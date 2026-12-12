# Avance del código

## RF-1 / RF-4 · MP2,5 de SINCA vía WAQI cuando SINCA bloquea la nube (12/12/2026)

Rama `feat/mp25-waqi`. SINCA responde 403 a cualquier IP de servidor (Azure, GitHub Actions y ~40 servidores
probados), así que desde Azure no llegaba el MP2,5 de RF-4. La API del World Air Quality Index Project republica las
mismas mediciones de las 6 estaciones; la tarea `mp25_waqi` del planificador (cada 30 min) guarda el promedio del día
(lectura de medianoche, AQI → µg/m³, validado contra SINCA en ± 0,5 µg/m³) sin pisar datos de SINCA. Necesita
`WAQI_TOKEN`. Cita a WAQI en el pie y en la escala de MP2,5. Detalle y condiciones: pendientes #74.

Complemento (rama `feat/sinca-desde-pc`): `herramientas/sinca_desde_pc.py` corre a diario en un PC con conexión de
hogar (Programador de tareas), baja 60 días de SINCA y los carga en el servidor por SSH
(`python -m sart.tareas.sinca_desde_pc`). El dato oficial de SINCA reemplaza al de WAQI.

## RNF-P-1 / RNF-S-3 · Despliegue en Azure, ingesta con menos memoria y ajustes de RF-7/RF-10 (12/12/2026)

Rama `feat/despliegue-azure`.

- **Despliegue (`despliegue/`):** `instalar_vm.sh` instala Docker y Caddy en una VM Ubuntu 24.04, clona `main` en
  `/opt/sart`, genera el `.env` de producción y levanta todo; `Caddyfile` da HTTPS en
  https://sart.chilecentral.cloudapp.azure.com; `actualizar.sh` (cron cada 5 min) reconstruye solo si `main`
  cambió y, si la construcción falla, reintenta sin dejar de servir. Datos reales cargados a mano la primera vez.
  SINCA responde 403 desde Azure (pendientes #73).
- **Ingesta (RNF-P-2):** `cargar_consultas` leía las 25 columnas del parquet del DEIS (3,8 M filas, 1,6 GB en
  memoria) y el planificador, con 2 GB, se quedaba sin memoria. Ahora lee solo las 10 que usa la normalización
  (362 MB); misma carga (prueba `test_rf1_real_lee_solo_las_columnas_que_usa` y regresión con el archivo real).
- **RF-7 paso 3 desde el mapa:** la ficha de cada punto trae «Ver detalle del centro» (`/red/<código>`, solo
  administrador y subdirector, como la red). Donde los puntos se tapan al zoom actual (menos de 22 px, p. ej.
  Concepción), el clic abre una ficha con todos los centros de ese lugar, su nivel y su enlace.
- **RF-10 / RF-9:** en Historial de alertas, una cuenta con un solo centro visible lo ve fijo, sin «Todos los
  centros visibles» (la API ya filtraba).

## RNF-U-1 / RNF-U-2 · Interfaz en celular y pantallas intermedias (10/12/2026)

Rama `fix/interfaz-movil`. Correcciones revisadas en el navegador a 320, 375, 425, 768, 1024 y 1440 px, sin
desborde de página en ningún ancho:

- **Red de centros y Usuarios:** bajo 600 px cada fila es una tarjeta con el nombre de cada columna
  (`tabla--tarjetas`); Pronóstico, Nivel, Estado y Acción quedan a la vista sin desplazar.
- **Menú:** en celular las secciones se reparten en columnas iguales; «Administración» ya no queda oculta.
- **Encabezado:** cerca de 1024 px «Cerrar sesión» se salía de la pantalla; ahora se ocultan nombre y rol
  bajo 1280 px y las secciones bajan a una segunda fila bajo 1100 px.
- **Gráfico de Mi centro:** la primera semana ya no se monta sobre el «0» del eje.
- **Mapa:** la instrucción cambia según el dispositivo («Pasa el cursor…» o «Toca un punto…»); al tocar un
  punto se abre la ficha del centro.

Web: lint sin errores, **86 pruebas aprobadas** y build correcto. La interacción táctil se probó con la
emulación de celular del navegador (clic sobre el punto), no en un teléfono real.

## RF-9 / RF-16 · Suspensión y reactivación de cuentas, #18 y #24 (06/12/2026)

Rama `feat/suspension-cuentas`. El administrador suspende y reactiva cuentas desde
**Administración → Usuarios** sin borrarlas: la cuenta suspendida conserva sus datos, no inicia sesión,
pierde la sesión abierta y no recibe alertas, boletines ni escalamientos; sus alertas sin confirmar se
escalan al Subdirector. Migración `0010` (`usuario.suspendida_en`). Decisiones en `pendientes_informe.md`
(#67 a #70); evidencia en [pruebas_integracion.md](pruebas_integracion.md): backend **754 aprobadas y
12 omitidas** con PostgreSQL 16, web **86 aprobadas**, y prueba manual con Mailpit. Falta trasladar el
texto al informe (RF-9, RF-16, RF-5, RF-8, RF-15, RB-2, RNF-S-1, §5.1, §5.3 y §11).

## RF-3 / RF-9 / RB-3 / RF-10 · Validación general #32/#36, fase 5 (01/12/2026)

Fase 4 validada por la usuaria y guardada en `cc0e895`. Fase 5 validada por la usuaria tras la comprobación visual satisfactoria del 01/12/2026.
[Evidencia, límites y pasos de demostración](validacion_umbrales_anuales.md).

Frontend completo: **81 pruebas aprobadas en 12 archivos**, ESLint, TypeScript y build correctos.
Advertencia no bloqueante del paquete principal mayor de 500 kB. Backend general: **615 aprobadas y
12 omitidas**, sin fallos, con PostgreSQL 16.16 aislado. Cobertura global **93 %** y dominio/tareas **92 %**
(mínimo 70 %). Las omisiones requieren datos reales (8), Mailpit (1) o el contenedor de restauración (3).
Los 98 casos de las fases 1, 3 y 4 y las cuatro pruebas de migraciones aprobaron sin omisiones, incluidas
concurrencia, transacciones, upgrade/downgrade y correspondencia del esquema con los modelos. Ruff y
`git diff --check` correctos. Advertencia existente de Starlette sobre su cliente de pruebas.

Nueva demo personal en `sart_demo_anual_7b77ffdf`, PostgreSQL 16.16, web `http://127.0.0.3:5175`, proxy
a backend `8002`. Inicio de sesión y rutas de T7/T8 verificados por HTTP. Ensayo independiente completo
aprobado en otra base nueva: corte, recuperación, no duplicación, manual antiguo y versiones de T8.
La simulación final también se ejecutó sobre la demo personal y su revisión visual fue satisfactoria. Los archivos,
credenciales y datos sintéticos se encuentran fuera del repositorio. No se cambiaron `.env`, el reloj
del equipo, Docker ni los servicios anteriores. El predictor de la demo es controlado; no valida el GLM.
No quedaron bases `sart_prueba_*`. El clúster aislado 55432 permanece activo para las dos bases nuevas
de demo/ensayo. No hay cambios de producción en fase 5. El ciclo 2026 quedó completado con un intento;
100001 pasó de 40/50 a 137,25/146,10 y ambos manuales conservaron 70/90. T8 conserva cuatro alertas.
TC-19 continúa parcial y falta trasladar las decisiones al informe y la especificación generada.

## RF-1 / RF-3 / RB-3 / T11 · Activación tras DEIS, fase 4 (01/12/2026)

La descarga diaria y `sart.catalogo cargar --consultas ...` registran la activación del año desde marzo,
en la misma confirmación que la corrida DEIS aceptada. Solo una corrida DEIS exitosa, terminada y con
registros admitidos permite ejecutar el ciclo, en una sesión independiente después del commit. Un corte
entre esa confirmación y el cálculo deja el año pendiente y la referencia a su corrida DEIS. El arranque
del planificador verifica esa evidencia confirmada y recupera el pendiente sin esperar otra ingesta.
También se reintenta tras una nueva ingesta válida. Se recuperan pendientes incluso en enero/febrero; no se
crean ciclos históricos sin activación ni se anticipa el año actual antes del mes configurado.

Si coinciden varios años pendientes, se evalúa una sola vez el ciclo activado más reciente, con los datos
y parámetros vigentes. Solo al completarlo se registran los anteriores como cubiertos por ese año, con
el mismo corte, cero versiones adicionales y auditoría explícita. El cierre es atómico: un fallo o la
ausencia de centros elegibles deja los pendientes abiertos; no se simulan recálculos históricos separados.

El cálculo ocurre antes de procesar SINCA y Open-Meteo. Sus fallos, incluida una configuración SINCA
incorrecta, no bloquean el ciclo DEIS. Si falla el cálculo, se informa por separado, sin convertir DEIS
en una fuente fallida ni impedir las demás descargas. El tipo y la etapa del error quedan en el ciclo y
la auditoría, sin copiar mensajes arbitrarios; la corrida de pronóstico registra el uso del umbral anterior.
Una falla en la confirmación de la corrida no puede
activar el ciclo ni anunciar la fuente como cargada correctamente.

T11 mantiene las mismas tareas, comandos y ejecución secuencial. Se valida que la ingesta no esté
programada después del pronóstico (si coinciden, la ingesta va primero). El proceso de ingesta incluye el
ciclo antes de terminar, por lo que el pronóstico posterior utiliza el umbral confirmado. Si el cálculo
falla, T11 conserva su política de continuar: el pronóstico usa el último umbral vigente. No se añadió una
tarea anual periódica ni recuperación general de horarios perdidos. Al iniciar se ejecuta únicamente la
recuperación de ciclos anuales ya activados; si falla, la programación normal continúa. `--mostrar` sigue
siendo de consulta. Una ingesta o recuperación lenta puede retrasar las tareas siguientes.

Pruebas en `backend/tests/test_rf3_activacion_deis.py`: fechas simuladas, carga real de archivos sintéticos,
transportes sin red, interrupciones antes/después del commit, cambio de año, pronóstico con umbral nuevo o
anterior, fallos ambientales y concurrencia sobre PostgreSQL temporal. Se conserva la fase 3 validada;
la fase 4 fue validada por la usuaria; esto no constituye validación con fuentes externas reales o cron de producción.

Verificación inicial del 01/12, previa a la revisión adicional: **604 pruebas backend aprobadas y 12
omitidas**, sin fallos. Los **26 casos nuevos
aprobaron: 24 con SQLite y 2 con PostgreSQL 16.16**, incluidos ingestas concurrentes y rechazo de corridas
sin confirmar. Cobertura de dominio/tareas **92 %** (mínimo exigido: 70 %), activación nueva **100 %**;
Ruff y `git diff --check` sin errores. Las omisiones requieren datos reales, Mailpit o el entorno Docker de
restauración; no corresponden a esta integración.

Revisión adicional de los cuatro escenarios: se reprodujo el cálculo doble de dos años pendientes y se
añadieron pruebas de recuperación sin ingesta, validación de su evidencia, cierre conjunto reversible y
diagnóstico del pronóstico. Tras `git fetch origin`, los nueve PR abiertos (#1, #26, #27, #30–#35) conservan
las migraciones 0001–0008 idénticas a `origin/main`, sin cambios de modelos: no hay colisión de revisión
con 0009 a sus commits consultados. Esto verifica el esquema, no una integración general de sus ramas.

Resultado de esta revisión: **166 pruebas relacionadas aprobadas y 1 omitida** por falta del dataset real
opcional, sin fallos. Incluye control anual, descarga, T11, pronóstico, T7, T8 y migraciones. El módulo de
fase 4 reúne ahora **37 casos aprobados: 32 SQLite y 5 PostgreSQL 16.16**. Se verificaron bloqueos con dos
ingestas concurrentes y un año anterior pendiente, reversión del cierre conjunto y reintento sin ingesta.
Ruff, `git diff --check` y la única cabeza Alembic 0009: correctos. No se modificaron la base habitual,
la demostración ni los PR consultados. La fase 4 fue validada y guardada posteriormente en `cc0e895`.

## RF-3 / RF-9 / RB-3 · Control persistente del ciclo anual, fase 3 (01/12/2026)

Servicio interno `procesar_ciclo_anual(sesion, anio, fecha=...)` y migración aditiva 0009 para
`ciclo_anual_umbrales`: un registro por año, pendiente/completado, intentos, último error, corte o evidencia
previa y resumen de omisiones. El año explícito permite recuperar un pendiente después de diciembre.
Antes del mes configurado no inicia ese ciclo. En esta fase el servicio quedó independiente;
su conexión con la ingesta y el planificador corresponde a la fase 4 descrita arriba.

El bloqueo del año serializa intentos concurrentes. Las consultas permanecen estables durante RB-4/RB-3;
los parámetros se leen después de obtener los bloqueos. Umbrales, marcas y cierre se confirman juntos.
Un fallo de procesamiento revierte cambios y guarda el intento pendiente. Una desconexión antes del commit
revierte todo el intento, incluido su contador: no deja un cierre falso y permite reintentar. No hay un estado
«en curso» persistente que requiera caducidad.
Se respetan todos los manuales y se conservan umbrales anteriores de centros sin historia suficiente, con
advertencias y omisiones registradas. Sin centros elegibles por historia no cierra el ciclo; con elegibles,
solo cierra tras procesarlos todos, incluidas las omisiones justificadas por origen manual.

En el primer intento, acreditar un recálculo anterior exige una corrida exitosa del año desde marzo,
su cantidad de centros, auditorías de sistema y versiones calculadas concordantes dentro de la corrida.
La ausencia de evidencia completa obliga a recalcular. El legado no guardaba el corte exacto: al acreditarlo
se conserva el identificador de evidencia y no se inventa una fecha de corte. Los nuevos recálculos
extraordinarios quedan identificados en auditoría y no acreditan ni cierran el ciclo anual. Tampoco lo hace
«Restablecer cálculo automático» de T7. Las versiones originales usadas por T8 permanecen intactas.

Pruebas en `backend/tests/test_rf3_ciclo_anual_umbrales.py` con SQLite en memoria y bases PostgreSQL 16
temporales, incluidos bloqueos, ajuste de parámetros durante la espera, fallo parcial, pérdida real de la
conexión y migración con datos previos. La fase 3 fue validada por la usuaria; la activación tras una ingesta válida del
DEIS corresponde exclusivamente a la fase 4. No se migraron la base habitual ni la demostración manual.

Verificación del 01/12: **578 pruebas backend aprobadas y 12 omitidas**, cobertura de dominio/tareas del
**92 %** y del servicio nuevo del **98 %**. Los **42 casos nuevos aprobaron: 17 con SQLite y 25 con PostgreSQL
16.16**, sin omisiones. Incluyen regresión del caso de parámetros leídos antes de esperar el bloqueo,
corregido leyendo los valores después de obtener los bloqueos. Las omisiones de la suite completa requieren
datos reales, SMTP con Mailpit o el contenedor de restauración; ninguna se debe a PostgreSQL no disponible.
Ruff y `git diff --check` sin errores. No se repitieron las verificaciones de frontend: su código no cambió
desde la fase 2 validada.

## RF-9 / RB-3 · Restablecer cálculo automático, fase 2 (01/12/2026)

La pestaña «Umbrales» de Administración ofrece «Restablecer cálculo automático» solo cuando el centro
seleccionado tiene un umbral manual. Reutiliza el motivo obligatorio del formulario y llama al endpoint de
la fase 1; no envía los valores del borrador manual. Actualiza los valores, origen y ventana desde la respuesta,
limpia el motivo y bloquea nuevas acciones mientras espera. Si falla, conserva los valores y el motivo;
el HTTP 409 muestra la explicación de falta de historia. El historial identifica la operación como
«Restablecimiento automático» con autor, motivo y valores anteriores/nuevos al abrir su pestaña.

Se conservan los estilos, la edición manual, los parámetros y las pestañas de T7. La ruta de Administración
sigue restringida a administradores y la API vuelve a comprobar el rol. No se implementó el ciclo anual (#36).
Pruebas de interfaz y navegación en `configuracionAdministracion.test.tsx` y `pantallas.test.tsx`.
La usuaria completó satisfactoriamente la comprobación visual en una demostración aislada con PostgreSQL
16.16 y datos sintéticos: edición manual, motivo obligatorio, restablecimiento, origen y valores actualizados,
auditoría y rechazo por historia insuficiente. No se modificó la base habitual.

Validación del 01/12: **81 pruebas frontend aprobadas** (8 nuevas, más ampliaciones del historial y permisos),
ESLint, TypeScript y build sin errores. El build avisa del paquete principal mayor de 500 kB; no bloquea la
compilación. Se restauró `node_modules` desde el lockfile porque faltaban dependencias del mapa, sin cambiar
`package.json` ni `package-lock.json`. La fase 2 quedó validada mediante pruebas automatizadas y revisión manual.

Comprobación manual en una base de pruebas: entrar como administradora, abrir Administración → Umbrales,
elegir un centro con umbral manual, escribir el motivo y pulsar «Restablecer cálculo automático». Verificar
los valores calculados y el registro en Historial. Sin historia suficiente, debe mostrarse el motivo del
rechazo y mantenerse el manual; sin motivo, no debe enviarse la solicitud.

## RF-9 / RB-3 · Restablecer cálculo automático, fase 1 (01/12/2026)

Backend disponible mediante `POST /administracion/umbrales/{codigo_deis}/restablecer-automatico`, solo para
administradores, con `{"motivo": "justificación"}` y sin otros campos. Devuelve el mismo contrato de umbral
por centro de T7 (200). Sin sesión: 401; rol no permitido: 403; centro inexistente: 404; sin umbral vigente
o sin datos válidos suficientes: 409; cuerpo inválido: 422. Repetir cuando ya es calculado devuelve el vigente
sin versiones ni auditorías adicionales.

Reutiliza RB-3 y los parámetros vigentes, con mínimo de 52 semanas. Conserva el manual anterior y confirma
marcas RB-4, reemplazo y auditoría en una transacción. La auditoría usa `recalculo_umbral`, compatible con T7,
con autor administrador, motivo, valores anteriores/nuevos, ventana y operación
`restablecer_calculo_automatico`. Los nuevos cálculos guardan la ventana propia de cada centro.
T8 conserva los umbrales originales y la siguiente corrida puede utilizar el reemplazo.

No se añadió interfaz, migración ni control del ciclo anual: pendientes de las fases siguientes (#32, #36).
Las pruebas nuevas están en `backend/tests/test_rf9_restablecer_umbrales.py`, con SMTP bloqueado y bases
aisladas. Los casos PostgreSQL reutilizan el fixture de T7, que verifica `sart_prueba_*` y `current_database()`
antes de migrar. Cubren persistencia y concurrencia con otro restablecimiento, edición manual y recálculo
extraordinario.

Verificación del 01/12: regresión backend con **523 aprobadas y 24 omitidas**, cobertura de dominio/tareas
del **92 %**. En esa ejecución no estaba disponible PostgreSQL; también se omitieron comprobaciones
opcionales que requieren datos reales, Mailpit o el contenedor de respaldos. El archivo nuevo obtuvo
**15 aprobadas con SQLite** y, en una ejecución posterior, **4 aprobadas con PostgreSQL 16.16**, sin omisiones
entre esos cuatro casos. Se validaron persistencia, idempotencia y las tres situaciones de concurrencia.

PostgreSQL se ejecutó con binarios portables en una carpeta temporal, solo en `127.0.0.1:55432`, con
credenciales nuevas y `DATABASE_URL` exclusiva del proceso de pruebas. Se verificaron versión, directorio y
conexión antes de migrar. El fixture eliminó las bases `sart_prueba_*` y la instancia temporal se detuvo al
terminar. No se modificaron la base habitual, el PostgreSQL 18 existente en 5432, `.env` ni Docker Compose.
Ruff y `git diff --check` sin errores.

Estado al **30 de noviembre de 2026**: integradas las tareas T1 a T12 del equipo y los PR #1, #26, #27 y #30 a #33; el 27/11, RF-4 en todas las comunas, la comparación con un modelo alternativo y TC-12 y TC-19 con datos reales (ver `docs/tareas_equipo.md`)
sobre la base del 14/11. Este documento
resume qué hay, qué falta y en qué orden seguir. El detalle de cada paso para el asistente de código está en
`PASOS.md`; las desviaciones de la especificación, en `docs/pendientes_informe.md`; los casos de prueba, en
`docs/estado_tc.md`.

## Qué funciona hoy

| Área | Qué hace | IDs | Dónde |
|---|---|---|---|
| Entorno | `docker compose up -d --build` levanta base, API, planificador, web (http://localhost:8080) y Mailpit, el correo de la entrega (http://localhost:8025), dentro de 2 vCPU y 3,96 GB; sin despliegue remoto (decisión del 29/11, #63); `docker compose up -d db` sigue sirviendo para desarrollar; la API lee el `.env` sola | RNF-P-1, RNF-P-2, TC-13 | `docker-compose.yml`, `backend/Dockerfile`, `web/Dockerfile`, `backend/sart/configuracion.py` |
| Planificador | Respaldo 04:30, ingesta 05:00, pronóstico lunes 06:00, alerta ambiental 07:00, boletín lunes 07:30 y seguimiento de RB-2 cada hora; cada tarea en su proceso; los horarios se leen del YAML en cada vuelta; con `HC_PING_URL`, avisa el inicio y el código de cada tarea a Healthchecks.io, que escribe al administrador si una falla o no corre (RF-1 E1, 12/12) | RNF-P-1, RNF-M-4, TC-13 | `python -m sart.planificador [--mostrar]`, `sart/dominio/planificador.py` (T11, pendientes #57, #72; manual de operación §17.6) |
| Parámetros | Todos los supuestos y umbrales en el YAML; el administrador ajusta solo las claves de `administracion.parametros_editables` y las corridas leen `parametros_vigentes(sesion)` | RNF-M-4, RF-9 | `config/parametros.yaml`, `sart/db/supuestos.py` (pendientes #31) |
| Cuentas | Alta solo con la aceptación de la finalidad, Argon2id, 3 roles, centros asignados, restablecer clave, suspender y reactivar sin borrar la cuenta (#67); todo queda en la auditoría | RF-16, RF-9, RNF-S-1, TC-16 | `python -m sart.cuentas …` |
| Sesión | JWT en cookie httpOnly, cierre de sesión, MFA con códigos TOTP para administradores (bloqueo tras 5 fallos) | RNF-S-1, RNF-S-2 | `sart/api/auth.py` |
| Base de datos | 17 tablas: las entidades de §5.1 y las de apoyo (semanas cargadas, umbrales con historia, ajustes de parámetros, corridas, auditoría, dotación sugerida), con 5 migraciones de Alembic | §5.1 | `sart/db/modelos.py`, `migraciones/` |
| Carga de datos | Catálogo de centros, zonas y estaciones; consultas del DEIS; MP2,5 de SINCA; clima y MP2,5 previsto de Open-Meteo, **desde archivos ya descargados** en `datos/` | RF-1, CI-3 | `python -m sart.catalogo cargar [--prueba]` |
| Corridas | Cada carga queda registrada (inicio, fin, estado, filas); aviso tras fallas seguidas de una fuente | RNF-M-3 | `sart/tareas/corridas.py` |
| Semanas | Semanas epidemiológicas del MINSAL y marca de la semana incompleta | RB-4, TC-01 | `sart/dominio/semanas.py`, `semana_completa.py` |
| Umbrales | p75 y p90 por centro con las últimas 156 semanas válidas, recálculo anual en marzo, respeta los ajustes manuales | RB-3 | `python -m sart.catalogo recalcular-umbrales` |
| Modelo | GLM quasi-Poisson con rezagos (opción C), intervalo de 90 % | RF-2, TC-03, TC-11 | `sart/dominio/modelo.py` |
| Regla de alerta | Normal, atención o ALERTA con el margen k | RF-3, TC-04, TC-17 | `sart/dominio/alerta_demanda.py` |
| MP2,5 | Clasificación en 5 niveles | RB-1, TC-05 | `sart/dominio/mp25.py` |
| Dotación | Erlang C y profesionales mínimos en hora punta | RF-6, TC-07 | `sart/dominio/dotacion.py` |
| Panel desde la base | Panel semanal armado con `consulta_semanal` y `medicion` (MP2,5 con respaldo, clima, rezagos); con `datos/prueba` coincide exacto con el del notebook | RF-2, CI-3, RB-5 | `sart/tareas/panel.py`, `sart/dominio/panel.py` |
| Corrida semanal | Marca RB-4, reentrena el GLM, guarda un pronóstico vigente por centro y semana con su nivel (umbral y k usados), la alerta si no es «normal» (salvo pronóstico desactualizado) y la dotación con sus supuestos; todo en `corrida` y la auditoría | RF-2, RF-3, RF-6, RNF-M-3, RNF-S-4 | `python -m sart.tareas semanal [--fecha AAAA-MM-DD \| --prueba]`, `sart/tareas/semanal.py` |
| Qué se notifica | Solo ALERTA, por centro y semana; repetir la corrida solo notifica si sube el nivel (#29) | RF-3, RF-5 | `sart/db/alertas.py` (`alertas_por_notificar`, para RF-5) |
| Respaldo | Respaldo diario, poda y restauración probada en 59 s | RNF-D-2, TC-14 | `python -m sart.respaldo …` |
| API | `GET /salud`, `POST /auth/sesion`, `GET /auth/yo`, `POST /auth/cerrar-sesion`, `GET /referencias`, `GET /centros/estado` y `GET /centros/{codigo}/estado` (la jefatura solo ve sus centros; un centro ajeno da 403 y queda en la auditoría), `/administracion/usuarios` (solo el administrador) y `/acuse/{token}` | RF-7, RNF-S-2, TC-09 | `sart/api/` · documentación en http://127.0.0.1:8000/docs |
| Web | Inicio de sesión (con el código MFA), encabezado por rol, permisos y rutas; Mi centro y Red de centros adaptables de 390 px a 1440 px; mapa Leaflet de la red con OpenStreetMap, nivel rotulado y estación asignada; el mapa usa las coordenadas y centros visibles que entrega RF-7, sin cantidad fija | RF-7, RF-12, TC-20, RNF-U-1, RNF-S-2 | `web/src/` |
| Estado de los centros | Mi centro con el pronóstico, su rango, el nivel, el gráfico de 12 semanas (o tabla), la dotación guardada y el MP2,5 de la zona (RB-5); Red de centros con conteos, filtros, mapa sincronizado con los filtros, tabla ordenada por nivel y calendario de calor; detalle de un centro en `/red/<código>`; avisos de datos antiguos y de pronóstico desactualizado | RF-7, RF-6, RF-12, RB-5, TC-20, RNF-U-1 | `web/src/pantallas/`, `web/src/componentes/MapaCentros.tsx`, `DetalleCentro.tsx`, `GraficoConsultas.tsx` |
| Administración de cuentas | Pestaña «Usuarios»: lista de cuentas, alta con el texto de la finalidad y su aceptación, centros de cada jefatura y baja; solo el administrador; todo en la auditoría sin nombre ni correo | RF-9, RF-16, TC-09, TC-16 | `sart/api/administracion.py`, `web/src/pantallas/UsuariosAdministracion.tsx` (T6, pendientes #51) |
| Acuse | Página `/acuse/<token>` con «Confirmar lectura» (abrir no registra nada; una sola vez; exige sesión y solo el destinatario) y el seguimiento de RB-2 con el correo de RF-5: reenvío a las 24 h, aviso al Subdirector a las 48 h y aviso al administrador de las fallidas | RF-15, RB-2, TC-06 | `sart/api/acuse.py`, `sart/dominio/acuse.py`, `web/src/pantallas/Acuse.tsx`, `python -m sart.tareas seguimiento` (T5, pendientes #50, #53, #54) |
| Boletín del LLM | Redactado por Claude Haiku 5.5 (`boletin.llm`, clave en `ANTHROPIC_API_KEY`) con solo cifras agregadas; revisión de cifras y niveles; si falta la clave o el LLM falla, sale la plantilla; envío por correo a cada jefatura (sus centros) y al Subdirector (la red), una vez por semana | RF-8, TC-18 | `sart/dominio/boletin.py`, `sart/tareas/redactor_llm.py`, `python -m sart.tareas boletin` (T12, pendientes #52, #55, #63) |
| Datos reales del DEIS | `cargar_consultas` acepta el archivo real (`EstablecimientoCodigo`, `NumTotal`…) sin sumar dos veces subtotales ni totales, y reparte en enteros las semanas que cruzan el año | RF-1, TC-02, #45 | `sart/dominio/ingesta_deis.py`, `sart/tareas/carga.py` (T1, pendientes #58) |
| Descarga diaria | DEIS, SINCA y Open-Meteo con copia cruda, reintentos, aviso tras fallas seguidas y último dato válido | RF-1, TC-02, RNF-M-3 | `python -m sart.tareas.descarga` (T2) |
| Alerta ambiental | Promedio diario pronosticado de MP2,5 de los próximos días por zona, clasificado con RB-1; «datos insuficientes» sin pronóstico; respaldo con SINCA si TC-12 no cumple (RNF-Q-4) | RF-4, TC-12 | `python -m sart.tareas ambiental`, `sart/tareas/ambiental.py` (T3) |
| Correo de alerta | Un correo por usuario con sus alertas y el enlace de acuse, con reintentos y sin duplicar al repetir la corrida | RF-5, TC-06 | `sart/tareas/notificaciones.py` (T4) |
| Umbrales y parámetros desde la web | Pestañas «Umbrales», «Parámetros» e «Historial» de Administración, con motivo obligatorio y auditoría | RF-9, RB-3, TC-17 | `sart/api/configuracion_administracion.py` (T7) |
| Historial de alertas | Alertas pasadas de los centros del usuario frente a lo observado, con filtros y estado del acuse | RF-10, TC-19 | `sart/api/alertas.py` (T8) |
| Exportación CSV | «Descargar CSV» (Mi centro) y «Exportar red CSV» (Red de centros), con los centros que cada rol ve | RF-11, TC-15 | `GET /exportar/centros.csv` (T9, pendientes #56) |
| Sistema de diseño | Colores, tipografía (Figtree + Noto Sans), formas y componentes de SART; tokens en `App.scss` y tema de MUI con los mismos valores; contrastes AA verificados; niveles con texto e ícono SVG | RNF-U-1 | `DESIGN.md`, `web/src/tema.ts` |

### Integración ambiental RF-4/RF-5 · primera etapa (27/11/2026)

El comando `python -m sart.tareas ambiental` entrega al envío de T4 las alertas que la propia corrida
evalúa, incluidas las ya guardadas. Conserva los destinatarios, estados y límites de intentos existentes.
`backend/tests/test_rf4_rf5_integracion.py` comprueba el recorrido con pronósticos y respaldo SINCA,
persistencia, repetición sin duplicados y recuperación de avisos pendientes, en SQLite en memoria y con
transportador simulado; SMTP real está bloqueado. La recuperación se limita a las alertas evaluadas:
no se definió una política de antigüedad ni se modificó la regla de aumento de nivel. La prueba de este
recorrido en PostgreSQL se completó en la tercera etapa y el envío SMTP local se comprobó con Mailpit
(ver abajo); sigue pendiente la revisión visual personal de la usuaria.
Esta etapa no acredita la sensibilidad real de TC-12 ni cierra TC-19 (TC-19 se cerró aparte con el invierno
2025 real, #62; TC-12 sigue sin ser evaluable, #61 y #65).
Verificación de esta etapa: 105 pruebas relacionadas aprobadas (11 nuevas), Ruff y `git diff --check`
sin errores. Se excluyó expresamente la prueba SMTP opcional de Mailpit para no enviar correos.

### Contenido del correo ambiental RF-4/RF-5 · segunda etapa (27/11/2026)

El correo distingue Open-Meteo (pronóstico ambiental) de SINCA (observación utilizada como respaldo,
no un pronóstico). Conserva zona, emisión, nivel, MP2,5, día objetivo u observado y enlace de acuse.
Añade texto controlado indicando que el aviso de SART no constituye una declaración oficial de episodio
crítico, sin copiar el mensaje libre de la alerta. También se aplica al recordatorio que reutiliza ese detalle.
Las pruebas comprueban ambos contenidos ambientales y que el cuerpo del correo de demanda conserve
sus cifras y formato: 67 pruebas relacionadas aprobadas (3 nuevas), con SQLite aislada y transportadores
simulados; Ruff y `git diff --check` sin errores. Se excluyó la prueba SMTP opcional de Mailpit.
Este avance no valida por completo RF-4/RF-5 ni la sensibilidad real de TC-12, ni cierra TC-19.

### Integración ambiental en PostgreSQL · tercera etapa (27/11/2026)

Se reutilizan los escenarios de generación/envío, repetición sin duplicados y recuperación de una alerta
guardada que la corrida vuelve a evaluar, tanto con pronóstico como con respaldo SINCA: seis casos sobre
PostgreSQL 16.16. Cada caso usa `crear_base_temporal`, verifica el nombre `sart_prueba_<identificador>` y
`current_database()` antes de migrar o insertar, y aplica Alembic a esa URL temporal. Se comprueban nivel,
zona, fechas, fuente, destinatarios, estado e intentos mediante conexiones nuevas después del comando.
SMTP está bloqueado y el envío utiliza el transportador simulado de T4. Las seis bases temporales se
eliminaron al terminar; no se escribió en `sart` ni en la base de demostración anterior.
Resultado: 6 casos PostgreSQL y 67 pruebas relacionadas de SQLite aprobados; Ruff y `git diff --check`
sin errores. No hubo cambios de producción. La preparación SMTP local quedó comprobada con Mailpit;
su revisión visual personal sigue pendiente. No se amplían el aumento de nivel ni la recuperación de
pendientes, ni se cierra la validación real de TC-12/TC-19.

### SMTP local con Mailpit y revisión técnica (27/11/2026)

Se preparó una base PostgreSQL nueva y aislada, distinta de `sart` y de la demo anterior, con datos
exclusivamente sintéticos de Concepción. El comando ambiental real envió cuatro correos por SMTP local
a Mailpit (1025; bandeja 8025): uno a jefatura y otro a subdirección para cada ejemplo.

| Ejemplo | Fecha del dato | MP2,5 | Nivel |
|---|---|---|---|
| SINCA, observación de respaldo | 26/11/2026 | 85 µg/m³ | Alerta |
| Open-Meteo, pronóstico | 28/11/2026 | 95 µg/m³ | Alerta |

Se verificaron por API de Mailpit el contenido, la fuente, la aclaración no oficial y el enlace de acuse.
Repetir cada comando inmediatamente después no creó correos ni notificaciones adicionales. Las cuatro
notificaciones quedaron enviadas con un intento y sin confirmar. El backend de esta demo (8002) y el
frontend (5175, proxy exclusivo a 8002) funcionan separados de los servicios anteriores; no se modificaron
`.env`, Compose ni `vite.config.ts`. Los lanzadores y parámetros temporales permanecen fuera del repositorio.

**La revisión visual y la confirmación personal de la usuaria siguen pendientes.** No se confirmó ningún
acuse durante la preparación. La historia que habilitó el ejemplo de pronóstico es sintética: no valida
la sensibilidad real de TC-12 ni el invierno 2025 de TC-19.

Límites de la integración revisada: solo recupera alertas reevaluadas por la corrida; no versiona aumentos
de nivel para la misma zona, fuente y día. Los intentos se consumen por notificación y no se reinician al
repetir el comando. Según el comportamiento actual de T4, un fallo SMTP se guarda como `fallida` y se informa
en el resumen, pero el comando devuelve 0: ese código por sí solo no acredita el envío. La idempotencia
se prueba en ejecuciones secuenciales; no se afirma entrega única ante caídas entre SMTP y el commit o
corridas simultáneas (riesgos de lectura, sin reproducción en esta revisión).

La revisión añadió 23 casos: fallo SMTP persistido y límite total de intentos (1 y 3), fallo transitorio,
recuperación tras corregir la URL del acuse, conservación de una fallida con intentos disponibles,
agrupamiento por destinatario de varias zonas y envío de todos los niveles ambientales no normales.
El archivo de integración reúne 42 casos, incluidos 10 sobre PostgreSQL temporal. No cambió producción.
Suite backend completa: **545 aprobadas, 0 fallos y 9 omitidas**, con **22 pruebas de integración PostgreSQL
aprobadas**. Ocho omisiones requieren datos reales ausentes y una es el SMTP opcional, no repetido porque
Mailpit ya se comprobó. Cobertura de dominio y tareas: **93,3 %** (mínimo 70 %); Ruff y `git diff --check`
sin errores. La ejecución bloqueó SMTP real y usó una base de control desechable además de las bases de
los fixtures; no quedaron bases `sart_prueba_*`. No se repitió la suite web: no hay cambios en `web`.

Tras `git fetch origin --prune`, `origin/main` sigue en `26ff32f` (ningún commit por integrar). Aparecieron
las ramas remotas `rf-4/cobertura-comunas` y `rf-4/tc12-evaluacion`, todavía fuera de main y sin PR abierto
asociado al revisar. La primera amplía los puntos Open-Meteo y ajusta la selección usada por TC-12; la
segunda revisa el período evaluable y documenta una propuesta de muestra mínima. No se incorporaron.
Coordinar su integración y repetir la regresión conjunta antes de declarar RF-4 validado en producción.

### Respaldo externo de la base de datos · RNF-D-2 / TC-14 (06/12/2026) 

Se implementó un mecanismo de respaldo externo utilizando Cloudflare R2, independiente del proveedor de PostgreSQL. Los respaldos se generan diariamente a las 04:30 (America/Santiago), se cifran mediante AES-256-GCM y se transfieren al almacenamiento remoto.

Durante la subida se comprueba que el tamaño del objeto remoto coincida con el archivo cifrado y que el metadato SHA-256 almacenado coincida con el hash calculado localmente. Esta comprobación del metadato no constituye una verificación independiente del contenido almacenado. Durante la descarga se calcula nuevamente el SHA-256 del archivo recibido y se compara con el metadato remoto. Además, AES-256-GCM permite verificar la autenticidad e integridad del contenido durante el descifrado.

Se configuró una política de conservación de 14 respaldos, tanto locales como remotos. También se implementaron avisos ante fallos del proceso.

La recuperación se probó en una base de datos aislada (`sart_restore_test`), utilizando un respaldo descargado desde R2. La prueba incluyó verificación, descifrado, restauración PostgreSQL y recarga de datos sintéticos.

**Resultado de la prueba:** 89,39 segundos de recuperación total:
- Descarga, verificación y descifrado: 1,72 s.
- Restauración PostgreSQL: 1,53 s.
- Recarga de datos sintéticos: 86,11 s.

La prueba se completó dentro del objetivo de dos horas. Este resultado corresponde al alcance probado y no representa todavía una recuperación integral de todos los servicios de producción.

La antigüedad del último respaldo remoto observado fue de 5 h 53 min, inferior al límite de 24 horas. El horario diario quedó configurado en 04:30; la observación realizada no constituye por sí sola una demostración de cumplimiento continuo del RPO.

### Cifras verificadas

- 17/11, todo integrado, con PostgreSQL y `datos/`: backend **507 pruebas pasan y 4 se saltan** (Mailpit y las
  tres opcionales de datos reales); cobertura de `sart/dominio` + `sart/tareas` **93 %** (RNF-M-1 pide ≥ 70 %);
  ruff 0 errores. Web: **73 pruebas** con Vitest, lint y build sin errores. Unos 6 minutos.
- Regresión del backtest 2024–2026 (04/12, panel regenerado con la señal viral corregida, idéntico al del
  sistema, datos al 08/11/2026; pendientes #58): WAPE 14,91 % (semana anterior 14,93 %); k = 0 → precisión 0,836
  y sensibilidad 0,480; k = 0,4 → 0,712 y 0,657; línea base «semana anterior» → 0,683 y 0,683; cobertura del
  intervalo 91,1 %. Sigue cumpliendo RNF-Q-1 a Q-3, con poco margen en la precisión. Con el panel viejo del
  notebook (27/10) eran 14,86 %, 0,847/0,476, 0,726/0,659 y 0,689/0,685.
- Docker: `docker compose build` desde cero en 89 s; `docker compose up` con `/api/salud` en «ok» (TC-13).
- TC-08 (28/11): 70 usuarios virtuales durante 300 s, con sesiones distintas, sobre `/auth/yo`, `/referencias`
  y `/centros/estado`: 3.230 solicitudes exitosas, 0 fallidas, 10,77 solicitudes/s y p95 global de 207 ms
  (70, 88 y 305 ms por ruta, respectivamente). Arnés: `herramientas/pruebas_carga_tc08.mjs`.
- El arnés TC-08 ahora tiene un escenario `vista-red`: cada usuario virtual solicita `/red`, vuelve a validar su
  sesión con `/api/auth/yo` y carga referencias y centros por `/api/referencias` y `/api/centros/estado`.
  Esto mide la vista que presenta los datos de la red, no el envío de boletines por correo (RF-8/TC-18).
  Ejecutar `.\herramientas\ejecutar_prueba_carga_tc08.ps1 -UsarCuentaDemo` con la aplicación local en
  `127.0.0.1:8080`; la línea base anterior se conserva con `-Escenario api`.
- Lighthouse TC-08 (29/11): auditoría móvil autenticada de `/red` con tres corridas; Performance 93/94/85,
  accesibilidad 100 en las tres, buenas prácticas 100, LCP 1,4 s, TBT 320/290/570 ms y CLS 0,018/0/0.
  Informes locales: `web/.lighthouseci/`.
- Preliminar de `vista-red` (29/11, 30 s, 70 sesiones únicas en Compose): 195 solicitudes exitosas, 125
  timeouts, 6,50 solicitudes/s, p95 de solicitudes 10.018 ms y p95 de apertura 30.082 ms. No cumplía los
  umbrales; se corrigió con el YAML leído con `CSafeLoader` y los parámetros compartidos por solicitud.
- **TC-08 cumplido (06/12, pendientes #66):** `vista-red` de 300 s con 70 sesiones y la API en 1,0 vCPU:
  10,73 solicitudes/s, 0 fallidas, p95 de apertura 282 ms y de `/centros/estado` 247 ms.
- Rollback de Docker (02/12, `docs/resultados/tc13_rollback.md`): de `e3193f6` a `bca21de`, bajando la migración
  0009, en 59 s con caché y 243 s sin caché (≤ 10 min), sin perder filas (TC-13).
- 27/11, con los datos públicos reales descargados ese día (33 centros, `docs/resultados/`): el GLM
  quasi-Poisson da WAPE 14,90 %, precisión 0,709 y sensibilidad 0,652 en 2024 al 15/11/2026; la Binomial
  Negativa, 14,74 %, 0,743 y 0,641; la semana anterior, 14,87 %, 0,683 y 0,681 (se mantiene el quasi-Poisson,
  #60). Invierno 2025 sin información futura: precisión 0,31 y sensibilidad 0,50 (#62). RF-4 recibe un
  pronóstico por comuna (4 series distintas en la grilla de Open-Meteo, #59); TC-12 no es evaluable todavía (#61).
- 29/11, búsqueda de un modelo mejor (`docs/resultados/exploracion_modelos.md`, `mp25_alternativas.md`): en
  demanda, el ensamble 0,6 × GLM + 0,4 × gradient boosting da WAPE 13,77 %, precisión 0,733 y sensibilidad 0,632
  (supera al GLM y a la semana anterior; no está en el sistema todavía, #64). En MP2,5, el análisis de Open-Meteo
  marcó 7 a 15 µg/m³ en los 7 días altos de 2024–2026 (Kingston: 51 a 63) y un modelo logístico propio cumple la
  sensibilidad de TC-12 (0,57) con precisión 0,05: RF-4 sigue con SINCA (#65).
- Demo E5 (05/12): ensayo completo con datos reales en una copia de `sart_real` (umbral bajado en vivo, corrida
  `--fecha`, correo en Mailpit, acuse y historial). Arreglos que salieron del ensayo (rama
  `fix/correo-y-alerta-repetida`): el correo de RF-5 muestra cifras en formato chileno, la hora de Chile, el nivel
  con la etiqueta de RF-7 («ALERTA») y singular o plural; y repetir la corrida no duplica la alerta en el historial
  (pendientes #29).
  En el ensayo en el navegador, «Mi centro» decía «Pronóstico desactualizado» justo después de la alerta (la
  corrida simulaba el lunes y la web usaba el día real): `SART_FECHA_DEMO` fija el mismo «hoy» para la web y la
  corrida, solo en local (como el código MFA de desarrollo) y avisado en `/salud`. El texto de la alerta ya no
  dice «percentil 90» cuando el umbral lo fijó el administrador (RF-9).
- 05/12, licencias de las fuentes (`docs/licencias_fuentes.md`, para el capítulo de ética): DEIS urgencias
  CC BY-NC, establecimientos CC0, SINCA sin licencia publicada (datos preliminares), Open-Meteo CC BY 4.0 con la
  API gratuita solo no comercial, OpenStreetMap ODbL. Se agregó Copernicus a las citas del CSV y del boletín, un
  pie con las fuentes y sus licencias en todas las pantallas, y el mapa sigue la política de teselas de OSM.

## Qué falta

Las tareas T1 a T12 están integradas. Queda:

| Falta | IDs |
|---|---|
| Confirmar con el equipo la propuesta de T14 (#22, #34, #38, #40, #42) y pasarla al informe; #18 y #24 están implementadas (#67 a #70) y falta su texto en el informe | T14 |
| Probar el boletín con la clave real de Anthropic (`ANTHROPIC_API_KEY` en `.env`); sin ella sale la plantilla (#63) | RF-8, TC-18 |
| TC-10 con 3 a 5 personas (TC-08 ya cumplido, 06/12) | TC-10 |
| Medir TC-12 en el invierno 2027 con las emisiones que guarde el planificador; acordar el mínimo de días sobre 50 (#61) | RF-4, TC-12 |
| Decidir si la corrida semanal pasa al ensamble GLM + gradient boosting (#64) y si TC-12 exige también una precisión mínima (#65); medir el atraso real de SINCA | RF-2, RF-4, TC-03, TC-12 |
| Decidir con el equipo si TC-03 se reformula (el modelo empata en WAPE con la semana anterior y gana en la alerta, #60) y si conviene revisar k o los umbrales al inicio del invierno (#62) | TC-03, RF-3 |
| Pasar las cifras nuevas de la señal viral al informe, §2.7 (pendientes #58; Daniel aprobó el criterio en #38) | RF-1, RF-2 |

Cada fila está detallada en `docs/tareas_equipo.md` y `docs/pendientes_informe.md`.
Las decisiones del modelo (#60, #61, #62, #64, #65) tienen opciones y recomendación en `docs/decisiones_modelo.md`.

## Decisiones ya tomadas

Están anotadas en `docs/pendientes_informe.md` para pasarlas al informe. Las principales:

- **RB-4 (1A):** una semana está completa si reportan al menos el 90 % de los centros activos en las últimas
  12 semanas **y** el total es al menos 0,6 × la mediana de las 4 semanas anteriores.
- **RB-3:** recálculo anual en marzo con las últimas 156 semanas válidas (sin 2020–2021 ni semanas incompletas);
  los umbrales fijados a mano se respetan (#32, #36).
- **Modelo, opción C:** `modelo.especificacion: solo_rezagos`; la variante `con_pronostico` queda disponible.
- **Parámetros, opción a:** YAML versionado + ajustes del administrador en la base (#31).
- «Supera» es estrictamente mayor (#37). El enlace de acuse usa un identificador aleatorio (#34).
- **#29:** «atención» se guarda y se muestra (RF-7), pero solo ALERTA genera correo, por centro y semana; si se
  repite la corrida de la misma semana, solo se notifica si el nivel sube.
- **Dotación y nivel guardados (#39):** cada pronóstico guarda su nivel, el umbral y el k usados, y su dotación
  con los supuestos; un ajuste posterior del administrador no cambia lo ya recomendado.
- **#18 y #24 (06/12):** suspensión y reactivación manual por el administrador; la cuenta suspendida conserva
  sus datos, no entra al sistema ni recibe alertas, y sus alertas sin confirmar se escalan al Subdirector (#67 a #70).
- **Semana pronosticada y RF-3 E2 (#41):** se pronostica la semana siguiente a la fecha de corte; si no es la
  semana en curso, el pronóstico se guarda sin emitir alertas.

## Decisiones abiertas para el equipo

Hay una propuesta para cada una en `docs/pendientes_informe.md` (T14, 17/11), por confirmar.

- **#34:** ¿la página de acuse exige iniciar sesión (recomendado) o basta el enlace? El código usa la recomendada mientras se decide (#50).
- **#22:** la tarjeta «Virus circulando (ISP)» del diseño no tiene fuente ni requisito: ¿se agrega o se saca?
- **#38:** dónde se copian los respaldos en producción y quién lo revisa.
- **#40:** horas de funcionamiento de un SUR (hoy queda sin dotación sugerida).
- **#42:** ¿RF-2 E2 (usar el último valor medido) cubre también el MP2,5 y el clima de la semana anterior?
- **#45:** adaptar la carga de consultas al archivo real del DEIS (trabajo de RF-1).

## Próximos pasos

### 1. Terminar la base (Mario)

En este orden, cada uno es una parte de `PASOS.md`:

1. ~~**Parte 8 · Corrida semanal**~~ (hecha el 14/11).
2. ~~**Parte 9 · Estado de los centros (RF-7)**~~ (hecha el 14/11).
3. ~~**Parte 10 · Trabajo en equipo**~~ (hecha el 14/11): CI en `.github/workflows/ci.yml`, `CONTRIBUTING.md` y
   el tablero `docs/tareas_equipo.md`. El código está en GitHub y la CI corre con cada push a `main` (en verde desde el 15/11); desde el 16/11 `main` está protegida (PR revisado y CI en verde). El 16/11 se sumó la
   plantilla de pull request `.github/pull_request_template.md` (qué hace, IDs, cómo se probó, capturas y la lista
   de revisión con las reglas que no se negocian); la mencionan `CONTRIBUTING.md` (paso 6) y el `README.md`.

### 2. Repartir

Lo de «Qué falta» está repartido en 14 tareas en `docs/tareas_equipo.md` (T1 a T14), cada una con sus RF y TC,
los archivos que toca, de qué depende y cuándo se da por terminada. Responsables asignados por sorteo el 14/11
(Benjamín, Daniel, Juan, Joaquín y Jocabed).
