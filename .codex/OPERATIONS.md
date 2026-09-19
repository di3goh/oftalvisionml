# Desarrollo, operación y verificación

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
