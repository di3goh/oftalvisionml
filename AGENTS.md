# Guía de trabajo para Codex — Oftalvista Sistema

Antes de cambiar este proyecto, lee `.codex/README.md` y el documento temático relacionado con la tarea. Esta guía se mantiene breve porque Codex carga automáticamente `AGENTS.md` desde la raíz; los archivos de `.codex/` son la referencia detallada.

## Acuerdos obligatorios

- Verifica primero el código actual: la documentación describe el estado conocido, pero el código prevalece si cambió.
- Conserva la arquitectura Django + plantillas + Tailwind CSS v4 + PostgreSQL + Evolution API. No introduzcas Next.js, NestJS, Cloud API de WhatsApp ni un segundo backend sin solicitud explícita.
- Mantén la interfaz en español, clara para personal clínico no técnico, adaptable a móvil y de ancho completo. Usa `assets/input.css` con Tailwind; no edites `static/app.css` generado.
- Trata datos de pacientes, credenciales y artefactos del modelo como sensibles. No muestres ni guardes secretos en documentación, pruebas, logs o commits; no elimines volúmenes, bases de datos ni modelos existentes.
- Nunca presentes el modelo de demostración como validado clínicamente, ni un envío aceptado por Evolution API como mensaje entregado.
- Antes de cerrar cambios de lógica, ejecuta pruebas de Django; ante cambios de estilos, recompila Tailwind y comprueba visualmente escritorio y móvil cuando haya navegador disponible.
- Si cambian arquitectura, flujos, diseño, operaciones o límites de seguridad, actualiza el documento correspondiente en `.codex/` junto con el código.

Documentos: [índice](.codex/README.md), [arquitectura](.codex/ARCHITECTURE.md), [flujos](.codex/FLOWS.md), [diseño](.codex/DESIGN.md), [operación y pruebas](.codex/OPERATIONS.md), [seguridad y datos](.codex/SECURITY.md).
