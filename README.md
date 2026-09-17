# Oftalvista Sistema

Panel privado para gestionar pacientes y citas, estimar riesgo de inasistencia, reservar citas por WhatsApp y enviar recordatorios. Stack: Django, PostgreSQL, scikit-learn, Tailwind CSS y Evolution API.

## Iniciar

1. Copia `.env.example` a `.env`. Define `DJANGO_SECRET_KEY`, `POSTGRES_PASSWORD`, `EVOLUTION_DB_PASSWORD`, `EVOLUTION_API_KEY` y un `WHATSAPP_WEBHOOK_TOKEN` independiente con valores largos y privados. Ajusta `DATABASE_URL` para que use la contraseña PostgreSQL. No publiques `.env`.
2. Ejecuta `docker compose up --build -d`.
3. Ejecuta `docker compose exec web python manage.py createsuperuser` para crear la cuenta interna. En la instalación preparada en este equipo ya existe el usuario `admin`; su contraseña inicial está en el archivo local privado `.initial-admin-password`. Cámbiala en `/admin/password_change/` después de ingresar y elimina ese archivo cuando ya no la necesites.
4. Abre `http://localhost:8000/ingresar/`.

Los puertos 8000 y 8080 solo escuchan en localhost. Para acceso remoto, usa un proxy HTTPS y configura los hosts/orígenes permitidos y `DJANGO_SECURE_COOKIES=1`. El CSS se compila con Tailwind v4 en la construcción de Docker; para desarrollo local ejecuta `npm ci && npm run build:css`.

## Entrenar el modelo

Para probar la interfaz sin datos reales: `docker compose exec web python manage.py train_attendance --demo`. Esto crea `models/attendance.joblib` y `models/attendance.json` en la carpeta local persistente `models/`. Ya se generó un modelo de demostración en esta instalación. La interfaz lo marca como **demostración**. Las métricas de datos sintéticos no validan su uso en pacientes reales.

Para entrenar con historial real: `docker compose exec web python manage.py train_attendance --csv /ruta/dentro/del/contenedor/historial.csv`. El archivo CSV necesita las columnas `nombre,fecha_cita,fecha_reserva,faltas_previas,visitas_previas,resultado`. Resultado: `asistio` o `falto`. Mínimo 50 citas y 10 de cada clase. `fecha_cita` y `fecha_reserva`: `AAAA-MM-DD HH:MM` o `DD/MM/AAAA HH:MM`.

El modelo usa solo día, hora, anticipación de la reserva e historial de asistencia. No usa diagnósticos, edad ni sexo. El informe de entrenamiento incluye AUC y puntuación Brier en un conjunto de prueba separado. La predicción no es una decisión clínica: sirve para priorizar confirmaciones. Antes de depender de los porcentajes, valida el rendimiento con datos recientes del consultorio y revisa sesgos y cambios de comportamiento. Los datos subidos se procesan en memoria y no se guardan como archivos.

También puedes registrar el resultado de cada cita en el panel y usar **Predicciones → Entrenar con mis citas** cuando existan suficientes resultados. El último 25 % de citas por fecha se usa como prueba.

En Predicciones se pueden subir CSV, Excel `.xlsx` o PDF que contenga una tabla de texto con las cinco primeras columnas indicadas. Los PDF escaneados requieren OCR previo. Se limita a 5 MB, 10 páginas y 200 filas. Se puede descargar el resultado en CSV.

## WhatsApp con Evolution API

El contenedor Evolution API v2.3.7 se inicia junto al sistema. En el panel, abre **WhatsApp**, pulsa **Mostrar código QR** y vincula el teléfono del consultorio desde WhatsApp → Dispositivos vinculados. Es necesaria tu intervención con el teléfono para este paso. La pantalla crea automáticamente la instancia `oftalvista`; si prefieres otro nombre, cambia `EVOLUTION_INSTANCE` en `.env` antes de crearla.

Con el teléfono conectado, el personal puede pulsar **Encender bot** desde la misma pantalla. El paciente escribe “cita”, “agendar” o una solicitud similar; el asistente pide nombre completo, fecha, hora y autorización para recordatorios. Consulta la agenda, propone alternativas si una hora está ocupada y crea el paciente y la cita solo después de `CONFIRMAR`. Si varias personas comparten el número, busca una ficha por teléfono y nombre; si no existe, crea una nueva sin alterar las otras fichas. Se puede escribir `CANCELAR` durante el recorrido. **Apagar bot** detiene las respuestas automáticas sin detener los recordatorios. Los horarios automáticos predeterminados son lunes a sábado de 09:00 a 18:00, cada media hora; se ajustan en `.env`.

El sistema envía solo a pacientes con autorización marcada y teléfono internacional. El proceso `reminders` comprueba citas dentro de las próximas 24 horas cada minuto y espera a que WhatsApp esté conectado antes de reclamar una cita. Un intento ambiguo no se reenvía automáticamente para evitar duplicados; consulta el error en la cita y usa **Reintentar recordatorio** si corresponde. La aceptación de Evolution API indica mensaje pendiente, no entrega final al dispositivo. Para confirmar entrega se necesita integrar webhooks de estado.

El texto del mensaje no incluye datos clínicos ni motivo de consulta. La conexión Baileys puede requerir volver a vincular el teléfono si WhatsApp cierra la sesión.

La lista y el detalle de cada cita muestran el estado del recordatorio. **Programado** indica desde cuándo el worker podrá intentar el envío; **Pendiente de envío** indica que ya está dentro de la ventana configurada. **Envío aceptado** muestra fecha y hora de aceptación por Evolution API, no confirmación de entrega al teléfono. También se distinguen errores, falta de autorización o teléfono y citas a las que no aplica el recordatorio.

## Comprobaciones

`docker compose exec web python manage.py check --deploy`

`docker compose exec web python manage.py test`

`run_reminders --once` puede enviar mensajes reales; úsalo solo cuando desees ejecutar el ciclo de recordatorios.
