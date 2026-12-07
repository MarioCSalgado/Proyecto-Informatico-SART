# Pauta de la prueba de uso con personas del área de salud (TC-10)

Instrumento para evaluar si SART es útil, si se entiende y si es fácil de usar, con jefaturas de urgencia y
subdirección asistencial. Cubre el caso de prueba TC-10 (prueba de uso con 3 a 5 personas, sección 11 del
informe), el requisito no funcional RNF-U-2 (al menos el 80 % de los participantes completa la tarea principal
sin ayuda y en 4 clics o menos) y la restricción de usabilidad de la sección 2.6. Las tareas recorren RF-7
(consultar el estado de alerta) y RF-15 (confirmar la lectura de una alerta).

La hoja para anotar durante cada sesión está en [`ficha_registro.md`](ficha_registro.md); la misma ficha, para
pasarla al computador, en [`ficha_registro.csv`](ficha_registro.csv).

## 1. Perfil de participantes

| | Jefatura de urgencia | Subdirección asistencial |
|---|---|---|
| Quién | Jefa o jefe de turno o de servicio de un SAPU, SAR u hospital del Gran Concepción, o alguien que haya cumplido ese rol en los últimos 2 años | Subdirectora o subdirector asistencial, o quien coordine varios centros de urgencia de un Servicio de Salud |
| Cuántas personas | 3 o 4 | 1 o 2 |
| Rol en SART | `jefatura` (ve solo su centro) | `subdirector` (ve toda la red) |

Total: entre 3 y 5 personas, como pide TC-10. Con ese tamaño, el 80 % de RNF-U-2 se cumple con 3 de 3, 4 de 4
o 4 de 5.

Criterios de inclusión:
- Trabaja o trabajó en urgencia, o coordina centros de urgencia.
- Usa un teléfono o un computador en su trabajo; no se exige experiencia con sistemas de análisis de datos (la
  restricción de usabilidad supone alfabetización digital media).

Criterios de exclusión:
- Integrantes del equipo SART, docentes del ramo o personas que ya vieron la aplicación en una demostración.
- Personas que no acepten el consentimiento.

Si no se consiguen personas en ejercicio, se puede reemplazar hasta 2 participantes por estudiantes de último año
de Enfermería o Medicina con práctica en urgencia. Ese reemplazo se anota en la ficha y en el informe, porque
debilita la evidencia.

## 2. Consentimiento (sección 5.3 del informe)

Antes de empezar se lee este texto y se pide un «sí» verbal o firmado:

> Esta actividad es parte de un proyecto académico de la Universidad de Concepción. Vamos a pedirle que haga
> algunas tareas en una aplicación de prueba y que nos diga qué piensa. Evaluamos la aplicación, no a usted.
> Los datos de la aplicación son públicos o de prueba: no hay datos de pacientes. Anotaremos si completa cada
> tarea, el tiempo, los clics y sus comentarios. No anotaremos su nombre: usaremos un código (P1, P2…). Puede
> detenerse cuando quiera, sin explicar por qué. ¿Acepta participar?

No se graba audio ni video. Si el equipo quisiera grabar la pantalla, se pide un consentimiento aparte y la
grabación no muestra la cara ni el nombre de la persona.

## 3. Preparación del escenario

La sesión usa una copia local de SART con datos públicos o de prueba, nunca el sistema en operación.

Antes de cada sesión:
1. Levantar SART con Docker (`docker compose up -d --build`) o con la demostración de la entrega.
2. Dejar el escenario así:
   - Al menos **un centro en ALERTA** y otro en «atención». Si la demostración no trae alertas, usar una fecha
     de invierno con datos reales o agregar una alerta de ejemplo.
   - La cuenta de jefatura asignada al centro en ALERTA, con su **notificación sin confirmar** en la bandeja de
     Mailpit (http://localhost:8025).
   - La cuenta de subdirección con todos los centros a la vista.
3. Tener dos dispositivos: un teléfono de unos 360 px de ancho y un computador. RNF-U-3 pide que funcione en
   los dos; se alterna entre participantes (P1 teléfono, P2 computador, etc.).
4. Iniciar sesión antes de que llegue la persona y dejar la aplicación en la **pantalla de inicio de sesión**,
   con el usuario y la clave escritos en un papel aparte.
5. Imprimir una ficha de registro por participante y tener un cronómetro.

Roles del equipo en la sesión: una persona modera (lee las tareas y no ayuda) y otra anota en la ficha.

## 4. Guion de la sesión (unos 30 minutos)

1. **Bienvenida y consentimiento** (3 min).
2. **Preguntas de contexto** (3 min), anotadas en la ficha:
   - ¿Cuál es su cargo y en qué tipo de centro trabaja?
   - ¿Cómo sabe hoy que se viene una semana con más consultas respiratorias?
   - ¿Con cuánta anticipación arma los turnos?
3. **Tareas** (15 min), sección 5. Se le pide que piense en voz alta. La moderadora no explica la pantalla. Si
   la persona se bloquea 30 segundos o pide ayuda, se da la ayuda mínima y se anota.
4. **Preguntas de comprensión y utilidad** (6 min), sección 6.
5. **Cuestionario de facilidad de uso** (3 min), sección 7.
6. **Cierre** (1 min): agradecer y preguntar si quiere agregar algo.

## 5. Tareas según el rol

Cada tarea se lee tal como está escrita. Los clics se cuentan desde la pantalla indicada como inicio; escribir el
usuario y la clave no cuenta como clic, pero presionar «Ingresar» sí.

### Jefatura de urgencia

| Tarea | Lo que se le lee | Inicio | Se completa cuando | Máximo |
|---|---|---|---|---|
| J1 · Consultar el pronóstico (**tarea principal**) | «Es lunes en la mañana. Entre a SART y dígame cuántas consultas respiratorias se esperan esta semana en su centro y en qué nivel está.» | Inicio de sesión | Dice el número del pronóstico y el nivel que muestra la pantalla | 4 clics, 2 min |
| J2 · Interpretar la alerta | «Según lo que ve, ¿qué significa ese nivel para su centro esta semana? ¿Cuántos profesionales sugiere el sistema para la hora punta?» | Pantalla de su centro | Explica que se espera más demanda que lo habitual (o lo equivalente al nivel) y lee la dotación sugerida | 3 min |
| J3 · Confirmar la lectura | «Le llegó un correo de SART con una alerta. Ábralo y deje registrado que lo leyó.» | Bandeja de Mailpit | Presiona «Confirmar lectura» y ve el mensaje de lectura confirmada | 4 clics, 2 min |

### Subdirección asistencial

| Tarea | Lo que se le lee | Inicio | Se completa cuando | Máximo |
|---|---|---|---|---|
| S1 · Consultar el estado de la red (**tarea principal**) | «Entre a SART y dígame qué centros de la red están en alerta esta semana.» | Inicio de sesión | Nombra los centros en ALERTA que muestra la pantalla | 4 clics, 2 min |
| S2 · Interpretar la alerta de un centro | «Abra el centro que está en alerta. ¿Qué cree que pasará ahí esta semana y qué tan seguro está el sistema?» | Red de centros | Abre el detalle y explica el pronóstico y su rango | 3 min |
| S3 · Revisar el seguimiento | «¿Sabe si la jefatura de ese centro ya leyó la alerta? Búsquelo en SART.» | Detalle del centro o red | Encuentra el estado de confirmación (red de centros o historial de alertas) | 4 clics, 2 min |

La tarea principal de RNF-U-2 es **J1** para jefatura y **S1** para subdirección.

## 6. Preguntas de comprensión y utilidad

Se hacen después de las tareas, sin volver a mostrar la pantalla salvo que se indique. La respuesta esperada
está en la rúbrica (sección 8).

Comprensión:
- C1. ¿Qué diferencia hay entre «atención» y «ALERTA»?
- C2. El pronóstico mostraba un número y un rango. ¿Qué quiere decir el rango?
- C3. ¿Qué pasa si nadie presiona «Confirmar lectura»?
- C4. (Mostrando la pantalla de su centro) ¿De qué fecha son los datos con que se hizo este pronóstico?
- C5. ¿El número de profesionales que sugiere SART es una orden o una sugerencia?

Utilidad (escala de 1 a 5, donde 1 es «nada» y 5 es «mucho»):
- U1. ¿Qué tan útil le sería este pronóstico para armar los turnos de la semana?
- U2. ¿Qué tan útil le sería recibir el correo de alerta?
- U3. ¿Qué tan útil le sería el boletín semanal?
- U4. ¿Confiaría en el nivel que muestra el sistema para pedir refuerzos?

Preguntas abiertas:
- A1. ¿Qué fue lo más confuso?
- A2. ¿Qué información le faltó para tomar una decisión?
- A3. ¿A qué hora del lunes necesitaría tener el pronóstico?
- A4. ¿Cuánto dura en promedio la atención de una consulta respiratoria en su centro? ¿A qué hora del día hay
  más consultas?

A3 y A4 sirven además para contrastar supuestos que siguen sin validar (pendientes #13 y #40 de
`docs/pendientes_informe.md`): boletín antes de las 08:00 (RNF-D-3), 15 minutos por atención y factor de hora
punta de 1,6 (RF-6).

## 7. Cuestionario de facilidad de uso (escala SUS)

Escala de usabilidad de sistemas (System Usability Scale), en español. Cada afirmación se responde de 1
(«totalmente en desacuerdo») a 5 («totalmente de acuerdo»):

1. Creo que me gustaría usar este sistema con frecuencia.
2. Encontré el sistema innecesariamente complejo.
3. Pensé que el sistema era fácil de usar.
4. Creo que necesitaría el apoyo de una persona técnica para poder usar este sistema.
5. Encontré que las distintas funciones del sistema estaban bien integradas.
6. Pensé que había demasiada inconsistencia en este sistema.
7. Imagino que la mayoría de las personas aprendería a usar este sistema muy rápido.
8. Encontré el sistema muy engorroso de usar.
9. Me sentí muy seguro o segura usando el sistema.
10. Necesité aprender muchas cosas antes de poder usar este sistema.

## 8. Rúbrica

### 8.1 Resultado de cada tarea

| Puntaje | Nombre | Criterio |
|---|---|---|
| 2 | Éxito | Completa la tarea sin ayuda y dentro del máximo de clics y de tiempo |
| 1 | Éxito con dificultad | La completa, pero necesitó una ayuda mínima, o se pasó del máximo de clics o de tiempo |
| 0 | Fracaso | No la completa, necesitó más de una ayuda, o dio una respuesta equivocada (por ejemplo, otro nivel u otro número) |

Una ayuda mínima es repetir la tarea o decir «mire la parte de arriba de la pantalla». Mostrar dónde presionar
cuenta como más de una ayuda.

**Veredicto de TC-10 y RNF-U-2:** se cumple si al menos el 80 % de las personas obtiene 2 en su tarea principal
(J1 o S1): 3 de 3, 4 de 4 o 4 de 5. Si no se cumple, se anotan las causas observadas y la pantalla donde
ocurrieron.

### 8.2 Respuestas de comprensión

| Puntaje | Criterio |
|---|---|
| 2 | Correcta: contiene la idea esperada, con palabras propias |
| 1 | Parcial: contiene parte de la idea o la mezcla con un error menor |
| 0 | Incorrecta o «no sé» |

Respuestas esperadas:

| Pregunta | Idea esperada para puntaje 2 |
|---|---|
| C1 | «Atención» es más demanda que lo habitual del propio centro; «ALERTA» es bastante más, sobre su máximo habitual (percentil 90), y es la que manda correo |
| C2 | Entre esos valores es probable que quede el número real de consultas; el número central es lo más probable |
| C3 | Se reenvía la alerta a las 24 horas y se avisa a la subdirección a las 48 horas |
| C4 | Lee la fecha de corte o la semana de datos que muestra la pantalla |
| C5 | Es una sugerencia o estimación; la decisión es de la jefatura |

Un resultado de comprensión aceptable es un promedio de al menos 1,5 por pregunta. Si una misma pregunta tiene
puntaje 0 en dos o más personas, se revisa el texto de esa pantalla.

### 8.3 Utilidad

Se informa la mediana y el rango de U1 a U4. Se considera útil si la mediana de U1 y U2 es 4 o más. Las
respuestas abiertas se agrupan por tema (por ejemplo, «falta información», «confusión con el rango») y se cuenta
cuántas personas mencionaron cada uno.

### 8.4 Facilidad de uso (SUS)

Puntaje de cada persona: en las afirmaciones impares se resta 1 a la respuesta; en las pares se resta la
respuesta a 5; se suman los 10 resultados y se multiplica por 2,5. Queda un puntaje entre 0 y 100.

| Puntaje SUS | Lectura |
|---|---|
| 80 o más | Muy buena facilidad de uso |
| Entre 68 y 79 | Aceptable (68 es el promedio de referencia de la escala) |
| Entre 51 y 67 | Marginal: hay problemas que corregir |
| 50 o menos | Inaceptable |

### 8.5 Errores y ayudas

Cada error se clasifica por gravedad:

| Gravedad | Criterio |
|---|---|
| Crítico | Lleva a una conclusión equivocada sobre el nivel o el pronóstico, o impide terminar la tarea |
| Mayor | Demora la tarea más de 30 segundos o obliga a volver atrás |
| Menor | La persona lo nota y lo corrige sola |

Todo error crítico se registra como defecto para corregir antes de la entrega, aunque TC-10 se cumpla.

## 9. Evidencia existente de la validación inicial de concepto y requisitos

| Qué | Dónde está | Estado |
|---|---|---|
| Restricción de usabilidad: alfabetización digital media, sin capacitación, tarea principal en 4 clics por el 80 % | Informe, sección 2.6 (`docs/especificacion/02_restricciones_y_ciencias.md`) | Definida; esta prueba la verifica |
| Perfiles de usuario y roles (jefatura, subdirección, administración) | Informe, sección 2.4 (citada en la matriz de `docs/especificacion/11_trazabilidad.md`) | Definidos; la sección 2.4 no está exportada al repositorio |
| Evidencias EV-1, EV-2 y EV-3 que respaldan RF-1 a RF-4, RF-6 y RF-12 | Citadas en la matriz de trazabilidad; el detalle está en el informe | No están en el repositorio: hay que adjuntarlas desde el informe |
| Pauta de entrevistas (Anexo A, preguntas 1, 5 y 7) | Informe, Anexo A (citado en RNF-D-3, RF-6 y CI-2) | No hay en el repositorio ninguna respuesta registrada |
| Supuestos que esperan validación en entrevistas: 15 min por atención, factor 1,6, horas por tipo de centro, boletín antes de las 08:00 | `docs/pendientes_informe.md` #13 y #40; `dotacion.supuestos_validados: false` en `config/parametros.yaml` | Sin validar; la web los muestra «por validar» |
| Matriz de decisión que eligió el panel web (ALT-2) | Informe, sección 8 (citada en RF-7) | Decisión de diseño, no validación con usuarios |

Conclusión: en el repositorio no hay registro de entrevistas ni de pruebas con usuarios. La validación inicial
del concepto descansa en las evidencias EV-1 a EV-3 y en el Anexo A del informe, que el equipo debe adjuntar o
resumir. Esta prueba de uso es la primera evidencia con personas del perfil y aprovecha las preguntas A3 y A4
para cerrar los supuestos del Anexo A.

## 10. Cómo informar los resultados

Para el informe y `docs/estado_tc.md`:
1. Tabla por participante (código, rol, dispositivo) con el puntaje de cada tarea, clics y tiempo de la tarea
   principal.
2. Veredicto de TC-10 y RNF-U-2 (sección 8.1).
3. Promedio de comprensión por pregunta, mediana de utilidad y puntaje SUS promedio.
4. Lista de errores críticos y mayores, con la pantalla y la corrección propuesta.
5. Respuestas a A3 y A4, para actualizar los supuestos de dotación y el horario del boletín.
6. Limitaciones: tamaño de la muestra, reemplazos de participantes y datos de prueba.
