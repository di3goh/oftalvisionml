# Oftalvista Sistema

Panel privado para gestionar pacientes y citas, estimar riesgo de inasistencia, reservar citas por WhatsApp y enviar recordatorios. Stack: Django, PostgreSQL, scikit-learn, Tailwind CSS y Evolution API.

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

En una instalación nueva, ejecuta una sola vez `docker compose exec web python manage.py createsuperuser` para crear la cuenta interna. En la instalación preparada en este equipo ya existe el usuario `admin`; su contraseña inicial está en el archivo local privado `.initial-admin-password`. Cámbiala en `/admin/password_change/` después de ingresar y elimina ese archivo cuando ya no la necesites.

Abre `http://localhost:8000/ingresar/`.

Los puertos 8000 y 8080 solo escuchan en localhost. Para acceso remoto, usa un proxy HTTPS y configura los hosts/orígenes permitidos y `DJANGO_SECURE_COOKIES=1`. El CSS se compila con Tailwind v4 en la construcción de Docker; para desarrollo local ejecuta `npm ci && npm run build:css`.

## Entrenar el modelo

### Modelo principal de inasistencia

El sistema usa exclusivamente `models/modelo_inasistencia.joblib` como modelo principal. Es un pipeline Random Forest de scikit-learn 1.9.1 y recibe un `DataFrame` con estas diez columnas exactas: `edad, distrito, zona_lima, sexo_registrado, paciente_nuevo, citas_previas, inasistencias_previas, dias_anticipacion, dia_semana, canal_reserva`.

No copies al proyecto el Excel real de entrenamiento. El archivo no debe contener ni transmitir nombres, DNI, teléfonos, diagnósticos o historias clínicas. `id_cita` y `resultado_cita` tampoco se envían al modelo. El resultado solo prioriza recordatorios y seguimiento administrativo; nunca limita la atención.

Para cargar o reemplazar el artefacto:

1. Copia el archivo validado como `models/modelo_inasistencia.joblib`.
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

Con el teléfono conectado, el personal puede pulsar **Encender bot** desde la misma pantalla. El paciente escribe “cita”, “agendar” o una solicitud similar; el asistente pide nombre completo, fecha, hora y autorización para recordatorios. Consulta la agenda, propone alternativas si una hora está ocupada y crea el paciente y la cita solo después de `CONFIRMAR`. Si varias personas comparten el número, busca una ficha por teléfono y nombre; si no existe, crea una nueva sin alterar las otras fichas. Se puede escribir `CANCELAR` durante el recorrido. **Apagar bot** detiene las respuestas automáticas sin detener los recordatorios. Los horarios automáticos predeterminados son lunes a sábado de 09:00 a 18:00, cada media hora; se ajustan en `.env`.

El sistema envía solo a pacientes con autorización marcada y teléfono internacional. El proceso `reminders` comprueba citas dentro de las próximas 24 horas cada minuto y espera a que WhatsApp esté conectado antes de reclamar una cita. Un intento ambiguo no se reenvía automáticamente para evitar duplicados; consulta el error en la cita y usa **Reintentar recordatorio** si corresponde. La aceptación de Evolution API indica mensaje pendiente, no entrega final al dispositivo. Para confirmar entrega se necesita integrar webhooks de estado.

El texto del mensaje no incluye datos clínicos ni motivo de consulta. La conexión Baileys puede requerir volver a vincular el teléfono si WhatsApp cierra la sesión.

La lista y el detalle de cada cita muestran el estado del recordatorio. **Programado** indica desde cuándo el worker podrá intentar el envío; **Pendiente de envío** indica que ya está dentro de la ventana configurada. **Envío aceptado** muestra fecha y hora de aceptación por Evolution API, no confirmación de entrega al teléfono. También se distinguen errores, falta de autorización o teléfono y citas a las que no aplica el recordatorio.

### Diagnóstico técnico del bot

El menú **Diagnóstico técnico** explica los mensajes aceptados, duplicados, ignorados y fallidos sin guardar el texto del chat ni mostrar teléfonos completos. Solo aparece a superusuarios o cuentas con el permiso **Puede acceder al diagnóstico técnico**, y exige además una contraseña técnica que el superusuario crea desde la propia pantalla. La contraseña se almacena como hash en PostgreSQL; no se guarda en `.env` ni se muestra después. Los eventos se conservan durante 30 días y una aceptación de Evolution no confirma entrega al teléfono.

## Comprobaciones

`docker compose exec web python manage.py check --deploy`

`docker compose exec web python manage.py test`

`run_reminders --once` puede enviar mensajes reales; úsalo solo cuando desees ejecutar el ciclo de recordatorios.
