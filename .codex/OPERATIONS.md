# Desarrollo, operación y verificación

## Revision visual del tema claro (18 de octubre de 2026)

Fuentes IBM Plex Sans locales con licencia OFL. Compilar Tailwind antes de generar muestras: UI_REVIEW_OUTPUT=outputs/ui-review con scripts/render_ui_review.py. Los datos son ficticios, SQLite/media/modelos temporales; Evolution se simula para sus pantallas y nunca se envian mensajes. scripts/check_ui.cjs comprueba 40 pantallas a 1440/390 px con fuentes reales y sus interacciones. scripts/audit_ui.cjs revisa geometria, contraste de texto, jerarquia y buscadores a 360/390/768/1024/1440 px; informe outputs/ui-review/visibility-report.json. Ambas comprobaciones aprobaron. 123 pruebas Django y esquema sin diferencias. Ver DESIGN.md para criterios y limites.

## Verificación de interfaz (16 de octubre de 2026)

Actualización de la instancia local tras reportar que Nueva cita no permitía buscar: se confirmó que el contenedor web anterior no contenía `data-patient-picker`, `patient-picker.js` ni su carga en la plantilla base. Se reconstruyó la imagen web y se recreó únicamente ese servicio con `docker compose up -d --no-deps web`. Las migraciones clínicas hasta 0017 ya estaban aplicadas. Django `check` aprobó y el JavaScript versionado del buscador respondió HTTP 200 con el contenido actualizado. No se reiniciaron recordatorios ni servicios de datos. Esta actualización sustituye el estado anterior «no desplegado» de las verificaciones descritas abajo.

Correcciones posteriores de selección: 123 pruebas Django aprobadas con SQLite temporal, `check` correcto y sin migraciones nuevas. Las siete pruebas de `test_selection_ux.py` comprueban DNI para homónimos, selección por ID, minuto exacto, códigos manuales/minúsculas, descripción/categoría coherentes y ausencia de medicamentos automáticos al seleccionar diagnósticos.

Tailwind compilado y JavaScript comprobado. Chrome verificó 25 pantallas/estados a 1440 y 390 px. Las pruebas de interacción incluyen búsqueda de paciente por DNI y por palabras del nombre, invalidación de selección anterior, ausencia de resultados, teclado/Escape, filtros CIE-10 sin acentos, persistencia de seleccionados, ingreso manual y autocompletado, limpieza de categoría sugerida, prescripción independiente, hora exacta 09:37 y elección de mes/año. Capturas específicas: `patient-search-*`, `diagnosis-picker-*`, `time-picker-*` y `month-picker-*` dentro del directorio de revisión ignorado. Datos exclusivamente ficticios; no se desplegó en Docker.

116 pruebas Django aprobadas con SQLite temporal, `check` sin incidencias y comprobación de migraciones sin diferencias. Las pruebas de PDFs ahora cierran sus archivos después de leerlos, para permitir la limpieza de temporales en Windows. Tailwind compilado, JavaScript comprobado y diff sin errores de espacios.

`render_ui_review.py` admite `UI_REVIEW_OUTPUT=outputs/ui-review` para ejecutarse localmente. Este script y `verify_system.py` redirigen las rutas del modelo a temporales y cierran conexiones antes de limpiar la base. No requieren `.env` ni datos del consultorio. El render rechaza DATABASE_URL. En esta sesión se utilizó un entorno `.venv` local, ignorado por Git, porque Docker no estaba disponible.

Chrome verificó 25 pantallas/estados con datos ficticios a 1440 y 390 px, sin desbordamiento de página. Se probaron calendario, navegación móvil, campos obligatorios/condicionales, foco de resumen de errores y salto a campos simples y fecha/hora. Se inspeccionaron capturas de formularios, directorios móviles, documentos y resumen. Los artefactos están en `outputs/ui-review/` (ignorados por Git). Las capturas usan fuentes de respaldo y no son sesiones de producción. SQLite no verifica concurrencia de PostgreSQL. No se desplegó en Docker ni se enviaron WhatsApp reales.

## Revisión de agenda y calendarios (8 de octubre de 2026)

`scripts/verify_system.py` ejecuta collectstatic temporal, check, comprobación de migraciones y la suite Django. Ejecutarlo en un contenedor efímero de la imagen web con las fuentes montadas en solo lectura y `/app/models` en tmpfs. No pasar `.env` ni montar volúmenes del consultorio. Sin DATABASE_URL usa SQLite temporal; para PostgreSQL conectar exclusivamente a un contenedor de prueba desechable en una red interna. La revisión aprobó 113 pruebas con PostgreSQL; no hay nuevas migraciones.

`scripts/render_ui_review.py` genera seis muestras con pacientes ficticios bajo `/review`; rechaza DATABASE_URL y usa SQLite temporal. Montar únicamente `outputs/ui-review` en `/review`. `scripts/check_ui.cjs` sirve esas muestras en localhost, abre Chrome sin ventana y verifica anchos 1440/390, desbordamientos, visibilidad del icono, calendario y menú móvil. Requiere Playwright instalado fuera de las dependencias de ejecución; `PLAYWRIGHT_PACKAGE` permite señalar su paquete y `UI_BROWSER` el ejecutable. Las capturas y HTML generados se excluyen de Git.

El recorrido manual y los límites comprobados están en [UX_REVIEW.md](UX_REVIEW.md). Para publicar los cambios locales en Docker: `docker compose build web` y `docker compose up -d --no-deps web`. No se necesita reiniciar el worker por estos cambios de UI/formularios.

## Arranque local

La configuración de muestra está en `.env.example`. `start.sh` para Linux y `start.bat` (que ejecuta `start.ps1`) para Windows son los puntos de entrada recomendados: validan Docker, crean un `.env` privado con secretos aleatorios si falta, ejecutan `docker compose up --build -d`, esperan a Django y comprueban el acceso. `--no-build` en Linux y `-NoBuild` en Windows permiten reutilizar las imágenes locales. Los scripts nunca reemplazan un `.env` existente ni eliminan volúmenes. La app queda en `http://localhost:8000/ingresar/` y Evolution API en localhost:8080. Se requiere un superusuario Django para entrar. El vínculo WhatsApp necesita QR y acción con el teléfono del consultorio.

`compose.yaml` define los servicios `db`, `web`, `reminders`, `evolution-db`, `evolution-redis` y `evolution`. Los volúmenes de PostgreSQL, Redis/instancias de Evolution y `models/` contienen estado importante. No ejecutes `docker compose down -v`, borres volúmenes ni reemplaces artefactos reales por un modelo demo sin decisión explícita del usuario.

El volumen `media_data` conserva los PDFs privados de la cola de impresión. Inclúyelo en la política de respaldo y no uses `docker compose down -v`, porque eliminaría documentos junto con las demás bases y volúmenes persistentes.

## Comandos seguros habituales

```bash
./start.sh
./start.sh --no-build
docker compose ps
docker compose logs --tail=100 web
docker compose exec -T web python manage.py check
docker compose exec -T web python manage.py test
npm ci
npm run build:css
docker compose up --build -d web
```

`npm` solo compila estilos; Django sigue siendo quien sirve la UI. Si no hay Python/dependencias en el host, ejecuta comprobaciones dentro del contenedor. `docker compose up --build -d web` reconstruye el contenedor web sin eliminar la base de datos. Cambios del worker requieren reconstruir también `reminders`. Cambios de modelos Django requieren migración creada y revisada, y prueba de migración antes de despliegue.

La historia clínica se incorpora con `clinic.0003_clinicalentry_medicalhistory`, que crea dos tablas sin transformar los pacientes o citas existentes. Después de migrar, un superusuario puede entrar a las historias; a otras cuentas se les deben asignar explícitamente los permisos clínicos descritos en `SECURITY.md` desde la administración de usuarios. Antes de un uso clínico formal, documenta la política de respaldo, restauración, retención y auditoría de antecedentes.

`clinic.0004_clinicalentry_note_format_alter_clinicalentry_reason` marca las entradas existentes como texto simple y amplía la nota a 12 000 caracteres. Las nuevas se guardan en Markdown. La vista previa se solicita al mismo servidor y usa CSRF; no requiere un servicio externo.

## Comandos con efectos

- `python manage.py train_attendance --demo` **reemplaza** el artefacto persistente del modelo: úsalo solo para una instalación demo o con autorización consciente.
- `python manage.py train_attendance --csv ...` y el botón **Entrenar con mis citas** también reemplazan el modelo; conserva evidencia y evalúa sus métricas.
- `python manage.py run_reminders --once` **puede enviar WhatsApp reales** si hay citas elegibles. No es una prueba inocua: para verificar el código usa `manage.py test`, que simula llamadas externas.
- Reconstruir `web` interrumpe momentáneamente sesiones HTTP; coordina cambios en un entorno en uso.

## Matriz de verificación mínima

| Cambio | Pruebas esperadas |
| --- | --- |
| Solo documentación | Revisar rutas, comandos y consistencia con código; confirmar que no contiene secretos |
| UI/Tailwind | `npm run build:css`, render de escritorio y móvil, estados de carga/error/vacío afectados |
| Modelos, formularios o vistas | `manage.py check`, `manage.py test`, migraciones si cambia esquema |
| ML/importación | Pruebas de filas válidas/erróneas, límites de archivos, split temporal y distinción demo/real |
| WhatsApp/recordatorios | Mock de Evolution; consentimiento, elegibilidad temporal, éxito/error y no duplicación |
| Despliegue | `manage.py check --deploy`, HTTPS/proxy, hosts y cookies seguras, respaldos y restauración |

No consideres que el resultado “funciona” solo porque el contenedor arrancó. Separa pruebas de código, respuesta HTTP, visualización y entrega efectiva de WhatsApp. Consulta el `README.md` raíz para instrucciones de uso dirigidas a operadores.

## Activar y verificar el asistente

Configura `WHATSAPP_WEBHOOK_TOKEN` (secreto independiente de al menos 32 caracteres), `WHATSAPP_WEBHOOK_URL` (por defecto `http://web:8000/whatsapp/webhook/`) y permite el host `web` en `DJANGO_ALLOWED_HOSTS`. En `/whatsapp/`, tras conectar el teléfono, un usuario del personal pulsa **Encender bot**. Esto configura únicamente el evento `MESSAGES_UPSERT` en el webhook de esa instancia de Evolution. Si ya existía otro webhook por instancia, revisa su integración antes de activarlo porque Evolution usa una configuración por instancia.

Prueba el flujo automatizado con `python manage.py test`; simula Evolution y no envía mensajes reales. Para la prueba de extremo a extremo usa un número de prueba y una fecha disponible; verifica en el panel que aparece una sola cita tras `CONFIRMAR`, que el consentimiento es correcto y que la respuesta llegó al teléfono. El estado **Activo** confirma configuración de webhook, no recepción ni entrega. El contador de errores de respuesta indica intentos que Evolution no aceptó o cuya respuesta fue ambigua. La limpieza de datos del bot ocurre en el proceso `reminders` una vez al día.

El personal puede pulsar **Apagar bot** en la misma pantalla; esto deshabilita el webhook de la instancia y no detiene los recordatorios salientes. La pantalla muestra hasta cinco números y horas de respuestas fallidas para que recepción revise esas conversaciones. Para reanudar se usa **Encender bot**. Si el bot está encendido pero el teléfono perdió conexión, la pantalla muestra ambos estados por separado.

## Configurar y usar el diagnóstico técnico

Tras aplicar la migración `clinic.0010_whatsappeventlog_technicalaccesscredential`, un superusuario abre **Diagnóstico técnico** y el sistema lo dirige a `/soporte/clave/` para crear la contraseña adicional. Para otra cuenta técnica, asigna desde Django Admin el permiso **Puede acceder al diagnóstico técnico**; conocer la contraseña sin ese permiso no concede acceso. No establezcas la contraseña mediante SQL ni guardes su texto en `.env`, documentación o tickets.

El tablero solo explica eventos recibidos después de instalar esta versión; no puede reconstruir mensajes antiguos que el webhook descartó. Usa sus filtros para distinguir teléfono desconectado, webhook inactivo, contenido incompatible, LID sin número alternativo, duplicado, fallo de procesamiento y respuesta no aceptada. “Respuesta aceptada” continúa significando aceptación por Evolution, no entrega al teléfono. Para una verificación real de entrega hace falta un webhook de estado y una prueba con un teléfono autorizado.


## Migración del registro oftalmológico estructurado

`0012_structured_clinical_workflow` añade nacimiento, campos clínicos, instantáneas, catálogos e imágenes/anotaciones. No interpreta notas antiguas ni convierte edad en nacimiento. `0013_initial_diagnosis_catalog` añade CIE-10 inicial y reutiliza nombres/presentaciones de recetas anteriores; no cambia documentos originales ni infiere marcas/dosis.

Conservar respaldo de PostgreSQL y `media_data`. Ejecutar `python manage.py makemigrations --check --dry-run`, `python manage.py test` y `npm run build:css`. Las pruebas nuevas incluyen migración desde datos anteriores, historial, privacidad, conflictos de anotación, óptica y PDF de varias páginas. Actualizar web y reminders con las mismas fuentes, sin eliminar volúmenes. Una compilación exitosa no sustituye la revisión visual de escritorio/móvil cuando haya navegador disponible.

## Comprobaciones de octubre de 2026

La versión clínica pasó 89 pruebas Django, comprobación de esquema sin migraciones faltantes y compilación Tailwind. Se renderizaron y revisaron seis formatos PDF con datos ficticios, incluida receta médica de dos páginas. La sesión no ofreció navegadores conectados para verificar visualmente escritorio/móvil; esa comprobación sigue pendiente.

El respaldo previo de PostgreSQL de esta actualización quedó dentro del contenedor db, en `/tmp/oftalvista-before-clinical-20261002.dump`, con modo 600. Es una copia temporal de recuperación de la actualización; no sustituye un respaldo duradero ni se debe publicar. Los volúmenes de base, documentos, Evolution y modelos se conservaron.

Durante la construcción, npm audit reportó cuatro alertas altas en la cadena de desarrollo `@tailwindcss/cli -> @parcel/watcher -> micromatch -> braces`. El [aviso GHSA-vfj7-8cjw-p6xm](https://github.com/advisories/GHSA-vfj7-8cjw-p6xm) informa que no hay una versión corregida de braces a la fecha de la revisión. El ensayo `npm audit fix --dry-run --ignore-scripts` no propuso cambios de versiones. Esta dependencia sirve para compilar estilos y no está instalada en la imagen Python final. Evitar patrones de compilación aportados por usuarios no confiables y revisar el parche del proveedor cuando esté disponible; no se forzó una actualización o degradación de Tailwind.

Fuentes del catálogo inicial: [ICD-10-WHO 2019, refracción](https://klassifikationen.bfarm.de/icd-10-who/kode-suche/htmlamtl2019/block-h49-h52.htm), [catarata](https://klassifikationen.bfarm.de/icd-10-who/kode-suche/htmlamtl2019/block-h25-h28.htm) y [glaucoma](https://klassifikationen.bfarm.de/icd-10-who/kode-suche/htmlamtl2019/block-h40-h42.htm). El diseño de anotaciones sigue [Canvas y Pointer Events](https://developer.mozilla.org/en-US/docs/Web/API/Pointer_events/Using_Pointer_Events); el original privado permanece separado de los trazos JSON versionados.

La migración `0014_clinical_services_medication_details` añade el catálogo de estudios y campos opcionales composición, cantidad y vía en medicamentos. Es aditiva; crea su catálogo de servicios con valores comunicados por la clínica. Antes de aplicarla, conservar una copia de PostgreSQL y actualizar web/reminders juntos. En octubre de 2026 se ejecutaron 92 pruebas Django (incluidos alcance de servicios, antecedentes y campos de medicamentos) y Tailwind compiló correctamente. La fuente tabular real de medicamentos no estaba en la carpeta del proyecto y sus registros quedan pendientes.

La comprobación final de octubre de 2026 encontró 93 pruebas Django aprobadas y `makemigrations --check --dry-run` sin diferencias. `0015_medication_catalog_uniqueness` ajusta la identidad del catálogo para incluir composición, cantidad, presentación y vía; complementa `0014` sin reescribirla.

La comprobación final tras ampliar la vía de administración a texto libre: 93 pruebas Django aprobadas y `makemigrations --check --dry-run` sin diferencias. La migración `0016_expand_medication_route` solo amplía el campo de la instantánea de receta a 80 caracteres.


## Importación del Word (3 de octubre de 2026)
Tras aplicar 0017_optional_medication_name, ejecutar python manage.py import_clinic_medications. Conserva campos ausentes, no borra registros ni reemplaza filas existentes. Mantener respaldo previo de PostgreSQL. La fuente contiene 30 medicamentos; cualquier corrección de nomenclatura requiere datos confirmados por la clínica.

Verificación de esta entrega: 98 pruebas Django aprobadas, makemigrations --check --dry-run sin diferencias, JavaScript sin errores de sintaxis y Tailwind compilado. Web y reminders actualizados. Importación ejecutada: 30 nuevos, 0 existentes. Django check sin incidencias. Respaldo previo temporal: /tmp/oftalvista-before-medication-ux-20261003.dump dentro de db, permisos 600. No se dispuso de navegador para verificar escritorio/móvil.

## Verificación de facilidad de uso (8 de octubre de 2026)

Se aprobaron 105 pruebas Django, incluida la asistencia automática al registrar una visita, conservación del estado en aclaraciones y formularios inválidos, permisos de acciones clínicas, búsqueda por DNI, filtros por día/periodo y conteo de agenda superior a la vista previa. Se ejecutaron en un contenedor efímero de la imagen web existente, con las fuentes actuales montadas en solo lectura, base SQLite de pruebas y collectstatic dirigido a /tmp. No se iniciaron los workers de recordatorios ni se modificaron las bases, modelos o documentos persistentes. La primera ejecución no encontró el manifiesto estático del montaje; se corrigió preparando los estáticos temporales y se repitió la suite completa.

Tailwind compiló y JavaScript de navegación/formularios pasó la comprobación de sintaxis. La revisión visual en escritorio y móvil está pendiente porque no hay navegador conectado. Las pruebas de SQLite no equivalen a verificar bloqueos de concurrencia de PostgreSQL. No se reconstruyó ni desplegó la aplicación en esta revisión.

## Registro r?pido: noviembre de 2026
Migraci?n 0018: 308 categor?as/subcategor?as H00?H59 de MINSA, conservando registros existentes. Tailwind compilado. Despliegue y revisi?n visual pendientes. Fuente: https://files.minsa.gob.pe/s/szimSEZTwFrQR25

## Aplicaci?n en instancia local: 5 de noviembre de 2026
Web y reminders reconstruidos y activados. Migraci?n 0018 aplicada: 308 categor?as/subcategor?as H00?H59 confirmadas en PostgreSQL. Importaci?n de medicamentos: 1 nuevo (paracetamol 1 g), 30 existentes; 500 mg y 1 g separados. Dosis, frecuencia y duraci?n opcionales confirmados en la instancia. Respaldo previo privado dentro de db: /tmp/oftalvista-before-20261105.dump. 124 pruebas aprobadas en base temporal, check y esquema correctos, Tailwind compilado. Revisi?n automatizada de 40 pantallas a 1440/390 px aprobada; capturas de formulario/diagn?stico inspeccionadas. Acceso HTTP 200.

Citas simultaneas y controles: migracion 0019 retira unicidad por hora sin borrar citas. Respaldo previo en db /tmp/oftalvista-before-simultaneous-20261105.dump. Web/reminders reconstruidos y activados. 125 pruebas aprobadas; esquema/check correctos; Tailwind compilado durante build; 41 pantallas revisadas automaticamente a 1440/390 px, incluido control breve sin motivo ni tonometria obligatorios.

Selector de hora simplificado desplegado: web/reminders actualizados, HTTP 200, Tailwind compilado y 125 pruebas Django aprobadas. Revision de 41 pantallas a 1440/390 px aprobada, incluyendo hora invalida, entrada HHMM y ajuste +5 minutos. Capturas del selector inspeccionadas en ambos tamanos.

Control con diagnostico previo de referencia desplegado: seccion opcional plegada para nuevos diagnosticos, sin copia automatica. 126 pruebas aprobadas; revision automatizada de 41 pantallas a 1440/390 px y capturas de control inspeccionadas. Web/reminders actualizados, HTTP 200. Sin migracion de datos.

Receta medica actualizada y desplegada: cinco columnas independientes y firma al pie de ultima pagina. 126 pruebas Django aprobadas; muestras ficticias de 1/2 paginas generadas, texto/posicion de firma comprobados y todas las paginas renderizadas e inspeccionadas. Script reproducible: scripts/review_prescription_pdf.py. Web/reminders reconstruidos y activados; HTTP 200. PDFs historicos sin modificar.

Receta con concentracion independiente y campos vacios desplegada. 127 pruebas aprobadas; muestras con tabletas/gotas/campos vacios en 1 y 2 paginas, firma elevada a posicion 681 pt desde arriba, sin Sin registrar; paginas renderizadas e inspeccionadas. Web/reminders actualizados y HTTP 200. Sin cambios a PDFs historicos ni a pautas o concentraciones guardadas.
`n## WhatsApp: solo recordatorios (noviembre de 2026)`nWeb y reminders operan solo con recordatorios autorizados; el webhook conversacional de la instancia se encuentra apagado y la ruta entrante no procesa mensajes. Se deshabilitaron 26 pruebas del bot retirado; las pruebas de consentimiento y rechazo de activación verifican el comportamiento vigente.

## Preparación de VPS Ubuntu
La guía de despliegue vigente está en README.md. El contexto Docker usa una lista permitida de código y excluye datos locales, salidas, secretos y modelos. El modelo principal se transfiere por separado a models/. Compose mantiene web y Evolution en localhost. Las pruebas de despliegue se ejecutan con datos temporales y sin red. Para HTTPS detrás de un proxy confiable, configura hosts, orígenes, cookies seguras y confianza explícita en la cabecera solo después de configurar el proxy.
