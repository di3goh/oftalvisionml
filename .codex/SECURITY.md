# Seguridad, privacidad y límites de confianza

## Acceso y configuración

## Documentos clínicos

Las rutas de documentos requieren `generate_clinicaldocument` y permisos de lectura clínica. Los PDFs usan almacenamiento privado y rutas autenticadas; no se publican bajo `/media/`. La auditoría registra solo la acción y el identificador, nunca medicamentos, indicaciones, graduación u otro contenido clínico.

El panel usa autenticación por sesión de Django, contraseña validada, `@login_required` en vistas internas, CSRF en formularios y cierre de sesión por POST. No hay JWT; no lo añadas por costumbre si no existe un caso concreto. `settings.py` configura cookies HttpOnly/SameSite, `X_FRAME_OPTIONS=DENY` y otras cabeceras. Para exposición remota se necesita HTTPS, hosts/orígenes correctos, cookies seguras, proxy configurado y revisión de `check --deploy`. El `DEBUG` de producción debe estar apagado. `/admin/` usa Django Admin; controla qué usuarios tienen acceso.

`.env`, `.initial-admin-password`, bases de datos, CSV reales, sesiones, logs sensibles y `models/attendance.*` no son documentación publicable. Nunca imprimas claves de Evolution, contraseñas, teléfonos reales ni datos de salud en salidas de depuración o commits. Conserva archivos/volúmenes existentes al investigar. Usa `.env.example` solo con placeholders.

## Documentos, ingresos y auditoría

Los PDFs de la cola de impresión son datos privados: se validan por extensión, tamaño y firma PDF; se guardan con nombres aleatorios en el volumen persistente `media_data`; y solo se descargan mediante una vista autenticada con permiso. No publiques `/media/` mediante WhiteNoise, Nginx ni un proxy sin una capa equivalente de autorización. Define una política de retención y respaldo antes de usar la cola con documentos reales.

Los permisos `view/add/process_printjob`, `view/add_revenueentry` y `view_activitylog` deben asignarse por función laboral. La bitácora no tiene edición ni eliminación desde la interfaz y sus resúmenes excluyen el contenido clínico. El módulo de ingresos es administrativo y no debe almacenar números de tarjeta ni credenciales bancarias.

## Datos clínicos y predicción

La historia clínica requiere los permisos `view_medicalhistory` y `view_clinicalentry`; modificar antecedentes requiere además `add_medicalhistory` y `change_medicalhistory`, y añadir atenciones requiere `add_clinicalentry`. Solo una cuenta autorizada o superusuario puede abrir esas rutas. No se registran los modelos clínicos en Django Admin. Las páginas clínicas usan `Cache-Control: no-store`; las plantillas escapan texto de pacientes. Concede estos permisos únicamente al personal clínico autorizado desde la administración de usuarios. Las entradas de atención se agregan sin rutas de edición/borrado, con autor y fecha de creación. Los antecedentes registran autor y última modificación; cada nueva atención conserva una instantánea de los antecedentes vigentes, sin reinterpretar notas antiguas. Esto no versiona cada edición intermedia de antecedentes. Establece respaldo y auditoría antes de un uso clínico oficial.

Las notas nuevas guardan Markdown, no HTML. El servidor escapa el HTML escrito a mano, convierte Markdown y limpia la salida con `nh3` usando una lista corta de etiquetas y solo URL `http/https`; la vista previa usa el mismo renderizador por una ruta `POST` con sesión, permiso clínico y CSRF. No se cargan imágenes remotas ni scripts desde la nota. Las entradas anteriores mantienen `note_format=plain` y se escapan como texto normal, sin reinterpretar su contenido. El editor limita cada nota a 12 000 caracteres.

Minimiza datos personales: el modelo solo procesa calendario e historial administrativo. No uses diagnósticos, notas clínicas, edad o sexo sin una justificación, revisión de privacidad y validación explícita. Los archivos de predicción se leen en memoria, no se guardan como uploads ni crean fichas automáticamente; las filas de resultados sí quedan temporalmente en la sesión para descarga CSV. Si el volumen de datos cambia, revisa tamaño de sesión y retención.

  Un `joblib`/pickle puede ejecutar código al cargar: solo se carga el archivo producido y guardado localmente por el propio proyecto. Nunca aceptes un modelo serializado desde una carga de usuario o fuente no confiable. Los porcentajes no son diagnósticos ni decisiones clínicas. Las métricas mostradas en Predicciones son resultados reportados del archivo local, no validación clínica. No ocultes límites del modelo ni conviertas señales correlacionales en explicaciones causales.

## Integración WhatsApp

Solo se envían recordatorios a pacientes con `whatsapp_opt_in=True` y número internacional válido. El mensaje evita motivo de consulta y diagnóstico. El QR y el estado de conexión se sirven solo a usuarios autenticados y la respuesta tiene `Cache-Control: no-store`. Evolution API usa clave privada del servidor. No cambies a Cloud API por accidente: el proveedor elegido es Evolution API con WhatsApp-Baileys.

La API puede aceptar un envío sin garantizar entrega. Los errores ambiguos no se reintentan automáticamente para reducir duplicados. No registres cuerpos completos de mensajes o respuestas externas que puedan contener datos personales. Si se agregan webhooks de entrega, autentícalos/verifica su origen, hazlos idempotentes y define retención antes de mostrar estados de entrega al usuario.

El diagnóstico técnico exige sesión Django, el permiso `clinic.access_technical_dashboard` y una contraseña adicional. Esta contraseña se valida con los validadores de Django, se guarda solo con `make_password`, caduca a los 30 minutos por sesión y se bloquea temporalmente tras cinco errores. Solo un superusuario puede crearla o rotarla. `WhatsAppEventLog` no conserva cuerpos, respuestas, claves, JID completos ni teléfonos completos: guarda últimos cuatro dígitos, una huella HMAC del ID y causas generadas por el servidor. El worker elimina estos registros a los 30 días. Las notas de resolución no deben incluir datos del paciente.

## Revisión antes de cambios sensibles

Comprueba autorización en cada endpoint nuevo, método HTTP/CSRF para acciones, validación de archivos y datos, impacto en consentimiento, fugas por plantillas/logs y comportamiento ante error externo. Para cambios de esquema o servicios, planifica respaldo y reversión. Reporta claramente qué se verificó y qué requiere credenciales, teléfono o entorno productivo para validarse.

## Webhook del asistente

Evolution envía el evento por la red interna de Compose a `http://web:8000/whatsapp/webhook/`. La configuración por instancia añade el encabezado privado `X-Oftalvista-Webhook-Token`; Django lo compara en tiempo constante. Guarda `WHATSAPP_WEBHOOK_TOKEN` solo en `.env` con al menos 32 caracteres aleatorios; no uses la clave de Evolution como token público. El endpoint está exento de CSRF porque no usa sesión de navegador, pero rechaza solicitudes sin el token. `web` debe figurar en `DJANGO_ALLOWED_HOSTS`; no hace falta publicar el webhook en Internet si Evolution y Django comparten la red interna.

El bot procesa solo texto de chats individuales con JID telefónico o LID acompañado por un JID alternativo telefónico, filtra la instancia esperada y `fromMe=false`, limita cada cuerpo y deduplica por ID de mensaje. Normaliza mensajes efímeros, view-once de texto y respuestas de botones/listas, pero sigue rechazando multimedia y grupos. No guarda el contenido entrante ni el texto de respuesta. Guarda número, nombre provisional, cita deseada y consentimiento mientras dure el flujo; el worker depura conversaciones y eventos tras 30 días. No solicita diagnósticos ni motivo clínico. La API puede aceptar una respuesta sin garantizar que llegue al teléfono; si la respuesta HTTP no incluye un ID de mensaje se registra como fallo ambiguo y no se reintenta automáticamente para evitar duplicados.

El número de teléfono por sí solo no identifica a un paciente, porque puede compartirse en una familia. Para reutilizar una ficha se exige coincidencia de teléfono y nombre normalizado; si no existe, se crea una nueva solo tras confirmar la reserva. La respuesta no enumera nombres de otras fichas. Si hay más de una coincidencia exacta, recepción debe resolverla.


## Imágenes y documentos estructurados

Originales/anotaciones requieren permisos de lectura clínica; subir/anotar requiere también `add_clinicalentry`. Sesión, CSRF, métodos explícitos y `no-store` en todas las rutas. Se verifica extensión JPEG/PNG, contenido real, límite de 10 MB y 20 megapíxeles. No SVG ni imágenes remotas. Nombres aleatorios y almacenamiento privado en `media_data`; no publicar `/media/`.

JSON de anotaciones: máximo 200 marcas, 2000 puntos por marca, colores predefinidos, coordenadas finitas entre 0 y 1. Cada versión lleva autor y fecha; bloqueo transaccional de imagen y restricción única de revisión. Originales y versiones anteriores se conservan; la bitácora no copia contenido.

Documentos: validar formulario/formset antes de guardar. Receta de una atención usa su tratamiento persistido aunque el navegador envíe otro. Borrador debe pertenecer a la misma atención/cita y conservar su tipo. PDF nuevo congela nombre/DNI/edad y excluye teléfono. UUID evita colisiones de número. Las migraciones no reescriben PDF antiguos. DNI duplicado se rechaza en nuevas fichas; no se fusionan ni eliminan duplicados antiguos.

El catálogo `ClinicalService` solo conserva nombres clínicos compartidos por la clínica. Al generar una orden, `ClinicalDocument.payload` congela nombre y alcance del estudio para auditar qué se indicó. El listado `referral` se identifica como solicitar/derivar y no afirma que la clínica lo realice. Los nuevos campos de medicamentos no rellenan datos clínicos automáticamente; requieren entrada del personal desde una fuente autorizada.


La API GET /notificaciones/impresiones/ exige sesión y view_printjob; aplica no-store. Devuelve solo título, fecha/hora, piso, estado y enlace a cola, sin archivo ni datos adicionales del paciente. El cliente inserta texto mediante textContent y no guarda notificaciones en almacenamiento local. La campana solo aparece a usuarios con permiso.
`n## WhatsApp: solo recordatorios (noviembre de 2026)`nEl webhook entrante no procesa contenido ni responde conversaciones; la interfaz rechaza reactivar el asistente. La autorización y el teléfono se vuelven a consultar antes de enviar cada recordatorio. Evolution puede aceptar un envío sin confirmar su entrega. Esta sección prevalece sobre la descripción anterior del asistente.

## Proxy de producción
El registro de acceso de Gunicorn guarda fecha, método, ruta, estado y bytes de respuesta. Omite los parámetros de consulta y el encabezado Referer para proteger los términos de búsqueda de pacientes. Aplica el mismo criterio al proxy del VPS. En Nginx usa `$uri` para la ruta y omite `$request`, `$request_uri`, `$args` y `$http_referer` del formato de acceso.

DJANGO_TRUST_PROXY_HEADER=1 permite a Django confiar en X-Forwarded-Proto; actívalo únicamente cuando un proxy confiable reemplace esa cabecera y Gunicorn no sea accesible directamente por clientes. DJANGO_SECURE_COOKIES=1 activa cookies seguras y redirección HTTPS cuando DEBUG está desactivado. Los modelos joblib quedan fuera de Git y del contexto Docker; se transfieren por un canal privado y se cargan solo si su procedencia e integridad son confiables.
