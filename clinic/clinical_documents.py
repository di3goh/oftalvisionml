from io import BytesIO
from pathlib import Path

from django.conf import settings
from django.core.files.base import ContentFile
from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas


TYPE_HEADINGS = {
    "exams": "RECETA DE EXÁMENES",
    "medications": "RECETA DE MEDICAMENTOS",
    "optical": "RECETA ÓPTICA",
    "consultation": "CONSTANCIA DE CITA MÉDICA",
    "medical_leave": "DESCANSO MÉDICO",
    "optical_sale": "ORDEN ÓPTICA",
}


def _line(canvas_obj, x1, y1, x2, y2, color=colors.HexColor("#1b1b1b")):
    canvas_obj.setStrokeColor(color)
    canvas_obj.setLineWidth(.45)
    canvas_obj.line(x1, y1, x2, y2)


def _paragraph(canvas_obj, text, x, y, width, font="Helvetica", size=9, leading=13):
    words = (text or "Sin indicaciones.").split()
    lines, current = [], ""
    for word in words:
        proposal = f"{current} {word}".strip()
        if stringWidth(proposal, font, size) > width and current:
            lines.append(current)
            current = word
        else:
            current = proposal
    if current:
        lines.append(current)
    canvas_obj.setFont(font, size)
    for line in lines:
        canvas_obj.drawString(x, y, line)
        y -= leading
    return y


def build_pdf(document):
    buffer = BytesIO()
    page_width, page_height = A4
    c = canvas.Canvas(buffer, pagesize=A4)
    margin = 20 * mm
    logo_path = Path(settings.BASE_DIR) / "static" / "oftalvista-logo.png"
    if logo_path.exists():
        c.drawImage(str(logo_path), margin, page_height - 35 * mm, width=46 * mm, height=16 * mm,
                    preserveAspectRatio=True, mask="auto")
    c.setFillColor(colors.HexColor("#222222"))
    c.setFont("Helvetica-Bold", 8)
    c.drawRightString(page_width - margin, page_height - 24 * mm, "OFTALVISTA · CENTRO OFTALMOLÓGICO")
    c.setFont("Helvetica", 7)
    c.drawRightString(page_width - margin, page_height - 29 * mm, f"N.º {document.document_number}")
    _line(c, margin, page_height - 41 * mm, page_width - margin, page_height - 41 * mm)
    y = page_height - 53 * mm
    c.setFont("Helvetica-Bold", 15)
    c.drawString(margin, y, TYPE_HEADINGS[document.document_type])
    y -= 12 * mm
    c.setFont("Helvetica-Bold", 9)
    c.drawString(margin, y, f"Paciente:  {document.patient.full_name}")
    c.setFont("Helvetica", 9)
    patient_number = document.patient_id or 0
    c.drawString(margin, y - 6 * mm, f"Historia:  #{patient_number:05d}")
    age = f"{document.patient.age} años" if document.patient.age is not None else "No registrada"
    c.drawString(margin + 62 * mm, y - 6 * mm, f"Edad:  {age}")
    c.drawRightString(page_width - margin, y - 6 * mm, f"Fecha:  {timezone.localdate():%d/%m/%Y}")
    y -= 18 * mm
    payload = document.payload
    c.setFillColor(colors.HexColor("#f1f3f4"))
    c.rect(margin, y - 8 * mm, page_width - 2 * margin, 8 * mm, fill=1, stroke=0)
    c.setFillColor(colors.black)
    if document.document_type == "exams":
        c.setFont("Helvetica-Bold", 8)
        c.drawString(margin + 4 * mm, y - 5 * mm, "EXAMEN")
        c.drawString(margin + 72 * mm, y - 5 * mm, "INDICACIÓN CLÍNICA")
        c.drawString(margin + 143 * mm, y - 5 * mm, "PRIORIDAD")
        y -= 15 * mm
        c.setFont("Helvetica-Bold", 10)
        c.drawString(margin + 4 * mm, y, payload.get("exam_type", "Examen oftalmológico"))
        c.setFont("Helvetica", 9)
        _paragraph(c, payload.get("indication"), margin + 72 * mm, y, 64 * mm)
        c.drawString(margin + 143 * mm, y, payload.get("priority", "Normal"))
        y -= 23 * mm
        c.setFont("Helvetica-Bold", 9)
        c.drawString(margin, y, "Observaciones")
        y = _paragraph(c, payload.get("observations"), margin, y - 6 * mm, page_width - 2 * margin)
    elif document.document_type == "medications":
        c.setFont("Helvetica-Bold", 8)
        c.drawString(margin + 4 * mm, y - 5 * mm, "MEDICAMENTO")
        c.drawString(margin + 67 * mm, y - 5 * mm, "POSOLOGÍA")
        c.drawString(margin + 132 * mm, y - 5 * mm, "VÍA")
        y -= 15 * mm
<<<<<<< HEAD
        medications = payload.get("medications") or [{field: payload.get(field, "") for field in ("medication", "presentation", "dose", "frequency", "duration", "route")}]
        for medication in medications:
            c.setFont("Helvetica-Bold", 10)
            c.drawString(margin + 4 * mm, y, medication.get("medication") or "Medicamento")
            c.setFont("Helvetica", 9)
            posology = " · ".join(filter(None, [medication.get("presentation"), medication.get("dose"), medication.get("frequency"), medication.get("duration")]))
            _paragraph(c, posology, margin + 67 * mm, y, 58 * mm)
            c.drawString(margin + 132 * mm, y, medication.get("route") or "Oral")
            y -= 14 * mm
        c.setFont("Helvetica-Bold", 9)
        c.drawString(margin, y, "Indicaciones especiales")
        y = _paragraph(c, payload.get("instructions"), margin, y - 6 * mm, page_width - 2 * margin)
        c.setFont("Helvetica-Bold", 9)
        c.drawString(margin, y - 4 * mm, "Advertencias")
        y = _paragraph(c, payload.get("warnings"), margin, y - 10 * mm, page_width - 2 * margin)
=======
        c.setFont("Helvetica-Bold", 10)
        c.drawString(margin + 4 * mm, y, payload.get("medication", "Medicamento"))
        c.setFont("Helvetica", 9)
        posology = " · ".join(filter(None, [payload.get("presentation"), payload.get("dose"), payload.get("frequency"), payload.get("duration")]))
        _paragraph(c, posology, margin + 67 * mm, y, 58 * mm)
        c.drawString(margin + 132 * mm, y, payload.get("route", "Oral"))
        y -= 24 * mm
        c.setFont("Helvetica-Bold", 9)
        c.drawString(margin, y, "Indicaciones especiales y advertencias")
        y = _paragraph(c, " ".join(filter(None, [payload.get("instructions"), payload.get("warnings")])), margin, y - 6 * mm, page_width - 2 * margin)
>>>>>>> e8f8bc2d15b15f5e21843110150bc930a80f9cd7
    elif document.document_type == "optical":
        c.setFont("Helvetica-Bold", 8)
        c.drawString(margin + 4 * mm, y - 5 * mm, "PARÁMETRO")
        c.drawString(margin + 68 * mm, y - 5 * mm, "OJO DERECHO")
        c.drawString(margin + 125 * mm, y - 5 * mm, "OJO IZQUIERDO")
        y -= 15 * mm
        labels = [("Esfera", "right_sphere", "left_sphere"), ("Cilindro", "right_cylinder", "left_cylinder"),
                  ("Eje", "right_axis", "left_axis"), ("Adición", "right_add", "left_add")]
        c.setFont("Helvetica", 9)
        for label, right, left in labels:
            c.drawString(margin + 4 * mm, y, label)
            c.drawString(margin + 68 * mm, y, payload.get(right, "—"))
            c.drawString(margin + 125 * mm, y, payload.get(left, "—"))
            y -= 8 * mm
        c.setFont("Helvetica-Bold", 9)
        c.drawString(margin, y - 4 * mm, "Especificaciones")
        c.setFont("Helvetica", 9)
        specs = f"DP: {payload.get('pupillary_distance', '—')} · Lente: {payload.get('lens_type', '—')} · Material: {payload.get('material', '—')} · Tratamiento: {payload.get('treatment', '—')}"
        y = _paragraph(c, specs, margin, y - 10 * mm, page_width - 2 * margin)
<<<<<<< HEAD
        c.setFont("Helvetica-Bold", 9)
        c.drawString(margin, y - 4 * mm, "Observaciones")
        y = _paragraph(c, payload.get("observations"), margin, y - 10 * mm, page_width - 2 * margin)
=======
>>>>>>> e8f8bc2d15b15f5e21843110150bc930a80f9cd7
    elif document.document_type == "consultation":
        c.setFont("Helvetica-Bold", 9)
        c.drawString(margin, y - 5 * mm, "RESUMEN DE ATENCIÓN")
        y = _paragraph(c, payload.get("consultation_summary"), margin, y - 15 * mm, page_width - 2 * margin)
        c.setFont("Helvetica-Bold", 9)
        c.drawString(margin, y - 4 * mm, "Indicaciones")
        y = _paragraph(c, payload.get("instructions"), margin, y - 10 * mm, page_width - 2 * margin)
    elif document.document_type == "medical_leave":
        c.setFont("Helvetica-Bold", 10)
        c.drawString(margin, y - 5 * mm, f"Se otorga descanso médico por {payload.get('leave_days', '—')} día(s).")
        y -= 18 * mm
        c.setFont("Helvetica-Bold", 9)
        c.drawString(margin, y, "Motivo / diagnóstico")
        y = _paragraph(c, payload.get("diagnosis"), margin, y - 6 * mm, page_width - 2 * margin)
        c.setFont("Helvetica-Bold", 9)
        c.drawString(margin, y - 4 * mm, "Desde / hasta")
        y = _paragraph(c, f"{payload.get('leave_start', '—')} / {payload.get('leave_end', '—')}", margin, y - 10 * mm, page_width - 2 * margin)
        c.setFont("Helvetica-Bold", 9)
        c.drawString(margin, y - 4 * mm, "Indicaciones")
        y = _paragraph(c, payload.get("instructions"), margin, y - 10 * mm, page_width - 2 * margin)
    else:
        c.setFont("Helvetica-Bold", 9)
        c.drawString(margin, y - 5 * mm, "DETALLE DE ORDEN")
        y = _paragraph(c, payload.get("product_description"), margin, y - 15 * mm, page_width - 2 * margin)
        c.setFont("Helvetica", 9)
        y = _paragraph(c, f"Entrega: {payload.get('delivery_date', 'Por coordinar')} · Importe referencial: S/ {payload.get('amount', '—')}", margin, y - 4 * mm, page_width - 2 * margin)
    signature_y = max(35 * mm, y - 25 * mm)
    _line(c, page_width - margin - 55 * mm, signature_y, page_width - margin, signature_y)
    c.setFont("Helvetica-Bold", 9)
    professional = payload.get("professional_name") or (document.created_by.get_full_name().strip() if document.created_by else "")
    c.drawRightString(page_width - margin, signature_y - 5 * mm, professional or "Dr. Aníbal Orellana")
    c.setFont("Helvetica", 7)
    c.drawRightString(page_width - margin, signature_y - 9 * mm, "Centro Oftalmológico Oftalvista")
    _line(c, margin, 22 * mm, page_width - margin, 22 * mm, colors.HexColor("#777777"))
    c.setFont("Helvetica", 7)
    c.drawString(margin, 16 * mm, "Oftalvista · Documento clínico generado por el sistema")
    c.drawRightString(page_width - margin, 16 * mm, document.document_number)
    c.save()
    return buffer.getvalue()


def attach_pdf(document):
    document.pdf.save(f"{document.document_number}.pdf", ContentFile(build_pdf(document)), save=True)
    return document
