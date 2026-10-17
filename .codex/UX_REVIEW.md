# Revisión funcional y experiencia del doctor — 8 de octubre de 2026

## Alcance y resultado

Se revisaron las vistas, formularios, modelos, plantillas y pruebas actuales, conservando los cambios locales anteriores. La base del recorrido es coherente para un consultorio con una agenda compartida: identificación del paciente, reserva, atención, documentos y cierre administrativo. No equivale a validar todos los escenarios de producción ni la calidad clínica de los registros o del modelo.

Mejoras de esta entrega: calendario compartido en español, navegación correcta desde fin de mes, selección directa de mes/año, límites de nacimiento/atención, navegación de teclado, jerarquía visual del resumen y regreso a Hoy. La fecha elegida se conserva al crear una cita; el filtro por día no queda anulado por un periodo incompatible. Se rechazan resultados de citas futuras y se trata el conflicto de horario posterior a la validación sin duplicar citas ni perder el formulario.

## Eventos del doctor y evaluación

| Evento | Acción en el sistema | Evaluación y resultado esperado |
| --- | --- | --- |
| Revisar la jornada | Resumen → fecha → agenda | Correcto: orden por hora, estado visible y acceso a la historia. Se muestran hasta diez citas y el enlace permite consultar el total. |
| Identificar al paciente | Buscar nombre/DNI/teléfono; abrir historia | Correcto: revisar la ficha antes de crear otra; el DNI duplicado se rechaza. Recepción y permisos clínicos están diferenciados. |
| Registrar a alguien nuevo | Pacientes → Nuevo → Guardar y programar cita | Correcto: mantiene el paciente seleccionado y admite nacimiento o edad conocida. |
| Reservar/reprogramar | Citas → Nueva cita o Gestionar cita | Correcto para una agenda de un único horario compartido. La fecha seleccionada se conserva y una hora ocupada produce error. |
| Revisar antecedentes | Historia → antecedentes y consulta anterior | Correcto: permite continuidad y guarda una instantánea de antecedentes con la atención. Revisar alergias antes de prescribir. |
| Iniciar y guardar atención | Agenda → Iniciar atención → registrar consulta | Correcto: aparece cuando llegó la hora y existen permisos. Guardar una visita vinculada marca asistencia en la misma transacción; un formulario inválido no la marca. |
| Preparar receta/estudios/documentos | Guardar y preparar documentos | Correcto: reutiliza la atención; borrador, PDF definitivo y cola de impresión son acciones distintas. |
| Corregir información clínica | Registrar aclaración | Correcto: crea otra entrada y conserva la original. No equivale a editar el registro histórico. |
| Cerrar excepciones | Gestionar cita → No asistió o Cancelada | Correcto: no se permite inasistencia futura ni cancelar una cita con registro clínico. Marcar asistencia manualmente no genera una nota clínica. |
| Entregar y cobrar | Impresiones / Facturación, según permisos | El proceso es manual: confirmar impresión física y registrar ingreso. Facturación no emite comprobantes SUNAT. |

## Prueba manual sugerida en Docker

Usar datos ficticios y dejar desactivado el consentimiento de WhatsApp durante estas pruebas.

1. En Resumen, elegir otro día con el calendario y pulsar Nueva cita. Confirmar que mantiene la fecha y que la hora queda por completar.
2. Buscar una ficha ficticia por DNI. Crear otra solo si no existe; probar Guardar y programar cita.
3. Reservar una hora futura; intentar reservar otra cita a la misma hora. Debe mostrar un error y conservar los datos.
4. Reprogramar la cita; volver al listado y comprobar la nueva fecha/hora. No marcar Asistió o No asistió antes de tiempo.
5. Con una cita ficticia cuya hora ya pasó, abrir Iniciar atención, registrar antecedentes/consulta y guardar. Comprobar estado Asistió y entrada en historia. Repetir con un campo obligatorio vacío: no debe guardarse ni marcar asistencia.
6. Desde la atención, preparar documentos, guardar borrador, retomarlo, generar PDF y descargarlo. Comprobar identificación y fecha. La impresión física requiere confirmación humana.
7. Añadir una aclaración; verificar que la atención original continúa visible.
8. En móvil, abrir/cerrar menú y calendario. Probar enero 31 → febrero, febrero de un año bisiesto, cambiar año de nacimiento, Hoy y Quitar fecha en campos opcionales.

## Evidencia y límites

- 113 pruebas Django aprobadas con PostgreSQL temporal; `check` sin incidencias y `makemigrations --check --dry-run` sin cambios. Incluyen pacientes, citas, búsqueda, permisos, atenciones, documentos, anotaciones, impresión, ingresos, bot y recordatorios simulados.
- Ocho pruebas nuevas cubren fecha inicial, fechas inválidas, prioridad de filtro, estados futuros, resultados históricos/cancelación, conflicto de horario posterior a validación, reprogramación y conservación de cita ante conflicto.
- Tailwind compilado y JavaScript verificado. Seis pantallas renderizadas por Django se probaron con Chrome a 1440 y 390 px; calendario probado con teclado, año bisiesto, selección, borrado y retorno de foco. Las capturas están en `outputs/ui-review/`, ignorado por Git. La prueba visual usa fuentes de respaldo, sin descargar Google Fonts.
- La primera ejecución SQLite tuvo 112/113 aciertos por una aserción que ignoraba el nombre versionado del JavaScript; se corrigió y la suite posterior completa aprobó en PostgreSQL.
- Las pruebas visuales usan HTML renderizado con datos ficticios, no sesiones ni datos reales. El guardado y las redirecciones se verifican con el cliente Django. No hubo envíos reales de WhatsApp ni entrenamiento de modelos.
- La prueba de conflicto introduce otra reserva entre validar y guardar contra PostgreSQL; no es una prueba de carga de usuarios simultáneos.

## Decisiones de producto pendientes

- La agenda impide coincidencias exactas de hora globalmente; no modela varios médicos, consultorios ni duración y solapamiento de consultas. Definir esos datos antes de ampliar a atención simultánea.
- No hay estado Llegó/En espera/En atención. El flujo actual pasa de Programada a Asistió al guardar una visita; incorporar recepción y cola de espera si el trabajo diario lo necesita.
- Iniciar atención se habilita cuando llega la hora. Si se atiende antes, actualmente hay que ajustar la cita o registrar una atención sin vínculo; conviene definir una política explícita para llegadas anticipadas.
- Las listas tienen límite de cien registros, sin paginación. Con mayor volumen conviene paginar y mejorar la selección de pacientes en el formulario de citas.
- Un recordatorio aceptado por Evolution no confirma entrega. La entrega al teléfono y la impresión física necesitan pruebas manuales separadas.
