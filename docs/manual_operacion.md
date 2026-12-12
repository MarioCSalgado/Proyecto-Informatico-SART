# Manual de operación de SART

## Propósito y alcance

Esta guía está dirigida al responsable técnico autorizado para supervisar SART, sus procesos y su conexión
con PostgreSQL y los servicios externos. Requiere conocimientos básicos de terminal, Docker o Python y de
la configuración de la instalación. Tener el rol **Administrador** en la web no concede permisos sobre el
equipo, los contenedores ni la base de datos.

Esta versión cubre la **operación habitual (3.1)**, la **revisión de registros (3.2)**, la **gestión de fallos (3.3)**
y los **respaldos (4.1)** y su **restauración, recuperación de fuentes y diferencias con rollback (4.2)**.
La [validación práctica nativa](validacion_operacion.md#validación-de-respaldos-y-restauración-43) cubre Windows
y servicios simulados. La [validación Docker](validacion_operacion.md#validación-docker-aislada-54) comprueba
supervisión, SQL y respaldo/restauración local. Siguen pendientes Linux/macOS nativo, R2 real y RPO/RTO
representativos de producción.
Corresponde a RF-1 a RF-6, RF-8, RF-9, RF-15, RB-2, RB-3, RNF-M-3/M-4 y RNF-D-2/TC-14.

La instalación, los puertos y la preparación inicial se explican en el [README](../README.md).
Para las acciones desde la web, consulte el [manual de usuario](manual_usuario.md).

Revisión documental de fase 5: código de `main` en `d22e1bd`, integrado en `docs/manuales-sart` mediante
`5a26719`. Los cambios de rendimiento y de Red de centros no modificaron los horarios ni los comandos
operativos siguientes. La demo visual utiliza contenedores y una base aislada; su
[validación de interfaz](validacion_usuario.md) no sustituye los
[ensayos Docker posteriores](validacion_operacion.md#validación-docker-aislada-54) de este manual.

## 1. Identificar la instalación y su modalidad

Antes de operar, compruebe la carpeta del proyecto, la modalidad utilizada y la base de destino. Distinga
la instalación habitual de cualquier demostración. No copie configuraciones entre ambas sin revisar sus
destinos ni comparta contraseñas, claves de API o enlaces personales de acuse.

| Aspecto | Docker Compose | Ejecución nativa |
|---|---|---|
| Procesos | Los servicios son `db`, `api`, `web`, `planificador` y `correo-prueba`. El planificador espera el control de salud de la API. | API, frontend y planificador se ejecutan por separado. Iniciar Uvicorn o Vite no inicia las tareas automáticas. |
| Continuidad | Los servicios tienen `restart: unless-stopped`; necesitan que Docker esté funcionando. Un servicio detenido expresamente no se reactiva por esa política. | Cerrar la terminal o detener el proceso interrumpe su ejecución. No hay un servicio nativo de inicio automático configurado por el proyecto. |
| Configuración | El YAML está incluido en la imagen. Sus cambios requieren reconstruirla y recrear los contenedores afectados; los de `.env` requieren recrearlos. | El planificador relee el YAML en cada vuelta y el backend consulta `.env` al leer la configuración. Las variables heredadas del entorno tienen prioridad; cambiarlas requiere relanzar los procesos afectados. |
| Correo de la entrega | Compose dirige SMTP a su Mailpit interno, reemplazando las variables SMTP del `.env`. | Depende de la configuración del entorno. Para una demostración, debe apuntar a Mailpit local según el README. |

Los ajustes guardados desde **Administración → Umbrales** se almacenan en la base y se aplican cuando la
tarea correspondiente vuelve a leerlos. No requieren reconstruir imágenes. Consulte
[Configurar parámetros y supuestos de dotación](manual_usuario.md#8-configurar-parámetros-y-supuestos-de-dotación)
para conocer su alcance y momento de aplicación; los horarios no se editan desde ese formulario.

## 2. Comprobaciones básicas

Estas comprobaciones son de supervisión; no requieren repetir ingestas, pronósticos ni envíos.

1. Compruebe que los procesos de la modalidad elegida continúan activos. En Docker, ejecute desde la raíz de
   **esa instalación**:

   ```sh
   docker compose ps
   ```

   Deben aparecer los cinco servicios en ejecución. Revise también el estado de salud de `db` y `api`.
   En nativo, compruebe las terminales o procesos de API, frontend y planificador por separado.
2. Abra la interfaz y compruebe que carga la pantalla de acceso. Si dispone de una cuenta autorizada,
   verifique el acceso a su sección sin modificar datos ni confirmar notificaciones de otras personas.
3. Abra la dirección de salud y lea el contenido JSON:

   | Modalidad | Interfaz predeterminada | Salud a través de la web | Salud directa de la API |
   |---|---|---|---|
   | Docker | `http://localhost:8080` | `http://localhost:8080/api/salud` | El puerto de la API no se publica al equipo en el Compose base. |
   | Nativa | `http://localhost:5173` | `http://localhost:5173/api/salud` | `http://127.0.0.1:8000/salud` |

   Espere `estado: "ok"`, con `parametros` y `base_de_datos` en `"ok"`. **HTTP 200 no basta**: también se
   responde 200 con estado `"degradado"`. Revise los indicadores de fecha simulada y MFA de desarrollo para
   reconocer un entorno de demostración. Adapte las direcciones si cambió los puertos, según el
   [README](../README.md#2-instalación-con-docker).
4. En la entrega con Mailpit, compruebe que abre `http://localhost:8025`, o el puerto de su instalación.
   Una bandeja vacía no demuestra un fallo; abrirla tampoco prueba que SART haya enviado un correo.
5. Consulte el calendario con `sart.planificador --mostrar`, usando el prefijo de la
   [sección de comandos](#6-comandos-manuales). Muestra las próximas 24 horas, pero **no ejecuta tareas ni
   comprueba que exista un planificador activo**.

La salud de la API no comprueba el funcionamiento del planificador, la entrega SMTP ni la actualidad de los
datos. La interpretación de los avisos visibles se explica en
[Interpretar la información](manual_usuario.md#3-interpretar-la-información).

## 3. Calendario automático

Los horarios actuales se definen en [config/parametros.yaml](../config/parametros.yaml), sección `horarios`,
con zona **America/Santiago**. Son horas programadas de inicio, no garantías de finalización.

| Tarea automática | Horario actual | Dependencias y condiciones |
|---|---|---|
| Respaldo | Diario, 04:30 | Requiere acceso a la base, herramientas PostgreSQL y espacio local; con almacenamiento externo, también configuración y acceso a R2. Consulte las secciones 19 a 22. |
| Ingesta | Diario, 05:00 | Requiere catálogo cargado, configuración válida y acceso a las fuentes. Descarga y carga DEIS, SINCA, clima y MP2,5 pronosticado de Open-Meteo. |
| Pronóstico semanal y notificación de demanda | Lunes, 06:00 | Parte de la última semana completa del DEIS y utiliza los datos disponibles para el modelo. Con la configuración actual se requieren 52 semanas de historia; un centro puede quedar sin pronóstico si no tiene los datos necesarios. Los pronósticos desactualizados no generan nuevas alertas; solo el nivel Alerta genera correo de demanda. |
| Alerta ambiental y notificación | Diario, 07:00 | Utiliza los datos ambientales guardados. La evaluación disponible de TC-12 determina si usa pronóstico de Open-Meteo o la vía de observaciones SINCA. Si no puede evaluar TC-12 o no cumple, utiliza SINCA; la falta de datos utilizables se informa como insuficiencia, no como nivel Normal. |
| Boletín | Lunes, 07:30 | Usa los pronósticos vigentes y no desactualizados de los centros de cada destinatario activo. Sin clave del LLM, o si la redacción falla o no es válida, utiliza una plantilla. Se omiten los boletines ya enviados a esa persona para la misma semana. |
| Seguimiento | Cada 60 minutos | Revisa las notificaciones pendientes de jefatura: recordatorio desde las 24 horas y escalamiento desde las 48, contadas desde el envío original. Los plazos pueden ajustarse en T7. Una jefatura suspendida no recibe recordatorio y sus pendientes se intentan escalar sin esperar el plazo habitual. |
| Recálculo anual de umbrales | Tras una ingesta válida del DEIS, a partir de marzo | Se activa con una corrida DEIS exitosa, terminada y con registros aceptados. Se procesa antes de continuar con las fuentes ambientales; no es una tarea independiente con hora fija. |

Los destinatarios y el significado del acuse se explican en el
[manual de usuario](manual_usuario.md#notificación-y-acuse). Los envíos omiten cuentas suspendidas.
El comportamiento ambiental descrito corresponde al código actual; la propuesta de mantener permanentemente
la vía SINCA en [decisiones del modelo](decisiones_modelo.md#d4--tc-12-y-el-pronóstico-de-mp25-61-65)
no debe darse por implementada.

## 4. Límites del planificador y recuperación anual

El planificador revisa el calendario aproximadamente cada minuto y ejecuta las tareas una por una, en
procesos separados. Si coinciden ingesta y pronóstico, procesa primero la ingesta. El calendario exige que
esta no quede después del pronóstico y que el boletín quede después del pronóstico y antes de las 08:00.

Una tarea lenta puede retrasar las siguientes. Si una termina con error, la programación continúa: la tarea
posterior puede utilizar datos anteriores o no disponer de información suficiente. Un mensaje de finalización
o un código de salida cero no acredita por sí solo que todos los centros tengan pronóstico o que todos los
correos se hayan enviado.

Al reiniciar, **no se recuperan automáticamente todos los horarios perdidos** durante la detención.
El seguimiento vuelve a evaluar los plazos cuando se ejecuta; no reproduce necesariamente cada paso que
habría ocurrido mientras el sistema estuvo apagado. Una ejecución manual requiere revisar primero qué quedó
guardado y qué tareas siguen activas.

La recuperación automática al arrancar se limita al **ciclo anual de umbrales ya activado**:

- Verifica la referencia persistida a una ingesta DEIS válida. No basta con que haya consultas antiguas en la base.
- Si la ingesta quedó confirmada antes de una interrupción, puede recuperar el ciclo sin otra ingesta, incluso después de marzo. También se reintenta tras una nueva ingesta válida del DEIS.
- Usa los datos y parámetros actuales, respeta los umbrales manuales de cualquier antigüedad y conserva el umbral anterior de los centros sin historia suficiente. Sin centros elegibles por historia, el ciclo sigue pendiente.
- Evita repetir ciclos completados. Cuando coinciden años pendientes, una evaluación del ciclo activado más reciente puede cubrir los anteriores, sin crear recálculos históricos separados.
- Si la recuperación falla, la programación habitual continúa. El recálculo extraordinario y el restablecimiento individual desde T7 no dan por completado el ciclo anual.

Para el efecto sobre los centros y sus alertas anteriores, consulte
[Comprender el recálculo anual](manual_usuario.md#7-comprender-el-recálculo-anual).

## 5. Rutina recomendada de supervisión humana

La siguiente rutina es una **propuesta operativa**, no una obligación institucional aprobada. La institución
deberá acordar quién la realiza, con qué frecuencia y cómo deja constancia de incidencias.

| Frecuencia propuesta | Acción del responsable técnico |
|---|---|
| Diaria, después del procesamiento diario | Comprobar servicios y resultado de las tareas. Revisar las fechas efectivas del DEIS y de las mediciones ambientales, además de la fecha de ejecución: una carga aceptada puede contener información antigua. |
| Semanal, el lunes después del pronóstico y boletín | Comprobar semana objetivo, fecha de corte, centros sin pronóstico o dotación y resultado de los envíos. Revisar avisos de datos antiguos; no exigir un correo cuando no corresponde emitirlo. |
| Después de una interrupción o cambio de configuración | Verificar instalación, procesos y programación. Determinar qué terminó antes de repetir una tarea y comprobar la recuperación anual si existía un ciclo activado. |
| Periódica, con frecuencia por acordar | Revisar espacio disponible para datos y logs, continuidad de los responsables activos y configuración de los enlaces de correo. Coordinar cambios fuera de las tareas en ejecución. |

Para revisar registros, consulte las secciones 9 a 14. No interprete la ausencia de un correo
como prueba de éxito ni de fallo. El aviso de fallos consecutivos de una fuente se muestra en consola;
no existe todavía un correo automático al administrador por ese motivo. Es distinto del aviso por
notificaciones de alerta que agotaron sus intentos de envío. Consulte los
[procedimientos de gestión de fallos](#16-preparar-la-intervención).

## 6. Comandos manuales

Utilice la modalidad de la instalación. Antes de ejecutar una tarea, compruebe la base de destino y que no
coincida con otra ejecución manual o programada. Los módulos y argumentos de la tabla se añaden a estos
prefijos; `MODULO` y `ARGUMENTOS` son marcadores que deben sustituirse, no comandos literales:

| Modalidad y carpeta de trabajo | Forma del comando |
|---|---|
| Docker, raíz del repositorio | `docker compose exec api python -m MODULO ARGUMENTOS` |
| Windows, desde `backend/` | `.venv/Scripts/python.exe -m MODULO ARGUMENTOS` |
| Linux/macOS, desde `backend/` | `.venv/bin/python -m MODULO ARGUMENTOS` |

Por ejemplo, esta consulta se puede ejecutar desde la raíz de una instalación Docker ya activa:

```sh
docker compose exec api python -m sart.planificador --mostrar
```

| Módulo y argumentos | Cuándo utilizarlo | Efectos que debe considerar |
|---|---|---|
| `sart.planificador --mostrar` | Consultar el calendario de las próximas 24 horas. | Solo consulta la configuración; no inicia el planificador ni modifica datos. |
| `sart.planificador` | Mantener las tareas automáticas en una instalación nativa que no tenga otro planificador. | Permanece activo, intenta recuperar ciclos anuales y ejecuta tareas que escriben datos y envían correos. En Docker, utilice el servicio existente; no lance otro proceso con este comando. |
| `sart.tareas.descarga` | Repetir de forma controlada la descarga y carga de fuentes. | Descarga todas las fuentes configuradas, guarda archivos y registros y puede activar o recuperar el ciclo anual. No ofrece un selector de una única fuente. |
| `sart.catalogo cargar --establecimientos "RUTA/establecimientos.csv"` | Cargar o actualizar el catálogo desde un archivo verificado; no es una tarea diaria obligatoria. | Escribe catálogo y registros de ejecución. Puede añadir `--consultas "RUTA/consultas.parquet"`, `--sinca "RUTA/sinca"`, `--clima "RUTA/clima.csv"` o `--pronostico-mp25 "RUTA/pronostico.csv"`. Sustituya las rutas de ejemplo. La carga DEIS también puede activar el recálculo anual. |
| `sart.tareas semanal` | Reejecutar de forma justificada pronóstico, clasificación y dotación. | Crea versiones de pronóstico y puede emitir alertas y correos. Utiliza la última semana completa; repetir no actualiza por sí solo los datos de entrada. |
| `sart.tareas ambiental` | Reevaluar alertas ambientales con los datos guardados. | Puede crear alertas y enviar correos, o recuperar notificaciones de las alertas reevaluadas. No recorre todo el histórico de pendientes. |
| `sart.tareas seguimiento` | Ejecutar una revisión adicional de pendientes. | Puede reenviar correos, escalar alertas y avisar al administrador de envíos fallidos. No genera un nuevo pronóstico. |
| `sart.tareas boletin` | Intentar emitir el boletín con los pronósticos disponibles. | Puede llamar al LLM configurado y enviar correos. Un envío ya registrado para esa persona y semana se omite; no genera un nuevo pronóstico. |
| `sart.tareas tc12` | Consultar la evaluación ambiental disponible. | Lee los datos y muestra el resultado; no envía notificaciones ni constituye por sí solo una validación de TC-12. |
| `sart.tareas.umbrales_tras_ingesta` | Recuperar un ciclo anual previamente activado sin reiniciar todo el planificador. | Puede guardar umbrales, estado del ciclo y auditoría. No crea una activación sin evidencia DEIS válida. |
| `sart.catalogo recalcular-umbrales` | Realizar un recálculo extraordinario autorizado. | Genera versiones calculadas y respeta los manuales. No completa el ciclo anual ni sustituye el botón de T7 para restablecer un umbral manual. |

Las cargas desde archivos requieren `--establecimientos`, aunque el catálogo ya exista. Para DEIS, utilice
la publicación completa original: un recorte no acredita que el histórico esté completo. La carga local no
tiene el mismo recorrido de reintentos que la descarga automática.

## 7. Precauciones antes de intervenir

1. Mantenga **un solo planificador por instalación**. No combine el planificador de Compose con otro nativo
   conectado a la misma base. Lanzar una tarea desde `api` tampoco la coordina automáticamente con el planificador.
2. Revise la programación y si hay tareas en curso antes de ejecutar comandos que escriben datos. Los bloqueos
   del ciclo anual no son una protección general contra ejecuciones simultáneas de todas las tareas.
3. No repita ingestas o pronósticos solo para comprobar que la aplicación responde. Utilice primero las
   comprobaciones de salud y calendario.
4. Repetir una corrida puede crear versiones y registros aunque no duplique notificaciones. Las protecciones
   existentes no garantizan un único correo ante cualquier corte entre el envío SMTP y la confirmación en la base.
   No borre notificaciones ni reinicie contadores para forzar otro envío.
5. Reserve `--prueba`, `--fecha` y las herramientas de demostración para entornos aislados. No cambie el reloj
   ni simule una fecha para presentar datos antiguos como actuales. Para la demo, siga el
   [README](../README.md#demostración-con-datos-sintéticos).
6. En demostraciones, compruebe que SMTP apunta a Mailpit y que los enlaces usan la dirección pública de
   esa instalación. Mailpit recibe los mensajes localmente: su recepción no acredita entrega a correos externos.

## 8. Plan de comprobaciones de operación habitual

Los horarios, módulos, argumentos y límites anteriores se contrastaron mediante lectura del código vigente.
**No se ejecutaron comandos operativos ni se intervinieron servicios o bases para redactar esta subtarea.**
Las pruebas existentes sirven de referencia; no sustituyen la comprobación de estas instrucciones.
Los resultados posteriores y lo que sigue pendiente se registran en
[Validación del manual de operación](validacion_operacion.md).

| Comprobación posterior | Entorno y resultado a verificar |
|---|---|
| Controles básicos y calendario en Docker y nativo | Instalación independiente, puertos propios y configuración aislada. Comprobar salud, servicios, prefijos de comandos y salida de `--mostrar`. Incluir los ejemplos nativos en Windows y Linux/macOS. |
| Calendario y continuidad tras errores | Fechas y ejecutor simulados, reutilizando `test_tc13_despliegue.py`. Verificar orden, días y continuidad sin ejecutar realmente las tareas del calendario. |
| Recuperación anual tras interrupción | SQLite y PostgreSQL temporal, reutilizando `test_rf3_activacion_deis.py`. Comprobar evidencia DEIS, recuperación y ausencia de recálculos duplicados. |
| Comandos que escriben o envían | Datos sintéticos y base aislada; transportadores simulados o Mailpit local. Verificar cambios y conteos, sin SMTP externo ni llamadas reales al LLM. |

Para PostgreSQL se reutilizará `crear_base_temporal`, verificando primero la conexión del entorno de pruebas.
Se bloqueará el acceso a R2 real. No se iniciará el calendario completo contra una instalación habitual para
validar este documento: incluye el respaldo, cuyo procedimiento pertenece a la fase 4.

## 9. Consultar e interpretar la salud

Utilice las direcciones de [Comprobaciones básicas](#2-comprobaciones-básicas). Estos ejemplos consultan la
salud a través de la web Docker; en nativo sustituya el puerto 8080 por el de su frontend.

**Windows (PowerShell):**

```powershell
Invoke-RestMethod -Uri 'http://localhost:8080/api/salud' | ConvertTo-Json -Depth 4
```

**Linux/macOS:**

```sh
curl --fail --silent --show-error http://localhost:8080/api/salud
```

| Resultado | Interpretación |
|---|---|
| `estado: "ok"` y componentes de parámetros/base en `"ok"` | La API pudo leer parámetros y realizar una consulta básica a PostgreSQL. No comprueba migraciones, actualidad de datos, planificador ni SMTP. |
| `estado: "degradado"` | Alguna de esas dependencias falló. Lea el componente afectado; HTTP 200 o `curl` sin error no acreditan salud completa. |
| `base_de_datos: "sin configurar…"` o `"sin conexión (…)"` | Falta configuración o no pudo conectarse. La respuesta limita el detalle al tipo de error. |
| Aviso de MFA fijo o fecha simulada | Identifica una configuración local de demostración. Puede aparecer aunque `estado` sea `"ok"`. |
| No responde o devuelve HTML | No se ha comprobado la salud de la API. Verifique que consulta la dirección de la instalación correcta. |

## 10. Consultar los logs

### Docker

Desde la raíz de la instalación, para revisar las últimas 24 horas y un máximo inicial de 100 líneas por servicio:

```sh
docker compose logs --since 24h --tail 100 --timestamps planificador api correo-prueba
```

Para observar nuevas líneas del planificador, sin reiniciarlo:

```sh
docker compose logs --follow --tail 50 --timestamps planificador
```

Salga del seguimiento con `Ctrl+C`; esto termina la consulta, no detiene los contenedores. Las tareas hijas
heredan la salida del planificador, por lo que sus resúmenes aparecen en sus logs. La API y Mailpit tienen
salidas separadas. El planificador imprime sus marcas temporales en UTC, aunque programa en America/Santiago.

Por ejemplo, `ingesta: falló con código 1` indica fallo del comando, no caída de todos los servicios.
`pronostico: terminó bien` debe contrastarse con el resumen de centros y envíos. El límite `--tail` puede
ocultar el inicio de una incidencia; amplíelo si necesita más contexto. La disponibilidad depende de los
contenedores y la conservación de logs de Docker; no existe una política propia de rotación definida por SART.

### Ejecución nativa

Revise la terminal del planificador para tareas programadas, la del comando para ejecuciones manuales y la
de Uvicorn para la API. SART no crea automáticamente un archivo general de logs nativos.

Si la instalación ya conserva la salida en `logs/planificador.log`, puede leerla desde `backend/`:

```powershell
Get-Content -LiteralPath ./logs/planificador.log -Tail 100 -Wait
```

En Linux/macOS, desde esa misma carpeta:

```sh
tail -n 100 -f ./logs/planificador.log
```

Es una ruta de ejemplo, no un archivo garantizado. `Ctrl+C` termina estas consultas. Si no se guardó la
salida de una terminal cerrada, no puede recuperarse como log de SART. Para un próximo arranque nativo
acordado, puede conservarla con redirección, **solo si no existe otro planificador** y la carpeta `logs` ya
está preparada:

```powershell
.venv/Scripts/python.exe -m sart.planificador > ./logs/planificador.log 2>&1
```

```sh
.venv/bin/python -u -m sart.planificador > ./logs/planificador.log 2>&1
```

Estos dos últimos comandos sí inician el planificador y sobrescriben ese archivo: no son consultas ni deben
ejecutarse para inspeccionar uno que ya funciona. Su conservación y rotación deben acordarse para la instalación.
Antes de compartir logs, oculte secretos, datos de contacto y enlaces de acuse que pudieran aparecer.

## 11. Abrir una sesión SQL de solo lectura

Las siguientes consultas son para PostgreSQL 16. No existe una pantalla ni un comando de SART para listar
todas las corridas. Utilice una cuenta técnica autorizada; preferentemente, una con permisos limitados a lectura.
No copie una URL con contraseña en la terminal ni en evidencias. `postgresql+psycopg://…` es una URL de
SQLAlchemy, no una conexión que deba pegarse directamente en `psql`.

**Docker**, desde la raíz del proyecto correcto, usando las variables del contenedor:

```sh
docker compose exec db sh -c 'PGOPTIONS="-c default_transaction_read_only=on" psql -X -P pager=off -U "$POSTGRES_USER" --dbname "$POSTGRES_DB"'
```

**Windows, Linux/macOS nativo**, con el cliente `psql` instalado:

```sh
psql -X -W -P pager=off --dbname "host=127.0.0.1 port=5432 dbname=BASE_VERIFICADA user=USUARIO_AUTORIZADO options='-c default_transaction_read_only=on'"
```

Sustituya `BASE_VERIFICADA`, `USUARIO_AUTORIZADO` y el puerto por los de esa instalación; no use el nombre
de la base habitual por defecto para una prueba. `-W` solicita la contraseña sin incluirla en el comando.
`-X` evita cargar personalizaciones de `psql` y `-P pager=off` desactiva el paginador. Mantenga las opciones
antes de la conexión: el cliente Windows puede ignorarlas si se colocan después de un argumento posicional.
El cliente debe estar en el `PATH`; en caso contrario, utilice su ruta completa (en PowerShell, anteponga
`&` a una ruta entre comillas). Ambos ejemplos solicitan modo de solo lectura para la sesión.

`-W` solicita la contraseña de forma **interactiva**, incluso si la conexión no la necesita. No utilice
esa variante en un lote sin terminal. Para una automatización autorizada, use `-w` y configure previamente
la autenticación por el mecanismo seguro acordado: `-w` evita la pregunta y falla si falta la contraseña
necesaria; no desactiva la autenticación. No incluya contraseñas en los argumentos. En el ensayo aislado se
usó `-w` con autenticación local `trust`, exclusiva de ese clúster; no es una recomendación para producción.

Antes de consultar tablas, pegue este bloque en `psql`:

```sql
SELECT current_database() AS base, current_user AS usuario,
       inet_server_addr() AS servidor, inet_server_port() AS puerto,
       current_setting('transaction_read_only') AS solo_lectura;
```

Continúe solo si la base, usuario y servidor son los previstos y `solo_lectura` es `on`. Dentro del contenedor,
el puerto del servidor es 5432 y una conexión por socket puede mostrar servidor/puerto nulos; no confunda eso
con el puerto publicado al equipo. Si el destino no coincide, salga con `\q`. No cambie la conexión ni el modo
de lectura dentro de esta sesión. Todas las consultas siguientes se pegan en esa misma sesión y son `SELECT`.
Al terminar, salga con `\q`.

## 12. Revisar corridas y actualidad de los datos

### Últimas ejecuciones y errores

```sql
SELECT id, tarea, fuente,
       inicio AT TIME ZONE 'America/Santiago' AS inicio_local,
       fin AT TIME ZONE 'America/Santiago' AS fin_local,
       estado, filas, mensaje
FROM corrida
ORDER BY inicio DESC, id DESC
LIMIT 30;
```

| Campo o valor | Cómo interpretarlo |
|---|---|
| `tarea` | Por ejemplo, `descarga_y_carga`, `carga_consultas`, `pronostico_semanal`, `alerta_ambiental_diaria` o `recalculo_umbrales` extraordinario. |
| `fuente` | En descarga: `DEIS`, `SINCA/Kingston College`, `Open-Meteo/clima` o `Open-Meteo/pronostico`, entre otras estaciones. Puede estar vacía en cálculos. Las cargas locales usan otras etiquetas, como `SINCA` u `Open-Meteo`. |
| `inicio_local` / `fin_local` | Fechas convertidas a Santiago. No son la fecha de los datos de origen. |
| `exitosa` | Terminó el bloque registrado. No demuestra que los datos sean recientes ni que el envío posterior funcionara. |
| `fallida` | Se registró una excepción; `mensaje` conserva tipo y detalle, limitado a 2.000 caracteres. No todo error deja un diagnóstico completo. |
| `en_curso`, sin fin | Puede seguir trabajando o haber quedado interrumpida. Requiere contrastar con proceso y logs. |
| `filas` | Registros procesados; en pronóstico, cantidad de pronósticos; en ambiental, promedios calculados. No necesariamente filas nuevas ni número de correos. Nulo no equivale a cero. |
| `mensaje` | Resumen del cálculo o error, cuando existe. Puede estar vacío incluso en una carga exitosa. |

Para revisar una fuente concreta, por ejemplo DEIS:

```sql
SELECT id, tarea, inicio AT TIME ZONE 'America/Santiago' AS inicio_local,
       estado, filas, mensaje
FROM corrida
WHERE fuente = 'DEIS'
ORDER BY inicio DESC, id DESC
LIMIT 10;
```

Dos últimas corridas terminadas fallidas, sin un éxito entre ellas, explican el aviso de fallos consecutivos.
Los reintentos HTTP internos no son corridas independientes y `en_curso` no cuenta para esa racha.

### Posibles interrupciones

```sql
SELECT id, tarea, fuente, inicio AT TIME ZONE 'America/Santiago' AS inicio_local,
       CURRENT_TIMESTAMP - inicio AS tiempo_desde_inicio, filas
FROM corrida
WHERE estado = 'en_curso' AND fin IS NULL
ORDER BY inicio;
```

Una fila antigua tras un apagado es una señal para investigar, no prueba suficiente de interrupción.
No hay caducidad automática ni un plazo universal que permita declararla fallida. Compruebe si el proceso
continúa y qué alcanzó a registrar; no edite su estado desde SQL. Un fallo anterior a conectar con la base
puede aparecer solo en consola, sin fila en `corrida`.

### Datos recientes frente a ejecución reciente

```sql
SELECT anio, semana, centros_reportados, completa,
       cargada_en AT TIME ZONE 'America/Santiago' AS registro_creado_local
FROM semana_carga
ORDER BY anio DESC, semana DESC
LIMIT 8;

SELECT e.nombre AS estacion, e.fuente, m.tipo, m.origen,
       MAX(m.fecha_hora) AT TIME ZONE 'America/Santiago' AS ultima_fecha_dato
FROM medicion AS m
JOIN estacion AS e ON e.id = m.estacion_id
GROUP BY e.nombre, e.fuente, m.tipo, m.origen
ORDER BY e.nombre, m.tipo, m.origen;

SELECT anio, semana, COUNT(*) AS pronosticos_vigentes,
       MIN(fecha_corte) AS corte_mas_antiguo, MAX(fecha_corte) AS corte_mas_reciente,
       MAX(creado_en) AT TIME ZONE 'America/Santiago' AS ultima_creacion_local
FROM pronostico
WHERE vigente IS TRUE
GROUP BY anio, semana
ORDER BY anio DESC, semana DESC
LIMIT 8;
```

Ejemplo ilustrativo, no resultado medido: una descarga exitosa de hoy con datos hasta una semana anterior
no acredita información de la semana actual. En `semana_carga`, `completa = false` indica evaluación
incompleta y nulo significa sin evaluar. `cargada_en` corresponde a la creación de la marca y no se actualiza
en cada reevaluación: no acredita la última ingesta ni sustituye al año y semana de los datos. La marca no
certifica que cada centro tenga todos los datos necesarios.

En mediciones, distinga `observado` de `pronostico`: una fecha futura de un pronóstico no acredita una
observación reciente. El máximo tampoco prueba continuidad, cobertura de todas las estaciones ni calidad
de cada registro; las estaciones sin mediciones no aparecen. La consulta puede recorrer muchas mediciones.
En pronósticos, `vigente` identifica una versión por centro/semana, no necesariamente la semana actual.
Contraste con las fechas y avisos de la interfaz: SART utiliza semanas domingo–sábado, no la numeración ISO
de PostgreSQL. No transforme ausencias en cero ni concluya que todos los centros están cubiertos por un total.

## 13. Comprobar notificaciones, boletines y seguimiento

El lugar de comprobación depende de la operación:

| Operación | Registro disponible |
|---|---|
| Envío inicial de alertas | Tabla `notificacion`: estado, intentos y fechas. Resumen RF-5 en la salida del comando semanal/ambiental. |
| Boletín | Conteos en consola y auditoría `enviar_boletin` cuando el envío fue registrado como exitoso. No tiene una corrida propia ni una fila en `notificacion`. |
| Seguimiento | Conteos en consola, fechas/estados de notificación y auditorías de acciones realizadas. No tiene una corrida propia. |

Últimas notificaciones, sin correos, nombres ni tokens:

```sql
SELECT id, alerta_id, estado, intentos,
       fecha_envio AT TIME ZONE 'America/Santiago' AS envio_local,
       fecha_confirmacion AT TIME ZONE 'America/Santiago' AS confirmacion_local,
       fecha_reenvio AT TIME ZONE 'America/Santiago' AS reenvio_local,
       fecha_escalamiento AT TIME ZONE 'America/Santiago' AS escalamiento_local
FROM notificacion
ORDER BY fecha_envio DESC, id DESC
LIMIT 30;
```

Puede añadir `WHERE alerta_id = 123` antes de `ORDER BY`, sustituyendo 123 por el identificador investigado.
`enviada` acredita aceptación del envío por el transportador, no lectura ni llegada a la bandeja final;
`confirmada` requiere fecha de acuse. `reenviada` y `escalada` no equivalen a confirmación. `fallida` conserva
la fecha del intento y su contador: `fecha_envio` por sí sola no prueba un envío exitoso. Los intentos son del
envío inicial; no contabilizan todos los intentos de recordatorio o escalamiento.

Una alerta puede tener varias notificaciones. Consulte su significado en
[Notificación y acuse](manual_usuario.md#notificación-y-acuse); T8 permite comprobar demanda por rol, pero no
es un registro de todas las tareas ni del historial ambiental. No use `SELECT *` sobre notificaciones o usuarios.

Boletines registrados y acciones de seguimiento de los últimos siete días:

```sql
SELECT fecha AT TIME ZONE 'America/Santiago' AS fecha_local,
       accion, entidad, entidad_id,
       CASE WHEN accion = 'enviar_boletin' THEN valor_nuevo->>'origen' END AS redaccion,
       CASE WHEN accion = 'enviar_boletin' THEN valor_nuevo->>'centros' END AS centros
FROM auditoria
WHERE fecha >= CURRENT_TIMESTAMP - INTERVAL '7 days'
  AND accion IN ('enviar_boletin', 'reenviar_notificacion',
                 'escalar_notificacion', 'avisar_fallida_administrador')
ORDER BY fecha DESC, id DESC
LIMIT 50;
```

En boletín, `entidad_id` identifica semana y cuenta mediante identificadores, y `redaccion` distingue
`llm` de `plantilla`. En seguimiento, `entidad_id` identifica la notificación afectada. Una auditoría de
escalamiento no demuestra que todos los subdirectores recibieran correo: basta un envío exitoso para
registrar la acción. La ausencia de auditoría no distingue entre tarea no ejecutada, ningún caso elegible
o fallo; el filtro temporal y el límite también pueden excluir resultados.

Contraste con los conteos de consola: RF-5 informa enviados y fallidos; boletín informa `enviados`,
`ya_enviados`, `sin_pronostico`, `correos_fallidos` y `con_llm`; seguimiento informa `reenviadas`, `escaladas`,
`fallidas_avisadas`, `correos_fallidos` y `sin_subdirector` (se imprimen con espacios en lugar de guiones bajos).
Un código de salida cero puede coexistir con correos fallidos. No hay un detalle persistido completo del
error SMTP para cada intento. En Mailpit, revisar el mensaje recibido acredita entrega local; abrirlo no
confirma el acuse. No genere un nuevo envío ni confirme una notificación para comprobar registros.

Ejemplo ilustrativo: `pronostico_semanal` con `estado = 'exitosa'` y `filas = 31`, seguido de un resumen
RF-5 con dos correos fallidos, indica que el cálculo terminó y hubo problemas de envío. No son dos corridas
de pronóstico fallidas. Al compartir resultados SQL, revise también los mensajes libres para ocultar
información sensible; no publique una salida completa sin revisarla.

## 14. Consultar el ciclo anual de umbrales

```sql
SELECT anio, estado, intentos,
       ultimo_intento_en AT TIME ZONE 'America/Santiago' AS intento_local,
       completado_en AT TIME ZONE 'America/Santiago' AS completado_local,
       fecha_corte, evidencia_corrida_id, ultimo_error,
       resumen->>'activacion_deis_id' AS corrida_deis_activadora,
       resumen->>'guardados' AS guardados,
       resumen->>'manuales_respetados' AS manuales_respetados,
       resumen->>'sin_historia' AS sin_historia,
       resumen->>'cubierto_por_anio' AS cubierto_por_anio,
       resumen->'causa'->>'etapa' AS etapa_del_error
FROM ciclo_anual_umbrales
ORDER BY anio DESC
LIMIT 10;
```

`pendiente` puede indicar falta de historia suficiente o un fallo; lea `ultimo_error`, etapa e intentos.
`completado` acredita el cierre persistido, aunque se hayan respetado manuales u omitido centros sin historia.
Los valores de `manuales_respetados` y `sin_historia` son identificadores internos de centro, no códigos DEIS.
`cubierto_por_anio` indica cobertura por un ciclo posterior, sin otro recálculo histórico independiente.
`activacion_deis_id` identifica la ingesta activadora; `evidencia_corrida_id` puede acreditar un recálculo
previo y no debe confundirse con ella. Campos JSON ausentes o nulos no equivalen a cero. No hay estado
persistido `en_curso` del ciclo anual ni panel web de su finalización global.

Para revisar eventos del ciclo, incluidos intentos anteriores:

```sql
SELECT fecha AT TIME ZONE 'America/Santiago' AS fecha_local,
       accion, entidad_id AS anio,
       valor_nuevo->>'intento' AS intento,
       valor_nuevo->'causa'->>'tipo' AS tipo_error,
       valor_nuevo->'causa'->>'etapa' AS etapa
FROM auditoria
WHERE entidad = 'ciclo_anual_umbrales'
ORDER BY fecha DESC, id DESC
LIMIT 30;
```

Una tabla de ciclos vacía no demuestra un fallo: puede no existir activación válida desde marzo. Las
consultas reflejan lo confirmado en la base; una operación todavía sin confirmar puede no verse. El tipo
y etapa del error se conservan cuando fue posible registrar el fallo, sin garantizar diagnóstico tras toda
interrupción abrupta. Esta revisión no ejecuta la recuperación descrita en
[Límites del planificador y recuperación anual](#4-límites-del-planificador-y-recuperación-anual).

## 15. Plan de comprobaciones de revisión de registros

Esta ampliación se contrastó con los modelos y las funciones que escriben los registros. No se consultaron
bases existentes ni se ejecutaron comandos contra servicios para redactarla. Se planificaron estas
comprobaciones aisladas; su ejecución y pendientes constan en [el registro de validación](validacion_operacion.md):

- Comandos de salud, estado degradado y lectura de JSON en Windows y Linux/macOS.
- Logs Docker, consulta nativa y captura de salida, sin iniciar un segundo planificador ni sobrescribir logs habituales.
- Conexión `psql` en ambas modalidades, identidad de la base y `solo_lectura = on`; ejecución de todos los `SELECT` sobre PostgreSQL 16 temporal.
- Interpretación de casos controlados: éxito con datos antiguos, fuente fallida, corrida interrumpida, medición faltante y versión vigente de una semana anterior.
- Correspondencia de conteos, estados y auditorías con envíos simulados; boletín con plantilla y seguimiento sin duplicados, sin SMTP externo ni llamadas reales al LLM.
- Ciclos pendientes, completados, sin historia y cubiertos por otro año, con fechas simuladas y sin modificar el reloj del equipo.

Se reutilizarán las pruebas y el aislamiento identificados en la sección 8. Los ejemplos de interpretación
son ilustrativos y no se presentan como resultados de una nueva ejecución. Para actuar sobre las incidencias,
consulte los [procedimientos siguientes](#16-preparar-la-intervención).

## 16. Preparar la intervención

Estos procedimientos orientan al responsable técnico; no autorizan a alterar datos ni a cambiar reglas del
modelo. Antes de actuar:

- Identifique instalación, base, hora local, tarea y fuente. Use las consultas de lectura de las secciones
  [11](#11-abrir-una-sesión-sql-de-solo-lectura) y [12](#12-revisar-corridas-y-actualidad-de-los-datos), y los
  [logs](#10-consultar-los-logs). No borre registros de una ejecución incompleta.
- Compruebe si sigue trabajando otro proceso. No repita comandos mientras haya una ejecución equivalente
  ni los lance cerca de su horario sin coordinarlo; siga las [precauciones](#7-precauciones-antes-de-intervenir).
- Corrija solo problemas de conexión o configuración cuyo valor correcto esté verificado. Los cambios de
  formato, algoritmo, límites de calidad o política de reenvío requieren revisión del equipo mantenedor.
- Si hace falta repetir una tarea después de corregir la causa, utilice el módulo indicado con el
  [prefijo de su modalidad](#6-comandos-manuales). Todos los comandos de procesamiento pueden escribir datos;
  varios también envían correos. Repita solo la tarea necesaria y compruebe su resultado antes de continuar.

Para escalar, comunique versión de SART, tarea/fuente, identificadores de corrida o alerta, fechas, mensaje
depurado, alcance del problema y acciones ya realizadas. No envíe `.env`, contraseñas, claves ni tokens de
acuse. Si afecta a la disponibilidad de la información o a avisos necesarios, informe también al responsable
operativo acordado, sin afirmar que los datos o correos están disponibles mientras no lo haya comprobado.

## 17. Procedimientos por situación

### 17.1. DEIS: fallo de descarga o publicación incompleta

1. **Detectar:** revise `descarga_y_carga` con fuente `DEIS`, errores de consola y las últimas semanas de
   `semana_carga`. Una semana incompleta puede coexistir con una ingesta exitosa.
2. **Revisar:** examine mensaje, fecha de la publicación, catálogo y `descarga.deis_url`. Distinga un fallo
   HTTP de columnas incompatibles, ausencia de registros utilizables o publicación todavía incompleta.
3. **Automático:** con la configuración actual hay un intento inicial y tres reintentos. Ante los errores
   gestionados conserva los datos anteriores y no publica el candidato rechazado. RB-4 evalúa semanas
   incompletas; el cálculo utiliza la última completa. Tras dos corridas fallidas consecutivas de esa fuente
   aparece un aviso en consola, sin correo automático de ingesta.
4. **Intervenir:** si el proveedor aún no publicó datos completos, espere la próxima publicación; no fuerce
   su aceptación. Tras corregir una conexión o URL verificada, espere la ingesta programada o ejecute una vez
   `sart.tareas.descarga` si hay una necesidad operativa. Procesa todas las fuentes. Si dispone de una copia
   completa verificada, la carga local debe seguir `sart.catalogo cargar` y sus argumentos de la sección 6.
5. **Comprobar:** confirme nueva corrida exitosa, registros aceptados y semanas efectivamente disponibles.
   Solo vuelva a ejecutar `sart.tareas semanal` si es necesario actualizar un pronóstico y ya existen datos
   adecuados; una nueva descarga no lo recalcula por sí sola. Revise también el ciclo anual si se activó.
6. **Escalar:** si cambió el contrato de columnas, persiste el fallo, faltan centros sin explicación o la
   publicación está completa pero RB-4 la rechaza. No recorte el archivo ni cambie la cobertura mínima para aceptarlo.

### 17.2. SINCA: descarga fallida o mediciones antiguas

1. **Detectar:** busque corridas fallidas `SINCA/nombre de estación`, `SIN URL CONFIGURADA` y zonas con datos
   insuficientes. Compruebe la fecha del dato observado; una descarga exitosa puede traer mediciones antiguas.
2. **Revisar:** contraste estación, URL, catálogo y fecha de última medición. La descarga aplica actualmente
   un margen de dos días; no es garantía de publicación diaria. Distinga una estación omitida de una fuente caída.
3. **Automático:** reintenta la descarga y conserva el dato anterior ante errores gestionados. En la vía
   ambiental SINCA, busca observaciones utilizables de los últimos siete días; si falta la estación asignada,
   intenta Kingston College. Si tampoco hay dato reciente de respaldo, informa insuficiencia y omite esa zona.
4. **Intervenir:** si hay datos publicados dentro del rango solicitado y se corrigió la causa, espere la
   descarga programada o repita `sart.tareas.descarga` de forma controlada. Después, solo si hace falta evaluar
   esos nuevos datos, ejecute `sart.tareas ambiental`. No cambie la fecha de la medición ni amplíe su vigencia
   para ocultar el atraso. Un cambio de estación o del margen requiere verificación y coordinación.
5. **Comprobar:** revise corrida, fecha/origen de la medición, fuente utilizada por la corrida ambiental y
   zonas todavía insuficientes. Cero alertas puede ser correcto si las concentraciones son normales.
6. **Escalar:** si la fuente oficial está disponible pero SART no la acepta, faltan columnas o la estación
   de respaldo no existe. Un atraso del proveedor que impida información útil debe comunicarse, sin inventar datos.

### 17.3. Open-Meteo y límites del respaldo ambiental

1. **Detectar:** revise por separado `Open-Meteo/clima` y `Open-Meteo/pronostico`, sus fechas y el resumen
   ambiental. El éxito de una no compensa el fallo de la otra.
2. **Revisar:** compruebe URL, conexión, respuesta, punto geográfico y cobertura horaria. El clima histórico
   se solicita actualmente con siete días de margen; el pronóstico es otro conjunto de datos. Consulte
   `sart.tareas tc12` si necesita conocer la evaluación disponible, sin interpretar su ejecución como validación.
3. **Automático:** reintenta y conserva los datos previos ante errores gestionados. RF-4 selecciona la vía
   pronosticada cuando la evaluación TC-12 cumple; si no cumple o no puede evaluarse, usa SINCA. **Un error
   HTTP de Open-Meteo no fuerza por sí solo SINCA**: si se seleccionó pronóstico y falta cobertura, puede
   informar datos insuficientes. El respaldo de Kingston pertenece a la vía observada de SINCA.
4. **Intervenir:** tras corregir una causa verificable, espere la ingesta o repita `sart.tareas.descarga`.
   Reevalúe con `sart.tareas ambiental` únicamente si los datos ya están disponibles y necesita actualizar
   el resultado. Para fallos de clima que afecten a demanda, siga también el caso 17.4.
5. **Comprobar:** contraste éxito de cada fuente, fechas observadas frente a pronosticadas, cobertura por
   zona y fuente realmente utilizada en el resumen. La desaparición de un error HTTP no acredita datos suficientes.
6. **Escalar:** si cambió la respuesta, persiste la insuficiencia o se necesita otra política de respaldo.
   No baje el criterio de TC-12 ni copie una serie a otras zonas para habilitar alertas.

### 17.4. Datos desactualizados o insuficientes para pronosticar

1. **Detectar:** revise avisos de pronóstico desactualizado, centros sin historia, sin datos recientes,
   sin umbral o sin dotación. Son situaciones distintas; consulte el resumen `pronostico_semanal` y la interfaz.
2. **Revisar:** contraste semana objetivo con semana actual, última semana completa y datos del centro.
   Compruebe historia válida, rezagos necesarios y configuración vigente, sin modificar observaciones.
3. **Automático:** utiliza la última semana completa, omite centros sin datos suficientes y no emite nuevas
   alertas de demanda con pronóstico desactualizado. No arrastra automáticamente mediciones antiguas para
   completar rezagos. La falta de umbral o de supuestos de dotación puede dejar esos resultados vacíos sin
   impedir que exista un pronóstico.
4. **Intervenir:** atienda primero la fuente afectada. Si todavía no hay historia suficiente, informe esa
   limitación; repetir el cálculo no crea historia. Con datos nuevos ya aceptados, ejecute `sart.tareas semanal`
   solo cuando deba actualizar el resultado. Para umbrales y supuestos, use los controles autorizados de T7
   explicados en el manual de usuario, con motivo y valores respaldados.
5. **Comprobar:** revise nueva semana, corte, centros procesados y avisos restantes; compruebe por separado
   clasificación, dotación y correo. Un centro con umbral recién guardado necesita un cálculo posterior para utilizarlo.
6. **Escalar:** si faltan pronósticos pese a disponer de los datos requeridos, hay resultados incoherentes
   o sería necesario imputar datos o cambiar el modelo. No reduzca las 52 semanas ni simule la fecha para forzar resultados.

### 17.5. Correos fallidos y agotamiento de intentos

1. **Detectar:** revise conteos de correos fallidos y las notificaciones de la
   [sección 13](#13-comprobar-notificaciones-boletines-y-seguimiento). No recibir correo no implica necesariamente fallo SMTP.
2. **Revisar:** identifique alerta, destinatarios activos y asignaciones desde Administración, estado e
   intentos. Verifique servicio SMTP, configuración efectiva y URL pública según modalidad; en Compose rige
   Mailpit interno. No muestre credenciales ni tokens. La causa SMTP de cada intento no se conserva íntegramente.
3. **Automático:** el envío inicial intenta hasta tres veces en total con la configuración actual y deja
   `fallida` al agotarlas. El seguimiento no reenvía esa notificación agotada: intenta avisar a administradores
   activos, registrándolo cuando logra el envío. Si falla el propio SMTP, ese aviso tampoco llegará.
4. **Intervenir:** corrija la causa verificable y compruebe los estados antes de repetir. Con intentos
   disponibles, un envío fallido solo se recupera si otra corrida vuelve a seleccionar esa alerta y destinatario.
   En demanda puede omitirse una alerta ya notificada a otro destinatario; en ambiental solo se reevalúan los
   casos del recorrido actual. No existe un comando general para reenviar todo. Con intentos agotados, comunique
   el caso y coordine la continuidad por el canal institucional acordado; no borre filas ni reinicie contadores.
5. **Comprobar:** contraste conteos, estado persistido y recepción en el transporte utilizado. La aceptación
   SMTP no prueba lectura; Mailpit solo prueba recepción local. Un problema de enlace no se corrige reenviando
   mientras la URL pública siga equivocada. No confirme un acuse en nombre del destinatario.
6. **Escalar:** si se agotaron intentos, hay destinatarios pendientes que el recorrido ya no selecciona,
   se sospechan duplicados o persiste el fallo tras corregir SMTP. No aumente el máximo para eludir el límite existente.

### 17.6. Planificador interrumpido o tarea omitida

1. **Detectar:** contraste servicios/procesos, calendario, logs y registros esperados. La ausencia de una
   fila no prueba omisión del boletín o seguimiento, que no tienen una corrida propia.
2. **Revisar:** anote intervalo de detención, hora de Santiago y si hay procesos todavía activos o registros
   `en_curso`. Una tarea lenta puede retrasar otras; una corrida antigua sin fin no debe corregirse con SQL.
3. **Automático:** Docker aplica su política de reinicio cuando corresponde; no inicia servicios detenidos
   expresamente por esa política. Al arrancar, el planificador intenta recuperar ciclos anuales activados,
   pero no reproduce todas las tareas perdidas. El seguimiento evalúa vencimientos al volver a ejecutarse.
4. **Intervenir:** si comprobó que está detenido, con base y API disponibles, puede iniciar el servicio
   Docker existente con `docker compose start planificador` desde la raíz correcta. En nativo, use
   `sart.planificador` con el prefijo de la sección 6, sin otro activo. Si faltan contenedores o configuración,
   siga el README; no reconstruya toda la instalación solo para inspeccionarla. Valore cada tarea omitida:
   ingesta antes de pronóstico; boletín después de un pronóstico válido. No ejecute toda la lista sin comprobar necesidad.
5. **Comprobar:** observe la programación posterior y los resultados de cada tarea necesaria. Verifique
   por separado recuperación anual y envíos; un planificador activo no demuestra que se repuso lo perdido.
6. **Escalar:** si se detiene repetidamente, existen procesos duplicados, no puede determinar qué quedó
   confirmado o necesita una política de recuperación no implementada. No mate procesos ni elimine registros a ciegas.

**Aviso por correo con Healthchecks.io (RF-1 E1, pendientes #72).** Con `HC_PING_URL` en el `.env`, el
planificador avisa a Healthchecks el inicio y el código de salida de cada tarea, y Healthchecks escribe al
administrador si una falla o no llega a su hora. Para activarlo, una vez:

1. Crear una cuenta gratuita en healthchecks.io con el correo del administrador y un proyecto «SART».
2. En *Settings*, crear la *Ping key* y poner `HC_PING_URL=https://hc-ping.com/<ping key>` en el `.env` del
   servidor; luego `docker compose up -d planificador`.
3. Las revisiones `sart-<tarea>` aparecen solas tras su primera corrida (la de `sart-seguimiento`, dentro de la
   hora). En cada una, ajustar *Schedule* con zona `America/Santiago`: `sart-seguimiento` cada 1 h;
   `sart-respaldo`, `sart-ingesta` y `sart-alerta_ambiental` cada 1 día; `sart-pronostico` y `sart-boletin` cada
   7 días; *Grace* de 1 h para todas. Sin este ajuste, las semanales quedarían «caídas» al segundo día.

El correo de Healthchecks dice qué tarea falló, no por qué: el motivo está en los logs (sección 10) y en las
corridas (sección 12). Solo llegan el nombre de la tarea y el código, sin datos (RNF-S-5).

### 17.7. Recálculo anual de umbrales fallido o pendiente

1. **Detectar:** consulte el [estado y la auditoría anual](#14-consultar-el-ciclo-anual-de-umbrales),
   logs y avisos del pronóstico sobre uso del umbral anterior.
2. **Revisar:** compruebe año, ingesta DEIS activadora, intentos, `ultimo_error`, etapa y centros sin historia.
   Un ciclo pendiente sin datos suficientes no equivale a excepción; antes de marzo puede no existir activación.
3. **Automático:** conserva los umbrales manuales. Ante un fallo de cálculo revierte los cambios de ese
   intento y deja el ciclo pendiente cuando puede registrar el diagnóstico. La ingesta DEIS confirmada no se
   deshace; la programación continúa y el pronóstico utiliza el umbral anterior vigente, si existe. Se intenta
   recuperar al arrancar el planificador o tras otra ingesta válida, incluso después de marzo.
4. **Intervenir:** atienda la causa indicada. Si faltan datos, espere una ingesta válida; no repita el
   cálculo indefinidamente. Tras corregir un fallo, si hay activación pendiente verificada y no hay ejecución
   concurrente, utilice `sart.tareas.umbrales_tras_ingesta`; no es necesario reiniciar todos los servicios.
   No use `recalcular-umbrales` ni el restablecimiento individual de T7 para simular el cierre anual.
5. **Comprobar:** confirme estado, intento, corte, omisiones justificadas y versiones correspondientes.
   Cero umbrales guardados puede ser correcto cuando se respetaron manuales o se acreditó evidencia previa.
   Si no hay centros elegibles por historia, es correcto que siga pendiente; no lo marque completado manualmente.
6. **Escalar:** si persiste la misma etapa de fallo, falta evidencia de activación pese a una ingesta válida,
   aparece un cierre incoherente o se alteró un manual. No toque estados, auditorías ni versiones desde SQL.

### 17.8. Boletín no generado o no enviado

1. **Detectar:** revise salida de `boletin`, conteos y auditorías `enviar_boletin`, como indica la sección 13.
   Que no aparezca en `corrida` es normal. Un correo con plantilla no es por sí solo un fallo.
2. **Revisar:** compruebe pronósticos vigentes y no desactualizados, destinatarios activos, centros asignados,
   URL pública y SMTP. Si se esperaba LLM, revise su configuración y disponibilidad sin exponer la clave.
3. **Automático:** sin LLM o ante fallo o texto inválido, utiliza plantilla. Omite destinatarios sin
   pronóstico utilizable y los boletines ya enviados a esa persona/semana. Los intentos SMTP se limitan por
   envío; los fallos no crean una auditoría de éxito. No hay recuperación general del boletín perdido al reiniciar.
4. **Intervenir:** si faltan pronósticos, resuelva primero el caso 17.4. Corregida una causa de configuración
   o transporte, ejecute `sart.tareas boletin` solo si corresponde emitirlo y no hay otro ejecutándose. Puede
   intentar los envíos aún no registrados; cada ejecución puede volver a intentar SMTP y llamar al LLM.
   No borre auditorías para reenviar boletines ya enviados ni añada una clave de pago solo para obtener texto.
5. **Comprobar:** revise `enviados`, `ya_enviados`, `sin_pronostico`, `correos_fallidos` y origen de redacción
   en auditoría; contraste cifras y recepción. No exija `con_llm` mayor que cero si se utilizó correctamente la plantilla.
6. **Escalar:** si la plantilla o el mensaje contiene cifras/niveles incorrectos, no sale con datos adecuados,
   hay envíos duplicados o el requisito operativo exige LLM y no puede utilizarse. Detalle el problema sin reenviar datos sensibles.

## 18. Escenarios de validación de gestión de fallos

Los procedimientos se contrastaron con el código durante la redacción. La validación práctica posterior
se registra en [validacion_operacion.md](validacion_operacion.md), separando pruebas automatizadas,
comandos comprobados y pendientes. Los escenarios previstos son:

| Situación | Ensayo aislado y resultado a comprobar |
|---|---|
| DEIS | Fallo transitorio y persistente, columna incompatible y semana incompleta. Verificar reintentos, conservación del dato anterior y aviso de consola, sin confundir éxito de carga con actualidad. |
| SINCA | Estación caída, omitida o sin observación reciente; respaldo válido y ausente. Comprobar fuente, fecha, zonas insuficientes y ausencia de alertas inventadas. |
| Open-Meteo | Fallos independientes de clima/pronóstico y cobertura horaria insuficiente, con TC-12 cumplido, no cumplido e imposible de evaluar. Verificar que no existe conmutación universal por fallo HTTP. |
| Pronóstico | Historia insuficiente, rezago requerido ausente, semana antigua, falta de umbral y horas de SUR indefinidas. Comprobar omisiones y avisos sin desactivar validaciones. |
| Correo | Fallo transitorio, intentos agotados, varios destinatarios con éxito parcial y aviso al administrador. Comprobar selección limitada de pendientes y ausencia de reinicio de contadores. |
| Interrupción | Detención y arranque aislados, tarea lenta y horario perdido. Comprobar una sola instancia y que no se reproducen automáticamente todas las tareas omitidas. |
| Ciclo anual | Corte después de confirmar DEIS, fallo de cálculo, falta de historia y reintento sin nueva ingesta. Verificar reversión, persistencia, respeto de manuales y conservación del historial de T8. |
| Boletín | LLM ausente, fallido o con texto inválido; sin pronósticos; SMTP fallido y repetición. Verificar plantilla, conteos y auditoría, sin duplicar envíos ya registrados. |

Se reutilizarán las pruebas de descarga, RF-4/RF-5, seguimiento, boletín y activación anual existentes,
además de `crear_base_temporal` para PostgreSQL 16. Se bloquearán SMTP externo, R2 real y llamadas reales
al LLM. El calendario se simulará con un ejecutor controlado para no lanzar respaldos; los ensayos de
arranque se prepararán con configuración aislada. No se modificarán el reloj ni los servicios habituales.
Los respaldos quedan fuera de los ensayos anteriores; su creación y verificación se explican a continuación.
La restauración, recuperación de fuentes y rollback se describen en las secciones 23 a 26.

## 19. Alcance y requisitos de los respaldos

El respaldo protege el estado propio de SART en PostgreSQL. No es una copia completa del servidor ni de
todos los archivos necesarios para reinstalarlo. El alcance actual se define en `respaldo.tablas_sin_datos`
de [config/parametros.yaml](../config/parametros.yaml).

| Contenido | Tratamiento actual |
|---|---|
| Cuentas, asignaciones de centros, aceptaciones y configuración MFA almacenada en la base | Se incluyen, junto con sus datos personales y credenciales almacenadas. El archivo requiere acceso restringido. |
| Catálogo, umbrales, parámetros ajustados y control del ciclo anual | Se incluyen sus versiones y registros persistidos. |
| Pronósticos, dotaciones, alertas, notificaciones, acuses, auditoría y corridas | Se incluyen. También se guarda la versión de migraciones de la base. |
| `consulta_semanal` y `medicion` | Solo se guarda su estructura; sus filas se excluyen porque proceden de fuentes públicas. No se excluyen todas las tablas ambientales: `pronostico_ambiental` sí se incluye. |
| Archivos de `datos/`, boletines u otros archivos fuera de PostgreSQL | No se incluyen en el `.dump`. |
| `.env`, YAML, código, imágenes, claves R2 y clave de cifrado | No se incluyen. Deben conservarse por separado según el procedimiento que acuerde la institución. |
| Propietarios y permisos PostgreSQL | El comando omite propietarios y privilegios; no respalda los roles globales del servidor. |

El archivo local `.dump` **no está cifrado por este mecanismo**. La copia que se envía a R2 sí se cifra.
No publique respaldos ni sus contenidos en Git, incidencias, correos de soporte o carpetas compartidas sin
autorización. Excluirlos de Git no sustituye los permisos del almacenamiento.

### Objetivos y evidencia disponible

RNF-D-2 exige **RPO de 24 horas** (pérdida máxima de datos medida en tiempo) y **RTO de 2 horas** (tiempo
para recuperar el servicio, incluida la recuperación de fuentes públicas). La copia debe estar fuera del
proveedor de la base. La institución debe confirmar esa independencia para su despliegue concreto.

| Objetivo | Evidencia registrada | Qué no demuestra |
|---|---|---|
| RPO ≤ 24 h | Horario diario configurado; el 06/12/2026 se observó una copia remota de 5 h 53 min de antigüedad. | No acredita continuidad diaria, ausencia de tareas omitidas ni disponibilidad permanente de copias recuperables. |
| RTO ≤ 2 h | Simulacro local registrado de 59 s; ensayo desde R2 del 06/12/2026 de 89,39 s; recuperación local sintética de 4.3 del 07/12/2026 de **66,30 s**, incluida recarga y comprobaciones de datos y API. | No acredita recuperación integral de producción ni tiempos con un volumen representativo y todos los servicios afectados. El alcance exacto de cada medición está en su registro. |

Consulte la [evidencia y sus límites](avance.md#respaldo-externo-de-la-base-de-datos--rnf-d-2--tc-14-06122026)
y [TC-14](estado_tc.md). No use el tamaño histórico de 0,1 MB como garantía de capacidad futura. Deben
validarse volumen, crecimiento, costos y tiempos representativos.

## 20. Crear y localizar respaldos

### Requisitos y precauciones

1. Identifique la instalación y base según las [secciones 1](#1-identificar-la-instalación-y-su-modalidad)
   y [11](#11-abrir-una-sesión-sql-de-solo-lectura). Revise también el destino de archivos y el almacenamiento
   remoto antes de crear una copia: el comando puede aplicar retención y borrar copias antiguas.
2. Compruebe permisos para leer los datos y registrar la corrida en la base, espacio para el `.dump` y,
   si usa R2, para una copia cifrada temporal. La carpeta debe ser escribible por quien ejecuta la tarea.
3. Utilice las dependencias del backend y los clientes PostgreSQL 16. La imagen incluye esos clientes;
   en nativo, `pg_dump` debe estar en el `PATH`. La instalación se explica en el [README](../README.md).
4. Revise calendario, procesos y [corridas en curso](#posibles-interrupciones). No lance un respaldo manual
   mientras se ejecuta otro ni cerca del horario automático si puede coincidir. El comando no ofrece un
   bloqueo general contra ejecuciones simultáneas; sus nombres tienen precisión de segundos.
5. Mantenga una carpeta y un almacenamiento remoto separados para cada instalación. Cambiar solo el nombre
   de la base no aísla la retención. No utilice el espacio habitual para ensayos.

**Selección de conexión:** en nativo, sin un servicio Compose `db` detectado, se usan host, puerto, usuario
y base de `DATABASE_URL`; la contraseña se pasa a la herramienta mediante el entorno. Si el comando
ejecutado desde el equipo detecta `db` en el proyecto Compose de esa carpeta, utiliza ese contenedor y no
pasa el host ni el puerto de la URL. No mezcle una conexión nativa con un Compose de otra instalación.
En Compose, compruebe la configuración efectiva del contenedor: sustituye la URL del `.env` por su base `db`.

### Ejecución automática y manual

El planificador ejecuta `sart.respaldo crear` diariamente a las **04:30, America/Santiago**, antes de la
ingesta de las 05:00. Debe estar activo; la API por sí sola no programa respaldos. Una detención puede
omitir la tarea y el arranque no la recupera automáticamente. Consulte los
[límites del planificador](#4-límites-del-planificador-y-recuperación-anual).

Para crear una copia manual autorizada o listar las existentes, utilice **solo la modalidad de esa instalación**:

| Modalidad y carpeta | Crear respaldo | Listar respaldos locales |
|---|---|---|
| Docker, raíz del repositorio, servicios ya activos | `docker compose exec api python -m sart.respaldo crear` | `docker compose exec api python -m sart.respaldo listar` |
| Windows, `backend/` | `.venv/Scripts/python.exe -m sart.respaldo crear` | `.venv/Scripts/python.exe -m sart.respaldo listar` |
| Linux/macOS, `backend/` | `.venv/bin/python -m sart.respaldo crear` | `.venv/bin/python -m sart.respaldo listar` |

`crear` genera la copia local, intenta la externa si está activada y aplica retención. No es una consulta
ni ofrece simulación. Un resultado normal muestra `Respaldo local creado` y, si hubo copia externa,
`Respaldo externo verificado`. Revise advertencias y corrida según la sección 22.

Los archivos se llaman `BASE_AAAAMMDD_HHMMSS.dump`, con la hora del proceso. La carpeta predeterminada es
`respaldos/`, relativa a la raíz; puede cambiar mediante `respaldo.carpeta` en el YAML seleccionado por
`SART_PARAMETROS`. No se configura desde T7. En Compose, `/app/respaldos` corresponde a `./respaldos` del
equipo; una ruta distinta requiere revisar también su persistencia. El YAML está incluido en la imagen:
sus cambios requieren el tratamiento indicado en la sección 1.

### Retención local y remota

El valor actual `respaldo.conservar: 14` se aplica por separado a ambos destinos:

| Destino | Criterio y momento de eliminación |
|---|---|
| Local | Ordena los `.dump` reconocidos por la fecha del nombre y elimina los más antiguos al finalizar el recorrido de creación. |
| R2 | Ordena los objetos `.dump.enc` del prefijo `sart/respaldos/` por `LastModified` y elimina los más antiguos después de una subida verificada. |

Son **14 copias, no 14 días garantizados**: las ejecuciones manuales también cuentan. No se comprueba que
cada copia retenida pueda restaurarse. Un fallo puede dejar más archivos que el límite; no los elimine
manualmente sin comprobar primero cuáles son recuperables. Un archivo parcial puede entrar en ese listado;
revise la advertencia de la sección 22 antes de repetir una creación que aplique retención.

La retención local incluye copias de distintas bases que compartan carpeta. La remota abarca el prefijo
completo del bucket; ese prefijo está fijado en el código y no tiene una opción de configuración por
instalación. Utilice buckets separados para instalaciones independientes. No apunte pruebas al bucket
habitual ni confíe en cambiar solo el nombre del archivo. Los 14 respaldos configurados no constituyen
una política institucional de archivo, conservación legal o inmutabilidad aprobada.

## 21. Almacenamiento externo y custodia de claves

El almacenamiento externo utiliza la API compatible con S3 de Cloudflare R2. Se controla con
`respaldo.externo` en el YAML: `true` intenta transferir la copia; `false` mantiene únicamente la local.
El valor integrado actualmente es `true`; desactivarlo no satisface por sí solo el requisito de copia externa.

La configuración se prepara en el entorno autorizado siguiendo el [README](../README.md) y
[.env.example](../.env.example). No copie valores reales al manual.

| Variable | Contenido necesario |
|---|---|
| `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY` | Credenciales autorizadas para el almacenamiento de esa instalación. |
| `R2_ENDPOINT_URL`, `R2_BUCKET_NAME` | Endpoint y bucket previstos. La aplicación no crea el bucket. |
| `RESPALDO_ENCRYPTION_KEY` | Clave aleatoria de 32 bytes, codificada en Base64, para AES-256-GCM. |
| `RESPALDO_ALERTA_EMAIL` | Dirección autorizada para los avisos de fallo; no se obtiene automáticamente de las cuentas administradoras. |
| Variables SMTP | Conexión y remitente para esos avisos. En el Compose de la entrega apuntan a Mailpit; no se envían a una bandeja externa. |

Las operaciones requieren permisos para subir, consultar, listar, descargar y eliminar objetos del espacio
asignado. Acuerde permisos restringidos con quien administre R2; no comparta credenciales con otras
instalaciones. Cambiar variables de Compose requiere recrear los contenedores afectados, según la sección 1.

Cada copia externa se cifra con **AES-256-GCM** y un nonce aleatorio. Se almacena como
`sart/respaldos/BASE_AAAAMMDD_HHMMSS.dump.enc`. El archivo cifrado temporal se elimina al terminar el intento;
la copia local `.dump` permanece sin este cifrado.

Recomendaciones de custodia, sujetas a acuerdo institucional:

- Generar la clave con una herramienta criptográfica o un gestor de secretos autorizado; no usar una
  contraseña elegida por una persona. Guardarla fuera de Git y de R2, con acceso restringido y un mecanismo
  de recuperación independiente del servidor de SART.
- Conservar las claves necesarias para las copias todavía retenidas. El archivo no contiene un identificador
  de clave ni el sistema administra su rotación. Cambiar la variable no vuelve a cifrar copias anteriores.
  **Perder la clave impide recuperar los archivos cifrados**, aunque R2 continúe disponible.
- No divulgar `.env`, claves, volcados ni logs sin revisar su contenido. Limitar también el acceso a la
  carpeta local, que contiene información de cuentas y puede contener temporales descifrados en operaciones posteriores.

Queda por acordar quién autoriza y custodia los accesos, cómo se recuperan y rotan las claves, qué proveedor
aloja PostgreSQL y quién supervisa los avisos. También deben validarse capacidad, crecimiento, costos y
frecuencia de revisiones y ensayos. La configuración actual no acredita esas decisiones institucionales.

## 22. Verificar respaldos y atender fallos

### Comprobación local y externa

1. Consulte los [logs](#10-consultar-los-logs) y la corrida del respaldo. Identifique el archivo y, cuando
   corresponda, la clave del objeto remoto. No basta con `/salud`: ese control no verifica los respaldos.
2. Ejecute `sart.respaldo listar` con la modalidad de la sección 20. Muestra nombres y tamaños, no la validez
   del contenido ni las copias de R2. Compruebe que el archivo está en la carpeta correcta y no está vacío.
3. Para inspeccionar el índice de un archivo local sin restaurarlo ni conectar a una base, puede utilizar
   `pg_restore --list`. Sustituya `BASE_AAAAMMDD_HHMMSS.dump` por un nombre existente:

   | Modalidad y carpeta | Inspección del archivo |
   |---|---|
   | Docker, raíz del repositorio | `docker compose exec api pg_restore --list /app/respaldos/BASE_AAAAMMDD_HHMMSS.dump` |
   | Windows, `backend/`, cliente en `PATH` | `pg_restore --list "../respaldos/BASE_AAAAMMDD_HHMMSS.dump"` |
   | Linux/macOS, `backend/`, cliente en `PATH` | `pg_restore --list "../respaldos/BASE_AAAAMMDD_HHMMSS.dump"` |

   Adapte la ruta si cambió la carpeta. Una lista legible no comprueba todos los datos ni sustituye un ensayo
   de recuperación; tampoco debe usarse `pg_restore` sin `--list` para esta inspección.
4. Para la copia externa, contraste bucket, objeto, tamaño y fecha con el resumen registrado y, con acceso
   autorizado, con el listado del proveedor. No hay un subcomando `sart.respaldo listar-r2`. Consultar el objeto
   no demuestra que pueda descifrarse ni restaurarse. Consulte la [restauración desde R2](#24-restaurar-desde-un-archivo-local-o-r2).

| Control implementado | Alcance de la comprobación |
|---|---|
| Creación local | `pg_dump` debe terminar correctamente y generar un archivo no vacío. No se realiza una restauración automática. |
| Subida a R2 | Compara tamaño remoto y metadato SHA-256 con los calculados sobre el cifrado local. El metadato enviado no es una comprobación independiente de los bytes almacenados. |
| Descarga y descifrado | El mecanismo existente recalcula SHA-256 sobre lo recibido y autentica el contenido con AES-GCM. Su procedimiento está en la sección 24. |
| Ensayo de restauración | Comprueba la recuperación de datos y servicio dentro del alcance ensayado. Está separado de la verificación de transferencia. |

**Archivo parcial tras un timeout:** se comprobó que, si `pg_dump` agota su tiempo límite, puede quedar
un `.dump` incompleto con nombre normal y tamaño mayor que cero. El listado lo incluye y la retención se
basa en ese listado. No lo trate como copia válida ni confíe solo en su tamaño. Revise corrida, logs e
índice; antes de repetir una creación, coordine la identificación y separación del parcial, preservando
las copias verificadas. No borre archivos por su tamaño ni por una corrida `en_curso`. El
[hallazgo y la solución propuesta](hallazgos_operacion.md#archivo-local-parcial-tras-timeout-de-pg_dump)
siguen pendientes de corrección en código.

### Corridas, advertencias y avisos

Abra la sesión de solo lectura de la [sección 11](#11-abrir-una-sesión-sql-de-solo-lectura), verifique su
destino y pegue esta consulta:

```sql
SELECT id, inicio AT TIME ZONE 'America/Santiago' AS inicio_local,
       fin AT TIME ZONE 'America/Santiago' AS fin_local,
       estado, mensaje
FROM corrida
WHERE tarea = 'respaldo'
ORDER BY inicio DESC, id DESC
LIMIT 10;
```

| Resultado | Interpretación y acción |
|---|---|
| `exitosa`, mensaje `local=…; remoto=sart/respaldos/…` | Terminó el recorrido con copia externa verificada al subir. Contraste existencia y antigüedad; no acredita una restauración. |
| `exitosa`, mensaje `local=…; remoto=None` | **No se obtuvo una copia externa en esa corrida.** Puede estar desactivada o faltar configuración R2. Revise logs y configuración; el éxito local no acredita RNF-D-2 completo. |
| `ADVERTENCIA: faltan credenciales de R2` | Se omite la copia externa, se conserva la local y puede terminar con éxito. Esta excepción no activa el aviso de fallo del respaldo. |
| `fallida` | Revise etapa, tipo de error y logs. Puede existir una copia local aunque haya fallado cifrado, transferencia o retención; compruébela antes de repetir. |
| `en_curso`, sin fin | Contraste proceso y logs según la sección 12. No lance otra copia ni cambie el estado con SQL para desbloquearla. |
| No hay corrida | Compruebe planificador y logs: un error anterior al registro puede quedar solo en consola. |

El aviso tiene asunto `SART: fallo en respaldo diario` e informa la etapa y el error. Si falta
`RESPALDO_ALERTA_EMAIL`, no se envía; si SMTP falla, queda un mensaje en consola sin ocultar el fallo original.
Este aviso no utiliza el seguimiento de alertas T5 ni su política de reintentos. No asuma reenvío automático
del aviso ni recuperación del respaldo omitido. En Mailpit, recibirlo solo acredita el recorrido SMTP local.

Ante un fallo, determine si fue de conexión, espacio, herramienta, cifrado, permisos, transferencia o
retención; corrija la causa mediante el responsable autorizado y revise la última copia recuperable.
Repita manualmente solo cuando no haya otra ejecución, el destino sea correcto y haya revisado posibles
parciales y sus efectos sobre la retención. No borre archivos ni
reinicie registros para ocultar el error. Escale si no puede asegurar una copia dentro del RPO o si faltan
accesos o claves; conserve evidencia sin divulgar secretos.

### Validación y límites

La [subtarea 4.3](validacion_operacion.md#validación-de-respaldos-y-restauración-43) comprobó creación,
listado, restauración nativa y cifrado con PostgreSQL 16 aislado, además de R2 y correo simulados.
Las tres pruebas originales de TC-14 que exigen Docker quedaron omitidas en 4.3 y aprobaron después en
[5.4](validacion_operacion.md#validación-docker-aislada-54); sus equivalentes nativos se conservan como
evidencia separada. El error del archivo parcial sigue abierto. No se probó concurrencia de respaldos:
mantenga la precaución de una sola ejecución. El calendario ya tiene evidencia en la validación de fase 3.
Linux/macOS nativo y proveedor R2 real permanecen pendientes; no se acredita RPO/RTO de producción.

## 23. Preparar una restauración segura

La recomendación operativa es **restaurar primero en una base nueva**, comprobarla y decidir después su
puesta en servicio. Los comandos de SART no crean esa base ni impiden elegir por error una instalación activa.
La sustitución del servicio habitual requiere una ventana y autorización que debe acordar la institución.
No es necesario detener la instalación habitual para recuperar una copia en un entorno independiente.

### Preparar el destino y los archivos

1. Identifique copia, fecha, instalación de origen y versión de aplicación que la generó. Registre el inicio
   de la recuperación para medir también preparación, recarga y comprobaciones, no solo `pg_restore`.
2. Prepare otra instalación según el [README](../README.md#2-instalación-con-docker): carpeta, configuración,
   base, puertos, archivos, imágenes y, en Docker, proyecto y volumen propios. No reutilice el volumen ni
   `datos/` o `respaldos/` de una instalación activa. Preserve la copia seleccionada sin modificar el original.
3. Mantenga detenidos la API y el planificador **del destino**, y no ejecute semanal, ambiental, boletín ni
   seguimiento. Evite clientes que puedan escribir. En un ensayo, bloquee SMTP externo, R2 real y LLM;
   utilice exclusivamente datos y servicios controlados. Una recuperación operativa desde R2 sí necesita
   acceso autorizado al objeto elegido; no debe confundirse con una prueba simulada.
4. Disponga de PostgreSQL y clientes 16, permisos para crear la base y restaurar sus objetos, código compatible,
   configuración y secretos que no incluye el respaldo. El destino debe quedar bajo el propietario previsto;
   los roles y privilegios no se recuperan automáticamente. No utilice una cuenta limitada a lectura.
5. Para R2, compruebe bucket, objeto y disponibilidad de **la clave con la que se cifró esa copia** (sección 21).
   Sin ella, la copia cifrada no puede recuperarse: debe localizar otra copia y declarar el alcance perdido.

No aplique `alembic upgrade head` antes de restaurar una base vacía: el archivo contiene estructura y versión.
Use inicialmente código compatible con el respaldo. Un cliente incompatible puede rechazar su formato; una
aplicación que no conozca su revisión puede no iniciar. No resuelva estos errores con `alembic stamp`, borrando
versiones o ignorando fallos. Una actualización posterior requiere revisar y ensayar sus migraciones.

El código documentado incluye la migración `0010`, que añade `usuario.suspendida_en`. Las cuentas existentes
quedan activas si ese campo es nulo; una copia anterior no contiene las suspensiones posteriores. Antes de
ponerla en servicio, revise esos estados con la administración. Revertir `0010` elimina la columna y su
información: no lo utilice como un rollback automático de la aplicación. La comprobación de la demo en
`0010` no valida por sí sola una restauración y actualización desde cualquier copia anterior.

### Crear e identificar una base nueva

Los nombres y puertos siguientes son **ejemplos para una instalación de recuperación independiente**.
`sart_recuperacion` debe ser nueva y no estar en uso. Si ya existe, deténgase y elija otro destino: no la
borre ni la vacíe para repetir el ejemplo.

**Docker:** use otro clon preparado con el aislamiento del README, `COMPOSE_PROJECT_NAME=sart-recuperacion`
y `POSTGRES_DB=sart_recuperacion` en su configuración propia. Debe tener un volumen PostgreSQL nuevo;
cambiar esas variables no crea ni vacía una base en un volumen existente. La imagen del backend compatible
debe estar construida sin arrancar sus servicios. Desde la raíz de ese clon, inicie solo base y Mailpit:

```sh
docker compose -p sart-recuperacion up -d db correo-prueba
docker compose -p sart-recuperacion exec db sh -c 'PGOPTIONS="-c default_transaction_read_only=on" psql -X -P pager=off -U "$POSTGRES_USER" --dbname "$POSTGRES_DB"'
```

Con un volumen nuevo, PostgreSQL crea la base al inicializarse. No ejecute este arranque desde la carpeta
habitual: el nombre de proyecto por sí solo no aísla carpetas enlazadas, imágenes ni puertos.

**Nativo:** use un PostgreSQL de recuperación identificado y un clon con configuración propia. El puerto
`28433` es un ejemplo que debe estar libre y corresponder a ese servidor. Abra una sesión administrativa
contra su base de mantenimiento; este paso **no** usa el modo de solo lectura de la sección 11:

```sh
psql -X -W -P pager=off --dbname "host=127.0.0.1 port=28433 dbname=postgres user=USUARIO_AUTORIZADO"
```

Sustituya el usuario por uno autorizado. Consulte servidor y puerto antes de crear nada:

```sql
SELECT current_database(), current_user, inet_server_addr(), inet_server_port();
SHOW server_version;
```

Solo si corresponde al servidor previsto, cree la base y cierre esa sesión:

```sql
CREATE DATABASE sart_recuperacion TEMPLATE template0;
\q
```

Se espera `CREATE DATABASE`; si falla, investigue sin restaurar sobre otra base. El propietario será quien
ejecutó la orden. Si debe ser otro, acuerde su creación con el administrador PostgreSQL. Configure
`DATABASE_URL` en el entorno de recuperación para esa base y usuario; no cambie el `.env` habitual.
Las variables heredadas de la terminal prevalecen sobre el `.env` del clon.

**En ambas modalidades**, abra una nueva sesión de solo lectura contra el destino: use la orden Docker
anterior o, en nativo:

```sh
psql -X -W -P pager=off --dbname "host=127.0.0.1 port=28433 dbname=sart_recuperacion user=USUARIO_AUTORIZADO options='-c default_transaction_read_only=on'"
```

Compruebe identidad y ausencia de tablas de aplicación:

```sql
SELECT current_database() AS base, current_user AS usuario,
       inet_server_addr() AS servidor, inet_server_port() AS puerto,
       current_setting('transaction_read_only') AS solo_lectura;
SHOW server_version;
SELECT count(*) AS tablas_publicas
FROM information_schema.tables WHERE table_schema = 'public';
```

Se espera `sart_recuperacion`, el usuario previsto, PostgreSQL 16, `solo_lectura = on` y `tablas_publicas = 0`.
En Docker, una conexión por socket puede mostrar dirección y puerto nulos; confirme también proyecto y
contenedor con `docker compose -p sart-recuperacion ps`. Cierre con `\q`.

Compruebe además la URL efectiva de SART sin mostrar su contraseña, desde `backend/` en nativo:

| Modalidad | Consulta de configuración, sin conexión a la base |
|---|---|
| Docker, raíz del clon de recuperación | `docker compose -p sart-recuperacion run --rm --no-deps api python -c "from sart.db.sesion import url_base_de_datos; from sqlalchemy.engine import make_url; print(make_url(url_base_de_datos()).render_as_string(hide_password=True))"` |
| Windows | `.venv/Scripts/python.exe -c "from sart.db.sesion import url_base_de_datos; from sqlalchemy.engine import make_url; print(make_url(url_base_de_datos()).render_as_string(hide_password=True))"` |
| Linux/macOS | `.venv/bin/python -c "from sart.db.sesion import url_base_de_datos; from sqlalchemy.engine import make_url; print(make_url(url_base_de_datos()).render_as_string(hide_password=True))"` |

**Esto no basta para acreditar el destino real.** El comando SART ejecutado desde el equipo detecta el
servicio Compose `db` desde la raíz del repositorio y, si está activo, elige ese contenedor, ignorando host y
puerto de la URL. Revise la sección 20. Para la vía nativa, no continúe si puede seleccionar un Compose ajeno;
los ensayos nativos documentados se hicieron con Docker apagado y no acreditan esa vía con el motor activo.
La imagen actual de backend usa sus clientes
nativos dentro del contenedor temporal y conecta al `db` de su red. Una imagen o montaje personalizado puede
cambiar ese comportamiento y requiere comprobarlo de nuevo. Cambiar únicamente `DATABASE_URL` no garantiza aislamiento.

## 24. Restaurar desde un archivo local o R2

Continúe únicamente después de completar la sección 23. Los ejemplos Docker usan `run --rm --no-deps api`
con un comando explícito: no arrancan la API, no ejecutan su migración de inicio ni levantan el planificador.
La base ya debe estar activa. No use `docker compose up` sin seleccionar servicios durante esta etapa.

### Desde un archivo local

Coloque una copia del `.dump` en `respaldos/` **del entorno de recuperación**, revise su índice según la
sección 22 y sustituya `BASE_AAAAMMDD_HHMMSS.dump` por el nombre real. Desde `backend/` en nativo:

| Modalidad | Primer comando: advertencia, sin restaurar |
|---|---|
| Docker, raíz del clon de recuperación | `docker compose -p sart-recuperacion run --rm --no-deps api python -m sart.respaldo restaurar /app/respaldos/BASE_AAAAMMDD_HHMMSS.dump` |
| Windows | `.venv/Scripts/python.exe -m sart.respaldo restaurar "../respaldos/BASE_AAAAMMDD_HHMMSS.dump"` |
| Linux/macOS | `.venv/bin/python -m sart.respaldo restaurar "../respaldos/BASE_AAAAMMDD_HHMMSS.dump"` |

Debe advertir que reemplazará el contenido de **`sart_recuperacion`** y terminar con código 2; un archivo
inexistente produce error y código 1. La advertencia muestra el nombre de base, no verifica el servidor real.
Solo después de comprobar ambos, ejecute la variante confirmada:

| Modalidad | Restaurar en el destino ya comprobado |
|---|---|
| Docker | `docker compose -p sart-recuperacion run --rm --no-deps api python -m sart.respaldo restaurar /app/respaldos/BASE_AAAAMMDD_HHMMSS.dump --confirmar` |
| Windows | `.venv/Scripts/python.exe -m sart.respaldo restaurar "../respaldos/BASE_AAAAMMDD_HHMMSS.dump" --confirmar` |
| Linux/macOS | `.venv/bin/python -m sart.respaldo restaurar "../respaldos/BASE_AAAAMMDD_HHMMSS.dump" --confirmar` |

El resultado esperado es `Base «sart_recuperacion» restaurada en … s`, con el aviso de que falta recargar
fuentes públicas. Se emplea `pg_restore --clean --if-exists --single-transaction --exit-on-error`, sin
propietarios ni privilegios. Un error SQL revierte esa transacción; no convierte en segura una base mal
seleccionada. `--clean` reemplaza los objetos del archivo, pero no garantiza eliminar objetos adicionales
de una base usada. Por eso no sustituye la preparación de un destino vacío.

### Desde R2

Compruebe la configuración y custodia de la sección 21. Use la clave exacta del objeto de la instalación de
origen; el nombre del archivo no decide la base de destino. Sustituya el marcador del siguiente ejemplo:

| Modalidad | Primer comando: advertencia, sin descargar ni restaurar |
|---|---|
| Docker | `docker compose -p sart-recuperacion run --rm --no-deps api python -m sart.respaldo restaurar-r2 sart/respaldos/BASE_AAAAMMDD_HHMMSS.dump.enc` |
| Windows, `backend/` | `.venv/Scripts/python.exe -m sart.respaldo restaurar-r2 sart/respaldos/BASE_AAAAMMDD_HHMMSS.dump.enc` |
| Linux/macOS, `backend/` | `.venv/bin/python -m sart.respaldo restaurar-r2 sart/respaldos/BASE_AAAAMMDD_HHMMSS.dump.enc` |

Se espera la advertencia sobre `sart_recuperacion` y código 2. Tras verificar destino, objeto y clave:

| Modalidad | Descargar, verificar, descifrar y restaurar |
|---|---|
| Docker | `docker compose -p sart-recuperacion run --rm --no-deps api python -m sart.respaldo restaurar-r2 sart/respaldos/BASE_AAAAMMDD_HHMMSS.dump.enc --confirmar` |
| Windows | `.venv/Scripts/python.exe -m sart.respaldo restaurar-r2 sart/respaldos/BASE_AAAAMMDD_HHMMSS.dump.enc --confirmar` |
| Linux/macOS | `.venv/bin/python -m sart.respaldo restaurar-r2 sart/respaldos/BASE_AAAAMMDD_HHMMSS.dump.enc --confirmar` |

El comando descarga un temporal, compara tamaño y SHA-256, autentica y descifra con AES-GCM y luego
restaura. Si falla la verificación o la clave es incorrecta, no llega a `pg_restore`. Necesita espacio
local para los temporales cifrado y descifrado; el directorio temporal de recuperación se elimina al
salir normalmente o por excepción controlada. Tras un corte abrupto puede requerir revisión autorizada.
La orden no sube objetos ni aplica retención remota.

Se espera `Base «sart_recuperacion» restaurada desde R2 en … s`. Ese tiempo incluye descarga y descifrado,
pero **no** recarga pública ni puesta en servicio. La orden local tampoco mide la recuperación completa.
No vuelva a confirmar una restauración ya completada para comprobarla: utilice las consultas siguientes.

## 25. Recuperar fuentes y comprobar el sistema

### Recuperar las consultas y mediciones excluidas

Antes de cargar fuentes, consulte `alembic_version` y los datos propios según el apartado siguiente.
Las tablas `consulta_semanal` y `medicion` estarán vacías por diseño; no interprete sus metadatos de
`semana_carga` o las fechas de corridas restauradas como prueba de que sus filas ya fueron recuperadas.

Utilice las copias originales completas del catálogo, DEIS y mediciones. Conserve procedencia y cobertura.
Estos ejemplos suponen que los colocó en `datos/recuperacion/` del clon independiente; adapte los nombres
y omita únicamente las opciones de fuentes que realmente no correspondan:

**La variante completa siguiente incluye `--pronostico-mp25`.** Esa opción repuebla mediciones pronosticadas,
pero también añade emisiones a `pronostico_ambiental` con la hora de recarga, sin borrar las anteriores que
ya recuperó el respaldo. No reconstruye su fecha original. En 4.3 se pasó de 240 a 480 registros en esa
tabla. Si solo corresponde recuperar consultas y mediciones observadas, omita esa opción y su ruta;
las mediciones pronosticadas seguirán pendientes de recuperación. Acuerde su tratamiento antes de recargar
archivos antiguos o reactivar alertas: no interprete una nueva emisión de carga como un pronóstico recién obtenido.

| Modalidad | Recargar archivos verificados |
|---|---|
| Docker, raíz del clon de recuperación | `docker compose -p sart-recuperacion run --rm --no-deps api python -m sart.catalogo cargar --establecimientos /app/datos/recuperacion/establecimientos.csv --consultas /app/datos/recuperacion/consultas.parquet --sinca /app/datos/recuperacion/sinca --clima /app/datos/recuperacion/clima.csv --pronostico-mp25 /app/datos/recuperacion/pronostico_mp25.csv` |
| Windows, `backend/` | `.venv/Scripts/python.exe -m sart.catalogo cargar --establecimientos "../datos/recuperacion/establecimientos.csv" --consultas "../datos/recuperacion/consultas.parquet" --sinca "../datos/recuperacion/sinca" --clima "../datos/recuperacion/clima.csv" --pronostico-mp25 "../datos/recuperacion/pronostico_mp25.csv"` |
| Linux/macOS, `backend/` | `.venv/bin/python -m sart.catalogo cargar --establecimientos "../datos/recuperacion/establecimientos.csv" --consultas "../datos/recuperacion/consultas.parquet" --sinca "../datos/recuperacion/sinca" --clima "../datos/recuperacion/clima.csv" --pronostico-mp25 "../datos/recuperacion/pronostico_mp25.csv"` |

`--establecimientos` es obligatorio aunque el catálogo esté restaurado. El catálogo y nombres de estaciones
deben ser compatibles con los archivos; no sustituya ese catálogo por uno ajeno sin revisar las diferencias.
Se esperan resúmenes de catálogo, consultas y mediciones, con sus omisiones y última semana completa.
No basta con obtener código cero: compruebe cobertura y resultado de cada fuente. La carga tiene pasos
que se confirman por separado; un fallo posterior no deshace necesariamente los anteriores.

Una carga válida del DEIS puede activar o recuperar el ciclo anual de umbrales y guardar sus cambios. Por
ello, compare los datos propios **antes** de cargar, revise el ciclo y vuelva a comprobarlos después. No
modifique el reloj, los registros de control ni las validaciones para evitar esa ejecución. En 4.3, al no
existir historia suficiente, el ciclo quedó pendiente y añadió `ciclo_umbrales_pendiente` a la auditoría:
se conservaron los registros anteriores. Una auditoría nueva por una tarea ejecutada no implica pérdida
de los datos restaurados.

Si faltan archivos, el mecanismo existente para descargar y cargar es el siguiente, **solo con acceso
autorizado a las fuentes y después de comprobar el catálogo restaurado**:

| Modalidad | Descargar y cargar las fuentes configuradas |
|---|---|
| Docker | `docker compose -p sart-recuperacion run --rm --no-deps api python -m sart.tareas.descarga` |
| Windows, `backend/` | `.venv/Scripts/python.exe -m sart.tareas.descarga` |
| Linux/macOS, `backend/` | `.venv/bin/python -m sart.tareas.descarga` |

Esta orden procesa todas las fuentes, no una seleccionada. Una descarga actual no garantiza reconstruir
todo el histórico, las observaciones corregidas ni antiguos pronósticos ambientales. Si no dispone de los
archivos originales y el proveedor ya no los ofrece, declare la recuperación incompleta y coordine su
obtención; no rellene con ceros, datos sintéticos o valores antiguos. Consulte las secciones 12 y 17.

### Comprobaciones antes y después de recargar

Abra una sesión de solo lectura en la base recuperada según la sección 23. Consulte primero:

```sql
SELECT version_num FROM alembic_version;
SELECT 'usuario' AS tabla, count(*) AS filas FROM usuario
UNION ALL SELECT 'centro_salud', count(*) FROM centro_salud
UNION ALL SELECT 'umbral_centro', count(*) FROM umbral_centro
UNION ALL SELECT 'parametro_ajustado', count(*) FROM parametro_ajustado
UNION ALL SELECT 'ciclo_anual_umbrales', count(*) FROM ciclo_anual_umbrales
UNION ALL SELECT 'pronostico', count(*) FROM pronostico
UNION ALL SELECT 'dotacion_sugerida', count(*) FROM dotacion_sugerida
UNION ALL SELECT 'alerta', count(*) FROM alerta
UNION ALL SELECT 'notificacion', count(*) FROM notificacion
UNION ALL SELECT 'auditoria', count(*) FROM auditoria
UNION ALL SELECT 'consulta_semanal', count(*) FROM consulta_semanal
UNION ALL SELECT 'medicion', count(*) FROM medicion;
```

Compare versión y datos propios con el inventario de esa copia, no con la instalación actual, que puede
haber cambiado desde entonces. Si no existe inventario, los conteos permiten revisar presencia, pero no
demostrar identidad con el origen. Las claves foráneas y restricciones deben restaurarse sin errores;
los conteos por sí solos tampoco acreditan integridad funcional.

Después de recargar, revise semanas completas y cobertura según la sección 12. Para las mediciones:

```sql
SELECT origen, tipo, count(*) AS filas,
       min(fecha_hora) AS primera_medicion, max(fecha_hora) AS ultima_medicion
FROM medicion
GROUP BY origen, tipo
ORDER BY origen, tipo;
```

Compruebe también estaciones, calidad y periodos necesarios para el modelo: el máximo de una serie no
garantiza que todas estén completas. Revise las corridas de carga y el ciclo anual según las secciones
12 y 14. Confirme que no se perdieron alertas anteriores, versiones de umbral ni fechas de acuse; los
datos propios deberían coincidir antes de nuevas operaciones y los cambios posteriores deben explicarse
por las cargas y tareas realmente ejecutadas. Compare las fuentes recargadas por sus claves de negocio
(centro, semana, causa y edad; estación, tipo, origen y fecha), porque sus identificadores internos pueden
cambiar. Compruebe la conservación de las auditorías y emisiones originales, además de justificar las nuevas.

La restauración no genera un registro de corrida específico de recuperación. Conserve una evidencia
operativa sin secretos: copia utilizada, destinos, versiones, tiempos, comprobaciones y limitaciones.
El respaldo puede contener su propia corrida todavía `en_curso`, porque se creó mientras esa tarea estaba
activa. Contrástela con la evidencia del archivo y los logs; no edite su estado para corregir el aspecto.

### Reactivación controlada

Lo siguiente es una recomendación operativa; la autorización de puesta en servicio, la reconciliación de
operaciones perdidas y la asignación de responsables siguen pendientes de acuerdo institucional.

1. Revise los pendientes y cambios administrativos antes de permitir acceso o envíos. Todo lo posterior
   al respaldo puede haberse perdido: acuses, suspensiones, bajas y envíos. Una copia puede mostrar un
   acuse pendiente aunque ya se hubiera confirmado, o una cuenta anterior a un cambio administrativo.
   Coordine la reconciliación sin borrar registros ni reiniciar intentos mediante SQL.
2. Con código y esquema compatibles, inicie **solo API y web** del destino, restringidos a quienes verifican
   la recuperación y sin publicar todavía el acceso habitual. En Docker, desde el clon
   independiente:

   ```sh
   docker compose -p sart-recuperacion up -d api web
   docker compose -p sart-recuperacion ps
   ```

   La API ejecuta `alembic upgrade head` al arrancar; antes de este paso debe haberse revisado la compatibilidad.
   Para nativo, use las terminales separadas del [README](../README.md#3-ejecución-nativa-para-desarrollo),
   sin iniciar el planificador. El comando de API, desde `backend/`, es:

   | Windows | Linux/macOS |
   |---|---|
   | `.venv/Scripts/python.exe -m uvicorn sart.api.app:app --host 127.0.0.1 --port 8000` | `.venv/bin/python -m uvicorn sart.api.app:app --host 127.0.0.1 --port 8000` |

   Use 8000 solo si está libre y corresponde al destino. Los servidores de desarrollo y de previsualización
   de Vite apuntan a ese puerto: cambiar solo el puerto de Uvicorn no redirige el frontend.
   No abra la web habitual para comprobar otra API;
   cualquier puerto alternativo exige un proxy coherente en el entorno independiente.
3. Compruebe `/salud` y acceso desde la web con las direcciones de la sección 2, adaptadas a los puertos
   del destino. Espere JSON `estado: "ok"`, no solo HTTP 200. Verifique acceso por roles, MFA, asignaciones,
   T7 e historial T8, sin confirmar acuses ni cambiar configuraciones solo para probar una recuperación real.
4. Compruebe SMTP, destinatarios activos y `SART_URL_PUBLICA`. En el ensayo, mantenga Mailpit o transportador
   simulado y no active correo externo. En servicio, restituya únicamente la configuración autorizada.
   No debe haber dos instalaciones atendiendo usuarios o enviando a los mismos destinatarios por accidente.
5. Una vez aprobadas las comprobaciones, ponga en servicio el destino según el cambio de conexión o
   enrutamiento acordado. Detenga los escritores de la instalación sustituida durante ese cambio; una
   base restaurada en paralelo no se sincroniza automáticamente con la activa. SART no incorpora una orden
   que realice ese cambio, concilie datos o garantice pérdida cero.
6. Revise también carpeta de respaldos, `respaldo.externo` y bucket de destino: las credenciales del origen
   usadas para descargar no deben dejar un ensayo creando o eliminando copias en ese espacio. Mantenga
   desactivado el respaldo externo real en pruebas y aplique el aislamiento de las secciones 20 y 21.
   Inicie **una sola** instancia del planificador, después de revisar el calendario y los pendientes:

   | Modalidad | Reactivar tareas en la instalación aprobada |
   |---|---|
   | Docker | `docker compose -p sart-recuperacion up -d planificador` |
   | Windows, `backend/`, otra terminal | `.venv/Scripts/python.exe -m sart.planificador` |
   | Linux/macOS, `backend/`, otra terminal | `.venv/bin/python -m sart.planificador` |

   Al arrancar puede recuperar el ciclo anual activado; después ejecutará las tareas debidas, incluidos
   envíos y respaldos. No reproduce todos los horarios perdidos. Revise los efectos de la sección 4 y
   justifique cualquier reejecución manual según la sección 6.

Registre el tiempo hasta que el servicio y los datos necesarios estén operativos, así como cualquier
recuperación parcial. Contrástelo con RNF-D-2; el mensaje de restauración no acredita por sí solo el RTO.

## 26. Restauración frente a rollback y alcance de la validación

| Operación | Finalidad y efecto |
|---|---|
| Restaurar datos | Recuperar el estado de una copia en la base elegida. No cambia el código ni reconstruye todos los archivos. Puede perder operaciones posteriores a la copia. |
| Rollback de la aplicación | Volver a una versión anterior del código o imagen. No restaura automáticamente la base; puede requerir tratar migraciones compatibles. |
| Bajar una migración | Cambiar el esquema mediante una revisión `downgrade`. No equivale a restaurar un respaldo y puede eliminar datos o controles. |

Antes de un rollback, identifique versión actual y anterior, conserve un respaldo según las secciones
19 a 22 y revise el cambio de esquema. La API anterior puede no reconocer una revisión nueva. Si se necesita
un `downgrade`, su orden, efectos y reversibilidad deben comprobarse con la versión que contiene esa migración;
no basta con cambiar la imagen y arrancar.

El [ensayo de rollback de TC-13](resultados/tc13_rollback.md) conserva comandos, versiones, tiempos y límites
de un caso concreto. No los aplique como receta universal: bajar la 0009 elimina `ciclo_anual_umbrales` y puede
perder evidencia del recálculo anual. Restaurar un respaldo antiguo tampoco evita la necesidad de comprobar
compatibilidad, recuperar fuentes y revisar operaciones perdidas.

### Validación realizada y pendientes

El [registro de 4.3](validacion_operacion.md#validación-de-respaldos-y-restauración-43) distingue las 22 pruebas
aprobadas, las tres originales omitidas por Docker y los recorridos simulados. La recuperación local sintética
tardó **66,30 s** desde la creación del destino hasta las comprobaciones de contenido y API, con clúster y copia
ya disponibles. Las consultas `psql` documentadas se comprobaron aparte; su ejecución no está incluida en ese
tiempo. No se midió una recuperación integral de infraestructura ni con datos representativos de producción.

Quedan pendientes Linux/macOS nativo, proveedor R2 real, concurrencia de respaldos y cumplimiento continuo
del RPO y representativo del RTO. La puesta en servicio completa, la compatibilidad de otras versiones,
custodia y autorización del cambio requieren ensayos o acuerdos específicos. La comprobación por otro
integrante también sigue pendiente. El [archivo parcial por timeout](hallazgos_operacion.md) está registrado
sin corregir producción. En el cierre de 4.4 no se repitieron pruebas, no se iniciaron servicios y Docker
permaneció apagado. Después se inició la demo aislada de fase 5, con los planificadores detenidos; eso no
completa las comprobaciones de supervisión, respaldo o restauración Docker. En esta actualización documental
no se ejecutaron esos ensayos. Se completaron después los comandos Docker locales y las tres TC-14 originales
en [la validación aislada de 5.4](validacion_operacion.md#validación-docker-aislada-54), con sus límites específicos.
