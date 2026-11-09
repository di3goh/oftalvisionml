# Flujos y reglas de negocio

## Orientación en pantalla (16 de octubre de 2026)

Al reservar se busca el paciente por nombre o DNI y se selecciona su ficha; escribir otra búsqueda invalida la selección anterior. Los minutos exactos se conservan. El filtro mensual de ingresos permite elegir año y mes mediante un diálogo y se aplica con el botón del formulario.

Seleccionar diagnósticos no asigna medicamentos. El profesional registra el tratamiento por separado; solo el tratamiento guardado se reutiliza al preparar su receta. El catálogo CIE-10 es parcial: se puede buscar una opción o ingresar un código y descripción juntos. Los códigos manuales se normalizan a mayúsculas. Para un código existente, una descripción incompatible se rechaza y su categoría se toma del catálogo, conservando las instantáneas anteriores.

Los formularios muestran requisitos explícitos y condiciones sin cambiar reglas de negocio. Un paciente necesita nacimiento o edad conocida; los medicamentos se identifican mediante nombre, marca o composición. Al fallar el guardado, el resumen permite ir a cada campo; los archivos deben seleccionarse de nuevo. Los formularios administrativos advierten al salir después de una modificación. Los directorios muestran DNI para distinguir pacientes y permiten limpiar búsquedas. En documentos se explica cuándo guardar borrador, generar PDF y enviar a la cola; enviar a impresiones no confirma impresión física.

## Ajustes de agenda (8 de octubre de 2026)

Nueva cita conserva `?day=AAAA-MM-DD` (años 2000–2100) y `?patient=ID` cuando son válidos. No propone una hora sin elección del usuario. Un filtro de día concreto prevalece sobre el periodo, manteniendo paciente y estado. Los formularios impiden registrar asistencia o inasistencia de una cita futura; permiten cancelar citas futuras y registrar resultados históricos.

El guardado de citas, riesgo y auditoría es transaccional. Si otro usuario ocupa la misma hora después de validar el formulario, la restricción de PostgreSQL se convierte en un error junto a la fecha; se conserva el formulario y no se crea una segunda cita. Otras infracciones de integridad no se silencian. Reprogramar sigue reiniciando el seguimiento del recordatorio; editar solo el motivo lo conserva.

Recorrido del doctor y pruebas manuales: [UX_REVIEW.md](UX_REVIEW.md).

## Acceso y navegación

El usuario inicia sesión en `/ingresar/`; las vistas del panel requieren autenticación. Tras entrar ve un resumen con métricas, agenda semanal, alertas y pacientes recientes. La navegación primaria es Resumen → Citas → Pacientes; las herramientas son Predicciones y WhatsApp. La búsqueda de la cabecera lleva al directorio de historias clínicas para usuarios con permisos clínicos, y a Pacientes para los demás; admite nombre, DNI o teléfono. Los formularios usan mensajes claros de éxito/error y regresan al listado tras guardar.

## Pacientes y citas

## Documentos clínicos

Desde una atención se abren `/atenciones/<id>/documentos/` e `/atenciones/<id>/imagenes/`, incluso sin cita. La receta toma diagnóstico y tratamiento de la atención y conserva su fecha; el navegador no puede sustituir ese tratamiento. Se permite tratamiento general sin medicamentos. Guardar borrador permite retomar el mismo documento; generar fija un PDF privado; enviar lo copia a la cola del piso. Los documentos antiguos de una cita siguen accesibles. El personal del piso confirma manualmente la impresión.

1. Crear un paciente con nombre; para recordatorios, guardar teléfono con prefijo internacional (`+...`) y marcar consentimiento explícito.
2. Crear una cita asociada. La fecha/hora se valida y el formulario impide dos citas `scheduled` en la misma hora.
3. Al guardar una cita, calcular riesgo solo si existe un modelo. Si no existe, dejar el riesgo vacío; nunca inventar un porcentaje.
4. Tras la atención, marcar `attended`, `missed` o `cancelled`. Solo asistencia e inasistencia conocidas sirven como etiquetas para entrenar.
5. Cambiar fecha o paciente de una cita reinicia el seguimiento del recordatorio; cambiar otros datos no lo hace.

El listado de citas permite buscar por nombre, DNI o teléfono y filtrar por estado, día y periodo (próximos siete días o mes actual). El listado de pacientes permite buscar por nombre, DNI o teléfono. En citas, cada palabra debe aparecer en el nombre, DNI o teléfono de la misma persona; en pacientes e historias clínicas también se consulta el DNI, aunque las palabras no estén juntas ni en el mismo orden; la búsqueda ignora mayúsculas. Las vistas limitan los listados iniciales a 100 registros; no lo describas como paginación. El calendario del resumen permite navegar por semanas manteniendo el día seleccionado.

## Historia clínica por paciente

El menú incluye un directorio de Historias clínicas, protegido por permisos, que permite buscar pacientes registrados por nombre, DNI o teléfono antes de abrir su ficha.

Desde Pacientes o Citas, el personal con permisos clínicos abre la historia de una persona. La pantalla reúne antecedentes, atenciones documentadas y todas sus citas, incluso cuando todavía no tienen nota clínica. Los antecedentes se completan o actualizan en un formulario separado de los datos de contacto. Cada atención es una entrada nueva con fecha, profesional y secciones para motivo, tiempo de enfermedad, síntomas, observaciones, evaluación oftalmológica, diagnósticos CIE-10 y tratamiento. Puede vincularse a una cita anterior del mismo paciente o quedar sin cita. Antes del registro se muestra la última consulta registrada con observaciones, diagnósticos y tratamiento. El motivo mantiene formato Markdown y vista previa; fecha y profesional permanecen visibles. Una aclaración es otra entrada fechada; las anteriores siguen visibles. Las entradas previas con campos separados conservan esos datos y se muestran como texto normal.

Una entrada no puede vincularse a una cita futura, cancelada, no asistida o de otro paciente. Una cita ya vinculada a un registro clínico no puede cambiar de paciente, moverse al futuro ni pasar a cancelada/no asistida. La historia clínica no se envía por WhatsApp y no se usa como variable de predicción. Las notas administrativas de `Patient` siguen separadas.

## Predicción de inasistencia

El modelo actual es una regresión logística con estandarización. Utiliza día de la semana, hora, días de anticipación de la reserva, faltas previas y visitas previas. No usa diagnósticos, edad ni sexo. Devuelve probabilidad de faltar, nivel (`Bajo` < 30 %, `Medio` < 60 %, `Alto` desde 60 %) y señales administrativas descriptivas; estas señales no prueban causalidad.

Hay tres caminos distintos:

- `train_attendance --demo`: datos sintéticos reproducibles; solo demostración. Su AUC/Brier no validan resultados reales.
- `train_attendance --csv ...`: historial etiquetado (`resultado=asistio|falto`), ordenado cronológicamente.
- **Predicciones → Entrenar con mis citas**: usa citas terminadas; el historial previo de cada paciente se calcula al momento en que reservó la cita.

Entrenar requiere ≥50 citas y ≥10 de cada clase. Para datos reales se separa cronológicamente el último 25 % como prueba; se exige que ambos periodos contengan ambas clases. Los metadatos registran AUC, puntuación Brier, tasa base, tamaño y fuente. Antes de usar probabilidades operativamente, validar con datos recientes y revisar calibración, sesgos y deriva; no se usa para negar atención.

La carga para predecir acepta `.csv`, `.xlsx` y `.pdf` con tabla de texto; columnas: 
ombre, fecha_cita, fecha_reserva, faltas_previas, visitas_previas`. Máximo 5 MB, 200 filas y 10 páginas PDF. Los PDF escaneados necesitan OCR previo. Cada fila inválida produce error visible; la carga no crea pacientes ni citas. Los resultados pueden descargarse como CSV y se guardan temporalmente en la sesión para esa descarga; no se conserva el archivo original.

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


## Registro oftalmológico y continuidad de atención

- Buscar por nombre, DNI o teléfono antes de crear otra ficha. **Guardar y programar cita** abre la agenda con el paciente seleccionado.
- La edad se calcula desde nacimiento. Si solo se conoce edad, se conserva ese dato sin inventar una fecha. El PDF calcula edad a la fecha de atención.
- Antecedentes: hipertensión, diabetes, glaucoma, alergias, alergias medicamentosas y otros. Alergias y otros requieren detalle al seleccionarse.
- Diagnóstico: búsqueda por nombre/código, filtro por categoría y selección de varios CIE-10. Un código manual solo tiene validación de formato; el profesional debe verificar su nomenclatura.
- Medicamentos: genérico, marca, presentación/descripción, dosis, frecuencia, duración, vía e indicaciones. Las sugerencias no son una recomendación clínica.
- Constancia completa: identificación, motivo y sugerencias. Resumida: identificación y diagnóstico. Se reutiliza la misma atención.
- Óptica: medidas OD/OI independientes, centésimas con signo, ejes de 0 a 180 grados y DP en cm por ojo. Tipo de lente tiene opciones; tratamientos admiten selección múltiple. Material es texto hasta definir el catálogo del consultorio.
- Los borradores ópticos antiguos conservan sus especificaciones; no se asigna una unidad a su DP si no estaba registrada.
- Imágenes: subir JPEG/PNG y elegir ojo; dibujar, marcar rectángulos, seleccionar elipses y colocar texto. Cada guardado crea versión. Un conflicto con otra persona bloquea el guardado y pide recargar.

## Antecedentes y órdenes de estudios

La historia clínica permite registrar diabetes tipo 1, tipo 2 o gestacional, hipertensión arterial, tuberculosis, artritis reumatoide y trastornos de coagulación. Otros antecedentes y RAMs se describen en sus campos de texto; los valores históricos se conservan. En la receta de estudios se pueden seleccionar varios ítems, separados en disponibles en la clínica y solicitar/derivar. Las órdenes y PDFs rotulan el segundo grupo como disponibilidad no confirmada. “Otros” admite texto libre. Los nombres del catálogo derivan de la lista compartida por la clínica; MINIMUC queda escrito tal como fue recibido.

El catálogo de medicamentos contempla nombre, marca, composición, cantidad, presentación y vía de administración, además de dosis, frecuencia, duración e indicaciones de cada receta. La tabla fuente de medicamentos debe recibirse antes de cargar nombres y marcas institucionales.


## Medicamentos y continuidad (3 de octubre de 2026)
Se incorporan 30 filas del Word MEDICAMENTOS OFTALVISTA mediante import_clinic_medications. La primera columna se conserva como categoría; genéricos y otros campos ausentes quedan vacíos. Se conserva la escritura original sin inferir datos. La prescripción acepta genérico, marca o composición como identificación y requiere dosis, frecuencia y duración. El buscador permite elegir una presentación y evita mezclar datos diferentes en una tarjeta ya completada.
La historia ofrece Preparar receta médica; la receta ofrece Completar o corregir tratamiento. Esto abre una aclaración con datos de la atención del mismo paciente, fecha original y tipo aclaración bloqueado. El médico revisa el tratamiento completo antes de guardar una nueva entrada. Guardar documentos mantiene el tipo elegido. Pacientes permite programar cita con la persona seleccionada.

## Facilidad de uso para el médico (8 de octubre de 2026)

Desde Resumen, el paciente abre su historia cuando el usuario tiene permisos clínicos; para recepción abre la gestión de la cita. Una cita programada cuya hora ya llegó ofrece Iniciar atención. Los indicadores Citas para hoy, Próximos 7 días e Inasistencias del mes abren sus filtros correspondientes. La agenda muestra hasta diez citas, informa el total real del día y ofrece un enlace al listado completo; el listado muestra hasta cien e informa cuando se supera ese límite.

Guardar una atención de tipo visita vinculada a una cita programada cambia esa cita a Atendida en la misma transacción y registra el cambio en la auditoría. Una aclaración no cambia el estado de la cita. Un formulario inválido no registra atención ni cambia el estado. Se mantienen las restricciones de paciente, fecha y estado de la cita y los permisos clínicos existentes. No se modifican registros anteriores en bloque.

El profesional tratante se selecciona desde el catálogo vigente: **Dr. Anibal Olivera** o **Dra. Rayzza Yesenia Oliveros Chavez**. La atención y todos los tipos de documento clínico muestran el mismo selector. Los nombres históricos fuera del catálogo se aceptan para conservar documentos antiguos, pero no se agregan como opciones nuevas.

## Registro rápido (noviembre de 2026)
Motivo de consulta obligatorio; evolución, hallazgos y dosis/frecuencia/duración opcionales. Se conserva identificación del medicamento y validación de valores ingresados. Migración 0018 añade 308 categorías/subcategorías H00–H59 del catálogo oficial MINSA sin sustituir registros existentes ni instantáneas.

Paracetamol: opciones independientes de 500 mg (0,5 g) y 1 g; no se infiere pauta de administraci?n. Las recetas hist?ricas conservan sus instant?neas.

## Controles y citas simultaneas (noviembre 2026)
La agenda manual permite varias citas programadas a la misma hora, sin limite fijo de cupos. Migracion 0019 retira la unicidad por hora; conserva citas y recordatorios independientes. El bot conserva su politica de ofrecer horas libres. Registrar control abre una nueva visita en la misma historia, con signos/sintomas, medida libre por ojo, biomicroscopia, tonometria opcional, diagnostico y tratamiento. No exige repetir motivo: si se omite guarda Control / siguiente atencion. Consulta completa conserva motivo obligatorio. Antecedentes se consultan sin repetirlos y cada control conserva su instantanea. No se infieren mediciones ni se copia tratamiento automaticamente.

En control, el ultimo registro con diagnosticos CIE-10 se muestra con su fecha como referencia, aunque existan controles posteriores sin diagnostico. No se copia ni se exige seleccionarlo otra vez. Anadir o actualizar diagnostico es una seccion opcional plegada, que se abre si hay datos o errores para conservar la edicion. Lo registrado se guarda solo en el nuevo control y conserva las entradas previas.


La campana de cabecera muestra documentos pendientes o con error de impresión, ocho más recientes con fecha/hora de incorporación, piso y estado. El contador incluye todos los pendientes y errores. Enlace a cola filtrada por piso/estado; se actualiza al abrir, al recuperar visibilidad y cada 60 segundos. Desaparecen al procesarse; no representa una bandeja de leídos ni confirma impresión física.

Facturación permite elegir un mes en español y su año, o Todos los períodos. El total corresponde al filtro aplicado; Ver todos restablece el listado. Los enlaces anteriores month=AAAA-MM se conservan. El pago se elige entre cuatro radios nativos con apariencia de botones y sin selección automática. El buscador de pacientes mantiene sus resultados al cambiar de control para evitar saltos de posición; se cierran al elegir o con Escape.
`n## WhatsApp: solo recordatorios (noviembre de 2026)`nEl asistente conversacional y su activación están deshabilitados. El webhook entrante responde sin procesar mensajes ni crear citas. La pantalla permite conectar el teléfono y explica el consentimiento. Los recordatorios conservan la ventana, reclamo y estados existentes; se comprueba nuevamente la autorización antes del envío. Esta sección prevalece sobre las descripciones anteriores del bot.
