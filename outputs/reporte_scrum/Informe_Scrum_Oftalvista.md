# Informe de metodología Scrum del sistema clínico Oftalvista

## Carátula

**[NOMBRE DE LA INSTITUCIÓN]**  
**[FACULTAD O ESCUELA PROFESIONAL]**  
**[CARRERA PROFESIONAL]**

**INFORME DE METODOLOGÍA SCRUM**  
**Desarrollo del sistema clínico oftalmológico Oftalvista**

Autor: **[NOMBRE COMPLETO DEL ESTUDIANTE]**  
Curso: **[NOMBRE DEL CURSO]**  
Docente o asesor: **[NOMBRE DEL DOCENTE]**  
Ciclo o sección: **[CICLO Y SECCIÓN]**  
Lugar: **[CIUDAD, PAÍS]**  
Año: **2026**

Fecha de revisión técnica del software: **17 de octubre de 2026**.

---

## Índice general

1. [Introducción](#1-introducción)
2. [Descripción y alcance del proyecto](#2-descripción-y-alcance-del-proyecto)
3. [Aplicación de Scrum en el desarrollo individual](#3-aplicación-de-scrum-en-el-desarrollo-individual)
4. [Roles y responsabilidades](#4-roles-y-responsabilidades)
5. [Product Backlog](#5-product-backlog)
6. [Product Backlog priorizado](#6-product-backlog-priorizado)
7. [Planificación del producto y del lanzamiento](#7-planificación-del-producto-y-del-lanzamiento)
8. [Planificación y estimación](#8-planificación-y-estimación)
9. [Historias de usuario](#9-historias-de-usuario)
10. [Tareas y Sprint Backlog](#10-tareas-y-sprint-backlog)
11. [Cronograma de los sprints](#11-cronograma-de-los-sprints)
12. [Implementación del sistema](#12-implementación-del-sistema)
13. [Sprint 1](#13-sprint-1)
14. [Sprint 2](#14-sprint-2)
15. [Sprint 3](#15-sprint-3)
16. [Sprint 4](#16-sprint-4)
17. [Sprint 5](#17-sprint-5)
18. [Revisión y retrospectiva](#18-revisión-y-retrospectiva)
19. [Lanzamiento del sistema](#19-lanzamiento-del-sistema)
20. [Conclusiones](#20-conclusiones)
21. [Referencias](#21-referencias)
22. [Anexos y evidencias del código](#22-anexos-y-evidencias-del-código)

### Índice de tablas

- Tabla 1. Módulos y alcance funcional.
- Tabla 2. Responsabilidades en el desarrollo individual.
- Tabla 3. Product Backlog del sistema.
- Tabla 4. Product Backlog priorizado y dependencias.
- Tabla 5. Plan de incrementos y lanzamiento.
- Tabla 6. Estimación por sprint.
- Tabla 7. Sprint Backlog del Sprint 1.
- Tabla 8. Sprint Backlog del Sprint 2.
- Tabla 9. Sprint Backlog del Sprint 3.
- Tabla 10. Sprint Backlog del Sprint 4.
- Tabla 11. Sprint Backlog del Sprint 5.
- Tabla 12. Cronograma general de diez semanas.
- Tabla 13. Distribución diaria de un sprint.
- Tabla 14. Arquitectura y evidencia técnica.
- Tabla 15. Revisión propuesta de los cinco incrementos.
- Tabla 16. Retrospectiva y acciones de mejora.
- Tabla 17. Condiciones del lanzamiento.
- Tabla 18. Matriz de trazabilidad de historias y código.

### Índice de figuras

- Figura 1. Validación de la identidad y edad del paciente.
- Figura 2. Restricción de una cita programada por horario.
- Figura 3. Guardado transaccional de una atención clínica.
- Figura 4. Predicción administrativa con el artefacto local.
- Figura 5. Estados visibles de los recordatorios.
- Figura 6. Procesamiento de mensajes y control de duplicados.
- Figura 7. Control adicional del acceso técnico.
- Figura 8. Prueba de un horario ocupado después de validar.

Los índices no incluyen páginas porque la numeración dependerá de la plantilla académica final. Cada figura se incorpora en el anexo con explicación y referencia al archivo original.

## 1 Introducción

Oftalvista es un sistema web orientado a apoyar la gestión de un consultorio oftalmológico. Integra el registro de pacientes, la programación de citas, la documentación de atenciones, la elaboración de documentos clínicos y el seguimiento administrativo. También incorpora recordatorios y reservas mediante WhatsApp con Evolution API, así como una integración para estimar el riesgo administrativo de inasistencia.

El propósito de este informe es organizar y explicar el desarrollo del software mediante prácticas de Scrum. Se presentan las responsabilidades, el Product Backlog, las prioridades, las historias de usuario, las tareas, cinco Sprint Backlogs, un cronograma y los criterios para revisar y lanzar los incrementos. La documentación vincula estas decisiones con archivos y métodos existentes en el sistema, de modo que el reporte pueda sustentarse con evidencia técnica.

El desarrollo fue realizado por una sola persona, quien asumió el diseño y la programación con apoyo de Codex. Por ello, el enfoque metodológico se presenta como una adaptación individual inspirada en Scrum. El autor conserva la responsabilidad de comprender, revisar e integrar las soluciones; la asistencia de una herramienta no constituye un integrante humano del equipo ni una aprobación del producto.

La organización en cinco sprints corresponde a una reconstrucción académica del alcance implementado. Las duraciones, los puntos de historia y las actividades de revisión se formulan como planificación referencial. No equivalen a registros históricos de reuniones o jornadas realizadas. Esta distinción permite presentar una metodología coherente sin atribuir al proyecto evidencias de ejecución que no están documentadas.

## 2 Descripción y alcance del proyecto

### 2.1 Problema que aborda el sistema

La atención oftalmológica requiere relacionar información administrativa y clínica: identificar al paciente, reservar un horario, registrar la atención y disponer de los documentos correspondientes. Cuando estas actividades se gestionan en herramientas dispersas, resulta más difícil consultar antecedentes, evitar conflictos de agenda y seguir las tareas pendientes. El sistema reúne esos procesos en una aplicación accesible mediante navegador.

Este planteamiento describe la necesidad funcional que aborda el software. No se presenta como resultado de una encuesta ni de una medición de tiempos del consultorio. Para demostrar mejoras cuantitativas sería necesario comparar indicadores antes y después de la implantación.

### 2.2 Objetivo general

Desarrollar un sistema web para centralizar la gestión administrativa y el registro oftalmológico de Oftalvista, mediante incrementos funcionales verificables y una organización del trabajo basada en prácticas de Scrum adaptadas al desarrollo individual.

### 2.3 Objetivos específicos

- Gestionar pacientes y citas con validaciones de identidad, fechas y disponibilidad.
- Registrar antecedentes y atenciones estructuradas con diagnósticos, tratamientos y trazabilidad.
- Elaborar documentos clínicos y conservar imágenes originales con anotaciones versionadas.
- Integrar la estimación administrativa de inasistencia y mostrar sus límites de uso.
- Facilitar recordatorios y reservas por WhatsApp mediante Evolution API.
- Incorporar impresión manual, ingresos administrativos, auditoría y soporte técnico con permisos.

### 2.4 Alcance funcional

**Tabla 1. Módulos y alcance funcional**

| Módulo | Funcionalidad observada | Límite relevante |
| --- | --- | --- |
| Acceso | Inicio de sesión y permisos Django | Las funciones clínicas requieren permisos específicos |
| Pacientes | Registro, búsqueda, DNI, nacimiento o edad, contacto y consentimiento | Los datos administrativos se distinguen de las notas clínicas |
| Agenda | Crear, editar, filtrar y registrar resultados de citas | Una sola cita programada por fecha y hora |
| Historia clínica | Antecedentes, atenciones, aclaraciones, evaluación, diagnósticos y tratamiento | Las atenciones previas no tienen edición o borrado desde la interfaz |
| Documentos | Borradores y generación de PDF asociados a la atención | El PDF generado conserva una instantánea |
| Imágenes | Carga privada y anotaciones por versiones | El original se conserva sin sobrescribir |
| Predicciones | Probabilidad y nivel de riesgo de inasistencia | Apoyo administrativo sin validación clínica demostrada |
| WhatsApp | Conexión, recordatorios y asistente de reservas | Aceptación de la API no confirma entrega al teléfono |
| Operación | Cola de impresión, ingresos y bitácora | Confirmación manual de impresión e ingresos sin carácter tributario |
| Soporte | Diagnóstico técnico y acceso adicional | Sesión, permiso y contraseña técnica |

### 2.5 Alcance técnico y exclusiones

La solución utiliza Django con plantillas renderizadas en el servidor, Tailwind CSS v4, JavaScript para interacciones y PostgreSQL como base de datos principal. Evolution API, su base de datos y Redis resuelven la integración de WhatsApp. Docker Compose organiza los servicios. El proceso de recordatorios utiliza el mismo proyecto Django.

El alcance no contempla diagnóstico automático, prescripción autónoma, cobros con tarjeta, facturación tributaria ni impresión física automática. Tampoco se afirma que exista un despliegue público, una certificación sanitaria o una evaluación de impacto clínico. El catálogo CIE-10 inicial es parcial y no debe describirse como cobertura completa de todas las enfermedades.

## 3 Aplicación de Scrum en el desarrollo individual

### 3.1 Fundamento metodológico

Scrum ofrece una estructura para organizar trabajo complejo, inspeccionar resultados y adaptar prioridades. En este proyecto, su utilidad consiste en dividir un alcance amplio en incrementos revisables: primero pacientes y agenda, después el registro clínico, luego predicciones, comunicación y cierre operativo. Los conceptos del marco se toman de la Guía Scrum de Schwaber y Sutherland de 2020 [1].

La adaptación emplea una lista ordenada de necesidades, objetivos por sprint, tareas pequeñas y revisión de resultados. La transparencia se concreta al vincular requisitos con código; la inspección, al revisar los incrementos y sus validaciones; y la adaptación, al convertir problemas encontrados en acciones del backlog.

### 3.2 Adaptación y límites

El proyecto no contó con un equipo humano separado para cada responsabilidad de Scrum. El autor concentró las actividades de definición, organización, diseño, programación y revisión. Por esta razón, no se afirma una aplicación íntegra del marco ni se inventan integrantes, actas de reuniones o aprobaciones de interesados. Las responsabilidades se utilizan para ordenar el trabajo individual.

El Sprint Planning se adapta a una sesión de selección y descomposición del trabajo. El seguimiento diario consiste en revisar el objetivo, el avance y los impedimentos. La Sprint Review se plantea como demostración y comprobación funcional; la Sprint Retrospective, como evaluación del proceso y elección de una mejora concreta. Cuando participen usuarios del consultorio, sus comentarios deben registrarse con fecha y resultado antes de presentarse como validación externa.

### 3.3 Artefactos y compromisos

El Product Backlog reúne las necesidades del sistema y tiene como compromiso un objetivo de producto: centralizar la gestión del consultorio y ofrecer una atención documentada y trazable. Cada Sprint Backlog contiene un objetivo y las tareas seleccionadas. El incremento es la funcionalidad integrada que cumple los criterios de aceptación y la Definición de Terminado.

Un archivo existente demuestra implementación, pero por sí solo no demuestra que la funcionalidad esté terminada, aceptada por el usuario o desplegada. El informe distingue el estado técnico observado de los criterios que deben cumplirse para aceptar un incremento.

## 4 Roles y responsabilidades

**Tabla 2. Responsabilidades en el desarrollo individual**

| Responsabilidad | Asignación en este proyecto | Actividades |
| --- | --- | --- |
| Orientación del producto | Autor del proyecto | Definir alcance, ordenar necesidades y conservar criterios de aceptación |
| Organización del proceso | Autor del proyecto | Planificar iteraciones, identificar impedimentos y revisar mejoras |
| Diseño de interfaz | Autor del proyecto | Organizar pantallas, formularios, navegación y adaptación a móvil |
| Desarrollo | Autor del proyecto con apoyo de Codex | Implementar modelos, formularios, vistas, plantillas e integraciones |
| Verificación técnica | Autor del proyecto con apoyo de herramientas | Revisar cambios, ejecutar pruebas y contrastar resultados |
| Usuarios interesados | Personal clínico, recepción y operación como perfiles destinatarios | Aportar necesidades y evaluar flujos cuando se realice una validación formal |
| Asistencia tecnológica | Codex | Apoyar análisis, generación de código, correcciones y documentación bajo revisión del autor |

Las actividades de orientación y organización son equivalentes funcionales para esta adaptación; no acreditan una designación formal del autor como Product Owner o Scrum Master. Los perfiles de médico, recepción y técnico representan usuarios del sistema, no integrantes adicionales del desarrollo.

La concentración de responsabilidades facilita decisiones rápidas, pero reduce la independencia de la revisión. Para compensarlo, se propone revisar los criterios de aceptación antes de implementar, conservar pruebas reproducibles y solicitar evaluación externa del flujo clínico antes de un uso formal. La decisión final sobre el código integrado sigue siendo del autor.

## 5 Product Backlog

El Product Backlog se expresa mediante historias identificadas como HU01 a HU18. Los puntos son estimaciones relativas para la planificación académica; no representan horas registradas ni una medición de productividad. Las funcionalidades tienen presencia en el código inspeccionado, pero su aceptación final requiere los controles indicados en cada historia.

**Tabla 3. Product Backlog del sistema**

| ID | Necesidad | Valor para el usuario | Puntos |
| --- | --- | --- | ---: |
| HU01 | Acceso y permisos | Restringir información según función | 5 |
| HU02 | Pacientes e identificación | Ubicar una ficha y evitar nuevas duplicaciones de DNI | 8 |
| HU03 | Programación y edición de citas | Organizar horarios sin doble reserva | 8 |
| HU04 | Resumen y búsqueda de agenda | Consultar actividad y localizar registros | 5 |
| HU05 | Antecedentes y atención estructurada | Conservar continuidad del registro clínico | 13 |
| HU06 | Diagnósticos y medicamentos | Registrar evaluación y tratamiento por atención | 8 |
| HU07 | Documentos clínicos PDF | Elaborar documentos vinculados al registro guardado | 8 |
| HU08 | Imágenes y anotaciones | Documentar observaciones conservando originales | 8 |
| HU09 | Riesgo administrativo de inasistencia | Apoyar seguimiento de citas | 8 |
| HU10 | Predicción desde archivo | Revisar filas y descargar resultados | 5 |
| HU11 | Recordatorios WhatsApp | Gestionar avisos con consentimiento | 8 |
| HU12 | Reservas por WhatsApp | Facilitar reservas y evitar duplicados | 13 |
| HU13 | Cola manual de impresión | Seguir documentos por piso y estado | 5 |
| HU14 | Ingresos administrativos | Registrar importes y consultar periodos | 5 |
| HU15 | Bitácora de actividades | Atribuir acciones relevantes | 5 |
| HU16 | Soporte técnico protegido | Diagnosticar integración sin exponer mensajes | 5 |
| HU17 | Validación e integración transversal | Verificar flujos y conservación de datos | 8 |
| HU18 | Preparación de lanzamiento | Organizar instalación, operación y recuperación | 5 |
| **Total** | **18 historias** | **Alcance documental propuesto** | **131** |

La HU17 representa el esfuerzo final de integración y regresión. No sustituye la verificación que debe acompañar cada historia durante su sprint. La HU18 incluye preparación operativa y documentación; no acredita que se haya ejecutado un lanzamiento productivo.

## 6 Product Backlog priorizado

La priorización considera utilidad diaria, protección de datos, dependencias y riesgo técnico. Se adopta MoSCoW como técnica complementaria de clasificación: Must identifica capacidades necesarias para el alcance base y Should capacidades de alto valor que admiten una entrega posterior. Esta técnica y los puntos de historia no son requisitos obligatorios de Scrum.

**Tabla 4. Product Backlog priorizado y dependencias**

| Orden | ID | Prioridad | Dependencias principales | Sprint |
| ---: | --- | --- | --- | ---: |
| 1 | HU01 | Must | Ninguna | 1 |
| 2 | HU02 | Must | HU01 | 1 |
| 3 | HU03 | Must | HU02 | 1 |
| 4 | HU04 | Should | HU02 y HU03 | 1 |
| 5 | HU05 | Must | HU01 y HU02; HU03 para vínculo opcional | 2 |
| 6 | HU06 | Must | HU05 | 2 |
| 7 | HU07 | Must | HU05 y HU06 | 2 |
| 8 | HU09 | Should | HU02 y HU03 | 3 |
| 9 | HU10 | Should | HU09 | 3 |
| 10 | HU11 | Should | HU02 y HU03; Evolution API | 4 |
| 11 | HU12 | Should | HU02 y HU03; Evolution API | 4 |
| 12 | HU08 | Should | HU05 | 5 |
| 13 | HU13 | Should | HU01; HU07 para documentos clínicos | 5 |
| 14 | HU14 | Should | HU01 | 5 |
| 15 | HU15 | Must | Integración progresiva con cada módulo | 5 |
| 16 | HU16 | Should | HU01 y la integración WhatsApp | 5 |
| 17 | HU17 | Must | Incrementos integrados | 5 |
| 18 | HU18 | Must | HU17 y condiciones operativas | 5 |

La auditoría debe incorporarse progresivamente cuando una operación la requiera, aunque su revisión global figure en el Sprint 5. Del mismo modo, autenticación y permisos no se difieren al cierre. Si la capacidad disponible resulta insuficiente, imágenes, ingresos o soporte pueden separarse en una entrega posterior, preservando los controles de privacidad y el objetivo principal.

## 7 Planificación del producto y del lanzamiento

### 7.1 Objetivo del producto

Disponer de una aplicación integrada que permita identificar al paciente, gestionar su cita, registrar la atención oftalmológica y consultar los documentos relacionados, con trazabilidad y acceso según responsabilidades. La predicción y WhatsApp complementan el seguimiento administrativo sin sustituir decisiones del profesional.

### 7.2 Plan de incrementos

**Tabla 5. Plan de incrementos y lanzamiento**

| Incremento | Momento referencial | Resultado demostrable | Tipo de entrega |
| --- | --- | --- | --- |
| I1 | Cierre del Sprint 1 | Acceso, pacientes, citas y resumen | Demostración administrativa |
| I2 | Cierre del Sprint 2 | Antecedentes, atención, diagnóstico, tratamiento y PDF | Demostración clínica con datos ficticios |
| I3 | Cierre del Sprint 3 | Riesgo de inasistencia y resultados por archivo | Demostración de apoyo administrativo |
| I4 | Cierre del Sprint 4 | Recordatorios y reserva por WhatsApp | Integración controlada con número de prueba |
| I5 | Cierre del Sprint 5 | Imágenes, operación, soporte y revisión integral | Versión candidata a lanzamiento |

El plan propone demostrar un incremento al finalizar cada sprint. La publicación para usuarios reales requiere cumplir los criterios de lanzamiento de la sección 19 y obtener la conformidad correspondiente. La existencia de código integrado no constituye por sí misma una autorización de uso clínico.

### 7.3 Riesgos que condicionan el plan

El principal riesgo de planificación es la carga de una sola persona: el Sprint 5 concentra varios módulos y puede requerir subdivisión. Otros riesgos son la disponibilidad del teléfono para vincular WhatsApp, la falta de datos adecuados para evaluar el modelo y la diferencia entre la documentación previa y el código actual. Por ello se reserva capacidad de contingencia y se priorizan flujos completos sobre una ampliación indiscriminada de funciones.

## 8 Planificación y estimación

### 8.1 Técnica de estimación

Se emplea una escala relativa de 1, 2, 3, 5, 8 y 13 puntos para expresar complejidad, incertidumbre e integración. Una historia de 13 puntos se descompone en tareas antes de empezar. Los puntos no se convierten directamente en horas: una validación sencilla, una integración externa y una migración tienen incertidumbres diferentes.

No se utiliza Planning Poker porque el desarrollo fue individual. La estimación se plantea por comparación entre historias y revisión de dependencias. Tampoco se calcula una velocidad real, ya que no se dispone de un historial de puntos aceptados por sprint.

### 8.2 Capacidad referencial

Para el cronograma se consideran cinco sprints de dos semanas, cada uno con diez días hábiles y cuatro horas diarias de dedicación. Esto representa 40 horas nominales por sprint y 200 horas en total. Se reserva el 20 % para contingencias, dejando 32 horas orientativas de trabajo planificado por sprint. Estos valores son supuestos de programación y deben sustituirse si la dedicación real es distinta.

**Tabla 6. Estimación por sprint**

| Sprint | Historias | Puntos | Capacidad nominal | Reserva | Capacidad planificada |
| ---: | --- | ---: | ---: | ---: | ---: |
| 1 | HU01 a HU04 | 26 | 40 h | 8 h | 32 h |
| 2 | HU05 a HU07 | 29 | 40 h | 8 h | 32 h |
| 3 | HU09 y HU10 | 13 | 40 h | 8 h | 32 h |
| 4 | HU11 y HU12 | 21 | 40 h | 8 h | 32 h |
| 5 | HU08 y HU13 a HU18 | 42 | 40 h | 8 h | 32 h |
| **Total** | **18 historias** | **131** | **200 h** | **40 h** | **160 h** |

La distribución tiene una carga desigual. Los 42 puntos del Sprint 5 son una señal para renegociar alcance; no demuestran que ese trabajo quepa en 32 horas. El Sprint 3 conserva margen para incertidumbre de datos e integración del modelo. En una planificación real, el autor movería historias según resultados observados, sin comprometer como terminado aquello que no supera los criterios de aceptación.

### 8.3 Condiciones para iniciar una historia

Antes de comenzar se propone comprobar que existe un usuario destinatario, un resultado observable, reglas de validación, dependencias identificadas y ejemplos de aceptación. En integraciones se agregan casos de desconexión, datos incompletos y respuestas ambiguas. Esta preparación ayuda a reducir retrabajo, aunque no constituye un artefacto obligatorio de Scrum.

### 8.4 Definición de Terminado

Una historia podrá considerarse terminada cuando cumpla sus criterios de aceptación, esté integrada y no introduzca regresiones conocidas. Los cambios de lógica deben superar las pruebas Django pertinentes; los de datos requieren migraciones revisadas; y los de interfaz, compilación de Tailwind y revisión de escritorio y móvil. También deben verificarse permisos, validaciones, mensajes en español y ausencia de datos sensibles en la evidencia.

Las integraciones externas deben distinguir resultados comprobados de estados inferidos. Un recordatorio aceptado no se marca como entregado; un documento en cola no se considera impreso físicamente. Las limitaciones o defectos que impidan el objetivo vuelven al Product Backlog. La revisión de este informe no ejecuta ni certifica esas verificaciones del software.

## 9 Historias de usuario

Las siguientes historias expresan necesidades desde la perspectiva del usuario. Cada criterio es una condición de aceptación propuesta y puede convertirse en un escenario de prueba.

### HU01 Acceso y permisos

**Como** usuario autorizado, **quiero** iniciar sesión y acceder a las funciones correspondientes a mi responsabilidad, **para** proteger la información y realizar mi trabajo.

- Dado un visitante sin sesión, cuando intenta abrir una ruta privada, se solicita autenticación.
- Dado un usuario sin permiso clínico, cuando intenta acceder a una historia, la solicitud se rechaza.
- Las acciones que modifican datos desde el navegador utilizan los métodos previstos y protección CSRF.

Evidencia: `config/urls.py`, decoradores en `clinic/views.py` y pruebas de permisos en `clinic/tests.py`.

### HU02 Registro y búsqueda de pacientes

**Como** personal de recepción, **quiero** registrar y localizar pacientes por sus datos de identificación, **para** usar la ficha correcta al reservar una cita.

- El formulario exige DNI válido y rechaza un nuevo registro con DNI ya utilizado.
- Se registra fecha de nacimiento o edad conocida, conservando la edad histórica cuando corresponde.
- La búsqueda permite identificar la ficha por nombre, DNI o teléfono; el consentimiento de WhatsApp se registra explícitamente.

Evidencia: `Patient`, `PatientForm` y figura 1. El control de duplicados no fusiona fichas antiguas.

### HU03 Programación y edición de citas

**Como** personal de recepción, **quiero** reservar y actualizar una cita disponible, **para** organizar la atención sin asignar el mismo horario a dos citas programadas.

- La cita queda vinculada a un paciente existente y conserva la fecha y hora seleccionadas.
- Si el horario se ocupa después de validar, el sistema informa el conflicto y conserva el formulario.
- No se registra asistencia o inasistencia de una cita futura; reprogramar reinicia el seguimiento del recordatorio cuando corresponde.

Evidencia: `Appointment`, `AppointmentForm`, `try_save_appointment`, figuras 2 y 8.

### HU04 Resumen y consulta de agenda

**Como** personal del consultorio, **quiero** consultar el resumen y filtrar la agenda, **para** ubicar citas y revisar la actividad registrada.

- La agenda admite filtros por día, estado y periodo, y búsqueda por datos del paciente.
- El día específico prevalece sobre el periodo general.
- Los indicadores corresponden a registros guardados y la navegación semanal conserva el contexto seleccionado.

Evidencia: vistas `dashboard` y `appointments`, plantillas y `clinic/test_agenda_ux.py`.

### HU05 Antecedentes y atención estructurada

**Como** profesional autorizado, **quiero** registrar antecedentes y una atención oftalmológica, **para** mantener la continuidad de la historia del paciente.

- La atención contiene fecha, profesional y campos clínicos estructurados, y guarda una instantánea de antecedentes.
- Una cita vinculada debe pertenecer al paciente y ser compatible con la atención; se admite una atención sin cita.
- Una aclaración se agrega como nuevo registro; no sustituye la atención anterior.

Evidencia: `MedicalHistory`, `ClinicalEntry`, `ClinicalEntryForm`, `save_entry` y figura 3.

### HU06 Diagnósticos y tratamiento

**Como** profesional autorizado, **quiero** guardar diagnósticos y medicamentos por atención, **para** conservar qué evaluación y tratamiento se registraron en cada consulta.

- Se pueden seleccionar diagnósticos del catálogo o ingresar código y descripción válidos.
- Seleccionar un diagnóstico no asigna automáticamente medicamentos.
- Las prescripciones guardan instantáneas de sus datos y se rechazan filas incompletas sin persistir parcialmente la atención.

Evidencia: `EntryDiagnosis`, `EntryMedication`, `clinic/clinical_forms.py`, `clinic/clinical_workflow.py` y pruebas clínicas.

### HU07 Documentos clínicos

**Como** profesional autorizado, **quiero** preparar y generar documentos de una atención, **para** disponer de un PDF coherente con el registro guardado.

- Se puede retomar un borrador del mismo tipo y atención.
- La receta utiliza el tratamiento persistido, sin aceptar su sustitución arbitraria desde el navegador.
- El PDF generado conserva datos y fecha de la atención y su descarga requiere autorización.

Evidencia: `ClinicalDocument`, `clinic/clinical_documents.py` y vistas de documentos en `clinic/views.py`.

### HU08 Imágenes y anotaciones

**Como** profesional autorizado, **quiero** adjuntar una imagen y guardar anotaciones por versión, **para** conservar evidencia visual sin modificar el archivo original.

- Se validan formato, contenido, dimensiones y tamaño de la imagen.
- Las anotaciones utilizan coordenadas normalizadas y cada versión conserva autor y fecha.
- Un conflicto de revisión exige recargar antes de guardar; el original y las versiones previas siguen disponibles para usuarios autorizados.

Evidencia: `ClinicalImage`, `ImageAnnotation`, `AnnotationForm` y vistas de imágenes.

### HU09 Riesgo administrativo de inasistencia

**Como** personal administrativo, **quiero** consultar una estimación de inasistencia, **para** apoyar el seguimiento de las citas sin condicionar el acceso a la atención.

- La integración valida las diez variables esperadas y el orden de columnas del modelo cuando está declarado.
- Devuelve probabilidad y nivel bajo, medio o alto con umbrales de 30 % y 60 %.
- Si faltan datos o el artefacto no está disponible, la cita puede mantenerse sin inventar un porcentaje.

Evidencia: `MODEL_FEATURES`, `validate_features`, `predict`, `appointment_prediction` y figura 4.

### HU10 Predicción desde archivo

**Como** usuario autorizado, **quiero** cargar una tabla y obtener resultados por fila, **para** revisar datos administrativos en lote.

- El importador reconoce CSV, XLSX y tablas extraíbles de PDF; exige las columnas del modelo.
- Se informa el error de una fila y se permite descargar los resultados preparados en CSV.
- La carga no crea automáticamente fichas de pacientes. El importador limita el conjunto a 200 filas y los PDF a diez páginas.

Evidencia: `clinic/importers.py`, `UploadForm`, `predictions` y `predictions_download`.

### HU11 Recordatorios WhatsApp

**Como** personal de recepción, **quiero** que el sistema procese recordatorios de citas autorizadas, **para** apoyar la comunicación previa con el paciente.

- Se consideran citas programadas futuras dentro de la ventana configurada, con teléfono y consentimiento.
- El worker registra un intento antes de llamar a la API para reducir duplicados; los fallos ambiguos requieren revisión.
- La pantalla diferencia pendiente, intento, error y envío aceptado, aclarando que la entrega no está confirmada.

Evidencia: `run_reminders.py`, `clinic/whatsapp.py`, `reminder_display` y figura 5.

### HU12 Reserva mediante WhatsApp

**Como** persona que solicita una cita, **quiero** completar una reserva por WhatsApp, **para** elegir un horario mediante un flujo guiado.

- El webhook verifica token privado, evento, instancia y dirección antes del procesamiento.
- La reserva se confirma solo si el horario sigue disponible y el consentimiento se consulta por separado.
- Un evento repetido no vuelve a crear la misma respuesta o reserva; compartir teléfono no basta para reutilizar la ficha de otra persona.

Evidencia: `whatsapp_webhook`, `flow`, `process_message`, pruebas del bot y figura 6.

### HU13 Cola manual de impresión

**Como** personal encargado de un piso, **quiero** consultar y actualizar la cola de documentos, **para** coordinar su impresión.

- Se registra el piso de destino y el estado del trabajo.
- Las transiciones válidas guardan responsable y marcas de tiempo; una reimpresión conserva su contador.
- El archivo requiere permiso y el estado impreso depende de confirmación manual.

Evidencia: `PrintJob`, `print_queue`, `print_job_download` y `print_job_action`.

### HU14 Ingresos administrativos

**Como** personal autorizado, **quiero** registrar ingresos y filtrarlos por periodo, **para** consultar la actividad económica interna.

- Se valida el importe y se registra el usuario de la operación.
- Los filtros permiten consultar el periodo solicitado.
- La operación genera trazabilidad y no se presenta como comprobante tributario.

Evidencia: `RevenueEntry`, `RevenueEntryForm`, `revenue_entries` y `revenue_entry_new`.

### HU15 Bitácora de actividades

**Como** responsable autorizado, **quiero** consultar acciones relevantes, **para** revisar quién realizó una operación y cuándo.

- Se conserva actor, acción, objeto y resumen según la operación instrumentada.
- La interfaz no ofrece edición o borrado de la bitácora.
- Los resúmenes evitan copiar contenido clínico sensible.

Evidencia: `ActivityLog`, `clinic/audit.py`, llamadas a `log_activity` y vista `activity_logs`.

### HU16 Soporte técnico protegido

**Como** usuario técnico autorizado, **quiero** consultar diagnósticos de WhatsApp con un acceso adicional, **para** investigar incidencias sin divulgar conversaciones.

- Se exigen sesión, permiso técnico y desbloqueo adicional.
- El desbloqueo caduca a los 30 minutos y cinco errores activan un bloqueo temporal de la sesión.
- Los eventos técnicos evitan almacenar mensajes completos; la depuración prevista es de 30 días.

Evidencia: `clinic/technical_access.py`, `TechnicalAccessCredential`, `WhatsAppEventLog` y figura 7.

### HU17 Validación e integración transversal

**Como** responsable del desarrollo, **quiero** verificar los flujos integrados, **para** detectar regresiones antes de aceptar una versión.

- Las pruebas contemplan permisos, colisiones de agenda, documentos, migraciones y fallos externos simulados.
- Se revisa que los cambios conserven información histórica y no expongan archivos privados.
- Se registran resultados reales de ejecución y se revisa la interfaz en escritorio y móvil.

Evidencia: `clinic/tests.py`, archivos `clinic/test_*.py`, `scripts/verify_system.py` y `scripts/render_ui_review.py`. Su existencia no certifica un resultado de ejecución actual.

### HU18 Preparación de lanzamiento

**Como** responsable de la instalación, **quiero** contar con instrucciones de arranque, respaldo y revisión, **para** preparar una entrega controlada del sistema.

- Se documentan servicios, configuración privada y permisos requeridos.
- Se respalda la base, documentos y artefactos antes de actualizar una instalación real.
- Se comprueban funcionamiento, recuperación y conformidad de uso antes de anunciar la puesta en operación.

Evidencia: `compose.yaml`, `Dockerfile`, scripts de arranque, `README.md` y `.codex/OPERATIONS.md`.

## 10 Tareas y Sprint Backlog

Cada tarea utiliza el prefijo del sprint y un número correlativo. Todas corresponden al autor como responsable humano. Los estados de estas tablas expresan trabajo seleccionado para la reconstrucción metodológica, no un tablero histórico de ejecución. Los archivos citados acreditan que existe implementación relacionada.

### 10.1 Sprint Backlog del Sprint 1

Objetivo: permitir que un usuario autorizado identifique un paciente y programe una cita consultable en la agenda.

**Tabla 7. Sprint Backlog del Sprint 1**

| Tarea | HU | Actividad | Evidencia o salida |
| --- | --- | --- | --- |
| S1 T01 | HU01 | Configurar acceso por sesión y navegación privada | Rutas de login y decoradores |
| S1 T02 | HU02 | Modelar pacientes y validar DNI, edad y contacto | Patient y PatientForm |
| S1 T03 | HU02 | Implementar búsquedas y selección inequívoca | Listados y buscador de pacientes |
| S1 T04 | HU03 | Crear formularios y persistencia de citas | AppointmentForm y vistas |
| S1 T05 | HU03 | Controlar horarios ocupados y reglas temporales | Restricción y manejo de IntegrityError |
| S1 T06 | HU04 | Presentar resumen, filtros y agenda responsive | Dashboard, plantillas y CSS |
| S1 T07 | HU01 a HU04 | Verificar el recorrido de registro a cita | Pruebas de acceso, agenda y selección |

### 10.2 Sprint Backlog del Sprint 2

Objetivo: registrar una atención y producir documentos que conserven el diagnóstico y tratamiento guardados.

**Tabla 8. Sprint Backlog del Sprint 2**

| Tarea | HU | Actividad | Evidencia o salida |
| --- | --- | --- | --- |
| S2 T01 | HU05 | Modelar antecedentes, atenciones y aclaraciones | MedicalHistory y ClinicalEntry |
| S2 T02 | HU05 | Implementar formulario clínico y guardado atómico | ClinicalEntryForm y save_entry |
| S2 T03 | HU06 | Gestionar selección y entrada manual CIE-10 | Diagnósticos e instantáneas |
| S2 T04 | HU06 | Validar medicamentos y conservar prescripciones | Formset y EntryMedication |
| S2 T05 | HU07 | Crear borradores y PDF privados | ClinicalDocument y generador PDF |
| S2 T06 | HU05 a HU07 | Revisar permisos, integridad e historial | Pruebas clínicas y documentos largos |

### 10.3 Sprint Backlog del Sprint 3

Objetivo: integrar la predicción administrativa y mostrar resultados sin impedir el registro de citas con datos incompletos.

**Tabla 9. Sprint Backlog del Sprint 3**

| Tarea | HU | Actividad | Evidencia o salida |
| --- | --- | --- | --- |
| S3 T01 | HU09 | Definir y preparar las diez variables del modelo | MODEL_FEATURES y appointment_features |
| S3 T02 | HU09 | Validar datos y consumir el artefacto local | validate_features y predict |
| S3 T03 | HU09 | Guardar riesgo, nivel y fuente en citas | Campos de Appointment y guardado |
| S3 T04 | HU10 | Leer CSV, XLSX y PDF tabular | read_rows y parse_model_row |
| S3 T05 | HU10 | Mostrar errores por fila y exportar CSV | Vistas y plantilla de predicciones |
| S3 T06 | HU09 y HU10 | Verificar contrato y comportamiento sin modelo | MachineLearningIntegrationTests |

### 10.4 Sprint Backlog del Sprint 4

Objetivo: añadir comunicación y reservas por WhatsApp con consentimiento y controles de duplicación.

**Tabla 10. Sprint Backlog del Sprint 4**

| Tarea | HU | Actividad | Evidencia o salida |
| --- | --- | --- | --- |
| S4 T01 | HU11 | Integrar conexión y envío por Evolution API | clinic/whatsapp.py |
| S4 T02 | HU11 | Seleccionar citas elegibles y registrar intentos | Worker run_reminders |
| S4 T03 | HU11 | Exponer estados claros y revisión de errores | reminder_display y plantillas |
| S4 T04 | HU12 | Autenticar y filtrar eventos del webhook | whatsapp_webhook |
| S4 T05 | HU12 | Implementar conversación y confirmación de reserva | flow y BookingConversation |
| S4 T06 | HU12 | Deduplicar mensajes y resolver horario ocupado | process_message y restricción de cita |
| S4 T07 | HU11 y HU12 | Simular fallos, consentimiento y eventos repetidos | Pruebas de WhatsApp y bot |

### 10.5 Sprint Backlog del Sprint 5

Objetivo: completar funciones operativas y preparar una versión candidata a evaluación y lanzamiento.

**Tabla 11. Sprint Backlog del Sprint 5**

| Tarea | HU | Actividad | Evidencia o salida |
| --- | --- | --- | --- |
| S5 T01 | HU08 | Validar imágenes y almacenar anotaciones versionadas | ClinicalImage e ImageAnnotation |
| S5 T02 | HU13 | Gestionar cola, responsables y estados de impresión | PrintJob y vistas de operación |
| S5 T03 | HU14 | Registrar ingresos y consultar periodos | RevenueEntry y formularios |
| S5 T04 | HU15 | Completar y revisar auditoría de operaciones | ActivityLog y audit.py |
| S5 T05 | HU16 | Proteger soporte y depurar diagnósticos técnicos | technical_access.py y worker |
| S5 T06 | HU17 | Revisar regresión, migraciones y usabilidad | Suite Django y revisión visual |
| S5 T07 | HU18 | Preparar instalación, respaldo y entrega | Documentación y lista de lanzamiento |

## 11 Cronograma de los sprints

### 11.1 Cronograma general

El horizonte referencial es de diez semanas. Se utilizan semanas relativas para no atribuir fechas históricas sin registro. La fecha del corte técnico del informe tampoco se utiliza como fecha de inicio o cierre de los sprints.

**Tabla 12. Cronograma general de diez semanas**

| Sprint | Semanas | Trabajo principal | Hito de revisión |
| ---: | --- | --- | --- |
| 1 | 1 y 2 | Acceso, pacientes y agenda | Registrar paciente y reservar cita |
| 2 | 3 y 4 | Historia, diagnóstico, tratamiento y PDF | Completar una atención documentada |
| 3 | 5 y 6 | Integración predictiva y archivos | Calcular o explicar ausencia de riesgo |
| 4 | 7 y 8 | WhatsApp, recordatorios y bot | Reserva y aviso en entorno controlado |
| 5 | 9 y 10 | Imágenes, operación y cierre | Recorrido integral y candidato de entrega |

### 11.2 Cronograma dentro de cada sprint

**Tabla 13. Distribución diaria de un sprint**

| Día hábil | Actividad orientativa | Resultado esperado |
| --- | --- | --- |
| 1 | Planificar objetivo y revisar criterios | Selección de historias y tareas |
| 2 | Revisar diseño y contratos de datos | Formularios, permisos y relaciones definidos |
| 3 a 6 | Implementar e integrar de forma incremental | Funcionalidades parciales verificables |
| 7 y 8 | Completar escenarios y corregir defectos | Flujo principal y alternativas revisados |
| 9 | Revisar el incremento y actualizar backlog | Observaciones y decisión sobre aceptación |
| 10 | Retrospectiva, documentación y ajuste | Mejora concreta y preparación del siguiente sprint |

Durante cada jornada se propone una revisión individual breve: qué avanzó hacia el objetivo, qué falta y qué impedimento debe resolverse. Esa revisión no constituye una reunión diaria histórica acreditada. Las pruebas se realizan durante la implementación; los días 7 y 8 concentran su integración, sin diferir toda la calidad al final.

## 12 Implementación del sistema

### 12.1 Arquitectura implementada

**Tabla 14. Arquitectura y evidencia técnica**

| Capa | Tecnología y responsabilidad | Archivos representativos |
| --- | --- | --- |
| Aplicación | Django resuelve rutas, sesiones, permisos y casos de uso | config/urls.py y clinic/views.py |
| Datos | ORM y PostgreSQL conservan registros y restricciones | clinic/models.py y clinic/migrations/ |
| Validación | Formularios y servicios verifican entrada y coherencia | clinic/forms.py y clinic/clinical_forms.py |
| Interfaz | Plantillas Django, Tailwind v4 y JavaScript | templates/clinic/, assets/input.css y static/*.js |
| Flujo clínico | Persistencia transaccional e instantáneas | clinic/clinical_workflow.py |
| Documentos | ReportLab genera PDF; las vistas controlan acceso | clinic/clinical_documents.py |
| Predicción | pandas, joblib y contrato de variables | clinic/ml.py y clinic/importers.py |
| Comunicación | Adaptador Evolution, webhook, bot y worker | clinic/whatsapp.py y clinic/booking_bot.py |
| Infraestructura | Servicios de aplicación, bases y Redis | Dockerfile y compose.yaml |

El diseño mantiene un solo backend Django para las funciones del consultorio. No incorpora una SPA ni otro servidor de aplicación para la predicción. Evolution API actúa como integración de mensajería y dispone de sus propios servicios de persistencia.

### 12.2 Flujo administrativo y clínico

Recepción inicia sesión, busca al paciente y programa una cita. El formulario verifica los datos y la base refuerza la disponibilidad del horario mediante una restricción única parcial. El guardado de cita integra la evaluación de riesgo cuando existen artefacto y variables suficientes, y puede registrar la operación en auditoría.

El profesional autorizado abre la historia, consulta antecedentes y registra una atención. El servicio `save_entry` conserva una instantánea de antecedentes y registros de diagnósticos y medicamentos dentro de una transacción. Una atención de tipo consulta vinculada a una cita programada puede actualizarla a atendida. Una aclaración se conserva como otra entrada.

Los documentos se preparan desde la información persistida y pueden pasar de borrador a PDF. Las imágenes originales permanecen privadas y las anotaciones se guardan como versiones. La cola coordina el trabajo de impresión por piso; la persona encargada confirma el resultado físico.

### 12.3 Integración de inasistencia y cambio frente a la documentación previa

El archivo `clinic/ml.py` define como principal `models/modelo_inasistencia.joblib`; `model_info()` lo identifica como Random Forest. La integración espera diez variables: edad, distrito, zona de Lima, sexo registrado, indicador de paciente nuevo, citas previas, inasistencias previas, días de anticipación, día de la semana y canal de reserva. El nombre y el DNI no se incluyen en ese contrato; tampoco diagnósticos ni notas clínicas.

La identificación como Random Forest procede de la descripción declarada en el código. En esta revisión documental no se deserializa el artefacto ni se confirma su existencia, composición interna, procedencia, métricas o validación. Por lo tanto, no se atribuyen exactitud, AUC, sensibilidad ni capacidad clínica al modelo principal.

El módulo conserva un entrenamiento anterior con regresión logística y cinco variables, cuyos resultados se escriben en `models/legacy/`. Ese camino no reemplaza el modelo principal. Además, la vista `train_from_history` informa que el modelo principal no se reentrena desde esa pantalla. Estas reglas vigentes sustituyen las descripciones anteriores de la guía que presentaban la regresión logística como modelo actual o un reentrenamiento directo desde el panel.

La incorporación de edad, sexo registrado y distrito requiere evaluar calidad de datos, equidad y pertinencia antes de un uso operativo. Esta necesidad se registra como trabajo de validación; no se presenta como actividad ya concluida. Las señales que muestra la interfaz son descriptivas y no explicaciones causales del comportamiento del paciente.

### 12.4 Seguridad y conservación

La autenticación utiliza sesiones Django. Las rutas clínicas y operativas aplican permisos, y los archivos privados se descargan mediante vistas autorizadas. Las anotaciones conservan sus versiones y las entradas clínicas históricas no se sustituyen desde la interfaz. La aplicación distingue notas administrativas de contenido clínico.

El soporte requiere un permiso adicional y un desbloqueo temporal. Los diagnósticos de WhatsApp están diseñados para guardar causas técnicas y referencias limitadas, evitando el cuerpo de las conversaciones. El reporte utiliza únicamente código y casos de prueba, sin incluir `.env`, QR, registros de pacientes ni artefactos del modelo.

## 13 Sprint 1

### 13.1 Objetivo y alcance

El primer sprint agrupa HU01 a HU04 y establece el circuito administrativo mínimo: entrar al sistema, registrar al paciente, seleccionar su ficha y reservar una cita. El incremento permite demostrar una operación completa sin depender todavía de historia clínica, predicción o WhatsApp.

### 13.2 Implementación identificada

`Patient` contiene identificación, nacimiento o edad, contacto y consentimiento. `PatientForm` añade requisitos de interfaz, como DNI obligatorio y alternativas para registrar la edad. Las validaciones del modelo y formulario son complementarias: el primero admite algunos campos vacíos para compatibilidad y otros flujos, mientras el formulario administrativo aplica sus requisitos específicos.

`Appointment` registra paciente, fecha, estado y seguimiento administrativo. Su restricción parcial impide dos citas con estado programado a la misma hora. Las vistas utilizan un guardado que transforma un conflicto de horario en un error visible junto al campo. El resumen y los listados permiten consultar el resultado de la reserva.

### 13.3 Demostración y revisión propuesta

La demostración comienza con una cuenta autorizada y un paciente ficticio. Se registra su ficha, se reserva una cita y se consulta la agenda por DNI. Después se intenta crear otra cita en el mismo horario y se comprueba que el sistema conserva los datos del formulario y explica el conflicto. También se verifica que no se pueda marcar asistencia futura.

Las figuras 1 y 2 muestran las validaciones y la restricción de datos. La figura 8 contiene una prueba que simula un horario ocupado entre validación y guardado. La existencia de estos mecanismos es evidencia de implementación; la aceptación exige registrar su ejecución y comprobar la interfaz.

### 13.4 Mejora para la siguiente iteración

La búsqueda y selección de pacientes debe revisarse con homónimos y datos incompletos. El aprendizaje metodológico es definir desde el inicio ejemplos que permitan distinguir fichas y comprobar colisiones, en lugar de evaluar únicamente el camino exitoso.

## 14 Sprint 2

### 14.1 Objetivo y alcance

El segundo sprint agrupa HU05 a HU07. Su objetivo es transformar la cita o la llegada del paciente en una atención documentada con antecedentes, evaluación, diagnóstico y tratamiento, y producir documentos coherentes con ese registro.

### 14.2 Implementación identificada

La historia separa antecedentes generales y registros de atención. `save_entry` utiliza `transaction.atomic` para guardar la atención y sus detalles. Se conservan instantáneas de antecedentes, diagnósticos y medicamentos, de modo que los cambios posteriores de catálogo no reescriban consultas previas.

Los documentos permiten borradores y generación de PDF privados. La receta asociada a una atención toma el tratamiento guardado, y las pruebas contemplan intentos de sustituir medicamentos mediante datos del navegador. El sistema también admite tratamiento general sin medicamentos y distingue estudios disponibles en clínica de solicitudes o derivaciones.

### 14.3 Demostración y revisión propuesta

Se registra una atención ficticia con antecedente, diagnóstico y tratamiento. Se genera una receta y se comprueba que coincide con la consulta, conserva su fecha y requiere permisos para descargarse. A continuación, se registra una segunda atención y se verifica que la primera mantiene sus datos. La figura 3 muestra el servicio transaccional que sostiene parte del flujo.

La revisión debe incluir errores en medicamentos, vinculación a una cita de otro paciente y documentos de varias páginas. El registro clínico exige continuidad de la información; un resultado visual correcto no basta si existen guardados parciales o pérdida del historial.

### 14.4 Mejora para la siguiente iteración

Conviene mantener ejemplos clínicos ficticios que cubran consulta sin cita, aclaración y tratamiento no farmacológico. También corresponde registrar qué partes del catálogo son parciales, para evitar que la interfaz sugiera una cobertura mayor que la disponible.

## 15 Sprint 3

### 15.1 Objetivo y alcance

El tercer sprint comprende HU09 y HU10. Se orienta a integrar el artefacto predictivo principal, normalizar las variables administrativas y presentar resultados tanto en citas como en archivos tabulares.

### 15.2 Implementación identificada

`appointment_features` prepara la entrada; `validate_features` comprueba columnas, valores necesarios y coherencia básica; `predict` carga el artefacto local, consulta `predict_proba` y clasifica el riesgo. El modelo solo se carga desde la ruta fija definida por el proyecto. `appointment_prediction` permite devolver ausencia de resultado cuando existen errores de datos o acceso al artefacto contemplados por ese método.

La carga tabular admite los formatos implementados por `read_rows` y valida las columnas del modelo. La vista procesa las filas, comunica errores individuales y conserva resultados para exportación. No crea pacientes de forma automática al cargar un archivo.

### 15.3 Demostración y revisión propuesta

Se emplea un modelo simulado o un artefacto de prueba y datos ficticios para verificar el orden de las diez columnas, la probabilidad esperada y el nivel de riesgo. Después se elimina un dato requerido y se comprueba que la cita puede registrarse sin un porcentaje inventado. La figura 4 reproduce el método de predicción.

Los valores de probabilidad incluidos en pruebas simuladas verifican el contrato del software, no la calidad del modelo en pacientes reales. La revisión de calidad predictiva debe efectuarse por separado con datos apropiados, diseño temporal y evaluación de diferencias entre grupos cuando corresponda.

### 15.4 Mejora para la siguiente iteración

La discrepancia entre código y documentos previos muestra la necesidad de actualizar las descripciones del modelo en cada cambio de integración. Como mejora se propone mantener una ficha de modelo con fuente, versión, variables, evaluación y límites, sin divulgar el artefacto ni los datos utilizados.

## 16 Sprint 4

### 16.1 Objetivo y alcance

El cuarto sprint agrupa HU11 y HU12. Integra recordatorios salientes y un asistente de reservas por estados, utilizando Evolution API como proveedor de WhatsApp. El asistente no utiliza un modelo generativo para interpretar la conversación.

### 16.2 Implementación identificada

El worker consulta citas elegibles y verifica conexión antes de procesar los envíos. Registra el intento antes de la llamada externa y conserva identificadores o errores según la respuesta. `reminder_display` traduce estos datos a mensajes comprensibles para recepción y aclara el significado de una aceptación de la API.

El webhook filtra eventos y autentica su origen mediante token privado. `process_message` bloquea la conversación durante el procesamiento, comprueba identificadores repetidos y delega el avance al flujo. La reserva utiliza la disponibilidad y la restricción de horario de la aplicación. El teléfono compartido requiere controles adicionales para no seleccionar la ficha de otra persona.

### 16.3 Demostración y revisión propuesta

Con un número de prueba autorizado, se recorre la reserva hasta confirmar la cita y se comprueba que existe un solo registro. Se repite un evento y se verifica que no se duplique. Para recordatorios se revisan consentimiento ausente, desconexión y respuesta ambigua. Las figuras 5 y 6 muestran los estados visibles y el control de mensajes repetidos.

Las pruebas automatizadas deben simular Evolution API. Una prueba real requiere autorización para utilizar el teléfono y observar la recepción. Este informe no realiza envíos ni afirma entrega efectiva de recordatorios.

### 16.4 Mejora para la siguiente iteración

La revisión debe separar disponibilidad del teléfono, configuración del bot, aceptación técnica y recepción del mensaje. Si se requiere mostrar entrega confirmada, esa necesidad debe entrar al backlog con integración y verificación de eventos de estado; no se deduce del éxito de una petición HTTP.

## 17 Sprint 5

### 17.1 Objetivo y alcance

El quinto sprint comprende HU08 y HU13 a HU18. Reúne imágenes, operación, auditoría, soporte técnico y preparación de la versión candidata. Su carga de 42 puntos exige una revisión explícita de capacidad antes de ejecutarlo como un único sprint real.

### 17.2 Implementación identificada

Las imágenes se almacenan de forma privada y sus anotaciones se guardan como revisiones consecutivas. El guardado consulta la versión actual dentro de una transacción y evita sobrescribir una modificación concurrente. La cola de impresión conserva responsables, estados y reimpresiones. Los ingresos registran movimientos administrativos y la bitácora permite consultar acciones instrumentadas.

El diagnóstico técnico requiere permiso y desbloqueo adicional. El decorador de la figura 7 verifica las condiciones antes de ejecutar la vista protegida. La suite incluye pruebas de permisos, imágenes, versiones, documentos, agenda y migraciones, que deben ejecutarse en un entorno de prueba antes de aceptar una entrega.

### 17.3 Demostración y revisión propuesta

El recorrido integral comienza en la ficha del paciente, continúa por cita y atención, genera un documento y lo envía a la cola de impresión. Se adjunta una imagen ficticia y se guardan dos revisiones de anotaciones. Se intenta acceder con una cuenta sin permisos y se comprueba el rechazo. Finalmente se revisa la preparación de instalación y recuperación.

La figura 8 aporta un ejemplo de prueba de regresión de agenda. Para el cierre se deben conservar resultados de ejecución con fecha y versión, en lugar de reutilizar resultados previos como si correspondieran al estado actual.

### 17.4 Mejora y decisión de alcance

Si el sprint no tiene capacidad suficiente, se recomienda separar imágenes o ingresos en una iteración adicional. La revisión de privacidad, integridad y recuperación se mantiene como condición para el lanzamiento. La aceptación del incremento se limita a las historias que cumplan la Definición de Terminado.

## 18 Revisión y retrospectiva

### 18.1 Revisión del producto

La revisión examina si el incremento resuelve la necesidad del usuario y qué debe cambiar en el backlog. Para este desarrollo individual puede comenzar con una demostración guiada del autor y complementarse con recepción o el profesional cuando exista disponibilidad. Los comentarios externos solo deben presentarse como recibidos si se registra su participación.

**Tabla 15. Revisión propuesta de los cinco incrementos**

| Sprint | Escenario principal | Evidencia que debe conservarse | Decisión al revisar |
| ---: | --- | --- | --- |
| 1 | Paciente y cita sin duplicación | Pruebas de agenda y captura con datos ficticios | Aceptar o corregir identificación y horarios |
| 2 | Atención y receta coherentes | PDF ficticio, historial y pruebas clínicas | Aceptar o corregir conservación de datos |
| 3 | Riesgo y archivo con errores controlados | Contrato de columnas y pruebas simuladas | Aceptar integración; evaluar modelo por separado |
| 4 | Reserva y recordatorio controlados | Eventos simulados y prueba autorizada de recepción | Separar aceptación técnica y entrega |
| 5 | Recorrido integral y operación | Resultados de regresión y revisión de permisos | Aprobar candidato o devolver defectos al backlog |

### 18.2 Retrospectiva del proceso

La retrospectiva evalúa la forma de trabajar. Las acciones siguientes son propuestas derivadas de la revisión técnica; no son actas de reuniones realizadas ni acuerdos confirmados por la clínica.

**Tabla 16. Retrospectiva y acciones de mejora**

| Área | Observación | Acción propuesta | Indicador de seguimiento |
| --- | --- | --- | --- |
| Planificación | El cierre concentra varias capacidades | Dividir historias grandes y revisar carga antes del sprint | Menor cantidad de historias trasladadas sin terminar |
| Requisitos | Los errores aparecen también en caminos alternativos | Escribir ejemplos de aceptación y fallo antes de implementar | Historias con criterios verificables |
| Agenda | Puede haber concurrencia tras validar | Mantener restricción de base y prueba del conflicto | Un solo registro programado por horario |
| Clínica | Los catálogos cambian con el tiempo | Conservar instantáneas y pruebas de historial | Consultas previas sin alteración por cambios de catálogo |
| Predicción | La guía previa no refleja la integración vigente | Versionar una ficha del modelo con revisión del código | Coincidencia entre variables documentadas y contrato real |
| Comunicación | Aceptación externa no demuestra recepción | Mantener estados explícitos y prueba controlada | Incidencias clasificadas sin afirmar entrega inexistente |
| Calidad | El autor concentra implementación y revisión | Añadir revisión externa del flujo antes de uso formal | Escenarios revisados y observaciones cerradas |
| Documentación | Los resultados previos tienen distinto contexto | Registrar fecha, versión y entorno de cada validación | Evidencia asociada a una versión identificable |

Para dar seguimiento, cada acción debe tener responsable, fecha objetivo y resultado observable. En el desarrollo individual el responsable es el autor; la fecha se fija al planificar la siguiente iteración. Se recomienda seleccionar una o dos mejoras por sprint y comprobar su cumplimiento, evitando una lista extensa sin seguimiento.

### 18.3 Tratamiento de defectos y cambios

Un defecto que impide cumplir la historia permanece dentro del trabajo necesario para terminarla. Una nueva necesidad detectada en la revisión se incorpora y ordena en el Product Backlog. Las solicitudes clínicas que cambien el alcance deben especificar su efecto en permisos, documentos e información histórica antes de implementarse.

No se adjunta un burndown ni una velocidad histórica porque no se dispone de registros diarios de trabajo pendiente y aceptación. Se podrán incorporar posteriormente si se reconstruyen a partir de evidencias reales, indicando su procedencia.

## 19 Lanzamiento del sistema

### 19.1 Alcance de la entrega

El lanzamiento propuesto consiste en poner una versión identificada a disposición de usuarios autorizados en un entorno controlado. La revisión del código acredita funcionalidades y mecanismos implementados; no confirma que la versión esté desplegada actualmente ni que haya sido aprobada para uso clínico formal.

El cierre del Sprint 5 produce una versión candidata. La decisión de puesta en operación depende de la conformidad funcional, las pruebas, los respaldos y las condiciones de acceso. La predicción puede permanecer deshabilitada o sin resultado si no existe un artefacto adecuado y evaluado, sin impedir el funcionamiento administrativo básico.

### 19.2 Condiciones de liberación

**Tabla 17. Condiciones del lanzamiento**

| Área | Condición a comprobar | Evidencia requerida |
| --- | --- | --- |
| Versión | Identificar el código entregado | Etiqueta o identificador de versión y notas |
| Funcionalidad | Revisar historias incluidas y defectos pendientes | Lista de aceptación por historia |
| Calidad | Ejecutar pruebas Django, chequeos y migraciones | Salidas fechadas del entorno de prueba |
| Interfaz | Compilar Tailwind y revisar escritorio y móvil | Capturas con datos ficticios y observaciones |
| Acceso | Asignar cuentas y permisos por responsabilidad | Matriz de permisos comprobada |
| Datos | Respaldar base, documentos, modelos y estado de mensajería aplicable | Copia protegida y ensayo de restauración |
| WhatsApp | Vincular teléfono y probar con contacto autorizado | Registro de prueba sin exponer conversaciones |
| Predicción | Identificar artefacto, variables, evaluación y límites | Ficha del modelo y decisión de uso |
| Operación | Definir responsables, incidencias y recuperación | Instrucciones revisadas y responsables designados |
| Conformidad | Validar el flujo con el responsable del consultorio | Constancia real de aceptación cuando se obtenga |

### 19.3 Secuencia de preparación y liberación

1. Identificar la versión candidata y las historias que realmente cumplen la Definición de Terminado.
2. Ejecutar las verificaciones en un entorno separado con datos ficticios y llamadas externas simuladas.
3. Respaldar el estado de la instalación real y ensayar la recuperación antes de actualizarla.
4. Preparar configuración privada, servicios y migraciones sin eliminar volúmenes ni reemplazar modelos existentes.
5. Revisar permisos y recorrer acceso, paciente, cita, atención, documentos e impresión.
6. Realizar una prueba de WhatsApp con un número autorizado y registrar por separado aceptación y recepción.
7. Obtener conformidad de los responsables y habilitar el uso conforme al alcance aceptado.
8. Supervisar incidencias y convertir mejoras en elementos del Product Backlog.

Esta secuencia es una propuesta de operación; no se ejecutó durante la elaboración del informe. La reversión requiere restauración compatible de código, esquema y archivos cuando existan cambios de datos. Una copia del código sin respaldo de la información persistente no constituye un plan completo de recuperación.

### 19.4 Entrega al usuario

La entrega debería incluir instrucciones de acceso, perfiles, flujos frecuentes, límites de predicción y mensajería, responsables de soporte y procedimiento de recuperación. La capacitación puede realizarse mediante un caso ficticio de inicio a fin. El acta de aceptación debe indicar versión, fecha, participantes, alcance y observaciones reales; no se incorpora una firma o aprobación supuesta en este informe.

## 20 Conclusiones

El sistema Oftalvista presenta una implementación que reúne procesos administrativos, clínicos y operativos en una arquitectura Django con plantillas, Tailwind y PostgreSQL, complementada por Evolution API. Esta integración permite organizar el reporte alrededor de flujos completos y evidencias identificables en el código.

La adaptación individual de prácticas de Scrum ofrece una estructura útil para ordenar prioridades, descomponer historias y revisar incrementos. El autor asumió diseño y programación con asistencia de Codex; la responsabilidad sobre las decisiones y la integración permanece en la persona que desarrolla el proyecto. La concentración de funciones requiere criterios explícitos de aceptación y una revisión externa antes del uso formal.

La reconstrucción en cinco sprints muestra dependencias y una carga de cierre elevada que debe ajustarse con capacidad real. Los puntos y el cronograma sirven como planificación académica, mientras que la aceptación y el lanzamiento necesitan evidencia de ejecución y conformidad. El código inspeccionado sustenta las descripciones técnicas, sin demostrar por sí solo mejora de tiempos, eficacia predictiva ni aprobación clínica.

La revisión también confirma la importancia de mantener la documentación alineada con los cambios: la integración principal de inasistencia difiere de la descrita en documentos anteriores. Conservar esta distinción, junto con la separación entre aceptación de mensajes y entrega efectiva, mejora la precisión del reporte y de futuras decisiones de operación.

## 21 Referencias

[1] Schwaber, K. y Sutherland, J. (2020). *La Guía Scrum*. Versión en español latinoamericano. https://scrumguides.org/docs/scrumguide/v2020/2020-Scrum-Guide-Spanish-Latin-South-American.pdf. Consulta: 17 de octubre de 2026. Se utiliza como fundamento del marco; los puntos, MoSCoW y el cronograma corresponden a decisiones de planificación del informe.

[2] Código fuente de Oftalvista. Archivos `clinic/models.py`, `clinic/forms.py`, `clinic/views.py`, `clinic/clinical_forms.py`, `clinic/clinical_workflow.py`, `clinic/clinical_documents.py`, `clinic/ml.py`, `clinic/importers.py`, `clinic/reminders.py`, `clinic/booking_bot.py`, `clinic/technical_access.py`, `clinic/management/commands/run_reminders.py` y `config/urls.py`. Revisión de la copia de trabajo: 17 de octubre de 2026.

[3] Pruebas del proyecto. `clinic/tests.py`, `clinic/test_clinical_workflow.py`, `clinic/test_agenda_ux.py` y archivos de pruebas de selección, opciones profesionales y catálogo de medicamentos. Inspección documental de escenarios; sin ejecución durante la elaboración de este reporte.

[4] Documentación del proyecto. `.codex/README.md`, `.codex/ARCHITECTURE.md`, `.codex/FLOWS.md`, `.codex/DESIGN.md`, `.codex/OPERATIONS.md` y `.codex/SECURITY.md`. Consultada como contexto y contrastada con el código vigente. Las descripciones anteriores del modelo no se adoptan como estado actual.

[5] Configuración de distribución del proyecto. `compose.yaml`, `Dockerfile`, `README.md` y archivos de instalación. La configuración se utiliza como evidencia del diseño de despliegue, sin afirmar que los servicios estén operativos en este momento.

## 22 Anexos y evidencias del código

### Anexo A Matriz de trazabilidad

**Tabla 18. Matriz de trazabilidad de historias y código**

| Historias | Sprint | Evidencia principal | Figura |
| --- | ---: | --- | --- |
| HU01 | 1 | Rutas, sesión y permisos en vistas | Sin figura específica |
| HU02 | 1 | Patient.clean y PatientForm | 1 |
| HU03 | 1 | Appointment.Meta y prueba de colisión | 2 y 8 |
| HU04 | 1 | dashboard, appointments y plantillas | Sin figura específica |
| HU05 y HU06 | 2 | save_entry e instantáneas clínicas | 3 |
| HU07 | 2 | ClinicalDocument y generador PDF | Sin figura específica |
| HU09 y HU10 | 3 | predict, importers y vistas | 4 |
| HU11 | 4 | reminder_display y worker | 5 |
| HU12 | 4 | process_message y webhook | 6 |
| HU08 | 5 | Imágenes, anotaciones y pruebas | Sin figura específica |
| HU13 y HU14 | 5 | PrintJob, RevenueEntry y vistas | Sin figura específica |
| HU15 | Transversal y cierre en 5 | ActivityLog y log_activity | Sin figura específica |
| HU16 | 5 | technical_access_required | 7 |
| HU17 | Transversal y cierre en 5 | Suite de pruebas; ejemplo de colisión | 8 |
| HU18 | 5 | Compose y documentación operativa | Sin figura específica |

### Anexo B Figuras del código fuente

Las imágenes siguientes son reproducciones documentales de fragmentos reales del código, con números de línea de la copia inspeccionada. No son capturas de una sesión del editor ni evidencias de ejecución. Las líneas extensas pueden continuar en la siguiente línea visual, señaladas con el signo >. No se cambia el contenido del archivo original.

#### Figura 1 Validación de la identidad y edad del paciente

![Figura 1. Validación de la identidad y edad del paciente](figuras/figura_01.png)

**Fuente:** `clinic/models.py`, símbolo `Patient.clean`, líneas 33 a 45.

El método comprueba duplicación de DNI en registros nuevos o modificados, fecha de nacimiento y rango de edad. El formulario administrativo complementa estas reglas y exige DNI. Evidencia vinculada con HU02 y el Sprint 1.

#### Figura 2 Restricción de una cita programada por horario

![Figura 2. Restricción de una cita programada por horario](figuras/figura_02.png)

**Fuente:** `clinic/models.py`, símbolo `Appointment.Meta`, líneas 89 a 92.

La restricción única parcial se aplica al estado scheduled. La base refuerza así la disponibilidad del horario, incluso si dos solicitudes intentan reservarlo casi al mismo tiempo. Evidencia vinculada con HU03 y el Sprint 1.

#### Figura 3 Guardado transaccional de una atención clínica

![Figura 3. Guardado transaccional de una atención clínica](figuras/figura_03.png)

**Fuente:** `clinic/clinical_workflow.py`, símbolo `save_entry`, líneas 32 a 57.

La transacción agrupa atención, instantáneas, diagnósticos y medicamentos. Una consulta vinculada puede actualizar la cita a atendida y registrar auditoría. La validación del formulario y formset se realiza antes de este servicio. Evidencia vinculada con HU05 y HU06, Sprint 2.

#### Figura 4 Predicción administrativa con el artefacto local

![Figura 4. Predicción administrativa con el artefacto local](figuras/figura_04.png)

**Fuente:** `clinic/ml.py`, símbolo `predict`, líneas 106 a 131.

El método valida la entrada, carga el artefacto principal local, comprueba las columnas declaradas y utiliza predict_proba. Clasifica con umbrales de 30 % y 60 %. La captura no demuestra exactitud ni procedencia del artefacto. Evidencia vinculada con HU09, Sprint 3.

#### Figura 5 Estados visibles de los recordatorios

![Figura 5. Estados visibles de los recordatorios](figuras/figura_05.png)

**Fuente:** `clinic/reminders.py`, símbolo `reminder_display`, líneas 17 a 48.

La función establece el mensaje visible según los campos de seguimiento, elegibilidad y ventana temporal. El estado aceptado aclara expresamente que la entrega al teléfono no está confirmada. Evidencia vinculada con HU11, Sprint 4.

#### Figura 6 Procesamiento de mensajes y control de duplicados

![Figura 6. Procesamiento de mensajes y control de duplicados](figuras/figura_06.png)

**Fuente:** `clinic/booking_bot.py`, símbolo `process_message`, líneas 204 a 219.

El método usa una transacción y bloqueo de conversación, comprueba message_id y delega la conversación al flujo. La autenticación y filtrado del webhook ocurren antes de esta función. Evidencia vinculada con HU12, Sprint 4.

#### Figura 7 Control adicional del acceso técnico

![Figura 7. Control adicional del acceso técnico](figuras/figura_07.png)

**Fuente:** `clinic/technical_access.py`, símbolo `technical_access_required`, líneas 58 a 74.

El decorador exige autenticación, permiso y desbloqueo técnico vigente. Redirige al acceso adicional cuando falta. Los parámetros de caducidad y bloqueo se definen en el mismo módulo. Evidencia vinculada con HU16, Sprint 5.

#### Figura 8 Prueba de un horario ocupado después de validar

![Figura 8. Prueba de un horario ocupado después de validar](figuras/figura_08.png)

**Fuente:** `clinic/test_agenda_ux.py`, símbolo `AgendaExperienceTests.test_slot_taken_after_validation_shows_error_without_duplicate`, líneas 63 a 77.

La prueba introduce una reserva después de validar el formulario y comprueba que la respuesta informa el conflicto, conserva el motivo y deja una sola cita. La imagen muestra el código de la prueba, sin acreditar que se haya ejecutado en esta elaboración. Evidencia vinculada con HU03 y HU17.


### Anexo C Control documental y personalización

El autor debe completar los campos de carátula y adecuar tipografía, márgenes y numeración al formato de su institución. Si dispone de fechas, estimaciones o actas reales, debe sustituir los supuestos de planificación y mantener su evidencia. El cronograma de diez semanas y los 131 puntos no deben presentarse como mediciones históricas.

La evidencia se limita a lectura de archivos de código, configuración no secreta y documentación. No se modificaron los archivos del software para elaborar el reporte, no se consultó la base de pacientes, no se cargó el artefacto predictivo y no se ejecutaron envíos de WhatsApp. Los archivos nuevos corresponden únicamente al informe y sus figuras.

En la carpeta del reporte, `evidencias.json` conserva archivo, símbolo, líneas y huella SHA-256 de los archivos utilizados en las figuras. Esta huella permite identificar la fuente inspeccionada; no certifica el comportamiento ni la aceptación del sistema.

### Anexo D Posibles capturas funcionales para la sustentación

Si el formato académico exige pantallas además de código, pueden añadirse capturas de acceso, selección de paciente, agenda, atención, documento PDF, resultado predictivo y cola de impresión. Deben obtenerse con datos ficticios y cuentas de prueba, ocultando QR, claves y referencias reales. Estas capturas funcionales no se incluyen ni se simulan en este reporte.
