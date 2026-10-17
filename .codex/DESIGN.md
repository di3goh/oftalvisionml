# Diseño y experiencia de uso

## Coherencia de interfaz (16 de octubre de 2026)

El elemento activo del menú lateral usa fondo verde suave, texto/icono verde y contorno fino uniforme. Se retiró el borde izquierdo grueso; la selección conserva el mismo espaciado que las demás opciones.

Correcciones de selección: `patient-picker.js` mejora los campos de paciente de citas, ingresos e impresiones con búsqueda por nombre/DNI, hasta veinte resultados visibles y selección explícita. Modificar la búsqueda elimina la selección anterior para evitar guardar una ficha distinta. Las etiquetas distinguen homónimos por DNI; sin JavaScript permanece el select de Django.

Diagnóstico usa `_diagnosis_picker.html` con tarjetas, búsqueda por palabras sin acentos, categoría y un grupo separado de seleccionados. El filtro toma `#id_diagnoses`: el atributo previo estaba en las casillas individuales y capturaba la primera, dejando de filtrar. El registro manual ofrece sugerencias del catálogo parcial, autocompleta descripción/categoría para códigos conocidos y permite descripción libre para uno nuevo. Los componentes distinguen «Texto libre», «Opciones predeterminadas» y «Sugerencias o texto libre».

`scheduling-controls.js` conserva inputs nativos editables y añade diálogos para hora (24 h, minutos frecuentes y minuto exacto) y mes (doce meses en español y año editable). Escape cierra, el foco vuelve al botón y los campos conservan su formato para el servidor. Elegir hora no confirma disponibilidad.

Las acciones `.text-link` y los regresos `.back-link` tienen superficie, borde y área táctil de botón; siguen siendo enlaces cuando navegan. Los componentes compartidos conservan el ancho completo, con fondo verde suave, tarjetas blancas, acentos teal y estados con texto. Impresiones e ingresos reutilizan esta paleta. Los directorios de pacientes e historias muestran DNI y se convierten en tarjetas en móvil.

`_field_requirement.html` distingue Obligatorio, Opcional y condiciones: nacimiento o edad; identificación de medicamentos; dosis/frecuencia/duración al añadir medicamento; antecedentes seleccionados y código/descripción juntos. No modifica la validación del servidor. `_form_guidance.html` explica las etiquetas y `_form_errors.html` reúne errores con accesos al campo. `interface.js` conecta ayudas y errores para lectores de pantalla, enfoca el resumen de errores y avisa antes de abandonar formularios administrativos modificados. No persiste datos en el navegador. Los formularios clínicos mantienen su aviso existente.

Pacientes agrupa identificación, contacto/consentimiento y notas administrativas. Las búsquedas permiten limpiar filtros. Documentos explica borrador, PDF y cola de impresión, además de requisitos alternativos de óptica y estudios. La cola usa «Iniciar impresión» y «Reportar error» para hacer explícita cada acción.

## Calendarios y jerarquía de agenda (8 de octubre de 2026)

`static/date-picker.js`, cargado desde la plantilla base, mejora los campos de fecha habilitados con un diálogo compartido en español. Mantiene el input ISO editable y la validación nativa; sin JavaScript permanece el selector del navegador. El calendario permite elegir mes y año, saltar a Hoy, quitar fechas opcionales y distinguir fecha elegida/hoy. Respeta min/max, devuelve el foco al cerrar y permite flechas, Home/End, PageUp/PageDown y Escape. La navegación desde el día 31 limita el día al último del mes siguiente. Las fechas de referencia usan el día del servidor.

Los indicadores usan superficies claras e iconos teal; la agenda tiene salto por fecha y regreso a Hoy. El diagnóstico técnico aparece después de la agenda y el gráfico no dibuja barras para conteos cero. El día elegido acompaña los accesos a Nueva cita. El filtro por día específico prevalece sobre el periodo y lo explica junto al resultado.

Se revisaron capturas reales de Chrome sin ventana en 1440 y 390 px con datos ficticios. Se corrigió el recorte del icono del calendario en el filtro móvil. Los escenarios y límites de esta revisión están en [UX_REVIEW.md](UX_REVIEW.md).

## Dirección visual

## Documentos clínicos

La pantalla conserva el contexto de cita en una cabecera compacta, con pestañas y tres tarjetas de receta. En escritorio, formulario y contexto de impresión se muestran en dos columnas; en móvil se apilan. Los botones distinguen borrador, generación de PDF y envío a la cola, y la tabla inferior deja visible el estado de documentos recientes.

El panel debe sentirse sereno, legible y profesional: clínica moderna sin estética recargada. Usa una base blanca, neutros suaves, acentos verde/teal discretos, divisores finos y tarjetas internas de radio moderado. La jerarquía se construye con tipografía, espacio y agrupación, no con grandes sombras ni gradientes dominantes. La referencia vigente es el diseño de barra lateral clara, cabecera superior y contenido en tarjetas; no reproducir marcas, cifras o módulos ajenos al consultorio.

La aplicación autenticada ocupa **todo el viewport**: `.app-shell` sin márgenes externos, sin `max-width`, sin borde ni radio exterior. La barra lateral queda pegada al borde izquierdo y `.content` usa el ancho disponible. No volver a convertir toda la app en un cuadro flotante centrado. Las tarjetas `.panel` sí tienen bordes y radios. El login conserva su composición propia a dos columnas.

## Sistema existente

- Fuente de UI: `DM Sans`; títulos/marca: `Manrope`. Se cargan en `templates/clinic/base.html`.
- Tokens de color en `@theme` de `assets/input.css`: `ink`, `muted`, `teal`, `line`. Reutilízalos y consolida nuevos tokens cuando se repitan.
- Componentes compartidos definidos en la capa `@layer components` de Tailwind: `.app-shell`, `.sidebar`, `.topbar`, `.content`, `.page-head`, `.button`, `.panel`, `.stat-card`, `.pill`, `.form-layout`, `.form-help`, `.table-scroll`, etc.
- Estados actuales: `success`, `scheduled`, `warning`, `danger`, `neutral`. El color refuerza texto e icono, nunca debe ser la única señal.
- `assets/input.css` es la fuente; `static/app.css` se genera con Tailwind v4. Usa utilidades Tailwind en plantillas para ajustes locales y componentes compartidos para patrones repetidos. No añadir una hoja CSS vanilla paralela ni editar la salida compilada.

## Pantalla de Resumen

El Resumen prioriza cuatro indicadores reales, la agenda de la semana y un gráfico semanal de citas programadas, atendidas e inasistencias. La semana visible en el gráfico siempre coincide con la semana seleccionada en la agenda; sus totales muestran atenciones, cancelaciones y porcentaje de inasistencia calculados desde las citas registradas. No se rellenan cifras de demostración. En escritorio, agenda y resumen semanal se muestran en dos columnas; en móvil se apilan y los indicadores pasan a dos columnas sin provocar desplazamiento horizontal.

## Reglas de interacción

- Usa palabras que entienda recepción: “Cita”, “Paciente”, “Recordatorio”, “No asistió”. Evita mostrar terminología del modelo sin explicación.
- Cada pantalla tiene título, contexto breve y una acción principal clara. Mantén patrones consistentes para filtros, formularios, mensajes de éxito/error y estados vacíos.
- Los botones de acciones mutables usan `POST` y CSRF; los enlaces navegan. No ocultes errores importantes ni simules éxito de servicios externos.
- En resultados de IA, muestra fuente demo/real, porcentaje y significado; evita lenguaje diagnóstico o certeza absoluta.
- En recordatorios, distingue “programado”, “aceptado por Evolution”, “error” y “entregado” solo si se integra confirmación verificable. Una marca verde de “enviado” debe aclarar que es aceptación por API.
- Conserva etiquetas, `aria-label` cuando el control no tiene texto visible, foco de teclado y contraste legible. No sacrifiques claridad por densidad visual.

## Responsive y verificación visual

Los cortes existentes están en `assets/input.css` (1100, 880 y 650 px). En escritorio, usa barra lateral fija en el flujo y contenido amplio; en móvil la barra lateral se abre con el botón de menú y las rejillas pasan a una columna. Las tablas pueden desplazarse horizontalmente mediante `.table-scroll`; las tarjetas y formularios no deben causar scroll horizontal de toda la página.

Citas usa una tabla en escritorio y tarjetas en móvil (hasta 650 px). Cada tarjeta muestra hora, fecha, paciente, estado, recordatorio y acciones sin desplazamiento horizontal. La estimación administrativa se consulta en un detalle desplegable, sin competir con las acciones clínicas.

Antes de cerrar un cambio visual, prueba al menos un ancho de escritorio cercano a 1440–1900 px y uno móvil cercano a 390 px. Comprueba navegación, formulario, tabla, estado vacío, textos largos y errores cuando estén afectados. Recompila con `npm run build:css` o reconstruye Docker. El resultado visual debe verificarse en navegador, no solo por compilación exitosa.

## Historia clínica

La ficha de cada paciente muestra antecedentes y atenciones en el área principal y citas en una columna lateral; en móvil las secciones se apilan. Los estados vacíos explican qué registrar. Los formularios reutilizan `.form-layout`, `.panel`, `.field` y los botones comunes; el vínculo a la historia solo aparece a usuarios autorizados. Registrar atención muestra cuatro secciones: datos, consulta/evaluación, diagnóstico y tratamiento. Una tarjeta mantiene identificación, nacimiento, edad, procedencia y teléfono. La consulta anterior y antecedentes aparecen a la derecha en escritorio y antes del formulario en móvil. El motivo conserva formato y vista previa. Las acciones permiten guardar, continuar con imágenes o preparar documentos. Las entradas largas se parten dentro de la tarjeta para evitar desplazamiento horizontal. Sin JavaScript, el campo Markdown y los metadatos siguen disponibles, aunque no hay botones ni vista previa.

## Pantalla de WhatsApp

La pantalla muestra por separado conexión del teléfono, activación del asistente, cantidad de conversaciones y errores de respuesta. Un recorrido en cuatro pasos explica al personal qué datos pide y cuándo se crea la cita. En móvil las tarjetas pasan a una sola columna y el QR conserva un tamaño legible. El estado “Activo” significa webhook configurado; nunca debe sugerir entrega garantizada de mensajes.

Cuando hay respuestas fallidas, la tarjeta muestra los últimos cinco números y horas para revisión por recepción. Los botones **Encender bot** y **Apagar bot** aparecen solo a personal autorizado. El estado del bot se muestra separado del estado del teléfono.

## Diagnóstico técnico

El acceso técnico reutiliza el layout autenticado, pero presenta una tarjeta de desbloqueo claramente marcada como área restringida. El tablero usa cuatro indicadores compactos, una franja de salud para teléfono/webhook y una tabla filtrable de eventos. Éxito, información, advertencia y error siempre combinan texto y color. Los contactos se presentan enmascarados y las explicaciones evitan contenido del chat. En móvil, los indicadores pasan a una columna, las acciones se envuelven y la tabla conserva desplazamiento horizontal dentro de su panel.


## Formularios clínicos e imágenes

Medicamentos usa tarjetas repetibles, hasta doce filas, con opción para quitarlas. Sugerencias de nombre/marca/presentación usan controles nativos y no sobrescriben una descripción escrita. Si falla el catálogo se puede seguir escribiendo. Alergias y otros muestran detalles al seleccionarse; sin JavaScript todos los campos siguen accesibles.

Óptica tiene columnas OD/OI que se apilan en móvil. Decimales con signo y dos posiciones; DP etiquetada en cm. El editor de imágenes usa Canvas sobre el original y Pointer Events para ratón, lápiz y tacto. Herramientas etiquetadas, selección con `aria-pressed`, mensajes de guardado/conflicto y lista de versiones. Una atención o anotación con cambios pendientes advierte al salir.

## Selección de estudios

La receta de estudios usa grupos de casillas adaptables a escritorio y móvil: “Exámenes disponibles en la clínica” y “Solicitar o derivar”. Una nota visible aclara que el segundo grupo no confirma disponibilidad. Se permite selección múltiple e ingreso de otro estudio. En PDFs se imprime el alcance junto a cada grupo.

El historial diferencia diabetes por tipo, conserva la diabetes antigua de tipo no especificado y ofrece texto libre para otros antecedentes y RAMs. Las tarjetas de medicamentos muestran los datos de composición, cantidad y vía junto a la prescripción.


## Mejoras de uso (3 de octubre de 2026)
La atención ofrece accesos a Datos, Consulta, Diagnóstico y Medicamentos y tratamiento. CIE-10 usa casillas filtrables; los seleccionados permanecen visibles. Cada tarjeta de medicamento busca por marca, composición, categoría o genérico y muestra opciones seleccionables con presentación y cantidad. Ante fallos del catálogo se conserva ingreso manual. Los documentos avisan al salir con cambios pendientes. La revisión visual de escritorio y móvil está pendiente: no hubo navegador conectado en esta sesión.

## Legibilidad y navegación (8 de octubre de 2026)

Los componentes compartidos usan texto de al menos 12 px, etiquetas de 13 px y contenido principal de 14 px. Los controles de formularios móviles usan 16 px. Las acciones principales y el día seleccionado usan teal; el menú activo usa una superficie verde clara. El fondo es suave y las superficies siguen siendo blancas, a ancho completo. La barra lateral permanece visible al desplazarse en escritorio.

El menú móvil tiene fondo de cierre, Escape, estado aria-expanded, foco dentro del menú al abrirlo y aislamiento de los enlaces ocultos mediante inert. Hay enlace Saltar al contenido y foco visible de teclado. Los formularios administrativos marcan campos obligatorios y muestran un aviso general cuando hay errores. Guardar aclaración se distingue de Guardar atención. Los textos, botones, formularios y tablas compartidos se ampliaron para mejorar lectura.

Verificación visual de esta revisión pendiente: la herramienta de navegador devolvió un inventario vacío; no se pudo revisar el render en escritorio ni móvil.
