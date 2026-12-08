# Tablero de tareas del equipo

Lo que falta para la entrega, a partir de «Qué falta» de `docs/avance.md` (14/11/2026). Cada tarea se hace en su
rama y entra por PR revisado por un compañero (ver `CONTRIBUTING.md`).

**Asignación (14/11/2026):** por sorteo entre Benjamín, Daniel, Juan, Joaquín y Jocabed (Mario no toma tareas de esta etapa), 3 tareas por persona y una con 2. Daniel, solo tareas sin interfaz, como pidió. Sorteo reproducible con `random.Random(20261114)`. Si alguien quiere cambiar, se acuerda entre los dos y se actualiza la tabla.
Al terminar una tarea, se marca aquí y se actualiza `docs/estado_tc.md` si cerró un TC.

Tamaño: **S** ≈ 1 día · **M** ≈ 2–4 días · **L** ≈ una semana. Perfil: back (Python, API, base), front (React),
datos (fuentes y modelo), docs.

## Resumen

| # | Tarea | IDs | Depende de | Tamaño | Perfil | Responsable | Estado |
|---|---|---|---|---|---|---|---|
| T1 | Cargar el archivo real del DEIS | RF-1, TC-02 · #45 | — | M | datos, back | Daniel Aburto | Hecha (PR #18, 17/11); con datos reales la señal viral cambia (pendientes #58) |
| T2 | Descarga automática de DEIS, SINCA y Open-Meteo | RF-1, TC-02, RNF-M-3 | T1 | L | datos, back | Daniel Aburto | Hecha (PR #20, 17/11) |
| T3 | Alerta ambiental diaria (07:00) | RF-4, TC-12 | — | M | back | Joaquín Sandoval | Hecha (PR #19, 17/11); 27/11: un punto de Open-Meteo por comuna (#59) y TC-12 no evaluable todavía, se mide en el invierno 2027 (#61) |
| T4 | Correo de alerta | RF-5, TC-06 | — | M | back | Joaquín Sandoval | Hecha (PR #19, 17/11) |
| T5 | «Confirmar lectura», reenvío y escalamiento | RF-15, RB-2, TC-06 · #34 | T4 | L | back, front | Juan Carvajal | Hecha (17/11): acuse, reenvío y escalamiento con el correo de T4 |
| T6 | Administración de cuentas y centros desde la web | RF-9, RF-16, TC-09, TC-16 | — | L | back, front | Juan Carvajal | Hecha (16/11) |
| T7 | Umbrales y parámetros desde la web | RF-9, RB-3, TC-17 | T6 | M | back, front | Jocabed López | Hecha (PR #21, 17/11) |
| T8 | Historial de alertas | RF-10, TC-19 | — | M | back, front | Jocabed López | Hecha (PR #22, 17/11); TC-19 con el invierno 2025 real el 27/11 (#62) |
| T9 | Exportación CSV | RF-11, TC-15 | — | S | back, front | Joaquín Sandoval | Hecha (17/11, la hizo Mario) |
| T10 | Mapa de centros | RF-12, TC-20 | — | M | front | Benjamín Díaz | Hecha (PR #17, 17/11) |
| T11 | Planificador de horarios y Docker Compose completo | RNF-P-1, RNF-P-2, TC-13 | T2, T3, T4 | M | back | Daniel Aburto | Hecha (17/11, la hizo Mario) |
| T12 | Boletín redactado con el LLM | RF-8, TC-18 | T4 | M | back | Juan Carvajal | Hecha (17/11) salvo elegir el proveedor del LLM (#12): mientras, sale la plantilla |
| T13 | Pruebas de carga y de uso | TC-08, TC-10, RNF-R-1, RNF-R-2 | Cuentas de prueba por CLI | M | docs, front | Benjamín Díaz | En curso: TC-08 cumplido (carga `vista-red` de 300 s con p95 de apertura 282 ms y Lighthouse aprobado); falta TC-10 con personas |
| T14 | Cerrar las decisiones abiertas con el equipo | #18, #22, #24, #34, #38, #40, #42 | — | S | docs | Jocabed López | En curso: propuesta escrita (pendientes, 17/11); falta confirmarla con el equipo. #18 y #24 decididas e implementadas (06/12, pendientes #67 a #70) |

## Detalle

### T1 · Cargar el archivo real del DEIS (RF-1, TC-02 · pendientes #45)
- **Qué hacer:** `cargar_consultas` solo entiende el formato de `datos/prueba` (`IdEstablecimiento`, `Menores_1`…,
  glosas como «Infección respiratoria aguda alta»). El archivo real usa `EstablecimientoCodigo`, `NumTotal`,
  `NumMenor1Anio`…, glosas como «IRA Alta (J00-J06)», y trae subtotales («- Por covid-19…», «- Causas sistema
  respiratorio») y totales que **no** deben sumarse dos veces. Aceptar los dos formatos (o convertir el real) y
  aplicar el calendario del MINSAL a las semanas que cruzan el año (#11).
- **Archivos:** `backend/sart/tareas/carga.py`, `backend/sart/dominio/catalogo.py`, `config/parametros.yaml`
  (`ingesta.causas`), `backend/tests/test_carga_*.py`.
- **Terminado cuando:** el panel armado desde la base con los datos reales coincide con
  `datos/procesados/panel_semanal.parquet` (como `test_rf2_panel_desde_la_base.py` con los de prueba), y
  `python -m sart.tareas semanal --fecha 2026-10-05` da pronóstico a los 31 centros con historia (Gherkin de RF-2).

### T2 · Descarga automática (RF-1, TC-02, RNF-M-3)
- **Qué hacer:** bajar cada día el archivo del DEIS (datos.gob.cl), el MP2,5 de SINCA y el clima y el pronóstico
  de MP2,5 de Open-Meteo, guardar la copia cruda, cargar con las funciones existentes y registrar la corrida; con
  `ingesta.reintentos_fuente` reintentos y aviso si una fuente falla dos veces seguidas (ya existe
  `hay_que_avisar`). Las URL están en el notebook 5.
- **Archivos:** nuevo `backend/sart/tareas/descarga.py`, `backend/sart/tareas/corridas.py`, `config/parametros.yaml`.
- **Depende de:** T1. **Terminado cuando:** TC-02 pasa con las descargas simuladas (sin red en la CI) y una corrida
  real deja las cuatro fuentes cargadas.

### T3 · Alerta ambiental diaria (RF-4, TC-12)
- **Qué hacer:** a las 07:00, promedio diario pronosticado de MP2,5 de los próximos 5 días por zona, clasificado
  con `clasificar_mp25` (RB-1, ya probado en TC-05); guardar una `alerta` ambiental por día sobre la norma, con la
  aclaración de que no es una declaración oficial (E2), y «datos insuficientes» si no hay pronóstico (E1, RB-5).
- **Archivos:** nuevo `backend/sart/tareas/ambiental.py`, `backend/sart/dominio/mp25.py`, pruebas `test_tc12_*.py`.
- **Terminado cuando:** pasa el Gherkin de RF-4 (95 µg/m³ el sábado → nivel «Alerta») y TC-12.

### T4 · Correo de alerta (RF-5, TC-06)
- **Qué hacer:** tomar `alertas_por_notificar` (ya decide qué se envía, #29), armar un correo por usuario solo con
  sus centros, enviar antes de las 08:00 con `notificaciones.reintentos_envio` reintentos y registrar la
  `notificacion` (estado y fecha; «fallida» si no se pudo). Servidor de correo en `.env`, nunca en el código.
  El correo enlaza a `/acuse/<token_acuse>`.
- **Archivos:** nuevo `backend/sart/tareas/notificaciones.py`, `backend/sart/db/alertas.py`, `.env.example`.
- **Terminado cuando:** el Gherkin de RF-5 pasa (un correo y no un segundo si el proceso se repite) con un servidor
  SMTP de prueba, y ningún correo lleva datos de pacientes.

### T5 · «Confirmar lectura», reenvío y escalamiento (RF-15, RB-2, TC-06 · #34)
- **Qué hacer:** página `/acuse/<token>` con el botón «Confirmar lectura» (el acuse no se registra al abrir el
  enlace), ruta de la API que lo registra con fecha, y tarea que reenvía a las 24 h sin acuse y escala al
  Subdirector a las 48 h (`notificaciones.reenvio_horas` y `escalamiento_horas`). Todo en la auditoría.
- **Depende de:** T4 y de decidir #34 (¿exige iniciar sesión?). **Terminado cuando:** TC-06 pasa completo.
- **Avance (16/11):** hechos `GET /acuse/<token>`, `POST /acuse/<token>/confirmar` y la página (`web/src/pantallas/Acuse.tsx`),
  con sesión obligatoria (#34, opción recomendada, provisoria: pendientes #50), y la regla `paso_rb2` en
  `sart/dominio/acuse.py`. Falta la tarea que reenvía y escala usando `paso_rb2` y el envío de T4.
- **Avance (17/11):** `python -m sart.tareas seguimiento` (`sart/tareas/seguimiento.py`) aplica `paso_rb2` con el
  correo de T4: reenvía a la jefatura a las 24 h, escala al Subdirector a las 48 h y avisa al administrador de
  las fallidas (RF-15 E2). TC-06 completo (`test_tc06_reenvio_escalamiento.py`). Decisiones en pendientes #53 y #54.

### T6 · Administración de cuentas y centros desde la web (RF-9, RF-16, TC-09, TC-16)
- **Qué hacer:** API para listar, crear (con la aceptación de la finalidad), dar de baja y asignar centros, solo
  para el administrador con MFA; conectar la pestaña «Usuarios» de Administración. La lógica ya existe en
  `sart/db/cuentas.py` (hoy se usa desde `python -m sart.cuentas`).
- **Archivos:** nuevo `backend/sart/api/administracion.py`, `web/src/pantallas/Administracion.tsx`, servicio nuevo.
- **Terminado cuando:** TC-16 pasa también en la pantalla y TC-09 cubre las rutas de RF-9 (0 accesos indebidos).
- **Hecha (16/11):** `sart/api/administracion.py` (`/administracion/usuarios`: listar, crear, centros, baja) y la
  pestaña «Usuarios» (`web/src/pantallas/UsuariosAdministracion.tsx`). Decisiones en pendientes #51.

### T7 · Umbrales y parámetros desde la web (RF-9, RB-3, TC-17)

Ampliación #32/#36 en `feat/recalculo-anual-umbrales`: fases 1–5 validadas, incluida la revisión visual anual.
[Implementación, evidencia y demostración aislada](validacion_umbrales_anuales.md). Falta trasladar
las decisiones al informe.

- **Alcance original integrado (PR #21):** API y pantalla de umbrales, parámetros e historial, reutilizando
  `fijar_umbral_manual` y `ajustar_parametro`, con motivo obligatorio. Solo las claves de
  `administracion.parametros_editables` son editables desde la web.
- **Dependencia original:** T6. **Validación:** cambiar k desde la web cambia el nivel en la corrida siguiente
  (TC-17) y el cambio aparece en el historial. La ampliación de restablecimiento está descrita arriba.

### T8 · Historial de alertas (RF-10, TC-19)
- **Qué hacer:** API y pantalla con las alertas pasadas de los centros del usuario, con nivel, semana, pronóstico,
  dotación original (#39) y estado del acuse registrado. Filtros por centro, fechas de semana objetivo y nivel.
- **Implementado y probado:** API y pantalla de historial con filtros, comparación con lo observado y alertas ligadas
  a pronósticos reemplazados. La jefatura ve sus propios estados de notificación y acuse. Subdirección y administración
  ven un resumen por alerta. El historial audita los intentos de jefatura rechazados con 403. Hay pruebas con datos
  controlados en SQLite y PostgreSQL, y pruebas de la pantalla.
- **Pendiente de aceptación (TC-19):** obtener el panel real (`datos/procesados/panel_semanal.parquet`),
  reproducir las emisiones del invierno de 2025 y verificar cada alerta frente a las consultas observadas.
- **Integración validada con datos controlados y sintéticos:** recorrido T4 → T5 → T8 probado de forma
  automatizada en SQLite y PostgreSQL, y recorrido principal confirmado manualmente en la interfaz con
  SMTP local y Mailpit. Evidencia y alcance en [pruebas de integración](pruebas_integracion.md).
  Sigue pendiente la aceptación de TC-19 con datos reales del invierno de 2025.
- **Terminado cuando:** pasa TC-19.

### T9 · Exportación CSV (RF-11, TC-15)
- **Hecha (17/11, Mario):** `GET /exportar/centros.csv[?codigo_deis=]` y los botones «Descargar CSV» (Mi centro) y
  «Exportar red CSV» (Red de centros). TC-15 en `backend/tests/test_tc15_exportacion_csv.py`. Decisiones en
  pendientes #56.
- **Qué hacer:** activar «Descargar CSV» (Mi centro) y «Exportar red CSV» (Red de centros) con los mismos datos de
  `GET /centros/estado`, respetando lo que cada rol puede ver. Sin datos de pacientes; citar la fuente (CC BY-NC).
- **Terminado cuando:** pasa TC-15.

### T10 · Mapa de centros (RF-12, TC-20)
- **Qué hacer:** mapa del Gran Concepción con cada centro coloreado **y rotulado** por nivel (RNF-U-1), a partir de
  la latitud y longitud de `centro_salud` agregadas a la respuesta de RF-7.
- **Terminado cuando:** pasa TC-20 y se ve bien a 390 px.

### T11 · Planificador y Docker Compose completo (RNF-P-1, RNF-P-2, TC-13)
- **Hecha (17/11, Mario):** `python -m sart.planificador` (horarios de `config/parametros.yaml`, cada tarea en su
  proceso) y `docker compose up -d --build` con base, API, planificador y web (nginx con `/api`), dentro de
  2 vCPU y 3,9 GB. Construcción desde cero: 89 s. Decisiones en pendientes #57.
- **Qué hacer:** correr a su hora el respaldo (04:30), la ingesta (05:00), el pronóstico (lunes 06:00), la alerta
  ambiental (07:00) y el boletín (antes de 08:00), con los horarios de `config/parametros.yaml`; agregar la API y
  la web a `docker-compose.yml`, dentro de 2 vCPU y 4 GB.
- **Depende de:** T2, T3 y T4. **Terminado cuando:** `docker compose up` levanta todo y TC-13 pasa.

### T12 · Boletín redactado con el LLM (RF-8, TC-18)
- **Qué hacer:** resumen del lunes redactado por el LLM **solo con cifras agregadas**, sin nombres ni correos, y
  sin poder cambiar un nivel (se comprueba que las cifras del texto coinciden con las de la base).
- **Depende de:** T4. **Terminado cuando:** pasa TC-18. Es posterior al MVP.
- **Avance (16/11):** `sart/dominio/boletin.py` arma las filas desde `estado_de_centros`, el texto para el LLM y la
  revisión de cifras y niveles, con plantilla de respaldo (pendientes #52). TC-18 pasa con un LLM de prueba. Falta
  elegir el proveedor (#12) y mandar el boletín con el correo de T4.
- **Avance (17/11):** `python -m sart.tareas boletin` (`sart/tareas/boletin.py`) lo manda por correo: cada jefatura
  con sus centros y el Subdirector con la red, una vez por semana (`test_tc18_boletin_envio.py`, pendientes #55).
  Sigue faltando elegir el proveedor (#12): mientras tanto sale la plantilla.

### T13 · Pruebas de carga y de uso (TC-08, TC-10)
- **Qué hacer:** TC-08 (70 usuarios en 5 minutos, p95 ≤ 2 s; Lighthouse móvil con 4G) y TC-10 (3 a 5 personas,
  ≥ 80 % llega en 4 clics). Hoy la jefatura llega a su pronóstico en 0 clics (Mi centro es su inicio).
- **Depende de:** cuentas sintéticas preparadas por CLI; no requiere que esté terminada la interfaz de T6.
- **Avance (16/11/2026):** una carga de 5 minutos sobre `GET /centros/estado` simuló 70 usuarios virtuales con
  una sesión local compartida: 3.209 solicitudes exitosas, 0 fallidas, 10,70 solicitudes/s y p95 de 1.159 ms.
  Cumple los umbrales de carga en ese endpoint, pero no cierra TC-08: falta repetir sobre el boletín. El arnés
  está en `herramientas/pruebas_carga_tc08.mjs` y
  `herramientas/ejecutar_prueba_carga_tc08.ps1`.
- **Avance (29/11/2026):** Lighthouse CI auditó `/red` con la cuenta demo de Subdirector, en móvil y con 4G
  simulada: tres corridas, Performance 93/94/85, accesibilidad 100, buenas prácticas 100, LCP 1,4 s,
  TBT 320/290/570 ms y CLS 0,018/0/0. Informes locales en `web/.lighthouseci/`.
- **Escenario de carga TC-08 añadido:** `vista-red` simula cada apertura como una secuencia autenticada de
  `/red`, `/api/auth/yo`, `/api/referencias` y `/api/centros/estado`; la línea base anterior sigue disponible con
  `-Escenario api`. Prueba la vista que entrega las cifras de la red, no el envío de correo de RF-8/TC-18.
  Falta ejecutar la corrida completa de 300 s sobre la aplicación local con
  `.\herramientas\ejecutar_prueba_carga_tc08.ps1 -UsarCuentaDemo`.
- **Preliminar (29/11/2026, 30 s):** 70 sesiones únicas, 195 solicitudes exitosas, 125 timeouts,
  6,50 solicitudes/s, p95 10.018 ms y p95 de apertura 30.082 ms. No cumple los umbrales; diagnosticar antes de
  ejecutar la corrida de 300 s.
- **Pendiente:** ejecutar la prueba de uso TC-10 con 3–5 personas y registrar si al menos el 80 % llega en
  4 clics. **Terminado cuando:** TC-08 y TC-10 estén completos y sus resultados documentados.

### T14 · Decisiones abiertas (docs)
- **Qué hacer:** cerrar con el equipo y pasar al informe: #34 (acuse con sesión), #18 y #24 (desactivar cuentas; implementadas el 06/12, falta su texto en el informe),
  #22 (tarjeta de virus del ISP), #38 (copia de los respaldos), #40 (horas de un SUR), #42 (RF-2 E2 para los
  rezagos ambientales). Ver `docs/pendientes_informe.md`.
- **Terminado cuando:** cada una tiene decisión escrita en `pendientes_informe.md` y su sección del informe.
