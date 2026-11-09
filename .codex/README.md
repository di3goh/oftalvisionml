# Referencia del proyecto para futuras sesiones

Oftalvista Sistema es un panel interno para un consultorio oftalmológico. Permite gestionar pacientes y citas, estimar el riesgo administrativo de inasistencia y enviar recordatorios por WhatsApp mediante Evolution API. El usuario principal es un oftalmólogo o personal de recepción sin conocimientos técnicos. La interfaz y los mensajes deben estar en español.

## Cómo usar esta carpeta

1. Lee `../AGENTS.md`, que es el punto de entrada que Codex detecta automáticamente.
2. Lee el documento pertinente antes de modificar una zona del sistema.
3. Comprueba las afirmaciones de estos documentos contra los archivos reales y actualiza la guía si cambias el comportamiento.

| Necesidad | Documento |
| --- | --- |
| Stack, componentes, rutas y límites entre módulos | [ARCHITECTURE.md](ARCHITECTURE.md) |
| Recorridos de usuario y reglas de negocio | [FLOWS.md](FLOWS.md) |
| Lenguaje visual, Tailwind, UX y responsive | [DESIGN.md](DESIGN.md) |
| Revisión funcional, eventos del doctor y prueba manual de agenda | [UX_REVIEW.md](UX_REVIEW.md) |
| Desarrollo, Docker, comandos, pruebas y despliegue | [OPERATIONS.md](OPERATIONS.md) |
| Acceso, privacidad, archivos, modelo y WhatsApp | [SECURITY.md](SECURITY.md) |

El `README.md` de la raíz es la guía de instalación para personas; esta carpeta es la memoria técnica y de producto para tareas futuras. Evita duplicar instrucciones extensas entre ambos lugares. No coloques aquí contraseñas, números reales de pacientes, resultados privados ni rutas locales de secretos.

## Estado conocido y decisiones vigentes

- Python/Django renderiza servidor y UI; la autenticación usa sesiones y CSRF de Django, no JWT.
- Tailwind CSS v4 compila `assets/input.css` hacia `static/app.css`. El CSS generado está ignorado por Git.
- PostgreSQL guarda pacientes, citas y registros clínicos por paciente. El modelo scikit-learn se persiste en `models/` y no en PostgreSQL.
- Evolution API con integración WhatsApp-Baileys es la única vía de WhatsApp actual; no se usa Cloud API.
- La instancia local puede tener un modelo sintético de demostración. La fuente efectiva se determina leyendo `models/attendance.json`, nunca suponiéndola.
- El diseño del panel es de ancho completo, sin marco exterior centrado. Las superficies rectas siguen la adaptacion de Carbon documentada en DESIGN.md; las tarjetas son internas, no el contenedor de toda la aplicación.

Última revisión de esta referencia: 2026-10-02. Es una fotografía del proyecto, no una promesa de que cada servicio externo siga disponible.


## Actualización clínica de octubre de 2026

El registro incorpora atenciones estructuradas, resumen de consulta anterior, antecedentes seleccionables, diagnóstico CIE-10, medicamentos con sugerencias, documentos por atención e imágenes con capas de anotación versionadas. Óptica registra cada ojo, centésimas con signo y DP en cm. La edad anterior y las notas/documentos históricos se conservan. El catálogo CIE-10 inicial es parcial y el material del lente permanece abierto a futuras opciones.
