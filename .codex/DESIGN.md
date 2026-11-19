# Diseño y experiencia de uso

## Temas claro y oscuro seleccionables

La base clara conserva Gray 10, capas blancas y campos Gray 10. El tema oscuro optativo toma Gray 100 (#161616) como fondo, Gray 90 (#262626) como superficie y campos #303030, una adaptación para acercar las capas y reducir su brillo. El texto principal usa Gray 20 y el secundario Gray 50. El selector de la cabecera usa iconos de luna/sol, nombre accesible y ayuda al pasar el puntero. El saludo del resumen es Buen día, sin atribuir un cargo al usuario. Los botones secundarios tienen relleno neutro en ambos temas y Gestionar cita usa contorno para distinguirlo de los accesos a historia y documentos. El hover de la fecha seleccionada mantiene fondo verde y texto blanco. El selector de la cabecera guarda solo la preferencia visual en localStorage (oftalvista-theme); el primer acceso siempre es claro. theme.js aplica la preferencia antes de cargar CSS y sincroniza otras pestañas.

Los botones secundarios oscuros usan relleno Gray 80, contorno Gray 70 y texto neutro Gray 20; hover más claro. Tamaño de texto 14 px y acciones de impresión con altura mínima de 44 px. Las tarjetas de pisos usan las capas del tema, incluyendo selección y hover. Se eliminan los rótulos decorativos redundantes sobre los títulos; las etiquetas que identifican contenido propio pasan a títulos normales. Se conserva la fecha del resumen por su utilidad.

Las acciones de Citas y Pacientes comparten button secondary compact para accesos y button tertiary compact para gestión/edición. Los enlaces de acción heredados text-link/back-link usan la misma apariencia secundaria global, con texto neutro y relleno gris en ambos temas. Altura mínima 44 px y texto de 14 px.

Tokens semánticos para texto, ayuda, foco, hover y estados. Se mantiene el verde de marca y se utiliza verde claro para enlaces oscuros. Estados seleccionados sólidos, foco visible y reducción de movimiento. El logotipo oscuro se invierte solo en el tema oscuro; las imágenes clínicas conservan su contenido y color.

Referencia: https://www.carbondesignsystem.com/building-blocks/foundations/color/overview . Es una adaptación con marca propia, no una instalación del paquete Carbon.

Los controles nativos, incluidos desplegables y sugerencias del navegador, heredan el esquema oscuro. Las opciones, los campos, las etiquetas de acceso y los indicadores de foco usan los colores del tema. `scripts/check_themes.cjs` comprueba persistencia, desbordamiento horizontal y contraste de texto en controles y etiquetas de las pantallas de prueba a 1440 y 390 px. Las capturas con datos ficticios se guardan en `outputs/ui-review`.

## Acceso

El login presenta el formulario blanco con la marca de Oftalvista a la izquierda y la fotografía original enmarcada con mensaje a la derecha. En móvil la fotografía queda como cabecera y el formulario aparece debajo. Se conservan la autenticación y los controles existentes. La verificación visual de escritorio y móvil está pendiente porque el acceso al navegador no estaba disponible.

## Resumen: jerarquía y consistencia

El botón Nueva cita tiene peso semibold e icono más visible; cada indicador usa un icono acorde a su dato. Agenda y resumen semanal comparten superficies y espaciado. La agenda prescinde del subtítulo decorativo TU JORNADA; el resumen mantiene su altura natural para evitar espacio vacío al lado de agendas largas.

## Consistencia visual de Carbon (22 de octubre de 2026)

El menú lateral mantiene filas fijas sin desplazamiento, animaciones ni barras decorativas al pasar el cursor. El overflow horizontal está bloqueado y cada enlace queda limitado al ancho del menú. La opción activa usa el verde de marca sólido con texto e icono blancos en todas las páginas; el hover conserva ese contraste.

Resumen y Nueva atención comparten ahora el mismo tema claro Carbon adaptado a Oftalvista que el resto de las pantallas autenticadas. Se retiraron los estilos de propuesta que introducían radios suaves, sombras, fondos destacados y botones secundarios sin contorno solo en estas dos vistas. Las superficies usan esquinas rectas, bordes Gray 20, campos Gray 10 con borde inferior, selección activa sólida en verde de marca y botones secundarios blancos con contorno verde. Las tarjetas de Resumen mantienen el tratamiento plano y la jerarquía tipográfica común.

Se conservan la composición de agenda, los cuatro indicadores, sus datos y permisos; también el resumen semanal y las cuatro secciones de Nueva atención, sus accesos, el contexto clínico, etiquetas, validación, búsqueda CIE-10, medicamentos y acciones de guardado. El contexto clínico sigue plegado inicialmente en móvil con JavaScript y abierto sin JavaScript; en escritorio permanece visible. No cambia ningún flujo ni regla clínica.

Tailwind se compiló después de consolidar los estilos. En esta revisión no había navegador disponible en la sesión; la inspección visual de escritorio y móvil queda pendiente.

## Tema claro Carbon y corrección de visibilidad (18 de octubre de 2026)

Esta revisión sustituye la primera adaptación de Carbon. La aplicación usa un tema claro coherente: cabecera y lateral blancos, fondo Gray 10, superficies blancas y campos Gray 10. Se conserva la foto original del acceso; en móvil aparece como cabecera de 220 px. El verde de Oftalvista identifica acciones y selecciones. Los botones secundarios usan superficie blanca y contorno verde. No hay cabecera ni bloques de acciones negros.

La tipografía IBM Plex Sans se sirve localmente desde static/fonts/ibm-plex-sans, con licencia OFL incluida, sin solicitudes a Google Fonts. Pesos: texto 400, navegación y estados 500, títulos/etiquetas/acciones/datos destacados 600 y nombre del paciente 700. Títulos de página 32 px (28 en móvil), secciones 18 px, cuerpo 14 px y ayuda 12–13 px. WhatsApp usa explicaciones de 13 px.

Tokens de assets/input.css: brand, brand-hover, brand-active, brand-soft y brand-soft-hover; surface, layer, layer-hover, border-strong e icon; estados de error independientes. Los alias teal/soft-teal mantienen compatibilidad. La paleta es una adaptación de marca de Carbon, no una instalación oficial del paquete ni una certificación. Referencias: [capas y estados](https://www.carbondesignsystem.com/building-blocks/foundations/color/overview), [tipografía](https://www.carbondesignsystem.com/building-blocks/foundations/typography/type-sets) y [búsqueda](https://www.carbondesignsystem.com/building-blocks/core/components/search/specifications).

El buscador de historias usa .search-field: icono en una celda de 48 px y campo flexible, sin márgenes negativos ni superposición. Los controles compuestos de fecha, hora, mes y teléfono comparten borde inferior y foco del contenedor. Los estados seleccionados de semana, calendario, horas, minutos y meses definen explícitamente fondo y texto en hover. Las tablas usan celdas blancas y hover neutro; los estados incluyen texto y colores semánticos.

Validación: Tailwind compilado; 123 pruebas Django, check y comprobación de migraciones aprobados con base temporal. Se generan 40 pantallas/estados ficticios, incluidos los seis tipos de documento, listas vacías y pobladas, errores, WhatsApp/QR, soporte e imágenes. audit_ui.cjs revisa 360/390/768/1024/1440 px: sin desbordamiento de página, solapamiento del icono de búsqueda, iconos o texto fuera de botones, títulos sin jerarquía ni fallos detectados de contraste de texto. check_ui.cjs comprueba carga real de Plex Semibold y las interacciones de selección, fechas, horas, meses, diagnóstico, teclado, menú y errores a 1440/390 px. Se inspeccionaron capturas de acceso, resumen, formularios, directorios, documentos, soporte, WhatsApp y anotaciones.

Los artefactos quedan en outputs/ui-review (ignorado). La comprobación automática de contraste excluye controles deshabilitados y texto sobre fotografía; se revisó el acceso visualmente. No equivale a una auditoría integral de accesibilidad ni a una prueba de usabilidad con personal clínico. No cambian reglas clínicas, permisos, mensajes de entrega, PDFs ni modelos.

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

- Fuente de UI: `IBM Plex Sans`; títulos/marca: `IBM Plex Sans`. Se cargan en `templates/clinic/base.html`.
- Tokens de color en `@theme` de `assets/input.css`: `ink`, `muted`, `teal`, `line`. Reutilízalos y consolida nuevos tokens cuando se repitan.
- Componentes compartidos definidos en la capa `@layer components` de Tailwind: `.app-shell`, `.sidebar`, `.topbar`, `.content`, `.page-head`, `.button`, `.panel`, `.stat-card`, `.pill`, `.form-layout`, `.form-help`, `.table-scroll`, etc.
- Estados actuales: `success`, `scheduled`, `warning`, `danger`, 
eutral`. El color refuerza texto e icono, nunca debe ser la única señal.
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

Antes de cerrar un cambio visual, prueba al menos un ancho de escritorio cercano a 1440–1900 px y uno móvil cercano a 390 px. Comprueba navegación, formulario, tabla, estado vacío, textos largos y errores cuando estén afectados. Recompila con 
pm run build:css` o reconstruye Docker. El resultado visual debe verificarse en navegador, no solo por compilación exitosa.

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

Biomicroscopia y observaciones oftalmológicas: altura inicial 72 px, ampliables verticalmente.

El buscador del cat?logo CIE-10 admite c?digos con o sin punto y sin distinguir may?sculas: H101 y H10.1 encuentran el mismo diagn?stico. Los c?digos mostrados y guardados conservan su formato oficial. La b?squeda por nombre y categor?a se conserva.

El selector CIE-10 muestra inicialmente seis sugerencias fijas (H52.1, H52.2, H52.4, H11.0, H10.1, H25.9), sin inferir frecuencia a partir de pacientes. Buscar por codigo/nombre o elegir categoria filtra todo el catalogo. Limpiar restaura las sugerencias; seleccionados siempre visibles aparte. El filtro cachea etiquetas y evita mover tarjetas que ya estan en su contenedor. El catalogo completo sigue cargado localmente; no se implementa consulta remota.

Selector de hora simplificado: entrada directa HH:MM (tambien admite HHMM), ajustes opcionales -5/+5/+10 minutos, Confirmar hora y Cancelar. Conserva minutos exactos, formato 24 horas, Escape y limites nativos; no elige una hora automaticamente. Reemplaza la matriz de 24 horas y presets de cuartos de hora.

La receta médica en PDF tiene seis columnas y deja vacíos los campos sin datos. El espacio para firma y sello se ubica en la parte superior derecha de la primera página, junto a los datos del paciente. Las filas de medicamentos se ajustan al contenido y el encabezado de la tabla se repite si el tratamiento ocupa más de una página. La receta en blanco reserva altura en las filas para escribir a mano.

Ajuste de receta: seis columnas, separando concentracion explicita de nombre/presentacion y de dosis. Se separan solo concentraciones simples reconocibles; mezclas y textos ambiguos se conservan integros. Gotas/tabletas y contenido/cantidad mantienen su identidad. Los campos vacios de receta se imprimen en blanco, con espacio para escritura; no se infieren pautas. Numero de receta, diagnostico, indicaciones y advertencias/alergias presentes. Firma elevada 18 mm respecto al formato anterior. Sin marca de agua. Documentos historicos sin modificar.


La campana abre un panel de pendientes de impresión con contador, fecha/hora y destino; Escape cierra y devuelve foco, clic fuera cierra. Los selectores nativos simples comparten una flecha de 16 px a 14 px del borde derecho y reservan 40 px para evitar superposición. Se mantienen selectores múltiples y apariencia nativa en modo de colores forzados.

El catálogo CIE-10 usa capas semánticas en sus tarjetas: superficie en reposo, capa de hover y verde suave al seleccionar. No usa fondos blancos fijos, por lo que conserva contraste en los temas claro y oscuro; foco, borde y casilla siguen visibles en todos los estados.

El selector compartido de pacientes utiliza tokens de superficie y texto en cada resultado, incluidos hover, foco y pulsación. Se verifica el fondo oscuro de los resultados para evitar filas blancas en Facturación y otros formularios.

Facturación: filtro con mes en español, año editable y Todos los períodos; los enlaces month=AAAA-MM siguen siendo compatibles. El formulario ocupa el ancho disponible sin nota lateral. Medio de pago utiliza radios nativos con apariencia de botones, selección visible, foco y persistencia al fallar validación.

Agenda: Iniciar atención tiene fondo de marca y texto blanco sin depender del hover, y comparte fila con la cita en escritorio. En pantallas estrechas puede pasar a una fila propia. Consentimiento de WhatsApp: casilla junto a etiqueta y explicación, sin etiquetas redundantes. Diálogo de hora: ajustes de minutos como botones secundarios globales y cierre neutro; confirmación principal blanca sobre verde, con estado deshabilitado diferenciado.
