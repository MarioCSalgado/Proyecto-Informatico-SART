# Validación del manual de operación

Registro del 07/12/2026, zona America/Santiago. Subtarea 3.4, rama `docs/manuales-sart`, sobre el código de
`2367254` (base integrada `7ba2602`). Documenta la comprobación práctica de
[manual_operacion.md](manual_operacion.md); no acredita un despliegue de producción. Las secciones iniciales
corresponden a fase 3; la [validación de respaldos y restauración de fase 4](#validación-de-respaldos-y-restauración-43)
se registra por separado al final.

**Actualización del 08/12/2026:** las comprobaciones Docker que quedaron pendientes en las fases 3 y 4
se ejecutaron en [Docker aislado, subtarea 5.4](#validación-docker-aislada-54). Los resultados y omisiones
descritos a continuación conservan su alcance histórico; no se sustituyeron por resultados nativos.

**Fase 3: validación nativa y automatizada completada; supervisión Docker pendiente.** El equipo se había
reiniciado antes de la fase 3. Docker Desktop quedó sin motor disponible; su configuración tiene
`AutoStart: false`. Esto es compatible con lo observado, pero no prueba que sea la única causa.

## Entorno y precauciones

- PostgreSQL **16.16** en un clúster nuevo, dentro de `%LOCALAPPDATA%/Temp/sart_ops34_2a5de9e9/pgdata`,
  escuchando exclusivamente en `127.0.0.1:28432`. Se verificaron versión y directorio antes de crear datos.
- Base sintética `sart_ops34_2a5de9e9` para las consultas. Las pruebas reutilizaron `crear_base_temporal`
  y sus bases `sart_prueba_*`; al terminar no quedaban bases con ese prefijo en el clúster de validación.
- API temporal en `127.0.0.1:28181`, con configuración externa al repositorio y sin leer el `.env` habitual.
  Los directorios de datos, configuración y logs fueron independientes. No se crearon volúmenes Docker nuevos.
- Se bloquearon conexiones Python externas, constructores SMTP reales, acceso S3/R2 y cliente LLM real.
  Se utilizaron transportadores y respuestas controladas; R2 permaneció desactivado en la configuración temporal.
- En fase 3 no se ejecutaron respaldos ni restauraciones. El calendario se consultó o se ensayó con ejecutores simulados.
  No se cambió la fecha del equipo.
- Las API temporales y el clúster de validación quedaron detenidos. Los puertos 28181 y 28432 quedaron sin
  escucha; no se detuvieron servicios habituales ni se eliminaron entornos anteriores.

## Pruebas automatizadas

**208 casos aprobados, incluidos 41 sobre PostgreSQL 16.16, sin omisiones finales**, en 13 módulos.
Es una selección relacionada con operación; no una nueva regresión completa de todo el proyecto.

| Módulo en `backend/tests/` | Casos aprobados |
|---|---:|
| `test_tc13_despliegue.py` | 11 |
| `test_corridas.py` | 5 |
| `test_tc02_descarga.py` | 9 |
| `test_rf3_activacion_deis.py` | 37 |
| `test_rf3_ciclo_anual_umbrales.py` | 42 |
| `test_rf4_rf5_integracion.py` | 42 |
| `test_rf4_alerta_ambiental.py` | 7 |
| `test_tc12_alerta_ambiental.py` | 12 |
| `test_tc06_reenvio_escalamiento.py` | 14 |
| `test_tc06_rf10_integracion.py` | 7 |
| `test_tc18_boletin_envio.py` | 6 |
| `test_tc18_boletin_llm.py` | 9 |
| `test_tc18_redactor_claude.py` | 7 |

La primera ejecución aprobó 160 casos; 7 quedaron bloqueados por la guarda de sockets y 41 se omitieron por
falta de acceso inicial al PostgreSQL temporal. Se permitió exclusivamente el socket interno que necesita
Python en Windows y se estabilizó el arranque del clúster. Se repitieron **solo esos 48 casos**, todos
aprobados, sin intentos de conexión externa registrados por la guarda en esa repetición. No se modificó
producción para resolver esos problemas del entorno. Quedó una advertencia no bloqueante de Starlette/TestClient.
En el cierre documental posterior no se repitieron las 208 pruebas.

## Comandos e interpretación comprobados

| Comprobación | Resultado y evidencia | Corrección o límite |
|---|---|---|
| Calendario nativo | El comando real `python -m sart.planificador --mostrar`, con intérprete y configuración aislados, terminó con código 0 y mostró las próximas tareas. | No ejecutó el calendario. |
| Salud nativa | `Invoke-RestMethod` y comprobación HTTP devolvieron 200 con `ok`; una base inexistente del mismo clúster produjo 200 con `degradado`. | Se confirma que hay que leer el JSON; no basta el código HTTP. |
| Logs nativos | Se revisaron las salidas de Uvicorn y se comprobó `Get-Content -Tail 100 -Wait` con una línea inicial y otra añadida a un log sintético. | No acredita logs Docker ni el comando `tail` de Linux/macOS. |
| Once consultas SQL | Las 11 sentencias exactas del manual se ejecutaron sobre datos controlados en PostgreSQL 16.16, con resultados y modo `solo_lectura = on`. Un intento de escritura de control fue rechazado. | Se comprobaron estados, fechas antiguas, notificaciones y auditorías sintéticas; estos datos no son evidencia real de actividad de SART. |
| Cliente `psql` | El comando documentado originalmente, con conexión posicional antes de opciones, ignoró `-W` en Windows. La variante corregida ejecutó las 11 consultas sin errores, también en una sesión interactiva. | Opciones primero, conexión con `--dbname`; no confundir salida 0 con ejecución de argumentos ignorados. |
| Paginador | El entorno Windows intentaba usar `cat` como paginador y no podía mostrar los resultados. | Se comprobó `-P pager=off` para evitar esa dependencia. |
| Horarios y dependencias | Pruebas de calendario y ejecutor simulado verificaron días, orden y continuidad tras errores. | No hubo espera real de horarios ni ejecución del respaldo. |
| DEIS, SINCA y Open-Meteo | Pruebas con respuestas controladas verificaron fallos transitorios/persistentes, formatos inválidos, conservación del dato anterior, reintentos y datos insuficientes. | No acreditan disponibilidad actual de los proveedores ni una recuperación ambiental universal. |
| SMTP y seguimiento | Se verificaron fallos, agotamiento, destinatarios, recordatorios, escalamiento y estados persistidos con transportadores simulados. | No se enviaron correos externos ni se comprobó entrega real institucional. |
| Interrupciones y ciclo anual | Pruebas con fechas simuladas, concurrencia y transacciones PostgreSQL verificaron recuperación, reversión, manuales e historial. | No se apagó realmente el equipo ni se validó la recuperación general de todas las tareas perdidas. |
| Boletín | Pruebas sin proveedor, con errores y texto inválido comprobaron el uso de plantilla y la omisión de envíos ya registrados. | Sin llamada ni gasto real del proveedor LLM. |
| Supervisión Docker | Se intentaron consultas de estado e inventario; el canal `dockerDesktopLinuxEngine` no estaba disponible. | Pendientes `compose ps`, logs y seguimiento, salud por proxy y sesión SQL del contenedor en un proyecto nuevo aislado. |
| Nativo Linux/macOS | No ejecutado; el equipo disponible es Windows. | Sigue pendiente. |

Las once consultas devolvieron, en orden: **1, 3, 3, 1, 8, 9, 1, 5, 1, 2 y 1 filas**. Se verificaron
por separado su ejecución y la conexión correcta. El escenario de auditoría anual se completó con un
evento sintético para comprobar la última consulta; una salida vacía previa no era un error del SQL.

## Correcciones incorporadas al manual

1. Comando nativo: `psql -X -W -P pager=off --dbname "CADENA_DE_CONEXION"`.
2. Comando Docker: se añadió `-P pager=off`, conservando el modo de lectura y las opciones antes de la base.
   Esa variante sigue pendiente de ejecución dentro del contenedor.
3. Se aclaró que `psql` debe estar en el `PATH` o invocarse por ruta completa; en PowerShell una ruta entre
   comillas necesita `&`. En el ensayo se utilizó el cliente PostgreSQL 16 de la instalación temporal.
4. Las listas de comprobaciones de 3.1–3.3 remiten a este registro, para distinguir planificación de evidencia
   obtenida. No se cambiaron las consultas SQL ni la lógica del sistema.

En fase 3 no se identificaron errores de implementación en los escenarios completados. Los problemas de cliente y
paginador se corrigieron en la documentación, sin cambios de dependencias ni código de producción.

## Conservación de entornos anteriores tras el reinicio

Comprobación de metadatos y archivos, sin iniciar los entornos detenidos:

| Entorno | Evidencia conservada | Alcance de la comprobación |
|---|---|---|
| Docker Desktop | `docker_data.vhdx` de **9.993.977.856 bytes** y `main/ext4.vhdx` de **100.663.296 bytes**, dentro de `%LOCALAPPDATA%/Docker/wsl/`. | Los discos siguen presentes; no permite certificar nombres, contenido o integridad de cada volumen con el motor apagado. |
| Clústeres PostgreSQL 16 anteriores | En `sart_pg16_fase1_5289bcb7/cluster`, `cluster2` y `sart_pg16_fase3_e9df42c5/cluster` existen `PG_VERSION` 16, `global/pg_control` y directorios `base`. | Conservación física; no se abrieron para verificar su catálogo lógico. |
| Demo anual personal y ensayo | Existen `sart_demo_anual_7b77ffdf` y `sart_demo_anual_26cae187`, con configuraciones, datos y registros. Ambas configuraciones apuntan al clúster anterior del puerto 55432, que está detenido. | No se comprobaron otra vez sus valores ni se ejecutaron simulaciones. |
| Instalaciones de validación del README | Se conservan las carpetas Docker y nativa de `sart_readme_4bd18c9e`, sus Compose/configuraciones, datos y evidencias. Bases configuradas: `sart_readme_docker` y `sart_readme_native`. | Pendiente comprobar volúmenes y bases de esos contenedores cuando el motor pueda consultarse. |
| Instalación habitual | `.env` apunta a `sart` en `127.0.0.1:5433`. La consulta de catálogo solicitada en modo de lectura, con tiempo de conexión limitado, no pudo completarse (`OperationalError`). El clúster Windows PostgreSQL 18 tiene otro puerto configurado, 5432. | No se sustituyó el destino por otro servidor ni se modificaron datos. Su conservación lógica no queda certificada. |

No se observó eliminación de esos archivos, pero **presencia física no equivale a validación de integridad**.
La evidencia anterior de persistencia del README sigue documentada en
[validacion_instalacion.md](validacion_instalacion.md); no sustituye esta comprobación posterior al reinicio.

## Pendiente: supervisión Docker sin interferencias

**Actualización de 5.4 (08/12/2026):** el motor ya se inició con autorización y se preparó la demo aislada.
Los párrafos siguientes conservan el antecedente de fase 3, cuando se decidió mantenerlo apagado; no son
una solicitud actual de abrirlo. Las comprobaciones específicas de supervisión y recuperación Docker
siguen pendientes y no se ejecutaron en esta actualización documental.

`docker desktop start --help` no ofrece una opción para impedir que el motor reactive contenedores
existentes. Las instalaciones SART utilizan `restart: unless-stopped`; iniciar Docker Desktop podría
reactivar las que no se detuvieron expresamente, incluido su planificador. Por eso **no se inició Docker**:
podría ejecutar tareas sobre bases habituales, en contra del aislamiento solicitado.

En esa etapa, la usuaria indicó **mantener Docker apagado por ahora**. Las comprobaciones del motor, inventario de
volúmenes y supervisión Docker quedaron pendientes por esa decisión. No era una limitación del comando;
ese impedimento se resolvió al autorizar el arranque vigilado para la demo.
Su resolución no sustituye los ensayos pendientes ni autoriza cambiar instalaciones habituales por cuenta propia.

Una vez resuelto, la comprobación pendiente usará un proyecto Compose nuevo con imágenes, volumen, red
interna, puertos y directorios propios, datos sintéticos y bloqueos externos. Primero se consultarán los
inventarios existentes, sin eliminar ni modificar sus recursos. Se comprobarán únicamente supervisión,
salud, logs y SQL del manual; el planificador de prueba no ejecutará el calendario real ni respaldos.
No se reutilizarán las bases de las demostraciones anteriores ni se repetirán las 208 pruebas aprobadas.

## Evidencia local y límites del cierre

Los artefactos de la validación práctica están fuera del repositorio, en
`%LOCALAPPDATA%/Temp/sart_ops34_2a5de9e9/`: `summary.json`, JUnit `tests.xml` y `tests_retry.xml`,
`manual_probe.json`, `psql_documented.log`, `psql_corrected.log`, `psql_cli_results.json`,
`native_results.json`, logs de salud y `cli_results.json`. Son rutas de esta máquina, no recursos
versionados ni requisitos de instalación.

La revisión documental no cierra las comprobaciones Docker, Linux/macOS ni la verificación lógica de los
entornos apagados. El seguimiento de instrucciones por otro integrante continúa pendiente. Los resultados
posteriores de respaldos y restauración se describen a continuación.

## Validación de respaldos y restauración (4.3)

Ensayo del **07/12/2026**, rama `docs/manuales-sart`, sobre el código de `d55ecb1` (base integrada `7ba2602`).
**Resultado: 22 pruebas aprobadas, tres omitidas por Docker y un error de implementación reproducido.**
No constituye una nueva regresión general ni acredita recuperación integral de producción. El cierre 4.4
solo actualizó documentación: no repitió estas pruebas ni corrigió código.

### Entorno y aislamiento de fase 4

- Clúster PostgreSQL **16.16** nuevo en `127.0.0.1:28433`, directorio exclusivo `sart_ops43_8d0b6c71/pgdata`.
  Se comprobaron versión y `data_directory` antes de crear o migrar bases.
- Bases `sart43_origen_b`, `sart43_destino_b`, `sart43_tiempo_b`, `sart43_remoto_b` y otras auxiliares del
  mismo clúster. Los equivalentes TC-14 reutilizaron `crear_base_temporal` y sus bases `sart_prueba_*`.
- Datos sintéticos de `datos/prueba`, con 14 centros, tres cuentas, configuración T7, versiones de umbral,
  alerta de demanda, notificación confirmada por la API T5 y auditoría. No se utilizaron datos reales.
- Entorno Python independiente que reutilizó bibliotecas instaladas sin modificarlas. La `.venv` habitual
  no disponía de `boto3`; no se actualizó. Los comandos se comprobaron con las dependencias disponibles en el entorno aislado.
- Guardas de conexión para permitir únicamente el PostgreSQL de prueba, comprobación de argumentos de
  clientes nativos y bloqueo de Docker, SMTP, S3/R2 y LLM reales. Se comprobaron rechazos preventivos de
  destinos ajenos antes de conectar o ejecutar el cliente. El correo fue simulado y el cliente S3 trabajó en memoria.
- No se leyeron las credenciales del `.env` habitual ni se cambiaron reloj, instalaciones o configuraciones
  existentes. Docker permaneció apagado y no se accedió a las fuentes públicas ni a R2 real.

### Pruebas reutilizadas y equivalentes nativos

| Módulo o adaptación | Aprobadas | Omitidas |
|---|---:|---:|
| `backend/tests/test_respaldo.py` | 8 | 0 |
| `backend/tests/test_comando_respaldo.py` | 3 | 0 |
| `backend/tests/test_respaldo_externo.py` | 8 | 0 |
| `backend/tests/test_tc14_restauracion.py`, originales con requisito Docker | 0 | 3 |
| Copia temporal `test_tc14_native_equivalent.py`, fuera del repositorio | 3 | 0 |
| **Total** | **22** | **3** |

La copia temporal conservó las aserciones de TC-14 y sus fixtures, adaptando la exigencia de Docker a la
disponibilidad de herramientas nativas y la ruta de Alembic. Las originales siguen omitidas; no se presentan
como pruebas Docker aprobadas. JUnit registró 25 casos, sin fallos, y una advertencia no bloqueante de
reescritura de aserciones de un módulo ya importado. No se modificaron los archivos de pruebas del proyecto.

### Comprobaciones prácticas y resultados

Además de pytest, se registraron **20 comprobaciones prácticas aprobadas y una reproducción del error**.
Son grupos de comprobaciones del ensayo, no casos pytest adicionales. Se resumen aquí por recorrido:

| Comprobación | Estado y evidencia | Límite o corrección documental |
|---|---|---|
| Crear, listar e inspeccionar copia local | Aprobada nativa: `.dump` de 68.500 bytes; comando de listado y `pg_restore --list` correctos. | Nombre, tamaño e índice no garantizan restaurabilidad. |
| Destino y confirmación | Aprobada nativa: base vacía identificada; código 2 sin `--confirmar`, sin cambios en destino ni origen. | En la vía remota tampoco se descargó antes de confirmar. |
| Conservación | Aprobada nativa: contenido de 17 tablas comparado antes de nuevas cargas, incluidas cuentas, configuración, umbrales, alertas, notificaciones, acuses y auditoría. | No se limitó a contar filas. |
| Exclusiones | Aprobada nativa: estructuras de `consulta_semanal` y `medicion` presentes, ambas sin filas tras restaurar. | No es pérdida accidental de datos propios. |
| Recarga desde archivos | Aprobada nativa: 1.120 consultas y 41.326 mediciones recuperadas, comparadas por contenido sin exigir los mismos IDs internos. | La ingesta añadió una auditoría anual legítima; se conservaron las anteriores. |
| Emisiones ambientales | Comportamiento confirmado: `--pronostico-mp25` conservó 240 emisiones y añadió otras 240 con hora de recarga. | Se advierte que no reconstruye la fecha de emisión original; debe acordarse si corresponde ejecutar esa opción. |
| Atomicidad y archivo inválido | Aprobada nativa: fallo SQL por dependencia dejó datos, claves primarias y vista intactos. Archivo inválido rechazado con código 1, sin modificar destino. | No protege de confirmar una base equivocada. |
| Cifrado | Aprobada: recuperación idéntica con AES-256-GCM; clave incorrecta y archivo alterado rechazados sin archivo descifrado parcial. | Claves exclusivamente de prueba. |
| R2 | Aprobada simulada: subida, consultas de tamaño/metadatos, descarga, SHA-256, descifrado y restauración real en base temporal. Tamaño incorrecto, objeto ausente y contenido alterado rechazados. | Cliente S3 en memoria, sin endpoint ni autenticación de proveedor reales. |
| Retención | Local cubierta por pytest; remota simulada: 17 objetos reducidos a 14, eliminando tres antiguos. | No se probó concurrencia ni la restaurabilidad de toda copia retenida. |
| Credenciales R2 ausentes | Comportamiento confirmado: advertencia, código 0, corrida `exitosa`, `remoto=None`, sin aviso SMTP. | Éxito de la corrida no implica copia externa. |
| Fallos y avisos | Aprobada simulada: transferencia y clave ausente registradas como fallos; dos avisos capturados y copia local conservada. Pytest cubrió el fallo del propio aviso SMTP. | No acredita entrega externa real. |
| Salud, permisos y T7/T8 | Aprobada mediante `TestClient`: salud `ok`, jefatura recibe 403 en administración, configuración e historial conservados, incluido el acuse y su fecha. | No fue una revisión visual del navegador ni una reactivación de producción. |
| SQL y comandos Windows | Aprobados cuatro bloques SQL y creación de base; `-X -P pager=off` y modo de lectura comprobados. `-W` aprobado en terminal interactiva; el lote automatizado usó `-w` en el clúster `trust` aislado. | `-W` no debe usarse en un lote sin terminal; `-w` no desactiva autenticación. |
| Timeout local | **Error reproducido:** quedó un `.dump` parcial de 17 bytes y el listado lo incluyó. | [Hallazgo abierto](hallazgos_operacion.md#archivo-local-parcial-tras-timeout-de-pg_dump); no se corrigió producción. |

La preparación requirió ajustar el supervisor del clúster y evitar consultas lentas de metadatos de Windows.
También se ajustaron las comparaciones para distinguir datos restaurados de los registros legítimos que
añade una recarga. Son ajustes del ensayo, sin cambios en SART. No se repitieron los 22 casos ya aprobados
ni las 208 pruebas de fase 3.

### Medición de recuperación y alcance

La recuperación local cronometrada tardó **66,297 s**, redondeados a **66,30 s**. Comenzó antes de crear
la base `sart43_tiempo_b`, con clúster, herramientas, respaldo y archivos sintéticos ya disponibles.
Incluyó restauración mediante el comando real, recarga desde archivos, comparación de datos y consultas
de salud, permisos, configuración T7 e historial T8 mediante sus APIs.

Las consultas `psql` documentadas se comprobaron después y no están incluidas en esa medición. Tampoco
incluye instalar infraestructura, recuperar secretos, descargar fuentes reales o R2, cambiar enrutamiento
ni poner en servicio todos los componentes. El tiempo mostrado por el comando de restauración no se usó
como tiempo total. Este ensayo **no garantiza RTO ≤ 2 h en producción ni cumplimiento continuo del RPO de 24 h**.

### Correcciones de cierre documental (4.4)

Se añadieron al manual la advertencia de parciales, los efectos de recargar MP2,5 y DEIS y la distinción
entre `psql` interactivo y automatizado. Se actualizaron alcance, referencias y estado de validación sin
repetir comandos operativos. El [hallazgo de timeout](hallazgos_operacion.md) registra evidencia,
reproducción y propuesta de solución, todavía sin implementar.

### Evidencia local, cierre y pendientes de fase 4

Los artefactos se conservaron fuera de Git, en el directorio de sesión `sart_ops43_8d0b6c71/`, bajo el
almacenamiento local de artefactos de Codex: `resultado_final.json`, `practical.json`, JUnit `existing.xml`,
`archive_index.log`, logs de restauración y recarga, `atomic_failure.log`, `timeout_listing.log`,
`manual_queries.log`, `psql_interactivo.json` y `shutdown_verified.json`. Son evidencia de esta máquina,
no archivos versionados ni requisitos para instalar SART; no se incorporaron claves, volcados ni datos sintéticos.

El cierre comprobó `pg_ctl status = 3` (sin servidor), ninguna escucha en 28433 y ningún proceso Docker.
Se detuvo únicamente el clúster temporal y se conservaron los entornos anteriores. En 4.4 Docker siguió
apagado y no se intervinieron servicios ni bases.

Quedan pendientes:

- Ejecución real de los comandos Docker, incluidos restauración y selección efectiva de contenedor.
  Las pruebas de construcción de argumentos no sustituyen esa ejecución.
- Comandos nativos en Linux/macOS y comprobación de instrucciones por otro integrante.
- R2 real: permisos, autenticación, disponibilidad, capacidad y recuperación del proveedor; SMTP institucional real.
- Concurrencia de respaldos, corrección del archivo parcial y sus pruebas de regresión.
- RPO continuo y RTO con volumen, infraestructura y fallos representativos de producción.
- Acuerdos institucionales sobre custodia de claves, supervisión, reconciliación de operaciones y puesta en servicio.

Este cierre es documental y mantiene esos límites abiertos. No modifica el estado de los TC ni acredita
validaciones históricas con datos reales.

## Actualización documental de fase 5

El código de `main` en `d22e1bd` quedó integrado mediante `5a26719`. Se revisaron las instrucciones frente a
esa versión, incluida la migración `0010` y su efecto sobre los estados de cuenta al recuperar una copia antigua.
Se aclaró que el proxy de desarrollo y `preview` apunta a la misma API y se conservaron horarios y comandos.

La demo posterior permitió revisar la [interfaz de los tres roles](validacion_usuario.md), su salud por HTTP,
el esquema `0010` y la conservación de los inventarios anteriores. Esto no acredita `compose ps`, seguimiento
de logs, consultas SQL desde un proyecto nuevo ni respaldos/restauraciones mediante Docker como ensayos del manual.

Se mantienen **208 casos nativos/automatizados aprobados**, **22 de respaldos aprobados** y **tres originales
omitidos por Docker**, cada grupo con el alcance descrito arriba. No se repitieron en 5.4. Los **66,30 s**
siguen correspondiendo al escenario sintético, no a una garantía de RPO/RTO. Linux/macOS, R2 real, concurrencia
y revisión por otro integrante continúan pendientes. No se ejecutaron las validaciones Docker pendientes
en esta parte documental de la subtarea.

## Validación Docker aislada (5.4)

Ensayo del **08/12/2026**, Windows con Docker Desktop y motor Docker **29.9.3**, rama `docs/manuales-sart`, código
`5a26719` (incluye `main` en `d22e1bd`). Se ejecutaron únicamente las comprobaciones Docker pendientes;
no se repitieron las 208 pruebas de fase 3 ni las 22 aprobadas en fase 4.

### Entorno y protección de las instalaciones anteriores

- Proyecto Compose exclusivo `sart-docker54-a6cce987`, PostgreSQL **16.16**, volumen
  `sart-docker54-a6cce987_postgres54` y carpetas fuera del repositorio. Sin descargas ni reconstrucción de imágenes:
  se reutilizaron imágenes locales, con una copia del código vigente y configuración exclusiva de prueba.
- Bases `sart54_origen`, `sart54_destino`, `sart54_control` y las `sart_prueba_*` de los fixtures originales.
  Puertos locales 28544 (PostgreSQL), 28881 (web) y 28256 (Mailpit), distintos de los anteriores.
- API y servicio de supervisión conectados únicamente a una red interna. PostgreSQL, web y Mailpit tuvieron
  una segunda red del proyecto para publicar puertos en `127.0.0.1`; sin conexión a redes de otras instalaciones.
  Guardas del ensayo bloquearon SMTP, S3/R2 y conexiones Python externas. LLM y R2 no tuvieron credenciales.
- El servicio denominado `planificador` ejecutó el calendario real con `--mostrar` y después emitió marcas
  de supervisión controladas. **No ejecutó el calendario**, ingestas, respaldos automáticos ni seguimiento real.
  Los horarios y dependencias ya estaban cubiertos por la evidencia anterior.
- Datos sintéticos de `datos/prueba` y del fixture T4 → T5 → T8: dos cuentas, configuración T7, versiones de
  umbrales, alerta, pronóstico, dotación, notificación confirmada y auditoría. Envío simulado, sin correos SMTP;
  Mailpit de prueba quedó con cero mensajes. No se utilizaron las bases de la demo de capturas.

El primer intento conectó todos los servicios solo a la red interna: Docker no publicó sus puertos y las tres
TC-14 se omitieron por falta de conexión. Se conservó ese resultado y se corrigió exclusivamente el montaje
temporal. La ejecución final, con los puertos de prueba accesibles, aprobó las tres originales sin omisiones.
También se ajustó el preparador sintético para no reutilizar una entidad ORM fuera de su sesión; no fue un
defecto del código de SART ni requirió modificarlo.

### Resultados nuevos

| Comprobación | Resultado y evidencia | Alcance |
|---|---|---|
| `docker compose ps` | Aprobada: cinco servicios del proyecto; API y PostgreSQL saludables. | No se iniciaron planificadores anteriores ni tareas automáticas. |
| Salud e interfaz | Aprobada: `/api/salud` devolvió `estado: ok`; web y Mailpit respondieron HTTP 200. | Es supervisión del proyecto de prueba, no otra validación visual ni de instalación completa. |
| Consulta de logs | Aprobada: `logs --since 24h --tail 100 --timestamps planificador api correo-prueba`. | Se identificaron las salidas separadas; las marcas del planificador eran de prueba. |
| Seguimiento de logs | Aprobada: `logs --follow --tail 0 --timestamps planificador` recibió una línea nueva; terminar el cliente dejó el servicio activo. | `--tail 0` evitó confundir líneas anteriores con seguimiento nuevo; el manual usa 50 como contexto inicial. |
| `psql` interactivo | Aprobada con el comando `exec db sh -c` documentado: cliente 16.16, base `sart54_origen`, usuario `sart54`, `solo_lectura = on`, paginador desactivado y salida con `\q`. | Servidor y puerto SQL nulos por conexión interna mediante socket, comportamiento previsto. |
| Once consultas SQL | Aprobadas las once sentencias exactas de las secciones 11–14, mediante `exec -T` para el lote. | Filas: **1, 2, 2, 1, 8, 9, 1, 1, 0, 1 y 1**. La consulta de boletines/seguimiento quedó vacía porque no se prepararon esos eventos recientes; no acredita un fallo. |
| Protección de lectura | Aprobada: una escritura de control fue rechazada, código 3, sin crear la tabla. | No se levantó el modo de lectura dentro de la sesión. |
| Tres originales TC-14 | **3 aprobadas, 0 omitidas, 19,82 s**. Archivo original sin adaptar; PostgreSQL 16 y `pg_dump`/`pg_restore` reales mediante `docker compose exec -T db`. | Se comprobaron recuperación y recarga sintética, reemplazo del destino y error por base inexistente sin archivo residual. No equivalen a una recuperación representativa de producción. |
| Crear, listar e inspeccionar respaldo | Aprobados `exec api python -m sart.respaldo crear`, `listar` y `exec api pg_restore --list`. Copia de **132.981 bytes**, clientes 16.16. | R2 desactivado; la corrida de origen quedó exitosa con `remoto=None`. No hubo copia externa. |
| Selección efectiva del destino | Aprobada antes de ambas invocaciones de restauración: etiqueta del proyecto y contenedor, URL sin contraseña y SQL real desde la API con base, usuario, dirección, puerto, directorio, revisión `0010` y marca exclusiva de destino. | No se consideró suficiente cambiar `DATABASE_URL`. Se mantuvo una base testigo independiente. |
| Sin `--confirmar` | Aprobada: `run --rm --no-deps api ... restaurar` devolvió **2** y el destino mantuvo su contenido. | Base nueva de pruebas; ningún destino habitual. |
| Restauración local confirmada | Aprobada: comparación de **20 tablas**, excluyendo `corrida` del cotejo idéntico. Las dos tablas públicas quedaron vacías; el resto conservó contenido, incluidas cuentas, configuración, datos de T7/T8 y acuse con fecha. | `corrida` cambia legítimamente durante la creación de la copia. La base testigo y el origen conservaron sus datos propios. |
| Comando remoto sin confirmar | Aprobado dentro de Docker: `restaurar-r2` devolvió **2**, mostró la base temporal y no descargó ni alteró el destino. | No se repitió con confirmación ni se contactó R2; la transferencia, cifrado y restauración remota simulados siguen siendo evidencia **nativa** de fase 4. |
| Bloqueos y cierre | Se verificó rechazo previo a conectar de SMTP, cliente S3 y socket externo; API solo en red interna. Sin claves LLM ni correos en Mailpit. | Las bases `sart_prueba_*` se eliminaron mediante sus fixtures; los demás recursos del ensayo se conservaron detenidos. |

Las tres originales cierran las omisiones Docker registradas en 4.3. No se suman a los equivalentes nativos
como si fueran escenarios distintos. No se detectaron nuevos defectos de producción en estas comprobaciones;
el [archivo parcial por timeout](hallazgos_operacion.md) continúa pendiente, sin corrección ni repetición del ensayo.

### Medición, evidencia y límites

El paso de restauración local tardó **14,50 s**, incluida su verificación previa del destino. No incluye
preparar infraestructura, crear el respaldo, recargar fuentes, comprobar todo el contenido ni poner en servicio
la instalación. **No es un RTO total ni una garantía de producción.** Los **66,30 s** de fase 4 conservan su
alcance nativo y sintético; no se sustituyen por esta medición ni demuestran cumplimiento continuo del RPO.

Una copia puede contener la corrida de su propia creación todavía `en_curso`, aunque en el origen haya
terminado después como exitosa. Tras restaurar, esa fila debe contrastarse con el respaldo y sus logs;
no demuestra por sí sola un proceso interrumpido ni autoriza editarla desde SQL.

Artefactos locales fuera de Git, en `sart_docker54_20261208_a6cce987/evidencia/`: JUnit `tc14_originales.xml`,
logs originales, `tc14_clientes_docker.jsonl`, `psql_interactivo.json`, `once_consultas_contenedor.log`,
`logs_follow.log`, identidades anteriores a la restauración, huellas de contenido y registros de cierre.
El Compose, las guardas, credenciales sintéticas y volcados no se incorporaron al repositorio.

El cierre detuvo **solo los cinco servicios del proyecto de prueba**; conservó su volumen y carpetas.
Los contenedores anteriores mantuvieron identificadores, estados, arranques, montajes y redes; los cuatro
volúmenes anteriores siguieron presentes. En las bases de los dos PostgreSQL previamente activos se
compararon recuentos de fuentes públicas y huellas de contenido de las demás tablas, sin diferencias.
No se iniciaron las bases detenidas para inspeccionarlas. La demo de `localhost:8081` permaneció activa y
su salud devolvió `ok`. Las comprobaciones de conservación constan en los inventarios antes/después y `cierre.json`.

En la parada solicitada, PostgreSQL, web y Mailpit terminaron con código 0. API y emisor de logs terminaron
con 137, sin `OOMKilled` ni error del motor; la API alcanzó a registrar `Application shutdown complete`.
Se deja constancia del resultado: no acredita un cierre ordenado de todos los procesos ni demuestra por sí
solo un defecto de producción, pues se utilizaron comandos temporales de supervisión. No se reiniciaron para investigarlo.

El cierre documental comprobó 157 enlaces relativos sin destinos ni anclas faltantes y `git diff --check`
sin errores. Los 17 PNG aprobados conservaron sus huellas; no se repitieron capturas ni se modificó código.

Continúan pendientes Linux/macOS **nativo**, revisión autónoma por otro integrante, proveedor R2 real,
SMTP institucional, concurrencia de respaldos y RPO/RTO representativos de producción. Ejecutar clientes
Linux dentro de contenedores no acredita una instalación nativa en Linux/macOS. No se avanzó a 5.5.

## Revisión final para publicación (5.5)

El **08/12/2026** se actualizaron las referencias remotas: `origin/main` continuaba en `d22e1bd`, ya
integrado en la rama. Se corrigieron dos referencias generales a Docker que seguían pendientes en el manual,
sin alterar los resultados históricos ni los hallazgos abiertos.

Se revisaron los nueve documentos Markdown de la propuesta: **164 enlaces relativos válidos**, referencias
internas y 17 figuras consecutivas. Los PNG son únicos, conservan exactamente las capturas aprobadas y no
contienen metadatos textuales. Se mantuvo la distinción entre datos sintéticos, Mailpit, ensayos nativos,
Docker y servicios simulados. No se incorporaron código, configuraciones, credenciales reales ni artefactos temporales.

No se repitieron pruebas aprobadas, recorridos ni capturas. Los resultados de las fases anteriores conservan
sus versiones y límites; no equivalen a una nueva regresión completa. Sigue pendiente que otro integrante
compruebe las instrucciones, junto con las limitaciones de plataforma y producción indicadas anteriormente.
