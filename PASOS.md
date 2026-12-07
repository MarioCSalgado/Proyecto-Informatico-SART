# Pasos de trabajo para Claude Code

## RF-9 / RB-3 · Pendientes #32 y #36 (01/12/2026)

Fase 1: backend de «Restablecer cálculo automático» implementado. El administrador usa
`POST /administracion/umbrales/{codigo_deis}/restablecer-automatico` con motivo obligatorio; se crea una
versión calculada sin perder el manual ni el historial de T8. Sin reemplazo válido, se revierte la operación.
Auditoría compatible con el historial actual: `recalculo_umbral`, autor administrador y operación explícita.
Se corrigió la descripción de ventana para los nuevos umbrales de cada centro.

Pruebas: `backend/tests/test_rf9_restablecer_umbrales.py`, reutilizando SQLite en memoria y el fixture
PostgreSQL temporal de T7: 15 aprobadas con SQLite y, posteriormente, 4 aprobadas con PostgreSQL 16.16,
incluidas persistencia y concurrencia. La instancia temporal en 127.0.0.1:55432 se detuvo al terminar;
el fixture eliminó sus bases de prueba. Regresión backend previa: 523 aprobadas y 24 omitidas, cobertura
de dominio/tareas 92 %; Ruff y `git diff --check` sin errores. No usar la base habitual ni SMTP externo.
Fase 1 validada por la usuaria y guardada en `67b34a2`.

Fase 2: acción «Restablecer cálculo automático» en Administración → Umbrales, solo para umbrales manuales,
con el motivo obligatorio del formulario, bloqueo durante la solicitud y actualización desde la respuesta.
El historial distingue el restablecimiento. Conserva las demás funciones y los permisos de T7.
Validación: 81 pruebas frontend aprobadas, ESLint, TypeScript y build sin errores; advertencia no bloqueante
por el paquete principal mayor de 500 kB. Ocho pruebas nuevas y ampliaciones de historial y permisos.
La usuaria completó la revisión manual en la demostración aislada, incluido el rechazo por historia
insuficiente, y validó la fase 2, guardada en `6d1219f`.

Fase 3: control anual persistente en `ciclo_anual_umbrales` (0009), con servicio interno de año explícito,
bloqueo por año, reintentos, omisiones, comprobación conservadora del legado y confirmación atómica.
Mantiene los manuales, el historial de T8 y la independencia del recálculo extraordinario. Las consultas se
mantienen estables y los parámetros se leen después de esperar los bloqueos. Se prueba con SQLite y
PostgreSQL 16 temporal, sin migrar la demostración ni la base habitual.
Resultados: 42 pruebas nuevas aprobadas (17 SQLite, 25 PostgreSQL 16.16); regresión completa con 578 aprobadas
y 12 omitidas por recursos opcionales. Cobertura dominio/tareas 92 %, servicio nuevo 98 %; Ruff y diff sin
errores. Corregida y cubierta la lectura de parámetros anteriores a la espera de un bloqueo concurrente.
La usuaria validó la fase 3 y autorizó comenzar la fase 4. La condición acordada para la fase 4 es una ingesta
válida del DEIS, no otra fuente.

Fase 3 guardada en `e89763c`. Fase 4: activación durable junto con el éxito de DEIS y procesamiento posterior
en otra sesión, tanto en la descarga diaria como en la carga local. No activar por archivos vacíos, inválidos,
fuentes ambientales ni corridas sin confirmar. Recuperar al arrancar T11, sin nueva ingesta, verificando la
corrida DEIS guardada como evidencia. Si coinciden años pendientes, un cálculo del ciclo activado más reciente
cubre los anteriores de forma atómica y auditada; sin elegibles o ante un fallo no se cierra ninguno.
T11 conserva sus tareas y ejecución secuencial, validando ingesta antes del pronóstico. Los fallos anuales
se informan sin reetiquetar DEIS y sin cancelar las demás fuentes/tareas; el pronóstico puede usar el umbral
anterior. Pruebas con fechas simuladas, archivos sintéticos y bases aisladas en `test_rf3_activacion_deis.py`.
El tipo y etapa de los fallos quedan en el ciclo/auditoría; el pronóstico registra el uso del umbral anterior.
Las migraciones 0001–0008 de los nueve PR abiertos son idénticas a main: 0009 no colisiona a la fecha consultada.
Resultados iniciales: 26 casos nuevos aprobados (24 SQLite, 2 PostgreSQL 16.16); regresión completa con 604 aprobadas
y 12 omitidas por recursos opcionales. Cobertura dominio/tareas 92 %, activación nueva 100 %; Ruff y diff sin
errores. No se migraron la base habitual ni la demostración y no se enviaron correos externos.
Revisión adicional: 166 pruebas relacionadas aprobadas y 1 omitida por falta de datos reales. El módulo de
fase 4 suma 37 aprobadas (32 SQLite, 5 PostgreSQL 16.16), sin omisiones; Ruff y diff sin errores.
Fase 4 validada por la usuaria y guardada en `cc0e895`. Fase 5 validada por la usuaria: regresión general
backend/PostgreSQL y frontend, migración y documentación de #32/#36. Resultado: 615 backend aprobadas,
12 omitidas por recursos opcionales; 81 frontend aprobadas. Cobertura global 93 %, dominio/tareas 92 %;
Ruff, lint, TypeScript, build, cuatro pruebas de migraciones y diff correctos. No quedaron bases de prueba;
55432 sigue activo para la demo anual nueva y su ensayo. Ver `docs/validacion_umbrales_anuales.md`.
Validación visual anual satisfactoria confirmada por la usuaria el 01/12/2026. Autorizó guardar fase 5,
publicar exclusivamente esta rama y abrir PR hacia main, sin merge. Pendiente trasladar acuerdos al informe.

Instrucciones para ejecutar **una parte a la vez**, cuando el usuario diga «haz la parte N».
Antes de cualquier parte, lee `CLAUDE.md`. Al terminar cada parte:
- haz commit en español citando los IDs (RF, RNF, RB, TC) de lo que hiciste;
- actualiza `docs/estado_tc.md` si implementaste o corriste algún TC;
- resume en pocas líneas qué hiciste y qué quedó pendiente, y espera la siguiente instrucción.

Si algo de lo que te pido contradice el informe o la especificación, no lo hagas en silencio:
anótalo en `docs/pendientes_informe.md` y pregúntame.

## Estado (14/11/2026)

Partes 1 a 10 **hechas**: el resumen de lo que quedó funcionando está en `docs/avance.md`. La base está
terminada; el trabajo sigue repartido en el equipo con `docs/tareas_equipo.md`.

### Integración RF-4/RF-5 · 27/11/2026

Primera conexión del comando ambiental con el envío de T4, probada con transportador simulado y SQLite
aislada. Recupera las alertas que la misma corrida vuelve a evaluar sin duplicar los envíos ya registrados.
No cambia la regla de aumento de nivel ni define antigüedad de pendientes. Alcance y pendientes en
`docs/avance.md`; pruebas en `backend/tests/test_rf4_rf5_integracion.py`.

Segunda etapa: el correo distingue pronóstico de Open-Meteo y observación SINCA de respaldo, e incluye
la aclaración no oficial con texto controlado. Pruebas de contenido ambiental y regresión del cuerpo de
demanda con transportadores simulados; no supone validación completa de RF-4/RF-5 ni de TC-12.

Tercera etapa: seis casos PostgreSQL aprobados reutilizando `crear_base_temporal`, con destino verificado
antes de migrar o insertar y SMTP bloqueado. Cubren generación/envío, repetición y recuperación dentro de
la reevaluación actual, con pronóstico y SINCA. No hubo cambios de producción; la validación real de TC-12
sigue pendiente.

SMTP local preparado con Mailpit y una base nueva aislada: cuatro correos (dos destinatarios por ejemplo),
SINCA de respaldo con 85 µg/m³ el 26/11 y pronóstico con 95 µg/m³ el 28/11. Se verificaron contenido y
repetición sin duplicados por API, con backend 8002 y frontend 5175 separados de los servicios previos.
**La revisión visual personal está pendiente y no se confirmó ningún acuse.** Esta evidencia sintética no
cierra TC-12. Límites y coordinación con las nuevas ramas remotas de RF-4 en `docs/avance.md`.

Revisión final: 23 casos adicionales sin cambios de producción; suite backend completa con 545 aprobadas,
9 omitidas y 22 de integración PostgreSQL aprobadas. Cobertura de dominio/tareas 93,3 %, Ruff y diff sin
errores. El archivo ambiental suma 42 casos (10 PostgreSQL). No hay credenciales, tokens ni datos de la
demo incorporados. La revisión visual personal y la validación real de TC-12 siguen pendientes.

### Seguimiento T13 · 16/11/2026

TC-08 tiene una medición de carga preliminar satisfactoria en `GET /centros/estado` (70 usuarios virtuales,
10,70 solicitudes/s, p95 1.159 ms). No se cierra: falta probar el boletín y Lighthouse móvil con 4G. TC-10 sigue
pendiente de realizar con 3–5 participantes. La interfaz de T6 no es requisito: las cuentas de prueba se pueden
preparar por CLI. Ver `docs/tareas_equipo.md` y `docs/estado_tc.md`.

### Seguimiento TC-08 · 28/11/2026

Corrida local de 300 s con 70 usuarios virtuales y sesiones distintas sobre las rutas RF-7 `/auth/yo`,
`/referencias` y `/centros/estado`: 3.230 solicitudes exitosas, 0 fallidas, 10,77 solicitudes/s y p95 global
de 207 ms (70, 88 y 305 ms por ruta, respectivamente). El arnés ahora ofrece `vista-red`, que solicita la
pantalla `/red` y sus llamadas API como un flujo por usuario; falta ejecutar la corrida completa de 300 s.
Después de levantar la aplicación local en `127.0.0.1:8080`, correr
`.\herramientas\ejecutar_prueba_carga_tc08.ps1 -UsarCuentaDemo`; `-Escenario api` conserva la línea base anterior.
Una preliminar de 30 s sobre Compose dio 195 solicitudes exitosas y 125 timeouts (6,50 solicitudes/s, p95 de
solicitudes 10.018 ms y p95 de apertura 30.082 ms), así que no cumple. Diagnosticar la respuesta de la API antes
de repetir la corrida completa. Resultados y arnés: `docs/estado_tc.md` y `herramientas/pruebas_carga_tc08.mjs`.

### Seguimiento Lighthouse TC-08 · 29/11/2026

Lighthouse CI auditó `/red` con la cuenta demo de Subdirector, en móvil y con 4G simulada: tres corridas,
Performance 93/94/85, accesibilidad 100 en las tres, buenas prácticas 100, LCP 1,4 s, TBT 320/290/570 ms y
CLS 0,018/0/0. Los informes quedan en `web/.lighthouseci/`. TC-08 sigue parcial hasta medir la carga sobre el
flujo `vista-red`. Comando: `npm --prefix web run lighthouse`.

### Cierre TC-08 · 06/12/2026

`vista-red` de 300 s en Compose con los datos reales, 70 sesiones distintas y la API en 1,0 vCPU (PR #44):
10,73 solicitudes/s, 0 fallidas, p95 de apertura 282 ms y de `/centros/estado` 247 ms. Con Lighthouse aprobado,
TC-08 queda cumplido (pendientes #66).

---

## Parte 1 · Ordenar los archivos

> **Hecha (13/11).**

La carpeta de arriba (`../`, «Proyecto Informatico») tiene material viejo que hay que ordenar
según `../COMO_ARMAR_LA_CARPETA.md`, pasos 2 y 3. **Muéstrame el plan de movimientos antes de mover nada.**

- `../codigo/analisis_informatico5.ipynb` → `notebooks/`
- `../codigo/datos/crudos` y `../codigo/datos/procesados` → `datos/crudos` y `datos/procesados`
- `../codigo/datos_prueba/*` → `datos/prueba/`
- Notebooks 1 a 4, `resultados_prueba/` y los PNG sueltos de `../codigo/` → `../archivo/`
- `../codigo/resultados/` → `../presentaciones/figuras/`
- `../PresentacionData/`: el .docx → `../informe/`; los PNG → `../presentaciones/`
- Verifica que `referencia/ing-software2/` exista y **no** tenga carpeta `.git` (si la tiene, avísame antes de borrarla).

Al final, las carpetas `../codigo/` y `../PresentacionData/` deben quedar vacías. No las borres: dime y lo hago yo.

## Parte 2 · Iniciar el repositorio

> **Hecha (13/11). Repositorio privado en GitHub: `Proyecto-Informatico-SART`.**

- `git init` en esta carpeta.
- `git status` y confirma que **no** aparecen: `datos/crudos`, `datos/procesados`, `referencia/` ni archivos `.env`.
  Sí debe aparecer `datos/prueba/`.
- Primer commit: «Estructura inicial de SART: especificación, parámetros e instrucciones».

## Parte 3 · Entender el proyecto

> **Hecha (13/11). Lo contradictorio quedó en `docs/pendientes_informe.md`.**

- Lee `CLAUDE.md`, todo `docs/` y `config/parametros.yaml`, y revisa por encima el notebook 5.
- Resume en unas 10 líneas qué entendiste.
- Lista qué información te falta o qué ves contradictorio.
- **No escribas código en esta parte.**

## Parte 4 · Planificar el backend

> **Hecha (13/11), y además: cuentas, sesión con MFA, modelo de datos completo y carga (ver `docs/avance.md`).**

Propón, sin crear archivos todavía:
- la estructura de `backend/`: `pyproject.toml` y los paquetes `sart/api`, `sart/tareas`, `sart/dominio` y `sart/db`;
- las dependencias (FastAPI, SQLAlchemy 2, Alembic, pandas, statsmodels, scipy, argon2, pytest, pytest-cov, ruff);
- el `docker-compose.yml` con PostgreSQL 16, con las credenciales en `.env` y un `.env.example`;
- qué funciones del notebook van a qué módulo.

Espera mi visto bueno antes de crear archivos.

## Parte 5 · Migrar la lógica del notebook (pruebas primero)

> **Hecha (14/11): TC-01, TC-05, TC-07 y TC-17; RB-4 con el criterio 1A y RB-3 anual.**

Lleva a `sart/dominio`, leyendo todos los valores desde `config/parametros.yaml`:
- semanas epidemiológicas (domingo a sábado, criterio del MINSAL) y la detección de la semana incompleta (RB-4);
- umbrales por centro (RB-3);
- regla de alerta con margen: ALERTA si pronóstico + k·(límite superior − pronóstico)/1,645 supera el p90 (RF-3);
- clasificación de MP2,5 en 5 niveles (RB-1);
- Erlang C y dotación mínima (RF-6, CI-2).

Orden de trabajo:
1. Escribe primero las pruebas TC-05, TC-07 y TC-17 a partir de los Gherkin de `docs/especificacion/`.
2. Después escribe el código que las hace pasar.
3. Ojo: el notebook usa 168 h para todos los centros; la especificación dice 123 h en SAPU y SAR y 168 h en hospitales. Sigue la especificación. Las horas del SUR no están definidas: déjalo como error claro si aparece un SUR.

## Parte 6 · Prueba de regresión del modelo

> **Hecha (14/11): reproduce todas las cifras con el panel del notebook (`datos/procesados/panel_semanal.parquet`). Opción C del modelo. Quedan pendientes las rutas del notebook (ver la parte 8).**
> **04/12: cifras actualizadas al panel regenerado con la señal viral corregida (pendientes #58).**

- Migra el ajuste del GLM quasi-Poisson y la predicción a `sart/dominio`.
- Agrega una prueba de regresión del backtest 2024–2026 con los datos reales de `datos/`. Debe reproducir:
  - WAPE 14,9 %;
  - con k = 0: precisión 0,84 y sensibilidad 0,48;
  - con k = 0,4: precisión 0,71 y sensibilidad 0,66;
  - línea base «semana anterior»: precisión 0,68 y sensibilidad 0,68.
- Si no da igual, explícame la diferencia antes de cambiar nada.
- Marca la prueba para que se salte cuando `datos/` no esté (en CI solo hay `datos/prueba/`).

## Parte 7 · Frontend

> **Hecha (13 y 14/11): partes fijas de los diseños de Figma; nombres en español (ver `docs/plan_reutilizacion_ing-software2.md`). Las pantallas aún no muestran datos (parte 9).**

Arma `web/` a partir de `referencia/ing-software2/main`, siguiendo `docs/plan_reutilizacion_ing-software2.md`:
- conserva Vite, TypeScript, MUI, axios, el contexto de autenticación y el patrón de permisos;
- cambia los roles a Jefatura, Subdirector y Administrador;
- agrega react-router (el correo de RF-15 necesita un enlace con URL a la página de acuse);
- crea la pantalla de estado del centro (RF-7): nivel con texto e ícono, no solo color (RNF-U-1);
- elimina las pantallas de incidentes, intervenciones y estudiantes;
- copia la licencia como `web/LICENSE-ing-software2`;
- no copies ningún `.env` de la referencia.

## Parte 8 · Corrida semanal (RF-2, RF-3, RF-6)

> **Hecha (14/11).** `python -m sart.tareas semanal [--fecha AAAA-MM-DD | --prueba]`. Decisiones: la dotación
> y el nivel se guardan con lo usado (#39); #29 cerrada (solo ALERTA notifica, por centro y semana); RF-3 E2
> definido (#41). Queda para RF-1: cargar el archivo real del DEIS (#45). Ver `docs/avance.md`.

Conecta la lógica de `sart/dominio` con la base: hoy el modelo solo corre sobre el parquet del notebook y no se
guarda ningún pronóstico ni alerta. **Muéstrame el plan antes de escribir código** (en particular, las dos
decisiones de abajo).

- **Panel desde la base:** arma el panel semanal (consultas por centro y semana + clima y MP2,5 agregados a la
  semana) leyendo `consulta_semanal` y `medicion`, con las mismas columnas que espera `sart/dominio/modelo.py`.
  Prueba de regresión: con `datos/prueba`, el panel armado desde la base debe coincidir con
  `datos/prueba/procesados/panel_semanal.parquet`.
- **Tarea** `sart/tareas/semanal.py` y comando `python -m sart.tareas semanal` (con `--prueba` para los datos de
  prueba), registrada en `corrida` (RNF-M-3) y leyendo `parametros_vigentes(sesion)` (RNF-M-4):
  1. `marcar_semanas` (RB-4) → la última semana completa es la `fecha_corte`;
  2. ajusta el modelo y pronostica la semana en curso de **cada centro con historia** (criterio de RF-2), con su
     intervalo de 90 %;
  3. guarda un `pronostico` vigente por centro y semana; si se vuelve a correr, el anterior queda `vigente = false`;
  4. clasifica con el `umbral_centro` vigente y el margen k (RF-3) y guarda una `alerta` de demanda cuando no es
     «normal»;
  5. dotación de hora punta con `recomendar_dotacion` (RF-6).
- **Decisiones que necesito antes:**
  - la dotación ¿se guarda (hoy no hay columna) o se calcula al leer, ya que es una función pura del pronóstico?;
  - #29: ¿«atención» genera alerta y notificación, o solo «alerta»? (hoy se guardan las dos).
- **Pruebas** (primero): todo centro con historia tiene pronóstico; correr dos veces deja uno solo vigente; un
  pronóstico con margen sobre el p90 queda ALERTA; la semana incompleta no se usa (RB-4).
- De paso: corrige las rutas del notebook 5 (`notebooks/analisis_informatico5.ipynb` todavía busca `datos/` y
  `datos_prueba/` junto a sí mismo; ahora están en `../datos/crudos`, `../datos/procesados` y `../datos/prueba/`).

## Parte 9 · Estado de los centros en la API y la web (RF-7)

> **Hecha (14/11).** `GET /centros/estado` y `/centros/{codigo}/estado` (TC-09), Mi centro y Red de centros con
> datos, y el detalle `/red/<código>`. Decisiones en `docs/pendientes_informe.md` #46 a #48. La jefatura llega
> a su pronóstico en 0 clics: Mi centro es su pantalla de inicio.

El primer endpoint de lectura, hecho con cuidado para que sirva de ejemplo al resto del equipo.

- `GET /centros/estado`: por centro, el nivel de la semana, el pronóstico con su intervalo, los umbrales, la
  dotación sugerida y el MP2,5 de su zona. La jefatura recibe **solo sus centros asignados**; el Subdirector y el
  administrador, todos (RNF-S-2). Sin datos de pacientes (RNF-S-5).
- Prueba de acceso por rol (TC-09): 0 accesos indebidos, incluida una jefatura que pide un centro ajeno.
- En la web: servicio en `web/src/servicios/`, y **Mi centro** y **Red de centros** muestran los datos reales,
  con el nivel siempre con texto o ícono (RNF-U-1) y estados de carga y vacío.
- Revisa que el estado del centro quede a 4 clics o menos (RF-7).

## Parte 10 · Preparar el trabajo en equipo

> **Hecha (14/11).** `.github/workflows/ci.yml`, `CONTRIBUTING.md` y `docs/tareas_equipo.md` (T1 a T14). El código ya
> está en GitHub y la CI pasa. El 16/11 se agregó la plantilla de PR
> `.github/pull_request_template.md` (citada en `CONTRIBUTING.md` y el `README.md`) y se protegió `main`: PR con una
> aprobación y los dos trabajos de la CI en verde, también para el administrador. Pendiente: crear issues.

- **CI en GitHub Actions** (`.github/workflows/`): backend con ruff, pytest con un servicio de PostgreSQL 16 y
  cobertura ≥ 70 % en `sart/dominio` y `sart/tareas` (RNF-M-1, RNF-M-2); web con lint, build y Vitest. Es parte
  de TC-13.
- **`CONTRIBUTING.md`:** instalación en 10 minutos, una rama por tarea (`rf-5/correo-alerta`), PR revisado por
  un compañero antes de entrar a `main`, commits en español con IDs, cómo escribir la prueba de un TC, y las
  reglas que no se negocian de `CLAUDE.md`.
- **`docs/tareas_equipo.md`:** el tablero con las tareas de «Qué falta» de `docs/avance.md`. Por tarea: RF y TC,
  qué hacer, archivos que toca, de qué depende, criterio de terminado, tamaño y perfil (back, front, datos o
  docs). La columna «Responsable» la llena Mario.
- Al final, actualiza `docs/avance.md`.
- Lo que se hace fuera del repositorio (subir con `git push`, proteger la rama `main` en GitHub, crear issues)
  **pregúntamelo antes**.