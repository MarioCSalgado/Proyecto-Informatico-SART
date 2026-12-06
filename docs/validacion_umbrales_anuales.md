# Validación de los pendientes #32 y #36

RF-3, RF-9, RB-3, RF-10 y TC-17. Rama `feat/recalculo-anual-umbrales`.

## Alcance y evidencia

- Fases 1 y 2 validadas: API y acción de T7 para restablecer el cálculo con motivo obligatorio,
  autorización de administrador, auditoría y conservación del manual si no existe reemplazo válido.
  La usuaria completó la demostración manual de T7, incluido el rechazo por historia insuficiente.
- Fase 3 validada: control anual persistente, bloqueo, cierre transaccional, respeto de manuales antiguos,
  mínimo de 52 semanas y comprobación conservadora de evidencia anterior.
- Fase 4 validada y guardada en `cc0e895`: activación tras DEIS, recuperación al arrancar el planificador,
  una sola evaluación para años pendientes coincidentes y diagnóstico del uso del umbral anterior.
- Fase 5 validada: regresión general y demostración anual aislada; revisión visual satisfactoria
  confirmada por la usuaria el 01/12/2026.

Pruebas principales: `test_rf9_restablecer_umbrales.py`, `test_rf3_ciclo_anual_umbrales.py`,
`test_rf3_activacion_deis.py`, `test_tc17_rf9_configuracion.py`, `test_tc19_rf10_historial.py` y
`web/src/tests/configuracionAdministracion.test.tsx`. Los resultados finales se registran en `docs/avance.md`.

Regresión general del 01/12/2026: **615 pruebas backend aprobadas, 12 omitidas**, cobertura global 93 %,
dominio/tareas 92 % (mínimo 70 %); **81 pruebas frontend aprobadas**. Ruff, ESLint, TypeScript, build y
`git diff --check` correctos. Los 19 casos de restablecimiento, 42 de control anual, 37 de activación y
cuatro de migraciones aprobaron sin omisiones. PostgreSQL 16.16 usó `crear_base_temporal`; no quedaron
bases `sart_prueba_*`. Las omisiones corresponden a datos reales, Mailpit y restauración con Docker.
Advertencias no bloqueantes: cliente de pruebas Starlette y paquete web mayor de 500 kB.

## Comportamiento implementado

La primera ingesta DEIS confirmada con filas aceptadas desde marzo activa el año. El pendiente y la
referencia a la corrida se guardan juntos; el cálculo posterior usa otra sesión. Al iniciar T11 se
recuperan esos pendientes, verificando su evidencia, sin esperar otra ingesta ni anticipar un ciclo nuevo.
Los fallos de SINCA y Open-Meteo no condicionan el cálculo anual.

Se usan las semanas válidas más recientes disponibles y los parámetros vigentes. Un centro sin 52 semanas
conserva su umbral anterior y genera una advertencia. Sin centros elegibles, el ciclo permanece pendiente.
Los manuales se respetan sin límite de antigüedad. Restablecerlos individualmente no completa el ciclo anual.

Si coinciden años activados pendientes, una evaluación del más reciente cubre los anteriores con el mismo
corte, sin versiones duplicadas. El cierre conjunto es atómico y deja `cubierto_por_anio` y auditoría.
Las alertas anteriores mantienen la versión de umbral usada; los pronósticos posteriores usan la vigente.

## Demostración local preparada el 01/12/2026

Esta instancia es temporal y específica de esta máquina:

- Web: <http://127.0.0.3:5175>; backend: <http://127.0.0.1:8002>.
- Base nueva: `sart_demo_anual_7b77ffdf`, PostgreSQL 16.16 en `127.0.0.1:55432`.
- Archivos y acceso: `%LOCALAPPDATA%\Temp\sart_demo_anual_7b77ffdf\ACCESO.txt`.
- No se modificaron `.env`, Docker Compose, la fecha del equipo ni la demostración anterior.
- Las fechas de referencia son simuladas; las fechas de emisión y auditoría conservan el reloj real.
- SMTP y descargas externas bloqueados. El controlador entrega archivos DEIS y respuestas ambientales
  sintéticos a los cargadores reales. El pronóstico de 300 consultas es controlado: se sustituye el
  predictor, conservando clasificación, persistencia e historial reales. No valida la precisión del GLM.

Centros: `100001` calculado (p75=40, p90=50 iniciales); `100002` manual desde 2015 (70, 90);
`100003` con 12 semanas y manual (70, 90). Los dos primeros tienen 60 semanas sintéticas.
Estado inicial: dos alertas de la SE 9 de 2026 y ningún ciclo anual activado.
Estado final validado: ciclo 2026 completado con un intento, una sola versión nueva de umbral y cuatro
alertas conservadas. 100001 tiene 137,25/146,10 (calculado); 100002 y 100003 mantienen 70/90 (manual).
La recuperación no necesitó otra ingesta y las repeticiones no duplicaron versiones ni cierres.
El pronóstico antiguo de 100001 conserva el umbral 50; el posterior usa 146,10. Solo cambia correctamente
la vigencia del pronóstico anterior. Estos resultados fueron comprobados por API/base y revisados
visualmente por la usuaria.

Se ensayó el controlador en otra base nueva, `sart_demo_anual_26cae187`: ingesta con corte, recuperación,
repetición y nuevo pronóstico. Comprobaciones aprobadas: un intento anual, una versión nueva de umbral,
manual antiguo conservado, cuatro alertas y referencias originales intactas. También se verificaron por
HTTP el acceso administrador, T7/T8 y la cabecera `X-SART-Demo-Base` a través del proxy de la demo personal.
El ensayo independiente se complementó con la ejecución final sobre la demo personal y la validación
visual satisfactoria de la usuaria.

### Secuencia de la demostración realizada

La base indicada ya está en el estado final validado. Estos pasos documentan la ejecución; para repetir
la transición inicial completa se necesita otra base aislada. Para revisar la existente basta con
`estado`, Administración → Umbrales/Historial y `/historial-alertas`.

#### Pasos en PowerShell

Desde la raíz del repositorio, definir:

```powershell
$py = (Resolve-Path .\backend\.venv\Scripts\python.exe).Path
$demo = "$env:LOCALAPPDATA\Temp\sart_demo_anual_7b77ffdf\control_demo.py"
Get-Content "$env:LOCALAPPDATA\Temp\sart_demo_anual_7b77ffdf\ACCESO.txt"
& $py $demo estado
```

1. Iniciar sesión en la web como administradora con las credenciales locales. Revisar Administración →
   Umbrales e Historial, y `/historial-alertas`. Dejar la edición de T7 para el paso 6.
2. Ingesta antes de marzo: debe aceptar los datos sin crear un ciclo anual.

   ```powershell
   & $py $demo ingesta --fecha 2026-02-28
   ```

3. Simular un corte después de confirmar DEIS. Debe quedar 2026 pendiente, con cero intentos.

   ```powershell
   & $py $demo interrumpir --fecha 2026-03-02
   & $py $demo estado
   ```

4. Recuperar sin otra ingesta. Es el servicio que llama T11 al arrancar. Debe completar 2026 una vez,
   reemplazar el calculado y conservar los dos manuales. La historia insuficiente debe advertirse.

   ```powershell
   & $py $demo recuperar --fecha 2026-03-02
   & $py $demo recuperar --fecha 2026-03-02
   & $py $demo ingesta --fecha 2026-03-03
   ```

   Las repeticiones deben mantener el contador en uno y no añadir versiones. Recargar Administración.

5. Generar otro pronóstico controlado y recargar T8. Deben existir cuatro alertas; las originales
   conservan sus umbrales y el pronóstico nuevo de 100001 usa la nueva versión. `estado` muestra los IDs.

   ```powershell
   & $py $demo pronostico --fecha 2026-03-02
   ```

6. En T7, editar manualmente 100001 con motivo y después «Restablecer cálculo automático» con otro motivo.
   Sin motivo se debe impedir guardar; con motivo debe cambiar el origen y aparecer en el historial.
   En 100003 el restablecimiento debe rechazarse sin perder su manual. El ciclo anual sigue completado.
7. Opcional: `ingesta --fecha 2027-03-02` inicia el siguiente ciclo y mantiene las excepciones manuales.

Los comandos modifican únicamente esta base nueva. No volver a ejecutar `preparar`: el escenario ya está
cargado y ese comando rechaza una base poblada. Para empezar desde cero se debe crear otra base aislada.

## Límites y pendientes

- La demostración y las pruebas sintéticas no completan TC-19 con datos del invierno real de 2025.
- La recuperación requiere arrancar el planificador y disponer de la evidencia DEIS confirmada. No se
  añadió recuperación general de otras tareas perdidas. Una recuperación lenta puede retrasarlas.
- Ante pérdida total de conexión, no es posible guardar el diagnóstico en la base en ese instante;
  el pendiente confirmado permite reintentar. Los errores controlados guardan tipo y etapa, sin texto
  arbitrario que pueda revelar información sensible.
- La migración 0009 debe aplicarse antes de desplegar este código. Es aditiva, no recalcula durante la
  migración y su reversión elimina el control anual; un rollback posterior exige revisar esa pérdida de
  evidencia antes de volver a activar el sistema.
- Trasladar las decisiones a RF-9/RB-3 y al informe; no se editaron los documentos generados de la
  especificación. Las ramas ajenas no se integraron. La comprobación de compatibilidad con los PR abiertos
  corresponde a las referencias consultadas el 01/12, no a cambios futuros.

La fase 5 y su revisión visual están validadas. Queda trasladar las resoluciones al informe; TC-19
permanece parcial y no se declara validado el cron de producción ni la precisión del predictor de la demo.

## Secciones del informe que deben actualizarse

- §3.2, RF-9: restablecimiento solo por administrador, motivo, auditoría, conservación de versiones y
  rechazo sin cambios si no hay reemplazo válido. Los manuales se conservan sin límite de antigüedad.
- §3.2, RF-1 y RF-3: activación tras DEIS confirmado desde marzo, cálculo antes del pronóstico y uso de
  la versión vigente; las fuentes ambientales no condicionan el recálculo anual.
- §6, RB-3: ventana vigente y semanas recientes, mínimo 52, omisiones, recuperación de pendientes,
  prevención de duplicados y cierre conjunto auditado. Separar ciclo anual, recálculo extraordinario y
  restablecimiento individual.
- §5.1, Modelo de información: versiones de UmbralCentro y referencia histórica desde Pronóstico;
  CicloAnualUmbrales con año, estado, intentos, evidencia, corte, error y resumen.
- §4.6, RNF-M-3 y RNF-M-4: registro de fallos y omisiones, continuidad con el umbral anterior y lectura de
  parámetros vigentes. Distinguir mes/horarios del YAML y claves editables desde T7.
- §11, Trazabilidad: evidencia RF-3/RF-9/RF-10 y TC-17; registrar regresión y demostración sintética,
  manteniendo TC-19 parcial hasta su backtest real de 2025.

Editar el informe fuente y regenerar la especificación; no corregir los Markdown generados a mano.
