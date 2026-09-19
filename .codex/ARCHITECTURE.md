# Arquitectura y mapa del código

## Stack y responsabilidades

## Documentos clínicos

`ClinicalDocument` enlaza una cita y paciente con un tipo de receta, datos estructurados y un PDF privado. `clinic/clinical_documents.py` genera recetas de exámenes, medicamentos u óptica con ReportLab. Al enviarlo, la vista crea una copia en `PrintJob`: la cola por piso sigue siendo el único control de impresión.

| Capa | Tecnología | Responsabilidad |
| --- | --- | --- |
| Servidor web | Python 3.12, Django 5.2, Gunicorn, WhiteNoise | Rutas, autenticación, formularios, plantillas, estáticos |
| Persistencia | PostgreSQL 16, Django ORM | Pacientes, citas, antecedentes, atenciones clínicas, riesgo y recordatorios |
| Presentación | Plantillas Django, Tailwind CSS v4, JavaScript mínimo | Panel responsive sin frontend separado |
| Predicción | scikit-learn, NumPy, joblib | Regresión logística y metadatos del entrenamiento |
| Archivos | `csv`, openpyxl, pdfplumber | Lectura tabular de CSV/XLSX/PDF de texto |
| Mensajería | Evolution API v2.3.7 + PostgreSQL/Redis propios | Vincular teléfono y enviar recordatorios vía WhatsApp-Baileys |
| Orquestación local | Docker Compose | `web`, `reminders`, `db`, `evolution`, `evolution-db`, `evolution-redis` |

`web` y `reminders` comparten la base de datos principal y el directorio persistente `models/`. Evolution API mantiene su propia base de datos, Redis y volumen de instancias. No hay servicio Python separado para IA, ni SPA, ni cola de tareas adicional. Los puertos publicados de web y Evolution escuchan solo en `127.0.0.1` en la configuración actual.

## Dónde cambiar cada cosa

| Archivo | Propósito |
| --- | --- |
| `config/settings.py`, `config/urls.py` | Configuración Django y rutas |
| `clinic/models.py`, `clinic/migrations/` | Estructura y migraciones de pacientes, citas e historia clínica |
| `clinic/forms.py` | Validación de formularios y cargas |
| `clinic/clinical_text.py`, `clinic/templatetags/clinical.py` | Render Markdown y limpieza de HTML de notas clínicas |
| `clinic/views.py` | Casos de uso HTTP, contexto y respuestas |
| `clinic/importers.py` | Lectura/normalización tabular |
| `clinic/ml.py` | Variables, entrenamiento, métricas y predicción |
| `clinic/reminders.py` | Ventana de envío compartida y estado visible del recordatorio |
| `clinic/whatsapp.py` | Adaptador HTTP a Evolution API |
| `clinic/management/commands/run_reminders.py` | Worker de recordatorios |
| `clinic/management/commands/train_attendance.py` | Entrenamiento por CSV o demo |
| `templates/clinic/base.html` | Layout, navegación y cabecera compartidos |
| `templates/clinic/*.html` | Pantallas del panel |
| `assets/input.css` | Tailwind, tokens, componentes y breakpoints |
| `static/clinical-editor.js` | Botones de formato y vista previa de la nota clínica |
| `clinic/tests.py` | Pruebas existentes de flujos clave |
| `compose.yaml`, `Dockerfile`, `.env.example` | Servicios y configuración de entorno |

## Datos persistentes

`PrintJob` guarda la cola manual de PDFs por piso, estado, responsables, marcas de tiempo y contador de reimpresiones. Los archivos se guardan en el volumen privado `media_data` y se descargan exclusivamente mediante una vista autenticada; no se publican desde `MEDIA_URL`. `RevenueEntry` guarda ingresos administrativos en soles sin representar comprobantes tributarios. `ActivityLog` conserva una bitácora inmutable desde la interfaz con usuario, acción, tipo de objeto y resumen sin copiar contenido clínico.

`WhatsAppEventLog` registra durante 30 días el resultado técnico de eventos autenticados del webhook: respuesta aceptada, fallo, duplicado o motivo de descarte. Solo conserva causa, nivel, tipo de excepción, huella no reversible del ID y últimos cuatro dígitos del contacto; nunca el mensaje ni la respuesta. `TechnicalAccessCredential` guarda únicamente el hash Django de la contraseña adicional del panel técnico.

`Patient` guarda nombre, teléfono internacional, consentimiento de WhatsApp y notas administrativas. `Appointment` guarda paciente, fecha de cita/reserva, estado (`scheduled`, `attended`, `missed`, `cancelled`), motivo breve, riesgo calculado y seguimiento del recordatorio. Las citas protegen la eliminación del paciente (`PROTECT`). El riesgo de una cita se vuelve a calcular al guardarla; no hay recálculo masivo automático de citas previas tras reentrenar.

`MedicalHistory` guarda antecedentes generales, oculares y familiares, alergias y medicación, con autor y fecha de última actualización. `ClinicalEntry` guarda atenciones y aclaraciones fechadas; cada una pertenece a un paciente y puede vincularse a una cita previa de ese mismo paciente. `reason` contiene la nota clínica; `note_format` distingue las entradas previas en texto simple de las nuevas en Markdown. Los campos antiguos de hallazgos, impresión y plan se conservan para leer entradas existentes, pero el formulario nuevo usa una sola nota. Las entradas no tienen ruta de edición ni eliminación: una corrección se agrega como aclaración. Ambos modelos protegen la eliminación de sus pacientes o citas asociadas. La historia se muestra en `/pacientes/<id>/historia/` y sus formularios están bajo esa ruta; requieren permisos Django específicos de los modelos clínicos además de autenticación.

`models/attendance.joblib` y `models/attendance.json` son artefactos locales persistidos; `.gitignore` los excluye. `attendance.json` informa fuente, fecha, variables y métricas. El modelo `joblib` solo se carga desde la ruta local fija; jamás aceptes un pickle/joblib subido por usuario.

## Rutas de aplicación

`/impresiones/` gestiona la cola manual por piso; `/facturacion/` registra ingresos internos y `/actividades/` muestra la auditoría a usuarios autorizados. Ninguna de estas rutas realiza impresión automática.

`/historias-clinicas/` ofrece al personal con permisos clínicos un directorio buscable que conduce a la historia de cada paciente.

`/soporte/` muestra el diagnóstico de WhatsApp exclusivamente a cuentas con `clinic.access_technical_dashboard` después de desbloquear una segunda contraseña. `/soporte/clave/` permite a un superusuario crear o rotar esa contraseña.

`/ingresar/` y `/salir/` manejan sesión; `/` es resumen; `/pacientes/` y `/citas/` ofrecen listado y formularios; la historia clínica está dentro de cada paciente; `/predicciones/` permite carga, entrenamiento desde historial y descarga; `/whatsapp/` muestra conexión/QR. `/admin/` es el administrador nativo de Django. Los nombres de URL y sus rutas exactas se definen en `config/urls.py`; usa `{% url %}` y `reverse()` en vez de codificar rutas absolutas.

## Límites de implementación

- La vista prepara datos y delega: validaciones en `forms.py`/`importers.py`, estimación en `ml.py`, API externa en `whatsapp.py`.
- Los mensajes se generan en el servidor; no colocar claves de Evolution ni datos privados en JavaScript del navegador.
- Mantén migraciones Django para cambios de esquema; no alteres tablas manualmente como parte normal de desarrollo.
- No conviertas un dato administrativo (`risk_probability`) en diagnóstico médico o decisión automatizada sobre atención.

## Asistente de reservas por WhatsApp

`/whatsapp/webhook/` recibe exclusivamente eventos `MESSAGES_UPSERT` de la instancia de Evolution API. `clinic/views.py` valida el token privado del encabezado, el tipo de evento, la instancia, el remitente y el tamaño del cuerpo. `clinic/whatsapp_diagnostics.py` normaliza contenedores efímeros y respuestas de botones/listas, y registra el resultado sin contenido. `clinic/booking_bot.py` lleva la conversación por estados y consulta disponibilidad; `clinic/whatsapp.py` envía cada respuesta mediante Evolution. No se usa un modelo generativo para interpretar texto ni se aceptan grupos o multimedia. Los chats LID solo se procesan cuando Evolution entrega un `remoteJidAlt` telefónico verificable.

`BookingConversation` guarda el estado temporal por número y `InboundWhatsAppMessage` guarda el identificador único de cada evento y el resultado del intento de respuesta, sin conservar el texto del mensaje. Una restricción parcial única en `Appointment.starts_at` para estado `scheduled` evita reservas simultáneas de la misma hora también fuera del bot. El worker existente de recordatorios depura conversaciones, mensajes y diagnósticos con más de 30 días una vez al día; no se añade un servicio nuevo.
