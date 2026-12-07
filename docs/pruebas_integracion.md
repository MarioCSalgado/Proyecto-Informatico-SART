# Validación de integración T4 → T5 → T8

Registro del 26/11/2026 (America/Santiago). Rama: `test/t4-t5-t8-integracion`.
Referencia de las pruebas: commit `67fa0ae` y sus cuatro commits anteriores de esta rama.
IDs: RF-5, RF-15, RF-10 y TC-06; evidencia parcial para TC-19.

## Pruebas automatizadas

| Entorno | Alcance | Resultado de la ejecución local |
|---|---|---|
| SQLite en memoria | Selección de pruebas relacionadas: envío simulado, acuse por API, historial, reenvío y escalamiento con tiempo simulado, fallos, permisos y auditoría. Incluye la conservación de umbrales históricos ante ajustes de T7. | **84 pruebas aprobadas**. |
| PostgreSQL 16.16 | Recorrido principal con `crear_base_temporal`, esquema migrado, transportador simulado y APIs reales de T5 y T8. Se comprueban estados, fechas y una sola auditoría al repetir la confirmación. | **1 prueba aprobada**, ejecutada por separado. |

La selección de regresión de SQLite y la prueba PostgreSQL suman 85 pruebas aprobadas. Ruff y
`git diff --check` pasaron. Los nuevos recorridos de integración bloquean SMTP real.
Estos resultados corresponden a la selección de pruebas relacionadas del backend.

Archivos de referencia:

- [Recorridos T4 → T5 → T8](../backend/tests/test_tc06_rf10_integracion.py), incluida
  `test_tc06_rf10_recorrido_principal_en_postgresql`.
- [Configuración T7 y conservación del historial](../backend/tests/test_tc17_rf9_configuracion.py), caso
  `test_tc17_rf10_cambiar_umbral_por_api_conserva_el_historial_de_dos_corridas`.

## Demostración visual con SMTP local y Mailpit

Se utilizaron datos sintéticos de `datos/prueba` en la base aislada
`sart_demo_integracion_0810979b`, con backend en 8001, frontend en 5174, SMTP local en 1025 y bandeja
Mailpit en 8025. Se ajustó un umbral exclusivamente en la base demo para garantizar una alerta.
La preparación conservó la base habitual `sart`, el código de producción y los archivos `.env`.

Mailpit recibió dos correos, dirigidos a las cuentas demo de jefatura y subdirección. La usuaria realizó
personalmente la confirmación desde la interfaz de acuse y comprobó en `/historial-alertas` el estado
**«Confirmada»**, con su fecha y hora. Este resultado visual fue comunicado por la usuaria; no se adjuntan
capturas a este registro.

| Dato observado en pantalla | Valor |
|---|---|
| Centro | Centro de demostración, código 100001 |
| Semana objetivo | SE 40 de 2026 |
| Pronóstico mostrado | 516 consultas |
| Dotación sugerida | 2 profesionales |
| Notificación y acuse | Confirmada, con fecha y hora visibles |

Esta demostración utilizó el envío SMTP de SART hacia Mailpit, sin correos externos. Cubre el recorrido
principal; los reenvíos, escalamientos, fallos y permisos se verificaron mediante las pruebas automatizadas.

## Alcance y pendiente de aceptación

La integración queda validada con datos controlados y sintéticos. **TC-19 sigue parcial y pendiente de
aceptación**: falta reproducir las alertas del invierno de 2025 con datos reales y comparar cada emisión
con las consultas observadas. La demostración de la SE 40 de 2026 no sustituye ese backtest ni acredita
la capacidad predictiva con datos reales.

# Validación de la suspensión y reactivación de cuentas (#18 y #24)

Registro del 06/12/2026. Rama: `feat/suspension-cuentas`, con `main` integrado después de
las PR #38, #39, #41 y #44. IDs: RF-9, RF-16, RF-5, RF-8, RF-15, RB-2, RNF-S-1, TC-06 y TC-09; decisiones en
`docs/pendientes_informe.md` (#67 a #70).

## Pruebas automatizadas

| Entorno | Alcance | Resultado |
|---|---|---|
| Backend, PostgreSQL 16 | Suite completa. Incluye el modelo y la migración `0010`, las reglas y la auditoría de suspender y reactivar, el inicio de sesión y la sesión abierta de una cuenta suspendida, las rutas de administración y su control de acceso (TC-09), los destinatarios de RF-5, el reenvío y el escalamiento de RB-2 (TC-06) y el boletín de RF-8. | **754 aprobadas**, 12 omitidas por falta de datos reales o del contenedor de la base. Ruff sin errores. |
| Web (Vitest) | Columna «Estado», acciones «Suspender» y «Reactivar», diálogos y aviso de continuidad. | **86 aprobadas**. `npm run lint` y `npm run build` sin errores. |

Archivos principales: `test_rf9_suspension_cuentas.py`, `test_rf9_suspension_acceso.py`,
`test_tc09_rf9_administracion.py`, `test_rf5_envio.py`, `test_tc06_reenvio_escalamiento.py`,
`test_tc18_boletin_envio.py`, `test_modelo_usuarios.py`, `test_migraciones.py` y
`web/src/tests/administracionUsuarios.test.tsx`.

## Prueba manual con SMTP local y Mailpit

Se utilizó la base local, las cuentas de `python -m sart.demo preparar`, la
API, la web y Mailpit (`correo-prueba`). Para asegurar una alerta, se fijaron umbrales bajos solo en la base
local para el Centro de prueba 01 (100001).

| Paso | Acción | Resultado observado |
|---|---|---|
| Administración | Suspender y reactivar a la jefatura desde **Administración → Usuarios**. | Estado «Suspendida desde …» y «Activa»; el diálogo de suspensión avisó que el centro 100001 quedaba sin jefatura activa. |
| A · Control (jefatura activa) | `python -m sart.tareas semanal --prueba` | 1 ALERTA emitida; **2 correos** en Mailpit, a la jefatura y al Subdirector. |
| B · Escalamiento | Suspender a la jefatura y correr `python -m sart.tareas seguimiento`. | «reenviadas 0, escaladas 1»: **un correo al Subdirector** con la alerta sin confirmar, sin esperar las 48 h, y **ningún recordatorio a la jefatura**. |
| C · Boletín | `python -m sart.tareas boletin` con la jefatura suspendida. | Solo se consideró al Subdirector («sin pronóstico 1»); la jefatura suspendida no entró en el envío. No hubo boletín por la fecha de los datos de prueba; el envío con pronóstico vigente está cubierto por `test_tc18_boletin_envio.py`. |

Tras la prueba se ajustó el encabezado del correo de escalamiento: cuando incluye una jefatura suspendida, ya
no afirma que pasaron 48 horas, sino que la alerta se escala por el plazo o por la suspensión de la cuenta.
El cambio está cubierto por `test_tc06_reenvio_escalamiento.py`.

El rechazo del inicio de sesión y el corte de la sesión abierta de una cuenta suspendida se verificaron con
las pruebas automatizadas (`test_rf9_suspension_acceso.py`).