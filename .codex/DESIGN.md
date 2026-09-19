# Diseño y experiencia de uso

## Dirección visual

## Documentos clínicos

La pantalla conserva el contexto de cita en una cabecera compacta, con pestañas y tres tarjetas de receta. En escritorio, formulario y previsualización se muestran en dos columnas; en móvil se apilan. Los botones distinguen borrador, generación de PDF y envío a la cola, y la tabla inferior deja visible el estado de documentos recientes.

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

En la tabla de citas, el estado del recordatorio se repite bajo el nombre del paciente solo en móvil, porque su columna normal queda fuera de la primera vista al desplazarse horizontalmente. Conserva esta visibilidad al rediseñar la tabla.

Antes de cerrar un cambio visual, prueba al menos un ancho de escritorio cercano a 1440–1900 px y uno móvil cercano a 390 px. Comprueba navegación, formulario, tabla, estado vacío, textos largos y errores cuando estén afectados. Recompila con `npm run build:css` o reconstruye Docker. El resultado visual debe verificarse en navegador, no solo por compilación exitosa.

## Historia clínica

La ficha de cada paciente muestra antecedentes y atenciones en el área principal y citas en una columna lateral; en móvil las secciones se apilan. Los estados vacíos explican qué registrar. Los formularios reutilizan `.form-layout`, `.panel`, `.field` y los botones comunes; el vínculo a la historia solo aparece a usuarios autorizados. Registrar atención presenta primero un editor Markdown grande con botones para título, negrita, cursiva, listas y cita, más una pestaña de vista previa; los metadatos se despliegan solo cuando se necesitan. Las entradas largas se parten dentro de la tarjeta para evitar desplazamiento horizontal. Sin JavaScript, el campo Markdown y los metadatos siguen disponibles, aunque no hay botones ni vista previa.

## Pantalla de WhatsApp

La pantalla muestra por separado conexión del teléfono, activación del asistente, cantidad de conversaciones y errores de respuesta. Un recorrido en cuatro pasos explica al personal qué datos pide y cuándo se crea la cita. En móvil las tarjetas pasan a una sola columna y el QR conserva un tamaño legible. El estado “Activo” significa webhook configurado; nunca debe sugerir entrega garantizada de mensajes.

Cuando hay respuestas fallidas, la tarjeta muestra los últimos cinco números y horas para revisión por recepción. Los botones **Encender bot** y **Apagar bot** aparecen solo a personal autorizado. El estado del bot se muestra separado del estado del teléfono.

## Diagnóstico técnico

El acceso técnico reutiliza el layout autenticado, pero presenta una tarjeta de desbloqueo claramente marcada como área restringida. El tablero usa cuatro indicadores compactos, una franja de salud para teléfono/webhook y una tabla filtrable de eventos. Éxito, información, advertencia y error siempre combinan texto y color. Los contactos se presentan enmascarados y las explicaciones evitan contenido del chat. En móvil, los indicadores pasan a una columna, las acciones se envuelven y la tabla conserva desplazamiento horizontal dentro de su panel.
