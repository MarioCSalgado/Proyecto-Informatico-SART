# Manual de operación de SART

## Propósito y alcance

Esta guía está dirigida al responsable técnico autorizado para supervisar SART, sus procesos y su conexión
con PostgreSQL y los servicios externos. Requiere conocimientos básicos de terminal, Docker o Python y de
la configuración de la instalación. Tener el rol **Administrador** en la web no concede permisos sobre el
equipo, los contenedores ni la base de datos.

Esta versión cubre la **operación habitual (3.1)**, la **revisión de registros (3.2)** y la **gestión de fallos (3.3)**.
Los respaldos y la restauración se incorporarán en la fase 4.
Corresponde a RF-1 a RF-6, RF-8, RF-9, RF-15, RB-2, RB-3 y RNF-M-3/M-4.

La instalación, los puertos y la preparación inicial se explican en el [README](../README.md).
Para las acciones desde la web, consulte el [manual de usuario](manual_usuario.md).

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
| Respaldo | Diario, 04:30 | Incluido en el calendario. Su configuración y procedimiento se documentarán en la fase 4. |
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
Los respaldos y la restauración siguen fuera de estos procedimientos y se documentarán en la fase 4.
