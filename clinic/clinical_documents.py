from io import BytesIO
import re
from pathlib import Path
from xml.sax.saxutils import escape
from django.conf import settings
from django.core.files.base import ContentFile
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, KeepTogether

TYPE_HEADINGS = {
    "exams": "RECETA DE EXÁMENES", "medications": "RECETA MÉDICA",
    "optical": "RECETA ÓPTICA", "consultation": "CONSTANCIA DE CITA MÉDICA",
    "medical_leave": "DESCANSO MÉDICO", "optical_sale": "ORDEN ÓPTICA",
}


def medication_identity(item):
    """Separate a single explicit strength; never infer dose or alter compounds."""
    name = item.get("generic_name") or item.get("medication", "")
    composition = item.get("composition", "")
    strength = ""
    pattern = r"^(.+?)\s+(\d+(?:[.,]\d+)?\s*(?:MG|MCG|G|GR|%|UI)(?:\s*/\s*(?:\d+(?:[.,]\d+)?\s*)?ML)?)$"
    source = composition or name
    match = re.fullmatch(pattern, source.strip(), flags=re.IGNORECASE)
    if match and not re.search(r"[+;/]|\d", match[1]):
        strength = match[2]
        if composition:
            composition = match[1]
        else:
            name = match[1]
    parts = []
    for value in (name, item.get("brand"), composition, item.get("presentation")):
        if value and value.strip().casefold() not in [p.casefold() for p in parts]:
            parts.append(value.strip())
    if item.get("quantity"):
        parts.append("Contenido / cantidad: " + item["quantity"])
    return "\n".join(parts), strength


def build_pdf(document):
    """Build a paginated, private PDF from the saved document snapshot."""
    buffer = BytesIO()
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="ClinicalBody", fontName="Helvetica", fontSize=10, leading=15,
                              spaceAfter=5, textColor=colors.HexColor("#263c37"), splitLongWords=True))
    styles.add(ParagraphStyle(name="ClinicalSmall", parent=styles["ClinicalBody"], fontSize=8, leading=12))
    styles.add(ParagraphStyle(name="ClinicalHeading", parent=styles["ClinicalBody"], fontName="Helvetica-Bold",
                              fontSize=11, spaceBefore=10, spaceAfter=7))
    styles.add(ParagraphStyle(name="ClinicalTitle", parent=styles["ClinicalHeading"], fontSize=17, leading=22, spaceAfter=15))

    def p(value, style="ClinicalBody"):
        empty = "" if document.document_type == "medications" else "Sin registrar"
        return Paragraph(escape(str(value if value not in (None, "") else empty)).replace("\n", "<br/>"), styles[style])

    def section(title, value):
        if value not in (None, ""):
            story.extend([p(title, "ClinicalHeading"), p(value)])

    def table(rows, widths, blank_prescription=False):
        padding = 5 if document.document_type == "medications" else 8
        result = Table([[p(cell, "ClinicalSmall") for cell in row] for row in rows], colWidths=widths, repeatRows=1, splitInRow=1, hAlign="LEFT",
                       minRowHeights=[0] + [14 * mm] * (len(rows) - 1) if blank_prescription else None)
        result.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eaf3ef")),
            ("LINEBELOW", (0, 0), (-1, 0), .7, colors.HexColor("#a8c6bb")),
            ("LINEBELOW", (0, 1), (-1, -1), .3, colors.HexColor("#e1e8e5")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8), ("TOPPADDING", (0, 0), (-1, -1), padding),
            ("BOTTOMPADDING", (0, 0), (-1, -1), padding),
        ]))
        return result

    payload = document.payload
    professional = payload.get("professional_name") or (document.created_by.get_full_name().strip() if document.created_by else "")
    day = document.clinical_date
    snapshot = payload.get("patient_snapshot", {})
    name = snapshot.get("name", document.patient.full_name)
    dni = snapshot.get("dni", document.patient.dni)
    age = snapshot.get("age", document.patient.age_on(day))
    age_text = str(age) + " años" if age is not None else ("________________" if document.document_type == "medications" else "Sin registrar")
    story = []
    logo = Path(settings.BASE_DIR) / "static" / "oftalvista-logo.png"
    if logo.exists():
        image = Image(str(logo))
        ratio = image.imageHeight / image.imageWidth
        image.drawWidth = 48 * mm
        image.drawHeight = image.drawWidth * ratio
        image.hAlign = "LEFT"
        story.extend([image, Spacer(1, 6 * mm)])
    story.append(p(TYPE_HEADINGS[document.document_type], "ClinicalTitle"))
    story.extend([p("Paciente: " + name), p("DNI: " + (dni or ("________________" if document.document_type == "medications" else "Sin registrar")) + "     Edad: " + age_text),
                  p("Fecha de atención: " + day.strftime("%d/%m/%Y")), Spacer(1, 5 * mm)])

    if document.document_type == "medications":
        story.append(p("Receta N.º: " + document.document_number, "ClinicalSmall"))
        signature = [Spacer(1, 15 * mm), p("__________________________")]
        if professional:
            signature.append(p(professional))
        signature.append(p("Firma y sello del profesional", "ClinicalSmall"))
        header = Table([[story, signature]], colWidths=[112 * mm, 58 * mm], hAlign="LEFT")
        header.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (0, 0), 6 * mm),
            ("RIGHTPADDING", (1, 0), (1, 0), 0),
            ("TOPPADDING", (0, 0), (-1, -1), 0),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ]))
        story = [header]
        story.extend([p("Diagnóstico", "ClinicalHeading"), p(payload.get("diagnosis"))])
        if not payload.get("diagnosis"):
            story.append(Spacer(1, 6 * mm))
        medications = payload.get("medications", [payload] if payload.get("medication") else [])
        rows = [["Medicamento / presentación", "Concentración", "Dosis", "Frecuencia", "Duración", "Vía / indicaciones"]]
        for item in medications:
            medication, strength = medication_identity(item)
            rows.append([
                medication, strength,
                item.get("dose"), item.get("frequency"), item.get("duration"),
                "\n".join(filter(None, [item.get("route"), item.get("instructions")])),
            ])
        if not medications:
            rows.extend([["", "", "", "", "", ""] for _ in range(3)])
        story.append(table(rows, [42 * mm, 26 * mm, 22 * mm, 25 * mm, 23 * mm, 32 * mm],
                           blank_prescription=not medications))
        for title, key in (("Indicaciones generales", "instructions"), ("Advertencias / alergias", "warnings")):
            story.extend([p(title, "ClinicalHeading"), p(payload.get(key))])
            if not payload.get(key):
                story.append(Spacer(1, 8 * mm))
    elif document.document_type == "optical":
        def optical_value(eye, field, legacy=None):
            value = payload.get(eye + "_" + field, payload.get(legacy, "") if legacy else "")
            if isinstance(value, list):
                return ", ".join(value)
            if field in ("sphere", "cylinder", "add") and value not in ("", None):
                try:
                    return f"{float(value):+.2f}"
                except (TypeError, ValueError):
                    return value
            if field == "axis" and value not in ("", None):
                return str(value).rstrip("°") + "°"
            if field == "pupillary_distance" and value not in ("", None):
                return str(value) + " cm"
            return value or "Sin registrar"
        rows = [["Parámetro", "Ojo derecho (OD)", "Ojo izquierdo (OI)"]]
        for label, field, legacy in [
            ("Esfera", "sphere", None), ("Cilindro", "cylinder", None), ("Eje", "axis", None), ("Adición", "add", None),
            ("Distancia pupilar", "pupillary_distance", None), ("Tipo de lente", "lens_type", None),
            ("Tratamientos del lente", "treatments", None), ("Material", "material", None),
        ]:
            rows.append([label, optical_value("right", field, legacy), optical_value("left", field, legacy)])
        story.append(table(rows, [50 * mm, 60 * mm, 60 * mm]))
        legacy = payload.get("legacy_optical", {}) or {key: payload[key] for key in ("pupillary_distance", "lens_type", "material", "treatment") if payload.get(key)}
        if legacy:
            labels = {"pupillary_distance": "Distancia pupilar (unidad no registrada)", "lens_type": "Tipo de lente", "material": "Material", "treatment": "Tratamiento del lente"}
            section("Especificaciones del registro anterior", "\n".join(f"{labels.get(key, key)}: {value}" for key, value in legacy.items()))
        section("Observaciones", payload.get("observations"))
    elif document.document_type == "consultation":
        if payload.get("format") == "brief":
            section("Diagnóstico", payload.get("diagnosis"))
        else:
            section("Motivo de consulta", payload.get("consultation_summary"))
            section("Sugerencias", payload.get("instructions"))
    elif document.document_type == "exams":
        services = payload.get("services") or payload.get("selected_services")
        if services:
            for scope, heading in (("clinic", "Exámenes disponibles en la clínica"), ("referral", "Solicitar o derivar (disponibilidad por confirmar)"), ("other", "Otros")):
                names = [item.get("name", "") for item in services if item.get("scope") == scope]
                if names:
                    section(heading, "\n".join("• " + name for name in names))
        else:
            section("Examen", payload.get("exam_type"))
        story.append(table([["Indicación clínica", "Prioridad"],
                            [payload.get("indication"), payload.get("priority", "Normal")]], [135 * mm, 35 * mm]))
        section("Observaciones", payload.get("observations"))
    elif document.document_type == "medical_leave":
        section("Descanso médico", "Se otorga descanso por " + str(payload.get("leave_days", "")) + " día(s).")
        section("Motivo / diagnóstico", payload.get("diagnosis"))
        section("Periodo", str(payload.get("leave_start", "")) + " al " + str(payload.get("leave_end", "")))
        section("Indicaciones", payload.get("instructions"))
    else:
        section("Producto o servicio", payload.get("product_description"))
        section("Importe referencial (S/)", payload.get("amount"))
        section("Fecha de entrega", payload.get("delivery_date"))
        section("Observaciones", payload.get("observations"))

    if document.document_type != "medications":
        story.append(KeepTogether([Spacer(1, 14 * mm), p("________________________________"), p(professional or "Profesional tratante"), p("Firma del profesional", "ClinicalSmall")]))

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setStrokeColor(colors.HexColor("#b9cdc4"))
        canvas.line(20 * mm, 18 * mm, 190 * mm, 18 * mm)
        canvas.setFont("Helvetica", 7)
        canvas.drawString(20 * mm, 13 * mm, "Oftalvista · " + document.document_number)
        canvas.drawRightString(190 * mm, 13 * mm, "Página " + str(doc.page))
        canvas.restoreState()

    doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm,
                            topMargin=18 * mm, bottomMargin=25 * mm, title=TYPE_HEADINGS[document.document_type], author="Oftalvista")
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return buffer.getvalue()


def attach_pdf(document):
    document.pdf.save(f"{document.document_number}.pdf", ContentFile(build_pdf(document)), save=True)
    return document
