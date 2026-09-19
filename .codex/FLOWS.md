# Flujos y reglas de negocio

## Acceso y navegación

El usuario inicia sesión en `/ingresar/`; las vistas del panel requieren autenticación. Tras entrar ve un resumen con métricas, agenda semanal, alertas y pacientes recientes. La navegación primaria es Resumen → Citas → Pacientes; las herramientas son Predicciones y WhatsApp. La cabecera ofrece búsqueda que lleva al listado de citas. Los formularios usan mensajes claros de éxito/error y regresan al listado tras guardar.

## Pacientes y citas

## Documentos clínicos

En `/citas/<id>/documentos-clinicos/`, el profesional crea una receta de exámenes, medicamentos u óptica. Guardar borrador conserva los datos; generar crea un PDF privado asociado a la cita; enviar genera el PDF si hace falta y lo copia a la cola del piso elegido. El personal del piso toma y confirma manualmente la impresión.

1. Crear un paciente con nombre; para recordatorios, guardar teléfono con prefijo internacional (`+...`) y marcar consentimiento explícito.
2. Crear una cita asociada. La fecha/hora se valida y el formulario impide dos citas `scheduled` en la misma hora.
3. Al guardar una cita, calcular riesgo solo si existe un modelo. Si no existe, dejar el riesgo vacío; nunca inventar un porcentaje.
4. Tras la atención, marcar `attended`, `missed` o `cancelled`. Solo asistencia e inasistencia conocidas sirven como etiquetas para entrenar.
5. Cambiar fecha o paciente de una cita reinicia el seguimiento del recordatorio; cambiar otros datos no lo hace.

El listado de citas y la búsqueda de la cabecera permiten buscar por nombre o teléfono del paciente y filtrar por estado. El listado de pacientes permite buscar por nombre o teléfono. En ambos, cada palabra escrita debe aparecer en el nombre o teléfono de la misma persona, aunque las palabras no estén juntas ni en el mismo orden; la búsqueda ignora mayúsculas. Las vistas limitan los listados iniciales a 100 registros; no lo describas como paginación. El calendario del resumen permite navegar por semanas manteniendo el día seleccionado.

## Historia clínica por paciente

El menú incluye un directorio de Historias clínicas, protegido por permisos, que permite buscar pacientes registrados por nombre o teléfono antes de abrir su ficha.

Desde Pacientes o Citas, el personal con permisos clínicos abre la historia de una persona. La pantalla reúne antecedentes, atenciones documentadas y todas sus citas, incluso cuando todavía no tienen nota clínica. Los antecedentes se completan o actualizan en un formulario separado de los datos de contacto. Cada atención se registra como una entrada nueva con fecha, profesional y una sola nota Markdown para motivo, hallazgos, impresión e indicaciones; puede vincularse a una cita anterior de ese mismo paciente o quedar como consulta histórica sin cita en el sistema. El editor ofrece botones de formato y una vista previa. Fecha, profesional, tipo de entrada y cita están en un panel desplegable. Una aclaración es otra entrada fechada; las anteriores siguen visibles. Las entradas previas con campos separados conservan esos datos y se muestran como texto normal.

Una entrada no puede vincularse a una cita futura, cancelada, no asistida o de otro paciente. Una cita ya vinculada a un registro clínico no puede cambiar de paciente, moverse al futuro ni pasar a cancelada/no asistida. La historia clínica no se envía por WhatsApp y no se usa como variable de predicción. Las notas administrativas de `Patient` siguen separadas.

## Predicción de inasistencia

El modelo actual es una regresión logística con estandarización. Utiliza día de la semana, hora, días de anticipación de la reserva, faltas previas y visitas previas. No usa diagnósticos, edad ni sexo. Devuelve probabilidad de faltar, nivel (`Bajo` < 30 %, `Medio` < 60 %, `Alto` desde 60 %) y señales administrativas descriptivas; estas señales no prueban causalidad.

Hay tres caminos distintos:

- `train_attendance --demo`: datos sintéticos reproducibles; solo demostración. Su AUC/Brier no validan resultados reales.
- `train_attendance --csv ...`: historial etiquetado (`resultado=asistio|falto`), ordenado cronológicamente.
- **Predicciones → Entrenar con mis citas**: usa citas terminadas; el historial previo de cada paciente se calcula al momento en que reservó la cita.

Entrenar requiere ≥50 citas y ≥10 de cada clase. Para datos reales se separa cronológicamente el último 25 % como prueba; se exige que ambos periodos contengan ambas clases. Los metadatos registran AUC, puntuación Brier, tasa base, tamaño y fuente. Antes de usar probabilidades operativamente, validar con datos recientes y revisar calibración, sesgos y deriva; no se usa para negar atención.

La carga para predecir acepta `.csv`, `.xlsx` y `.pdf` con tabla de texto; columnas: `nombre, fecha_cita, fecha_reserva, faltas_previas, visitas_previas`. Máximo 5 MB, 200 filas y 10 páginas PDF. Los PDF escaneados necesitan OCR previo. Cada fila inválida produce error visible; la carga no crea pacientes ni citas. Los resultados pueden descargarse como CSV y se guardan temporalmente en la sesión para esa descarga; no se conserva el archivo original.

## Impresiones, ingresos y auditoría

Un usuario autorizado carga un PDF de hasta 10 MB, elige uno de los tres pisos y lo añade a la cola. El personal del piso descarga el documento, toma el trabajo y lo marca como impreso o con error. Una reimpresión devuelve el mismo documento a pendiente y aumenta su contador; todas estas acciones quedan auditadas. La aplicación no se conecta directamente a las impresoras ni garantiza que un PDF descargado haya salido físicamente hasta que el usuario lo confirme.

Facturación es un registro interno de ingresos con fecha, concepto, importe en soles, medio de pago y paciente opcional. No emite comprobantes electrónicos, no calcula impuestos y no reemplaza un sistema contable o integración SUNAT. Las entradas no tienen eliminación desde la interfaz.

El registro de actividades muestra acciones relevantes de pacientes, citas, historias clínicas, impresiones e ingresos. No almacena contraseñas, contenido de documentos ni texto de notas clínicas. Solo usuarios con el permiso de auditoría pueden consultarlo.

## WhatsApp y recordatorios

En `/whatsapp/` se consulta la conexión con Evolution API; si falta la instancia, el usuario solicita QR y vincula el teléfono físicamente. El worker `reminders` revisa cada minuto las próximas citas dentro de la ventana configurada (`REMINDER_HOURS_BEFORE`, 24 por defecto, limitada a 1–168). Solo intenta citas programadas, futuras, no reclamadas, con teléfono y consentimiento, y solo cuando la conexión está abierta.

Antes de llamar a Evolution, el worker reclama la cita en transacción y marca `reminder_attempts=1` para evitar duplicados. Ante error ambiguo no reintenta solo; el usuario revisa la cita y puede pulsar **Reintentar recordatorio** si corresponde. Un `message_id` y `reminder_sent_at` significan aceptación por la API, no entrega final en el teléfono. No hay webhooks de estado de entrega integrados actualmente. El texto del mensaje solo incluye nombre, fecha y hora, nunca diagnóstico o motivo.

En la tabla de citas y en el formulario de edición se muestra el estado del recordatorio. **Programado** indica la fecha/hora en que entra a la ventana de envío; **Pendiente de envío** indica que ya está en esa ventana, no que exista un job individual garantizado. También se muestran **Envío aceptado** con fecha/hora, **Error de envío**, **Intento registrado**, **Sin autorización**, **Sin teléfono**, **Cita vencida** o **No aplica** según corresponda. La fecha prevista se calcula con la misma configuración que usa el worker (`clinic/reminders.py`). El estado se deriva de la cita en tiempo de lectura; no añade tabla ni tarea programada por cita.

Si cambias este flujo, prueba consentimiento, reconexión, reintento, duplicados, errores de red y cancelación antes de habilitar envíos reales.

## Reserva conversacional

El paciente inicia con una intención reconocible como “cita”, “consulta”, “agendar”, “reservar” o “turno”. El asistente solicita nombre y apellido, fecha DD/MM/AAAA, hora HH:MM, autorización separada para recordatorios y confirmación final. Permite `CANCELAR` en cualquier paso y olvida un flujo sin actividad tras 30 minutos. Los horarios ofrecidos son de lunes a sábado, entre `WHATSAPP_BOT_OPEN_HOUR` (9 por defecto) y `WHATSAPP_BOT_CLOSE_HOUR` (18 por defecto), cada media hora, desde una hora en adelante y hasta 90 días. Estas horas son una política configurable del bot; la interfaz manual de citas conserva sus reglas actuales.

Se consulta la base de datos antes de ofrecer horarios y otra vez al confirmar. Si la hora se ocupa, propone alternativas del día; si el día queda lleno, solicita otra fecha. La cita y el paciente se crean juntos únicamente tras `CONFIRMAR`. Un teléfono puede ser compartido: el bot busca una ficha con ese teléfono y nombre normalizado; si encuentra una sola, la reutiliza, y si no encuentra ninguna, crea una ficha nueva sin modificar las otras personas asociadas al número. Solo deriva a recepción cuando hay varias fichas que coinciden con el mismo teléfono y nombre, pues no puede elegir con seguridad. El consentimiento de recordatorios corresponde a la ficha seleccionada y sigue la respuesta explícita más reciente. Una confirmación del bot significa que la cita se guardó en la base de datos; el envío de esa respuesta puede fallar y aparece como error en `/whatsapp/`.

## Diagnóstico técnico de WhatsApp

Una cuenta autorizada abre **Diagnóstico técnico** e ingresa la contraseña técnica adicional. El acceso dura 30 minutos y cinco errores bloquean ese navegador durante cinco minutos. Un superusuario crea o rota la contraseña; la base guarda solo su hash y la rotación invalida accesos anteriores. Además de conocer la contraseña, la cuenta necesita el permiso `clinic.access_technical_dashboard`.

El tablero muestra conexión del teléfono, configuración del webhook y eventos de las últimas 24 horas. Cada fila explica si Evolution aceptó la respuesta, repitió un evento, entregó un formato no compatible, no resolvió un LID, dirigió el evento a otra instancia o produjo un fallo interno/de red. El técnico puede marcar advertencias y errores como revisados con una nota breve. No se muestran mensajes, respuestas ni teléfonos completos, y los eventos vencen a los 30 días.
