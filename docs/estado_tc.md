# Estado de los casos de prueba

Avance RF-4/RF-5 (27/11/2026): `backend/tests/test_rf4_rf5_integracion.py` verifica el comando ambiental
con envío simulado, persistencia y repetición/recuperación sin duplicados, tanto con pronósticos como con
SINCA, en SQLite aislada y PostgreSQL temporal. No acredita la sensibilidad real de TC-12 ni el backtest
de TC-19. SMTP local se comprobó con Mailpit y datos sintéticos; la revisión visual personal sigue pendiente.
Segunda etapa: se prueba también la distinción entre pronóstico y observación SINCA en el correo,
la aclaración no oficial controlada y la conservación del contenido de demanda (`test_rf5_envio.py`).
No se amplía el alcance de validación real de los TC.
Tercera etapa: seis casos PostgreSQL aprobados (generación/envío, repetición y recuperación dentro de la
reevaluación actual, cada uno con pronóstico y SINCA). Se verificó el destino antes de migrar y se limpiaron
las bases creadas por `crear_base_temporal`; envío simulado con SMTP real bloqueado.
Preparación SMTP: cuatro correos ambientales recibidos en Mailpit (jefatura y subdirección, pronóstico y
SINCA), contenido y enlaces de acuse verificados sin confirmar; repetir cada corrida no agregó avisos.
Esta evidencia es técnica: la usuaria todavía no realizó la demostración visual ni confirmó los acuses de esta demo.
Revisión técnica: 23 casos añadidos (el archivo ambiental reúne 42, con 10 PostgreSQL). Suite backend:
545 aprobadas y 9 omitidas (8 por datos reales ausentes y 1 SMTP opcional); 22 de integración PostgreSQL
aprobadas, cobertura de dominio/tareas 93,3 %, Ruff sin errores. Esto no cambia el estado parcial de TC-12.

| Caso | RF | Implementado | Pasa | Archivo |
|---|---|---|---|---|
| TC-01 | RF-1 | ☑ | ☑ | `backend/tests/test_tc01_semanas.py` (calendario y semanas que cruzan el año) y `test_tc01_semana_incompleta.py` (marca de RB-4) |
| TC-02 | RF-1 | ☑ | ☑ | `backend/tests/test_tc02_descarga.py` (descargas simuladas, sin red: fuente caída con reintentos, aviso y último dato válido; columna renombrada) y `test_carga_deis_real.py` (archivo real del DEIS, opcional con `SART_DATOS_REALES`) |
| TC-03 | RF-2 | ☑ | ☑ | `backend/tests/test_regresion_backtest.py`: WAPE 14,9 %, bajo la línea base (con los datos reales de `datos/`; en CI se salta). Con el panel del sistema hasta el 15/11/2026 (`docs/resultados/comparacion_modelos.md`) el WAPE empata con la semana anterior (14,90 % frente a 14,87 %): pendientes #60 |
| TC-04 | RF-3 | ☑ | ☑ | `backend/tests/test_regresion_backtest.py`: con k = 0,4, precisión 0,71 y sensibilidad 0,66 (cumple ≥ 0,70 y ≥ 0,60; panel con la señal viral corregida, pendientes #58) |
| TC-05 | RF-4 | ☑ | ☑ | `backend/tests/test_tc05_mp25.py` |
| TC-06 | RF-5, RF-15 | ☑ | ☑ | Envío: `backend/tests/test_rf5_envio.py` (T4: un correo por usuario, sin duplicar al repetir). Acuse: `backend/tests/test_tc06_acuse.py` y `web/src/tests/acuse.test.tsx` (abrir no confirma, «Confirmar lectura» una sola vez, solo el destinatario). Reenvío y escalamiento con correo de prueba: `backend/tests/test_tc06_reenvio_escalamiento.py` (reenvío una vez a las 24 h, aviso al Subdirector a las 48 h con fecha, fallida → aviso al administrador; pendientes #53 y #54). [Registro de integración T4 → T5 → T8](pruebas_integracion.md): pruebas automatizadas en SQLite y PostgreSQL, y recorrido principal visual con SMTP local y Mailpit. Cuentas suspendidas (RF-9, pendientes #68): `test_rf5_envio.py` (no son destinatarias), `test_tc06_reenvio_escalamiento.py` (sin reenvío, escalamiento inmediato) y `test_tc18_boletin_envio.py` (sin boletín); [registro de la suspensión](pruebas_integracion.md). |
| TC-07 | RF-6 | ☑ | ☑ | `backend/tests/test_tc07_erlang.py`; en la corrida semanal, la dotación se guarda con sus supuestos (`test_rf2_rf3_corrida_semanal.py`, parte 8) |
| TC-08 | RF-7 | ☐ (arnés parcial) | ☐ | Medición local de 5 min en `GET /centros/estado`: 70 usuarios virtuales, sesión compartida, 10,70 solicitudes/s, p95 1.159 ms y 0 fallidas. Falta boletín y Lighthouse móvil/4G. Arnés: `herramientas/pruebas_carga_tc08.mjs` |
| TC-09 | RF-7, RF-9 | ☑ | ☑ | `backend/tests/test_tc09_rf7_estado_centros.py` (RF-7: jefatura solo sus centros, centro ajeno 403 y auditado, subdirector y administrador todos, sin sesión 401). Parte RF-9: `backend/tests/test_tc09_rf9_administracion.py` (las 7 rutas de administración, incluidas suspender, reactivar y el aviso de suspensión: sin sesión 401, jefatura y subdirector 403). Cuentas suspendidas (RF-9, pendientes #69): `backend/tests/test_rf9_suspension_acceso.py` (no inician sesión y pierden la sesión abierta) |
| TC-10 | RF-7 | ☐ | ☐ | (con usuarios) |
| TC-11 | RF-2 | ☑ | ☑ | `backend/tests/test_regresion_backtest.py`: el intervalo de 90 % cubre 91,1 % de las semanas (RNF-Q-3; con los datos reales, en CI se salta) |
| TC-12 | RF-4 | ◐ | ☑ | `backend/tests/test_tc12_alerta_ambiental.py`, `test_tc12_integracion.py` y `test_tc12_precision_pronostico.py` (el cálculo de la sensibilidad y la alerta de RF-4). Medición real del 27/11 (`docs/resultados/tc12_mp25.md`): **no evaluable**, 0 días comparables (una emisión guardada y SINCA con atraso); la meta no se declara cumplida y RF-4 usa SINCA (RNF-Q-4). Se mide de verdad en el invierno 2027 (pendientes #61) |
| TC-13 | Transversal | ☑ | ☑ | `backend/tests/test_tc13_despliegue.py` (Compose con los 4 servicios dentro de 2 vCPU y 4 GB, planificador con los horarios del YAML, una tarea que falla no frena las demás). Construcción desde cero medida el 17/11: 89 s (≤ 15 min); `docker compose up` probado con `/api/salud` en «ok» y un respaldo desde el planificador. CI: ruff, pruebas y cobertura en cada PR. Rollback cronometrado el 02/12 (`docs/resultados/tc13_rollback.md`): 59 s con caché y 243 s sin caché (≤ 10 min), sin perder filas |
| TC-14 | RF-1 | ☑ | ☑ | `backend/tests/test_tc14_restauracion.py` (simulacro con la base de desarrollo el 14/11: 59 s). Restauración adicional desde Cloudflare R2 (06/12): descarga, verificación SHA-256, descifrado y restauración en una base aislada; recuperación total de 89,39 s, incluida la recarga de datos sintéticos. |
| TC-15 | RF-11 | ☑ | ☑ | `backend/tests/test_tc15_exportacion_csv.py` (CSV UTF-8 solo con los centros del usuario, centro ajeno 403 auditado, mismas cifras que RF-7, esquema sin columnas de pacientes y contrato OpenAPI) y `web/src/tests/exportacion.test.tsx` |
| TC-16 | RF-16 | ☑ | ☑ | `backend/tests/test_tc16_alta_sin_aceptacion.py` (backend y comando), `test_tc09_rf9_administracion.py` (API: 422 sin aceptación o con versión antigua, nada guardado) y `web/src/tests/administracionUsuarios.test.tsx` (pantalla: sin la casilla no se puede crear) |
| TC-17 | RF-3, RF-9 | ☑ | ☑ | Ampliación #32/#36: [validación del restablecimiento y ciclo anual](validacion_umbrales_anuales.md), con SQLite/PostgreSQL y regresión T7/T8; demostración anual validada visualmente por la usuaria. `backend/tests/test_tc17_regla_alerta.py`; de punta a punta en la corrida semanal, con el ajuste de k por el administrador (`test_rf2_rf3_corrida_semanal.py::test_rf3_alerta_solo_por_el_margen_y_cambio_de_k`) |
| TC-18 | RF-8 | ☑ | ☑ | `backend/tests/test_tc18_boletin_llm.py` (con un LLM de prueba: 0 nombres o correos enviados, cifra inventada o nivel cambiado → plantilla) y `test_tc18_boletin_envio.py` (envío: cada jefatura solo sus centros, una vez por semana, el saludo con el nombre no pasa por el LLM). Falta el proveedor real (#12) |
| TC-19 | RF-10 | ☑ | ☑ | `backend/tests/test_tc19_rf10_historial.py` prueba la comparación con lo observado y los permisos, incluido el 403 auditado, con datos controlados en SQLite y PostgreSQL. `web/src/tests/historialAlertas.test.tsx` cubre la pantalla. El [registro de integración T4 → T5 → T8](pruebas_integracion.md) añade pruebas automatizadas y la demostración visual con Mailpit y datos sintéticos. Invierno 2025 con datos reales (`docs/resultados/tc19_invierno_2025.md`, `test_tc19_reproduccion_historica.py`): 22 semanas sin información futura, cada alerta junto a si la semana fue alta (precisión 0,31, sensibilidad 0,50) y las 141 filas del historial coinciden con el cálculo independiente (pendientes #62) |
| TC-20 | RF-12 | ☑ | ☑ | `web/src/tests/estadoCentros.test.tsx` (33 centros, coordenadas, nivel, estación y filtros); contrato RF-7 en `backend/tests/test_tc09_rf7_estado_centros.py`; validación visual a 390 px |

