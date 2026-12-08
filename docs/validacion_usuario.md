# Validación visual del manual de usuario

Registro de las subtareas 5.2–5.4, **7–8/12/2026**. Complementa el [manual de usuario](manual_usuario.md)
y conserva el alcance histórico de las validaciones de [instalación](validacion_instalacion.md) y
[operación](validacion_operacion.md). La usuaria revisó y aprobó las **17 capturas** antes de incorporarlas.

## Versión y entorno

- Código de `main` en `d22e1bd`, integrado mediante `5a26719` en `docs/manuales-sart`.
- Demo aislada en `http://localhost:8081`, base `sart_capturas_f52_20261207`, esquema `0010`.
- Fecha de la aplicación simulada: **07/12/2026, SE 49**; no se cambió el reloj del equipo.
- Datos sintéticos: 20 centros, cinco cuentas y 12 alertas. No es un backtest ni una medición de precisión.
- SMTP dirigido a Mailpit local, sin reenvío externo; se conservaron los 17 correos de preparación.
  La API quedó en una red interna, sin descargas de fuentes reales, R2 ni LLM. Los planificadores permanecieron detenidos.
- Se conservaron las bases anteriores y los cuatro volúmenes; sus recuentos se compararon con la evidencia previa.

## Comprobaciones ejecutadas

| Recorrido | Evidencia y resultado | Alcance |
|---|---|---|
| Acceso y navegación | Ingreso de los tres roles, segundo paso de administración, navegación y cierre de sesión correctos. | MFA con código fijo de desarrollo; no con una aplicación autenticadora física. |
| Correo y acuse | Mailpit recibió los mensajes. Abrir el enlace no confirmó; pulsar Confirmar lectura registró fecha y estado en T8. Un enlace sin sesión volvió al mismo acuse después del ingreso. | Se confirmó la notificación actual de jefatura; el acuse anterior a confirmar se capturó antes de esa operación, sin revertirlo después. |
| Jefatura | Selector de seis centros, pronósticos y niveles, gráfico/tabla, dotación y calidad del aire comprobados. | Los centros sin historia y el SUR sin horario mostraron sus limitaciones. No se validaron supuestos de dotación ni ubicaciones reales. |
| Historial | Filtros por centro, semanas y nivel, estado propio y fecha, conteos por destinatarios, cero válido, ausencia de observación y Atención sin correo. | Los reenvíos, fallos y escalamientos ya estaban preparados con fechas simuladas; no se esperaron plazos reales ni se activó el planificador en el recorrido visual. |
| Red de centros | Filtros cambiaron mapa y tabla, sin cambiar tarjetas globales. Ficha del punto y detalle desde el nombre del centro funcionaron. | Cartografía y fuentes externas autorizadas; atribución OpenStreetMap visible. Las coordenadas DEMO son ficticias. |
| Exportación | Botones de descarga correctos. CSV de un centro: solo el elegido; Exportar red CSV: 20 centros aunque la tabla tuviera seis coincidencias. | Comprobación del contenido de las respuestas; no acredita su importación en todas las versiones de Excel. |
| Usuarios | Listado y asignaciones, formulario, aceptación obligatoria, aviso de continuidad y rechazo de acceso de una cuenta suspendida. Se reactivó y volvió a suspender la cuenta sintética. | Crear y dar de baja se cancelaron; no se acredita un alta ni una baja completa en esta revisión. La jefatura principal no se suspendió. |
| Umbrales | Guardado manual 620/780, motivo obligatorio, restablecimiento a 440/470 y rechazo con historia insuficiente, conservando el manual. | El ejemplo quedó restituido a 600/750. No se ejecutó ni cerró un ciclo anual. |
| Parámetros e historial | `k` cambió de 0,4 a 0,5 y volvió a 0,4; el historial mostró autores, motivos y valores anteriores/nuevos de las operaciones reales. | No se ejecutaron pronósticos durante esos cambios. |

En 5.2 también pasaron la compilación TypeScript/build y **42 pruebas frontend**. Son evidencia de preparación,
no pruebas repetidas durante la redacción de 5.4 ni una nueva regresión completa de backend.

## Capturas y comprobación documental

Se utilizaron Puppeteer y Chrome 158. Los 17 PNG de [la carpeta de imágenes](imagenes/manual_usuario/)
tienen **1600 × 1100 píxeles**. En las figuras del historial se ajustaron únicamente preferencias nativas
de tipografía y escala de un perfil temporal de Chrome para mostrar las nueve columnas; no se cambió CSS,
se ocultaron columnas ni se reconstruyeron tablas. El correo se amplió y su token visible se redactó.

Las figuras 1–17 siguen el orden de las instrucciones, no el número del archivo. Cada PNG se incorpora
una sola vez; la figura de umbrales y parámetros se referencia desde ambas secciones. Se comprobaron
existencia, mayúsculas, dimensiones, integridad PNG, ausencia de duplicados por SHA-256, rutas relativas y
referencias internas. Las figuras no muestran contraseñas, códigos MFA, tokens ni personas reales.
La revisión no requiere repetir las capturas aprobadas.

Se renderizó el manual con el procesador Markdown de GitHub y se abrió ese HTML localmente en Chrome:
las 17 imágenes cargaron con sus dimensiones originales, sin desbordar el ancho de lectura. No se hicieron
capturas nuevas ni solicitudes externas durante esa comprobación. Se verificaron 151 enlaces relativos
entre los siete documentos revisados, sin destinos ni referencias internas faltantes.

Los 17 PNG se incluyen junto con el Markdown mediante rutas relativas para su visualización en GitHub.
La comprobación de renderizado descrita aquí fue local, anterior a la publicación de la rama.

## Hallazgos y limitaciones

### Texto de conservación y cuentas suspendidas

**Inconsistencia de redacción confirmada.** El formulario de creación (figura 13) muestra el texto de finalidad
`2026-1`: «Se conservan mientras la cuenta esté activa». Sin embargo, suspender conserva la cuenta, sus
asignaciones y su historial; su estado pasa a Suspendida y se bloquean acceso y nuevos avisos, sin eliminarlos.

Evidencia: [texto configurado](../config/parametros.yaml), [formulario y avisos](../web/src/pantallas/UsuariosAdministracion.tsx),
[suspensión y baja](../backend/sart/db/cuentas.py) y [modelo de usuario](../backend/sart/db/modelos.py).
El recorrido reactivó y suspendió una cuenta manteniéndola en el listado. No se observó una eliminación al suspender.

Queda coordinar la aclaración con quien mantiene las cuentas y el texto de finalidad, revisando su versión
y el tratamiento de las aceptaciones. No se modificó el texto del sistema ni se aprobó una política nueva
de conservación o de cierre del proyecto. La guía distingue el comportamiento implementado de ese pendiente.

### Fechas de dos ejemplos sintéticos

El generador privado de 5.2 fijó la emisión a las 12:00 UTC, pero simuló el envío y el acuse desde una hora
anterior del mismo día. Se identificaron estos registros en la copia de pruebas:

| Alerta sintética | Emisión UTC | Confirmación UTC |
|---|---|---|
| 1 | 27/10/2026 12:00:00 | 27/10/2026 02:37:06 |
| 5 | 01/12/2026 12:00:00 | 01/12/2026 02:37:06 |

Es una incoherencia de preparación, no una demostración de fallo del acuse de producción. No se corrigieron
fechas ni código. La figura 8 usa la alerta actual, cronológicamente coherente; la figura 11 ilustra conteos,
sin presentar fechas individuales de confirmación. Queda revisar esos ejemplos antes de usarlos como
evidencia de cronología histórica. Esta demo no sustituye la validación histórica de TC-19 ni valida TC-12.

### Pendientes separados

- Revisión autónoma de las instrucciones por otro integrante y acceso con una aplicación TOTP física.
- Linux/macOS nativo. Las comprobaciones Docker se completaron después en
  [un ensayo operativo separado](validacion_operacion.md#validación-docker-aislada-54); no son parte del recorrido visual.
- Proveedor R2 real y RPO/RTO representativos de producción; los ensayos anteriores siguen siendo sintéticos.
- Los hallazgos previos de [Swagger/dependencias](hallazgos_instalacion.md) y
  [respaldos parciales](hallazgos_operacion.md) conservan sus propios alcances y pendientes.

En esta parte documental de 5.4 no se ejecutaron esas validaciones, no se repitieron capturas ni se
modificaron código, configuraciones, bases o servicios.
