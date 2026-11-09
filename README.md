# Oftalvista Sistema

Panel privado para gestionar pacientes y citas, estimar riesgo de inasistencia y enviar recordatorios autorizados por WhatsApp. Stack: Django, PostgreSQL, scikit-learn, Tailwind CSS y Evolution API. El asistente conversacional está desactivado.

## Iniciar

Con Docker iniciado, usa el lanzador de tu sistema operativo desde la raíz del proyecto:

```bash
# Linux
./start.sh
```

```powershell
# Windows
.\start.bat
```

El lanzador comprueba Docker y Compose, crea un `.env` privado con credenciales aleatorias si todavía no existe, construye e inicia todos los servicios, espera a Django y verifica el acceso web. En arranques posteriores puedes omitir la reconstrucción con `./start.sh --no-build` en Linux o `.\start.bat -NoBuild` en Windows. `start.bat` delega la ejecución en `start.ps1`; también puedes invocar este último directamente desde PowerShell. Los scripts conservan las bases de datos, documentos, modelos e instancia de WhatsApp existentes.

También puedes hacerlo manualmente: copia `.env.example` a `.env`, reemplaza sus claves de ejemplo y mantén `DATABASE_URL` coherente con `POSTGRES_PASSWORD`; luego ejecuta `docker compose up --build -d`. No publiques `.env`.

En una instalación nueva, ejecuta una sola vez `docker compose exec web python manage.py createsuperuser` para crear la cuenta interna. Si existe un archivo local de contraseña inicial, mantenlo privado, cambia la contraseña y elimina ese archivo cuando ya no lo necesites.

Abre `http://localhost:8000/ingresar/`.

Los puertos 8000 y 8080 solo escuchan en localhost. Para acceso remoto, usa un proxy HTTPS y configura los hosts/orígenes permitidos y `DJANGO_SECURE_COOKIES=1`. El CSS se compila con Tailwind v4 en la construcción de Docker; para desarrollo local ejecuta `npm ci && npm run build:css`.

## Despliegue en un VPS Ubuntu

Esta guía prepara el código para un servidor propio; no configura automáticamente el acceso público. Se necesitan Ubuntu actualizado, acceso SSH, Docker Engine con Compose v2, espacio para datos y copias, y un proxy inverso con HTTPS para acceso remoto. Mantén la base de datos, Redis y Evolution en la red privada de Compose; `web` y Evolution solo publican sus puertos en `127.0.0.1`. No expongas PostgreSQL, Redis, Evolution ni `/media/` directamente a Internet. Restringe SSH y los puertos públicos con el cortafuegos del servidor y su proveedor.

### Configuración privada

Transfiere el código sin `.env`, bases de datos, archivos privados, exportaciones ni modelos. Una copia nueva de Git no trae el estado de los volúmenes. No publiques secretos ni archivos de pacientes en el repositorio o el contexto de Docker.

Las reglas de `.gitignore` no eliminan archivos que ya estén en el historial de Git. Revisa también el índice y el historial antes de compartir o publicar el repositorio; retirar un archivo de la versión actual no elimina sus versiones anteriores.

En el directorio del proyecto en el VPS, crea `.env` solo si aún no existe:

```bash
umask 077
test ! -e .env && cp .env.example .env
```

Edita `.env` en el servidor y sustituye los valores ficticios por secretos independientes y aleatorios. `POSTGRES_PASSWORD` debe coincidir con la contraseña de `DATABASE_URL`; usa caracteres que puedan incorporarse sin ambigüedad a una URL, por ejemplo valores hexadecimales aleatorios. También configura `EVOLUTION_DB_PASSWORD`, `EVOLUTION_API_KEY` y `DJANGO_SECRET_KEY`. El lanzador `./start.sh` puede crear secretos automáticamente solo si `.env` todavía no existe, pero también inicia los servicios. Restringe el acceso al archivo (`chmod 600 .env`) y nunca lo incluyas en respaldos compartidos sin cifrar.

Para generar esos valores sin mostrarlos en la terminal, inmediatamente después de copiar el ejemplo intacto puedes ejecutar:

```bash
python3 - <<'PY'
from pathlib import Path
import os, secrets

path = Path('.env')
data = path.read_text(encoding='utf-8')
db_secret = secrets.token_hex(32)
replacements = {
    'DJANGO_SECRET_KEY=change-me-to-a-long-random-secret': 'DJANGO_SECRET_KEY=' + secrets.token_hex(48),
    'DATABASE_URL=postgresql://oftalvista:change-me@db:5432/oftalvista': 'DATABASE_URL=postgresql://oftalvista:' + db_secret + '@db:5432/oftalvista',
    'POSTGRES_PASSWORD=change-me': 'POSTGRES_PASSWORD=' + db_secret,
    'EVOLUTION_DB_PASSWORD=change-me': 'EVOLUTION_DB_PASSWORD=' + secrets.token_hex(32),
    'EVOLUTION_API_KEY=change-me-to-a-long-random-key': 'EVOLUTION_API_KEY=' + secrets.token_hex(32),
    'WHATSAPP_WEBHOOK_TOKEN=change-me-to-a-separate-random-token-of-at-least-32-characters': 'WHATSAPP_WEBHOOK_TOKEN=' + secrets.token_hex(32),
}
if any(old not in data for old in replacements):
    raise SystemExit('El archivo no es una copia intacta del ejemplo; no se modificó.')
for old, new in replacements.items():
    data = data.replace(old, new, 1)
path.write_text(data, encoding='utf-8')
os.chmod(path, 0o600)
PY
```

Mantén `DJANGO_DEBUG=0` en producción. Ajusta `DJANGO_ALLOWED_HOSTS` con los nombres o IP utilizados para acceder, separados por comas; incluye `localhost`, `127.0.0.1` y `web` cuando se necesiten para comprobaciones internas. Para HTTPS, `DJANGO_CSRF_TRUSTED_ORIGINS` contiene los orígenes externos completos con esquema y puerto cuando corresponda, separados por comas. No hay un dominio predeterminado: añade el que elijas cuando lo tengas, o configura la IP utilizada si tu solución HTTPS la admite.

### Proxy HTTPS

Instala y configura por separado un proxy HTTPS en el VPS que termine TLS y reenvíe solicitudes a `127.0.0.1:8000`. El proxy debe **reemplazar**, no aceptar del cliente, la cabecera `X-Forwarded-Proto`, enviando `https` únicamente para conexiones HTTPS, y transmitir el host válido. Por ejemplo, en la ubicación de Nginx que reenvía al servicio:

```nginx
proxy_pass http://127.0.0.1:8000;
proxy_set_header Host $host;
proxy_set_header X-Forwarded-Proto $scheme;
```

Las directivas anteriores son solo el bloque de reenvío: aún debes configurar la escucha TLS, el nombre o IP, el certificado, su renovación y la redirección HTTP → HTTPS. Una vez que el proxy esté operativo y sea el único punto de entrada confiable, configura `DJANGO_TRUST_PROXY_HEADER=1` y `DJANGO_SECURE_COOKIES=1` en `.env`, y recrea `web` y `reminders`. Django confiará en esa cabecera, marcará seguras las cookies de sesión y CSRF y redirigirá HTTP a HTTPS. No habilites la confianza en la cabecera si otros clientes pueden conectarse a Gunicorn y suministrarla directamente. Sin proxy confiable, deja `DJANGO_TRUST_PROXY_HEADER=0`. Para acceso local con túnel SSH y sin TLS termina la conexión solo en localhost y deja ambas opciones en `0`; no utilices HTTP público para datos clínicos.

### Modelo de predicción

El archivo requerido es `models/modelo_inasistencia_random_forest.joblib`. `models/` se monta desde el servidor en `web` y `reminders`; sus artefactos están fuera de Git y del contexto de Docker. Transfiérelo por un canal privado como SCP a la misma ruta del VPS y limita su lectura a las personas y procesos autorizados. Antes de usarlo, verifica origen, integridad, compatibilidad y autorización: un archivo joblib/pickle puede ejecutar código al cargarse. No descargues ni cargues modelos de origen desconocido. Si falta, el sistema sigue funcionando sin predicciones. La procedencia y los resultados del modelo no equivalen a validación clínica.

Por ejemplo, desde el equipo que tiene el archivo, después de verificar la identidad SSH del servidor y crear allí el directorio privado `models/`, sustituye los marcadores por tus datos y copia:

```bash
scp models/modelo_inasistencia_random_forest.joblib USUARIO@IP_DEL_VPS:/RUTA_DEL_PROYECTO/models/
```

En el VPS restringe el directorio y el archivo (`chmod 700 models` y `chmod 600 models/modelo_inasistencia_random_forest.joblib`) y verifica que los procesos que lo necesitan puedan leerlo. Conserva una copia protegida y comprueba que el archivo transferido coincide con el original, por ejemplo comparando su SHA-256 de forma privada.

### Inicio y comprobaciones

Tras preparar `.env` y, si corresponde, el modelo:

```bash
docker compose config --quiet
docker compose up -d --build
docker compose ps
docker compose exec -T web python manage.py migrate --check
docker compose exec -T web python manage.py check --deploy
```

Revisa las advertencias de `check --deploy`, incluidas HTTPS, cookies y HSTS; activa HSTS solo después de confirmar que todo el sitio funciona exclusivamente con HTTPS y de definir su política. En una base nueva crea una cuenta con `docker compose exec web python manage.py createsuperuser`. Verifica el acceso, permisos clínicos y archivos privados con usuarios autorizados. Conecta WhatsApp mediante QR si se necesita; comprueba recordatorios solo con un número de prueba autorizado. No ejecutes `run_reminders --once` como prueba inocua: puede enviar recordatorios reales.

### Persistencia y respaldo

`postgres_data` conserva PostgreSQL de la aplicación y `media_data` los documentos e imágenes privadas. `models/` es un directorio del servidor montado, no un volumen gestionado por Compose. `evolution_db_data`, `evolution_redis_data` y `evolution_instances` conservan el estado de Evolution; restaurar una sesión no garantiza que WhatsApp no solicite vincular el teléfono otra vez. Haz copias privadas, cifradas y externas al VPS de PostgreSQL, medios, modelo y, si se necesita, estado de Evolution; protege `.env` por separado. Prueba la restauración en un entorno aislado antes de depender de los respaldos.

Para crear una copia privada de PostgreSQL y de los archivos de aplicación en el propio servidor, antes de transferirla cifrada a otra ubicación:

```bash
umask 077
mkdir -p backups
docker compose exec -T db pg_dump -U oftalvista -Fc oftalvista > backups/oftalvista.dump
docker compose exec -T web tar -C /app/media -czf - . > backups/media.tar.gz
```

La base y los archivos deben respaldarse de forma coordinada durante una ventana sin escrituras si se necesita una recuperación consistente; esos comandos no incluyen Evolution ni el modelo. No restaures sobre una instalación con datos que deban conservarse sin revisar previamente el destino y hacer una copia. Nunca uses `docker compose down -v` para actualizar: elimina volúmenes persistentes.

## Entrenar el modelo

### Modelo principal de inasistencia

El sistema busca `models/modelo_inasistencia_random_forest.joblib` como modelo principal. Es un pipeline Random Forest de scikit-learn 1.9.1 y recibe un `DataFrame` con estas diez columnas exactas: `edad, distrito, zona_lima, sexo_registrado, paciente_nuevo, citas_previas, inasistencias_previas, dias_anticipacion, dia_semana, canal_reserva`.

No copies al proyecto el Excel real de entrenamiento. El archivo no debe contener ni transmitir nombres, DNI, teléfonos, diagnósticos o historias clínicas. `id_cita` y `resultado_cita` tampoco se envían al modelo. El resultado solo prioriza recordatorios y seguimiento administrativo; nunca limita la atención.

Para cargar o reemplazar el artefacto:

1. Copia el archivo validado como `models/modelo_inasistencia_random_forest.joblib`.
2. Confirma que fue generado con scikit-learn 1.9.1 y que conserva su pipeline de preprocesamiento.
3. Reconstruye el servicio: `docker compose up --build --force-recreate -d web`.
4. Ejecuta `docker compose exec -T web python manage.py check` y `docker compose exec -T web python manage.py test`.
5. Abre **Predicciones** y confirma que se muestre “Random Forest activo”. Al crear una cita con edad, distrito y sexo registrado completos, verifica que Citas muestre porcentaje y nivel Bajo, Medio o Alto.

El modelo anterior, si existe, se conserva únicamente en `models/legacy/attendance.joblib`; no participa en las predicciones principales. Los comandos históricos de entrenamiento escriben en `models/legacy/` y no reemplazan el Random Forest.

La prueba manual por archivo en **Predicciones** acepta CSV, Excel o PDF con las diez columnas administrativas mencionadas. No crea pacientes ni citas y no necesita información identificatoria.

### Entrenamiento anterior (legado)

`train_attendance --demo` queda disponible solo para compatibilidad y escribe en `models/legacy/`. Su resultado no se muestra ni se utiliza en las predicciones principales.

Para entrenar con historial real: `docker compose exec web python manage.py train_attendance --csv /ruta/dentro/del/contenedor/historial.csv`. El archivo CSV necesita las columnas `nombre,fecha_cita,fecha_reserva,faltas_previas,visitas_previas,resultado`. Resultado: `asistio` o `falto`. Mínimo 50 citas y 10 de cada clase. `fecha_cita` y `fecha_reserva`: `AAAA-MM-DD HH:MM` o `DD/MM/AAAA HH:MM`.

El modelo principal usa exclusivamente las diez variables administrativas documentadas arriba. La predicción no es una decisión clínica: sirve para priorizar confirmaciones. Antes de depender de los porcentajes, valida su calibración y rendimiento con datos recientes del consultorio y revisa sesgos y cambios de comportamiento. Los archivos de prueba se procesan en memoria y no se guardan como cargas.

Registrar el resultado real de cada cita conserva historial para futuras validaciones, pero esta versión no reentrena automáticamente el Random Forest desde la interfaz.

En Predicciones se pueden subir CSV, Excel `.xlsx` o PDF con las diez columnas exactas. Los PDF escaneados requieren OCR previo. Se limita a 5 MB, 10 páginas y 200 filas. Se puede descargar el resultado en CSV.

## WhatsApp con Evolution API

El contenedor Evolution API v2.3.7 se inicia junto al sistema. En el panel, abre **WhatsApp**, pulsa **Mostrar código QR** y vincula el teléfono del consultorio desde WhatsApp → Dispositivos vinculados. Es necesaria tu intervención con el teléfono para este paso. La pantalla crea automáticamente la instancia `oftalvista`; si prefieres otro nombre, cambia `EVOLUTION_INSTANCE` en `.env` antes de crearla.

El asistente conversacional está desactivado: el sistema no responde mensajes entrantes ni crea reservas desde el chat. El personal gestiona las citas desde la aplicación.

El sistema envía solo a pacientes con autorización marcada y teléfono internacional. El proceso `reminders` comprueba citas dentro de las próximas 24 horas cada minuto y espera a que WhatsApp esté conectado antes de reclamar una cita. Un intento ambiguo no se reenvía automáticamente para evitar duplicados; consulta el error en la cita y usa **Reintentar recordatorio** si corresponde. La aceptación de Evolution API indica mensaje pendiente, no entrega final al dispositivo. Para confirmar entrega se necesita integrar webhooks de estado.

El texto del mensaje no incluye datos clínicos ni motivo de consulta. La conexión Baileys puede requerir volver a vincular el teléfono si WhatsApp cierra la sesión.

La lista y el detalle de cada cita muestran el estado del recordatorio. **Programado** indica desde cuándo el worker podrá intentar el envío; **Pendiente de envío** indica que ya está dentro de la ventana configurada. **Envío aceptado** muestra fecha y hora de aceptación por Evolution API, no confirmación de entrega al teléfono. También se distinguen errores, falta de autorización o teléfono y citas a las que no aplica el recordatorio.

### Diagnóstico técnico

El menú **Diagnóstico técnico** permite consultar eventos históricos de la integración; el asistente ya no procesa nuevos mensajes. Solo aparece a superusuarios o cuentas con el permiso correspondiente y exige una contraseña técnica adicional.

## Comprobaciones

`docker compose exec web python manage.py check --deploy`

`docker compose exec web python manage.py test`

`run_reminders --once` puede enviar mensajes reales; úsalo solo cuando desees ejecutar el ciclo de recordatorios.
