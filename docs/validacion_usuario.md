# Validación visual del manual de usuario

Registro de las subtareas 5.2–5.4, **7–8/12/2026**. Complementa el [manual de usuario](manual_usuario.md)
y las validaciones de [instalación](validacion_instalacion.md) y [operación](validacion_operacion.md).

## Versión y entorno

- Código de `main` en `d22e1bd`, integrado mediante `5a26719` en `docs/manuales-sart`.
- Demo aislada con esquema `0010` y fecha simulada **07/12/2026, SE 49**, sin cambiar el reloj del equipo.
- Datos sintéticos: 20 centros, cinco cuentas y 12 alertas.
- Correo mediante Mailpit local, sin SMTP externo ni acceso a fuentes reales, R2 o LLM.
  Los planificadores permanecieron detenidos y se conservaron los entornos anteriores.

## Comprobaciones ejecutadas

| Recorrido | Evidencia y resultado | Alcance |
|---|---|---|
| Acceso y navegación | Ingreso de los tres roles, segundo paso de administración, navegación y cierre de sesión correctos. | MFA con código fijo de desarrollo; no con una aplicación autenticadora física. |
| Correo y acuse | Mailpit recibió los mensajes. Abrir el enlace no confirmó; Confirmar lectura registró fecha y estado en T8. Tras iniciar sesión se volvió al mismo acuse. | Se confirmó una notificación de jefatura; se capturó el acuse antes y después de confirmar. |
| Jefatura | Selector de seis centros, pronósticos y niveles, gráfico/tabla, dotación y calidad del aire comprobados. | Los centros sin historia y el SUR sin horario mostraron sus limitaciones. No se validaron supuestos de dotación ni ubicaciones reales. |
| Historial | Filtros por centro, semanas y nivel, estado propio y fecha, conteos por destinatarios, cero válido, ausencia de observación y Atención sin correo. | Los reenvíos, fallos y escalamientos ya estaban preparados con fechas simuladas; no se esperaron plazos reales ni se activó el planificador en el recorrido visual. |
| Red de centros | Filtros cambiaron mapa y tabla, sin cambiar tarjetas globales. Ficha del punto y detalle desde el nombre del centro funcionaron. | Cartografía y fuentes externas autorizadas; atribución OpenStreetMap visible. Las coordenadas DEMO son ficticias. |
| Exportación | Botones de descarga correctos. CSV de un centro: solo el elegido; Exportar red CSV: 20 centros aunque la tabla tuviera seis coincidencias. | Comprobación del contenido de las respuestas; no acredita su importación en todas las versiones de Excel. |
| Usuarios | Listado, asignaciones, formulario, aceptación obligatoria, aviso de continuidad, reactivación y suspensión comprobados. Se rechazó el acceso de la cuenta suspendida. | Crear y dar de baja se cancelaron; no se acredita un alta ni una baja completa. |
| Umbrales | Guardado manual 620/780, motivo obligatorio, restablecimiento a 440/470 y rechazo con historia insuficiente, conservando el manual. | El ejemplo quedó restituido a 600/750. No se ejecutó ni cerró un ciclo anual. |
| Parámetros e historial | `k` cambió de 0,4 a 0,5 y volvió a 0,4; el historial mostró autores, motivos y valores anteriores/nuevos de las operaciones reales. | No se ejecutaron pronósticos durante esos cambios. |

En la preparación de 5.2 pasaron TypeScript/build y **42 pruebas frontend**. No se repitieron en 5.4
ni constituyen una regresión completa de backend.

## Capturas y comprobación documental

Se obtuvieron **17 capturas de 1600 × 1100 px** con Puppeteer y Chrome 158, revisadas y aprobadas por la usuaria.
Las [imágenes](imagenes/manual_usuario/) siguen el orden de las instrucciones como figuras 1–17.
Para mostrar las columnas del historial se ajustaron preferencias de tipografía y escala del navegador,
sin cambiar la interfaz ni ocultar columnas. El token del correo se redactó.

Se comprobó localmente el renderizado del manual con el procesador Markdown de GitHub: las imágenes
cargaron sin desbordar el ancho de lectura. Se verificaron enlaces, referencias internas, ausencia de
imágenes duplicadas y de credenciales visibles. Se utilizan rutas relativas para su publicación.

## Hallazgos y limitaciones

### Texto de conservación y cuentas suspendidas

**Inconsistencia de redacción confirmada.** El formulario de creación (figura 13) muestra el texto de finalidad
`2026-1`: «Se conservan mientras la cuenta esté activa». Sin embargo, suspender conserva la cuenta, sus
asignaciones y su historial; su estado pasa a Suspendida y se bloquean acceso y nuevos avisos, sin eliminarlos.

Evidencia: [texto configurado](../config/parametros.yaml), [formulario y avisos](../web/src/pantallas/UsuariosAdministracion.tsx),
[suspensión y baja](../backend/sart/db/cuentas.py) y [modelo de usuario](../backend/sart/db/modelos.py).
Queda coordinar la aclaración del texto y el tratamiento de las aceptaciones. No se modificó el sistema
ni se aprobó una política nueva de conservación.

### Fechas de dos ejemplos sintéticos

La preparación de 5.2 dejó dos alertas con confirmación anterior a su emisión:

| Alerta sintética | Emisión UTC | Confirmación UTC |
|---|---|---|
| 1 | 27/10/2026 12:00:00 | 27/10/2026 02:37:06 |
| 5 | 01/12/2026 12:00:00 | 01/12/2026 02:37:06 |

Es una incoherencia de los datos sintéticos, no un fallo demostrado del acuse de producción. Las capturas
de esos ejemplos no presentan fechas individuales de confirmación. Deben revisarse antes de utilizarlos
como evidencia de cronología histórica; no se corrigieron fechas ni código.

### Pendientes separados

- Revisión de los manuales de usuario y operación por otro integrante y MFA móvil con una aplicación TOTP física.
  La [instalación Docker fue comprobada por Mario](validacion_instalacion.md#comprobación-independiente-de-mario-09122026).
- Linux/macOS nativo. Las comprobaciones Docker se completaron después en
  [un ensayo operativo separado](validacion_operacion.md#validación-docker-aislada-54); no son parte del recorrido visual.
- R2 real y RPO/RTO representativos de producción, según la [validación de operación](validacion_operacion.md).
- Los hallazgos previos de [Swagger/dependencias](hallazgos_instalacion.md) y
  [respaldos parciales](hallazgos_operacion.md) conservan sus propios alcances y pendientes.

La demostración no valida precisión predictiva, TC-12 ni el backtest de TC-19 con datos reales.

## Prueba exploratoria posterior en dispositivo real

Registro añadido el **10/12/2026**, a partir del recorrido manual y las capturas aportadas por la usuaria
en un **Samsung Galaxy A16**, por Wi-Fi local y sobre la demo sintética aislada. Es independiente de las
17 capturas del manual; las imágenes móviles permanecen en la conversación y no están en el repositorio.

| Comprobación | Evidencia y resultado | Alcance |
|---|---|---|
| Acceso y selección de centro | Confirmó el inicio de sesión de jefatura, acceso a Mi centro y selección de establecimiento. | No cubre todos los recorridos ni MFA móvil de administración. |
| Administración con Sitio de escritorio | Informó dificultad para visualizar el botón de cierre de sesión; aportó una captura. | Pendiente de reproducción; no se comprobó el cierre de sesión. |
| Red de centros sin Sitio de escritorio | La captura muestra la navegación, el botón Exportar red CSV y las tarjetas. | No se comprobaron la exportación, el mapa, los filtros ni el resto de la página. |

Queda reproducir la dificultad del cierre de sesión antes de seleccionar una corrección. No se registraron
la versión del navegador, el ancho efectivo ni la fecha exacta del recorrido. **No completa TC-10** ni
acredita accesibilidad integral o RNF-U-3 entre 360 y 1920 px: es evidencia exploratoria de un dispositivo,
sin validación con 3 a 5 participantes ni medición del criterio de éxito.
