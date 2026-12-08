# Manual de usuario de SART

## Acceso y funciones comunes

SART permite consultar pronósticos de consultas respiratorias y alertas para apoyar la gestión de urgencia.
Es una herramienta de apoyo a la decisión y no reemplaza el criterio clínico ni la evaluación local.

Esta versión explica el acceso, las funciones compartidas y los procedimientos de jefatura de urgencia,
subdirección asistencial y administración.

Las figuras corresponden a una **demostración con datos sintéticos**: sus establecimientos, ubicaciones,
valores y cuentas son ejemplos, no información para tomar decisiones asistenciales. Se muestran distintos
momentos del recorrido, por lo que los valores pueden variar entre figuras. **Mailpit es una bandeja de
correo de prueba**, no el correo institucional. No se muestran contraseñas, códigos MFA ni tokens de acuse.

Las comprobaciones visuales y sus límites se registran en [Validación del manual de usuario](validacion_usuario.md).
La revisión de las instrucciones por otro integrante sigue pendiente.

### 1. Iniciar sesión

Necesita la dirección de SART y una cuenta creada por el administrador. No hay registro público de usuarios.

1. Abra la dirección de SART en su navegador.
2. En **Bienvenido a SART**, complete **Correo institucional** y **Contraseña**.
3. Si necesita revisar lo escrito, pulse el icono **Mostrar contraseña**; vuelva a pulsarlo para **Ocultar contraseña**.
4. Pulse **Ingresar** y espere el resultado.

<a id="figura-1"></a>

![Pantalla de acceso con los campos de correo y contraseña vacíos.](imagenes/manual_usuario/01_inicio_sesion.png)

**Figura 1.** Pantalla de acceso con los campos de correo y contraseña vacíos.

Si su cuenta es de administrador, deberá completar además la verificación en dos pasos:

1. Abra la aplicación de autenticación que tenga habilitada para su cuenta.
2. Escriba el código de seis dígitos en **Código de verificación**.
3. Pulse **Verificar**. **Usar otra cuenta** permite volver al ingreso de correo y contraseña.

<a id="figura-2"></a>

![Segundo paso del acceso de administración; el código no se muestra.](imagenes/manual_usuario/02_verificacion_dos_pasos.png)

**Figura 2.** Segundo paso del acceso de administración; el código no se muestra.

Si todavía no tiene habilitada la aplicación o perdió el acceso a ella, solicite ayuda al responsable del sistema.
La pantalla de acceso no permite activar ese mecanismo ni recuperar la contraseña por cuenta propia.
No comparta su contraseña ni sus códigos de verificación.

### 2. Reconocer la navegación y cerrar sesión

La barra superior muestra su nombre, su rol y las secciones que puede utilizar.

| Rol mostrado | Pantalla inicial | Secciones disponibles |
|---|---|---|
| Jefatura | Mi centro | Mi centro e Historial de alertas, para los centros asignados. |
| Subdirector | Red de centros | Red de centros e Historial de alertas de la red. |
| Administrador | Administración | Administración, Red de centros e Historial de alertas de la red. |

Seleccione el nombre de una sección en la barra superior para abrirla. Si ingresó desde un enlace de correo,
SART puede llevarlo directamente a la notificación después de iniciar sesión.

Al terminar:

1. Pulse el icono **Cerrar sesión**, junto a su nombre y rol.
2. Compruebe que vuelve a la pantalla de acceso. Cerrar solamente la pestaña no equivale a cerrar sesión.

Si la sesión vence, vuelva a ingresar. Una cuenta suspendida no puede acceder al sistema ni confirmar
notificaciones; si aparece ese aviso, contacte al administrador.

### 3. Interpretar la información

#### Fechas, pronósticos y niveles

- **SE** significa semana epidemiológica. En SART abarca de domingo a sábado; revise también el año y las fechas mostradas.
- El **pronóstico** estima consultas futuras. Las **consultas observadas** son las que ya se registraron.
- El rango o banda del **90 %** expresa incertidumbre: no es un máximo garantizado.
- **Normal**, **Atención** y **Alerta** describen la demanda del centro respecto de sus umbrales. Lea el nombre y el icono; no se guíe solo por el color.
- Los umbrales pueden diferir entre centros. Una cifra de consultas no implica el mismo nivel en todos los establecimientos.

La **dotación sugerida** es orientativa. Cuando aparece **Supuestos por validar**, los supuestos de la
estimación aún requieren validación. La recomendación no confirma que existan profesionales disponibles.

#### Calidad del aire

La tarjeta **Calidad del aire · MP2,5** es independiente del nivel de demanda. Muestra un promedio de 24 horas,
su fecha y estación de origen. **De respaldo** indica que se utilizó otra estación; **Datos insuficientes** no
equivale a aire de nivel normal. La escala tiene cinco niveles: Normal, Sobre la norma, Alerta, Preemergencia
y Emergencia.

En los correos ambientales, distinga un **pronóstico de Open-Meteo** de una **observación SINCA utilizada como
respaldo**. Los avisos de SART no constituyen una declaración oficial de episodio crítico.

#### Datos incompletos o antiguos

| Mensaje o situación | Cómo interpretarlo |
|---|---|
| Pronóstico desactualizado | El pronóstico corresponde a otra semana. Revise su fecha antes de usarlo como información vigente. |
| Datos antiguos | La información observada llega hasta la fecha indicada; no representa necesariamente la situación actual. |
| Sin pronóstico todavía / Sin nivel | Falta el pronóstico o la información necesaria para clasificarlo; no significa Normal. |
| Sin estimación todavía / Sin dotación registrada | No hay una estimación de dotación disponible. |
| Sin dato / Sin observación válida | Falta información utilizable para esa consulta o comparación. No la interprete como cero. |

### 4. Consultar el Historial de alertas

Esta pantalla reúne las **alertas de demanda emitidas**, de nivel Atención o Alerta. No es el historial de
avisos ambientales ni una lista de todas las semanas de los centros.

1. Abra **Historial de alertas** en la barra superior.
2. En **Centro**, elija uno o mantenga **Todos los centros visibles**. Solo se incluyen los que su cuenta puede consultar.
3. Complete **Desde** y **Hasta** si desea limitar el período. Se incluyen las semanas objetivo de ambas fechas, no las fechas de emisión de los correos.
4. En **Nivel**, elija **Atención**, **Alerta** o **Todos los niveles**.
5. Pulse **Aplicar filtros**. Para volver a la consulta sin filtros, pulse **Limpiar filtros**.

La fecha **Desde** debe ser anterior o igual a **Hasta**. Si no ve todas las columnas, desplace la tabla
horizontalmente.

En **Alertas emitidas**, revise el centro, la emisión, la semana objetivo, el nivel, el pronóstico y las
consultas observadas. **Comparación** muestra **Superó el umbral** o **No superó el umbral**, según el total
observado frente al umbral de alerta original. El pronóstico y el umbral de una alerta anterior se conservan,
aunque después existan nuevos pronósticos o cambios de configuración.

Un valor observado de **0** es un dato válido de cero consultas. **Sin observación válida** indica que no puede
realizarse esa comparación; **Sin umbral registrado** indica que falta el umbral necesario.

#### Notificación y acuse

| Estado mostrado | Qué significa |
|---|---|
| Enviada sin confirmar | Hay un envío registrado, pero todavía no hay confirmación de lectura. |
| Confirmada | Se registró la confirmación del destinatario. |
| Reenviada | Se realizó un envío de recordatorio. No equivale a confirmación. |
| Escalada | Se avisó a subdirección para el seguimiento. No equivale a confirmación. |
| Fallida | Se registró un fallo de envío. |
| Sin notificación registrada / Sin notificaciones registradas | No hay un registro de notificación en el alcance mostrado; no es lo mismo que un envío fallido. |
| No aplica: Atención no genera correo. | Las alertas de demanda de nivel Atención no generan notificación por correo. |

La jefatura ve el estado de **su propia notificación** y la fecha de confirmación, si existe. Subdirección y
administración ven **conteos por estado**: una misma alerta puede tener varios destinatarios en estados distintos.
Esos conteos no muestran correos ni una fecha individual de confirmación por destinatario.

**Red de centros** no muestra una columna de confirmación. Consulte **Historial de alertas** para el
seguimiento: la [figura 8](#figura-8) muestra el estado propio de jefatura y la
[figura 11](#figura-11), los conteos de la red.

Si aparece **Ninguna alerta coincide con los filtros**, revise el período o pulse **Limpiar filtros**.
**Todavía no hay alertas emitidas** no significa que el sistema esté fallando. Si aparece un error de carga,
use **Reintentar**.

### 5. Leer un correo y confirmar su recepción

1. Abra el correo de SART y revise a qué centro o zona corresponde, la fecha y el nivel.
2. Abra el enlace **Acuse de recibo**; en los recordatorios aparece como **Confirmar lectura**.
3. Si se solicita acceso, ingrese con la cuenta a la que se envió ese correo. No basta con tener el enlace.
4. En **Confirmar lectura**, revise la notificación y pulse **Confirmar lectura**.
5. Compruebe que aparece **Lectura confirmada el**, junto con la fecha y hora.

<a id="figura-3"></a>

![Correo recibido en Mailpit durante la prueba; el token del enlace personal está oculto.](imagenes/manual_usuario/03_correo_notificacion.png)

**Figura 3.** Correo recibido en Mailpit durante la prueba; el token del enlace personal está oculto.

<a id="figura-4"></a>

![Notificación abierta antes de pulsar Confirmar lectura; todavía no hay acuse.](imagenes/manual_usuario/15_acuse_antes_confirmar.png)

**Figura 4.** Notificación abierta antes de pulsar Confirmar lectura; todavía no hay acuse.

<a id="figura-5"></a>

![Resultado de la confirmación, con su fecha y hora.](imagenes/manual_usuario/04_acuse_confirmado.png)

**Figura 5.** Resultado de la confirmación, con su fecha y hora.

Abrir el correo o el enlace **no confirma** la recepción. Repetir la confirmación no crea otro acuse.
El botón confirma su notificación, no las de otros destinatarios. Tampoco registra una decisión clínica
ni la ejecución de una medida de dotación.

Si el enlace corresponde a otra cuenta, no podrá consultar esa notificación. Cierre sesión y utilice la cuenta
destinataria; si sigue sin poder acceder o se informa de un envío fallido, contacte al administrador.

Los recordatorios y escalamientos dependen de los plazos configurados. La confirmación detiene el seguimiento
pendiente de esa notificación, pero no retira correos ya enviados. No todas las alertas generan correo.

### 6. Descargar información

1. En el detalle de un centro, pulse **Descargar CSV**; en **Red de centros**, pulse **Exportar red CSV**.
2. Espere mientras aparece **Descargando…** y localice el archivo en las descargas del navegador.
3. Abra el archivo con Excel u otra herramienta compatible. Si toda la información aparece en una columna,
   impórtelo usando punto y coma como separador.

El archivo contiene información agregada del estado de los centros, no datos de pacientes. **Exportar red CSV**
incluye la red visible para su cuenta, aunque haya aplicado filtros en esa pantalla. No descarga la tabla del
historial ni sus estados de notificación. El Historial de alertas no tiene un botón de exportación propio.
En Red de centros, los filtros limitan el mapa y la tabla; las tarjetas resumen siguen describiendo toda la red.

### 7. Si no puede continuar

| Situación | Qué hacer |
|---|---|
| Correo o contraseña incorrectos. | Revise ambos campos. Si olvidó la contraseña, solicite ayuda al administrador. |
| Código de verificación incorrecto. | Use el código vigente de su aplicación. Si se informa un bloqueo, espere el plazo indicado antes de intentar nuevamente. |
| Su cuenta está suspendida. Contacte al administrador del sistema. | Solicite la revisión de su acceso; no podrá entrar ni confirmar mientras continúe suspendida. |
| Su cuenta no tiene centros asignados | Solicite al administrador que revise la asignación. |
| No tiene acceso a una sección o centro | Compruebe que ingresó con la cuenta correcta y solicite revisar sus permisos. |
| No se puede cargar información | Use Reintentar si está disponible o recargue la página. Si persiste, comunique la pantalla y el mensaje al responsable del sistema. |
| No recibió un correo esperado | Revise su bandeja y correo no deseado. Consulte el historial cuando corresponda; ausencia de correo no equivale por sí sola a fallo. |

Al solicitar ayuda, indique la pantalla, el mensaje y el centro o semana consultados, sin enviar contraseñas,
códigos de verificación ni enlaces personales de acuse.

## Funciones de jefatura de urgencia

La cuenta con rol **Jefatura** permite consultar únicamente los establecimientos que tiene asignados.
Para ingresar o cerrar sesión, consulte [Iniciar sesión](#1-iniciar-sesión) y
[Reconocer la navegación y cerrar sesión](#2-reconocer-la-navegación-y-cerrar-sesión).

### 1. Abrir Mi centro y seleccionar el establecimiento

1. Ingrese con su cuenta de jefatura. La pantalla inicial es **Mi centro**; también puede abrirla desde la barra superior.
2. Compruebe el nombre del establecimiento y la comuna en el encabezado.
3. Si tiene varios establecimientos asignados, abra el selector **Centro** y elija el que desea revisar.
4. Compruebe que el encabezado y la información corresponden al establecimiento elegido antes de continuar.

El selector **Centro** aparece solo cuando tiene más de un establecimiento asignado. La selección actualiza
la información de la pantalla. Al volver desde otra sección, compruebe nuevamente qué centro está abierto.

Si aparece **Su cuenta no tiene centros asignados**, solicite al administrador que revise su asignación.
Si aparece **No se pudo cargar el estado de su centro. Intente recargar la página.**, recargue la página;
si el problema persiste, consulte [Si no puede continuar](#7-si-no-puede-continuar).

### 2. Consultar el pronóstico semanal

1. En **Mi centro**, localice **Pronóstico de consultas**.
2. Revise la **SE** y el período mostrado sobre el título para identificar la semana pronosticada.
3. Lea las **consultas respiratorias esperadas** y el **Rango con 90 % de confianza**.
4. Revise el nivel **Normal**, **Atención** o **Alerta** y los umbrales mostrados como **Atención sobre** y **Alerta sobre**, si están disponibles.
5. Revise **Datos del DEIS hasta la semana del** para conocer hasta qué semana llegan las consultas utilizadas.

Si aparece **con margen**, esa cifra incorpora un margen de incertidumbre utilizado para clasificar la alerta;
no es un segundo pronóstico ni consultas ya observadas. La jefatura consulta esos valores, pero no los modifica.

Antes de utilizar la información, revise si se muestran **Pronóstico desactualizado** o **Datos antiguos**.
Para interpretar el rango, los niveles y esos avisos, consulte
[Interpretar la información](#3-interpretar-la-información). **Sin pronóstico todavía** o
**Sin nivel: el centro no tenía umbral** no deben interpretarse como un nivel Normal.


<a id="figura-6"></a>

![Mi centro: selección de establecimiento, pronóstico, nivel, intervalo y gráfico.](imagenes/manual_usuario/05_mi_centro_pronostico.png)

**Figura 6.** Mi centro: selección de establecimiento, pronóstico, nivel, intervalo y gráfico.

### 3. Leer el gráfico y la tabla

1. En **Consultas respiratorias semanales**, revise las semanas representadas y la leyenda.
2. Identifique **Observado**, que representa consultas registradas, y **Pronóstico**, que corresponde a la estimación de la semana indicada.
3. Identifique **Intervalo 90 %**, la banda de incertidumbre, y **Umbral de alerta**, cuando exista un umbral para mostrar.
4. Para consultar las cifras por semana, pulse **Ver como tabla**.
5. Revise **Semana**, **Fechas**, **Consultas** y **Nivel**. La fila identificada con **(pronóstico)** contiene la estimación y su rango; las otras filas corresponden a observaciones.
6. Pulse **Ver como gráfico** para regresar al gráfico.

En el gráfico, las semanas se leen de izquierda a derecha y la altura representa el número de consultas.
La leyenda permite distinguir las series sin depender solo de sus colores. Revise las fechas de la tabla:
no dé por incluidas semanas sin registros.

El nivel de una fila observada describe esas consultas; no demuestra que se haya emitido una alerta en esa
semana. Para consultar alertas emitidas, utilice **Historial de alertas**.
Si aparece **Gráfico sin datos todavía**, el cambio a tabla puede estar deshabilitado por falta de información.

### 4. Consultar la dotación estimada

1. Localice la tarjeta **Dotación sugerida** del establecimiento seleccionado.
2. Revise el número de profesionales, la espera media estimada y las llegadas por hora en hora punta.
3. Si se muestra una comparación con un profesional menos, revise la espera que se estima para ese escenario.
4. Revise los supuestos mostrados: minutos por atención, factor de hora punta, horas semanales y espera objetivo, cuando estén disponibles.

La tarjeta describe un escenario orientativo de hora punta; no asigna turnos ni confirma disponibilidad de
personal. Si aparece **Supuestos por validar**, tenga presente la limitación explicada en
[Interpretar la información](#3-interpretar-la-información). Contraste la estimación con los turnos y la
disponibilidad local antes de actuar. **Sin estimación todavía** no significa que se requieran cero profesionales.

### 5. Consultar la calidad del aire

1. Localice **Calidad del aire · MP2,5**.
2. Lea la concentración en **µg/m³**, el nivel y la fecha indicada junto a **Promedio del**.
3. Revise la estación de origen y si aparece la etiqueta **de respaldo**.
4. Consulte la categoría destacada como **Ahora**, si está disponible, y los rangos de la escala.

La tarjeta utiliza mediciones SINCA. **Ahora** identifica la categoría del valor mostrado: no significa que
exista una medición en tiempo real. Compruebe siempre la fecha. Si aparece **Datos insuficientes** y se muestra
una **Última medición válida**, no la interprete como una medición actual.
La diferencia entre calidad del aire y alerta de demanda se explica en
[Calidad del aire](#calidad-del-aire), dentro de las funciones comunes.


<a id="figura-7"></a>

![Dotación orientativa y calidad del aire, con fecha, estación y supuestos por validar.](imagenes/manual_usuario/06_dotacion_calidad_aire.png)

**Figura 7.** Dotación orientativa y calidad del aire, con fecha, estación y supuestos por validar.

### 6. Revisar sus alertas y notificaciones

1. Abra **Historial de alertas** desde la barra superior.
2. En **Centro**, seleccione el establecimiento que desea revisar. El centro elegido en **Mi centro** no se aplica automáticamente a este filtro.
3. Aplique el período y nivel que necesite siguiendo [Consultar el Historial de alertas](#4-consultar-el-historial-de-alertas).
4. Revise **Notificación y acuse** para conocer el estado de la notificación dirigida a su cuenta y su fecha de confirmación, si existe.

Aunque otro funcionario haya confirmado su notificación, la suya puede seguir sin confirmar. Para registrar
su lectura, abra el enlace de su propio correo y siga
[Leer un correo y confirmar su recepción](#5-leer-un-correo-y-confirmar-su-recepción).
El historial no incluye un botón para confirmar directamente desde la tabla.

<a id="figura-8"></a>

![Historial de jefatura filtrado a la semana actual, con su propia confirmación y fecha.](imagenes/manual_usuario/07_historial_jefatura.png)

**Figura 8.** Historial de jefatura filtrado a la semana actual, con su propia confirmación y fecha.

### 7. Exportar información del establecimiento

1. Vuelva a **Mi centro** y compruebe el establecimiento seleccionado.
2. Pulse **Descargar CSV**, en la tarjeta **Pronóstico de consultas**.
3. Localice el archivo y compruebe que corresponde al centro elegido. Consulte
   [Descargar información](#6-descargar-información) para abrirlo y conocer su contenido.

El archivo corresponde al estado del establecimiento seleccionado; no exporta todas las semanas del gráfico
o de la tabla. El botón puede estar deshabilitado si no se ha cargado un establecimiento.

## Funciones de subdirección asistencial

La cuenta con rol **Subdirector** permite consultar los establecimientos de toda la red. Para ingresar o cerrar
sesión, utilice los pasos de [Iniciar sesión](#1-iniciar-sesión) y
[Reconocer la navegación y cerrar sesión](#2-reconocer-la-navegación-y-cerrar-sesión).

### 1. Abrir Red de centros y leer el resumen

1. Ingrese con su cuenta de subdirección. La pantalla inicial es **Red de centros**; también puede abrirla desde la barra superior.
2. Revise la **SE** y las fechas del pronóstico indicadas bajo el título, cuando estén disponibles.
3. Consulte las tarjetas **Centros en la red**, **Alerta**, **Atención** y **Normal**.

**Centros en la red** cuenta los establecimientos disponibles. Las otras tarjetas cuentan los centros con
pronóstico clasificado en cada nivel. Un centro sin pronóstico o **Sin nivel** no se cuenta en esos tres grupos;
por eso, su suma puede ser menor que el total de centros. Un guion durante la carga no equivale a cero.

Estas tarjetas describen toda la red y no actúan como filtros.

### 2. Buscar y filtrar establecimientos

1. En **Comuna**, elija la comuna que desea revisar o mantenga **Todas las comunas**.
2. En **Buscar centro**, escriba parte del nombre o del código del establecimiento. La búsqueda por nombre no distingue mayúsculas ni tildes.
3. Revise las coincidencias en **Mapa de centros** y **Seguimiento de centros**. Los resultados cambian al seleccionar o escribir, sin pulsar un botón de aplicación.
4. Para quitar los filtros, seleccione **Todas las comunas** y borre el texto de **Buscar centro**.

Si usa ambos campos, la búsqueda se realiza dentro de la comuna seleccionada.
**Ningún centro coincide con los filtros** no significa que la red no tenga datos: cambie o quite los filtros.

| Elemento | Efecto de Comuna y Buscar centro |
|---|---|
| Tarjetas resumen | No cambian; mantienen los conteos de toda la red. |
| Mapa de centros | Muestra las coincidencias que tienen coordenadas válidas. |
| Seguimiento de centros | Muestra solo las filas coincidentes, conservando su orden. |
| Exportar red CSV | Descarga toda la red visible para su cuenta, no solo las coincidencias. |

Los filtros de esta pantalla tampoco se trasladan a **Historial de alertas**, que tiene sus propios controles.

### 3. Consultar el mapa y abrir un centro

1. En **Mapa de centros**, consulte la leyenda para distinguir **Normal**, **Atención**, **Alerta** y **Sin nivel**.
2. Pase el cursor sobre un punto para identificar el centro y su nivel.
3. Seleccione el punto para ver su nombre, comuna, tipo, nivel y **Estación asignada**.
4. Para abrir el detalle completo, localice ese establecimiento en **Seguimiento de centros** y pulse su nombre en la columna **Centro**.
5. Compruebe el nombre y la comuna en el detalle. Pulse **Volver a la red de centros** para regresar y revise si necesita aplicar nuevamente sus filtros.

La ficha del punto del mapa no abre el detalle completo. Algunos centros pueden quedar fuera del mapa por
falta de coordenadas válidas, aunque estén en la tabla. Si los puntos se superponen, utilice la búsqueda para
localizar el establecimiento; no estime el número de centros contando solo los puntos visibles.

El detalle comparte la información descrita en las secciones de jefatura:
[pronóstico semanal](#2-consultar-el-pronóstico-semanal), [gráfico y tabla](#3-leer-el-gráfico-y-la-tabla),
[dotación estimada](#4-consultar-la-dotación-estimada) y [calidad del aire](#5-consultar-la-calidad-del-aire).
Esas explicaciones se aplican también aquí, sin necesidad de acceder a **Mi centro**.


<a id="figura-9"></a>

![Red filtrada por DEMO: las tarjetas mantienen los totales y el mapa muestra las coincidencias con su ficha.](imagenes/manual_usuario/08_red_mapa_filtros.png)

**Figura 9.** Red filtrada por DEMO: las tarjetas mantienen los totales y el mapa muestra las coincidencias con su ficha.

### 4. Revisar las semanas observadas

1. Localice la columna **Últimas 12 semanas** en **Seguimiento de centros**.
2. Lea las abreviaturas **N = Normal**, **At = Atención** y **Al = Alerta**, según la leyenda.
3. Pase el cursor sobre una casilla para consultar la semana, sus fechas y el número de consultas.
4. Si necesita revisar las cifras en una tabla, abra el centro y pulse **Ver como tabla**.

Las casillas describen consultas **ya observadas**, comparadas con los umbrales del centro. La columna **Nivel**
de la fila, en cambio, corresponde al pronóstico. No confunda una semana observada de nivel Alerta con una
alerta que necesariamente se haya emitido en esa fecha: estas últimas se consultan en el historial.

Puede haber menos casillas si faltan registros; no interprete una semana ausente como cero consultas o Normal.
Un guion en una casilla indica que no hay un nivel calculado para mostrar.

### 5. Identificar centros con mayor demanda prevista

1. En **Seguimiento de centros**, revise el orden indicado: **Alerta → Atención → Normal**.
2. Dentro de cada nivel, revise primero los centros con mayor **Pronóstico**; las filas ya vienen ordenadas de mayor a menor pronóstico dentro de su grupo.
3. Compare la cifra prevista y el rango que aparece debajo, y abra el detalle del centro para revisar las fechas, la dotación y los avisos de datos antiguos.

El orden prioriza el nivel antes que la cifra de consultas: no es una clasificación global por volumen.
Cada establecimiento tiene sus propios umbrales, por lo que un centro con más consultas puede tener un nivel
menor que otro. Consulte [Interpretar la información](#3-interpretar-la-información) antes de comparar centros.

Los acuses y envíos se consultan en **Historial de alertas**, según la sección siguiente.

<a id="figura-10"></a>

![Tabla de establecimientos ordenada por nivel, con pronósticos y semanas observadas; el centro sin pronóstico sigue visible.](imagenes/manual_usuario/16_tabla_red_centros.png)

**Figura 10.** Tabla de establecimientos ordenada por nivel, con pronósticos y semanas observadas; el centro sin pronóstico sigue visible.


### 6. Consultar las alertas y el seguimiento de la red

1. Abra **Historial de alertas** en la barra superior.
2. Mantenga **Todos los centros visibles** para revisar la red o seleccione un **Centro**.
3. Aplique **Desde**, **Hasta** y **Nivel** según el procedimiento común de
   [Consultar el Historial de alertas](#4-consultar-el-historial-de-alertas).
4. En cada alerta, revise **Notificación y acuse**. Con su rol se muestran conteos por estado, no la identidad de los destinatarios ni sus fechas individuales de confirmación.

Los conteos corresponden a notificaciones de **esa alerta**, no a establecimientos ni al total de correos
enviados. Por ejemplo, una confirmada y una escalada pueden corresponder a distintos destinatarios de la misma
alerta; no significan que todas las personas hayan confirmado. Consulte el significado de cada estado en
[Notificación y acuse](#notificación-y-acuse).

**Reenviada** indica un recordatorio y **Escalada**, un aviso a subdirección por seguimiento pendiente;
ninguno acredita lectura. Las acciones se ejecutan según los plazos configurados y las revisiones de
seguimiento, no por abrir o recargar la pantalla. Si la cuenta de una jefatura está suspendida, sus
notificaciones pendientes pueden escalarse en la siguiente revisión sin esperar el plazo habitual.

El correo de escalamiento incluye **Ver el estado de los centros**, que lleva a la red. Para confirmar la
notificación dirigida a su propia cuenta, utilice el enlace de su correo de alerta y el procedimiento de
[Leer un correo y confirmar su recepción](#5-leer-un-correo-y-confirmar-su-recepción).
Su acuse no confirma la notificación de la jefatura ni sustituye su lectura.

<a id="figura-11"></a>

![Historial de subdirección con conteos por estado para varios destinatarios de cada alerta.](imagenes/manual_usuario/09_historial_red.png)

**Figura 11.** Historial de subdirección con conteos por estado para varios destinatarios de cada alerta.

### 7. Exportar la red o un establecimiento

**Para toda la red:**

1. En **Red de centros**, pulse **Exportar red CSV**.
2. Localice el archivo descargado. Incluye toda la red visible para su cuenta, incluso si la tabla tenía filtros o no mostraba coincidencias.

**Para un establecimiento:**

1. En **Seguimiento de centros**, pulse el nombre del establecimiento.
2. Compruebe su nombre en el detalle y pulse **Descargar CSV**, en **Pronóstico de consultas**.
3. Localice el archivo y compruebe el centro al que corresponde.

El CSV contiene el estado de los centros, no todas las semanas del calendario ni la tabla del historial.
Para abrirlo y conocer las limitaciones comunes, consulte [Descargar información](#6-descargar-información).

## Funciones de administración

La cuenta con rol **Administrador** permite gestionar cuentas, umbrales y parámetros de toda la red.
El acceso requiere la verificación en dos pasos explicada en [Iniciar sesión](#1-iniciar-sesión).
Las otras cuentas no pueden utilizar estas funciones.

### 1. Abrir Administración y elegir una pestaña

1. Ingrese con su cuenta de administrador. La pantalla inicial es **Administración**; también puede abrirla desde la barra superior.
2. Seleccione la pestaña que corresponda:

| Pestaña | Contenido |
|---|---|
| Usuarios | Cuentas, roles, centros asignados, suspensión, reactivación y baja. |
| Umbrales | Umbrales por centro y, más abajo, Parámetros editables para toda la red. |
| Historial | Cambios de umbrales y parámetros, con sus valores anteriores y nuevos. |

**Historial**, dentro de Administración, es distinto de **Historial de alertas**, en la barra superior.
Para consultar la red como administrador, utilice los procedimientos de
[Funciones de subdirección asistencial](#funciones-de-subdirección-asistencial).


<a id="figura-12"></a>

![Usuarios y permisos: rol, alcance, estados Activa y Suspendida, y acciones disponibles.](imagenes/manual_usuario/10_usuarios_estados.png)

**Figura 12.** Usuarios y permisos: rol, alcance, estados Activa y Suspendida, y acciones disponibles.

### 2. Crear cuentas y asignar establecimientos

1. En **Usuarios**, pulse **Crear usuario**.
2. Complete **Nombre**, **Correo institucional**, **Rol** y **Contraseña inicial**.
3. Si eligió **Jefatura**, marque los establecimientos en **Centros asignados**. Puede asignar más de uno.
4. Presente al funcionario el texto **Finalidad del tratamiento de datos** de la versión mostrada. Marque **El funcionario leyó y aceptó este texto** únicamente cuando haya ocurrido esa aceptación.
5. Pulse **Crear cuenta**. **Cancelar** cierra el formulario sin crear la cuenta.
6. Compruebe que aparece en **Usuarios y permisos**, con el rol, alcance y estado **Activa** correctos.

<a id="figura-13"></a>

![Formulario con rol Subdirector, campos vacíos y aceptación sin marcar; no se creó una cuenta para esta figura.](imagenes/manual_usuario/17_formulario_crear_usuario.png)

**Figura 13.** Formulario con rol Subdirector, campos vacíos y aceptación sin marcar; no se creó una cuenta para esta figura.

Con la configuración actual, la contraseña inicial debe tener al menos 12 caracteres. El nombre es obligatorio,
el correo debe tener un formato válido y no puede estar registrado en otra cuenta. Sin la aceptación del texto
vigente, no se crea la cuenta. Si aparece un error, revise el mensaje antes de volver a intentarlo.

Una jefatura sin establecimientos asignados no puede consultar **Mi centro**. **Subdirector** y **Administrador**
tienen alcance **Toda la red**, sin selección individual de centros en este formulario. Si una cuenta de
administrador indica **(MFA sin activar)**, solicite su habilitación al responsable técnico antes de que la use.

Para modificar la asignación de una jefatura ya creada:

1. En su fila, pulse **Centros**. Se abre **Centros de**, seguido del nombre del funcionario.
2. Marque todos los establecimientos que debe conservar y desmarque los que debe retirar.
3. Pulse **Guardar centros** y compruebe la columna **Centro o alcance**.

La selección reemplaza la asignación anterior. Si no marca ninguno, la jefatura queda sin centros.
Los nuevos permisos se comprueban al consultar información; no modifican los acuses ya registrados ni
transfieren notificaciones anteriores a otra persona.

El texto de finalidad del formulario aún no distingue expresamente las cuentas suspendidas. La suspensión
conserva la cuenta y su historial, como se explica en la sección siguiente; no equivale a una baja. La
[discrepancia de redacción está registrada](validacion_usuario.md#texto-de-conservación-y-cuentas-suspendidas).

Esta pantalla no permite cambiar el nombre, correo, rol o contraseña de una cuenta existente ni activar su MFA.
Para esas gestiones, solicite apoyo al responsable técnico; no dé de baja una cuenta como sustituto de una
corrección de datos.

### 3. Suspender, reactivar o dar de baja una cuenta

| Acción | Consecuencias |
|---|---|
| Suspender | Impide el acceso, la confirmación de notificaciones y la recepción de nuevas alertas y boletines. Conserva la cuenta, sus centros y su historial. Es reversible. |
| Reactivar | Devuelve el acceso con la misma contraseña, configuración de verificación en dos pasos y centros asignados. La cuenta vuelve a recibir los avisos que le correspondan desde entonces. |
| Dar de baja | Elimina la cuenta, sus datos de contacto, la constancia de aceptación y sus asignaciones. No se puede deshacer con Reactivar. |

La suspensión es manual: no se aplica automáticamente por inactividad. El sistema no permite suspender ni dar
de baja la cuenta con la que está realizando la operación.

**Para suspender:**

1. En **Usuarios**, localice la cuenta y pulse **Suspender**.
2. En **Suspender a**, revise los avisos antes de continuar. **Centros que quedarán sin jefatura activa** identifica establecimientos sin otra jefatura activa; también se avisa si se suspende al único subdirector activo.
3. Si corresponde continuar, pulse **Suspender cuenta**; de lo contrario, pulse **Cancelar**.
4. Compruebe que el estado cambia a **Suspendida** y aparece la fecha de suspensión.

<a id="figura-14"></a>

![Advertencia de continuidad antes de suspender una jefatura; la captura muestra el paso previo, que se canceló.](imagenes/manual_usuario/11_suspension_advertencias.png)

**Figura 14.** Advertencia de continuidad antes de suspender una jefatura; la captura muestra el paso previo, que se canceló.

Estos avisos informan, pero no impiden suspender la cuenta ni asignan un reemplazo. Coordine la continuidad
de la gestión y, cuando corresponda, asigne los centros a otra jefatura mediante **Centros**. Si no queda un
subdirector activo, no se podrán enviar escalamientos hasta que exista uno disponible.
Una sesión que ya estaba abierta deja de permitir operaciones en la siguiente solicitud al sistema.

**Para reactivar:**

1. En la fila de una cuenta **Suspendida**, pulse **Reactivar**.
2. Revise **Reactivar a** y pulse **Reactivar cuenta**.
3. Compruebe que el estado vuelve a **Activa**.

La reactivación no envía automáticamente las alertas emitidas durante la suspensión. El funcionario puede
consultar las alertas de demanda de sus centros en **Historial de alertas**, sin que ello signifique que haya
recibido una notificación de cada una.

**Para dar de baja:**

1. En la fila correspondiente, pulse **Dar de baja**.
2. Revise el nombre de la persona en la confirmación del navegador y acepte solo si desea eliminar esa cuenta.
3. Compruebe que desaparece de **Usuarios y permisos**.

La baja conserva un registro de auditoría sin los datos de contacto. Las alertas y notificaciones históricas
se conservan, pero las notificaciones de esa persona dejan de estar vinculadas a una cuenta existente.

### 4. Revisar las notificaciones pendientes de una cuenta suspendida

Suspender una cuenta no confirma ni borra sus notificaciones. Una jefatura suspendida no puede confirmar
sus acuses ni recibe recordatorios. En la siguiente revisión de seguimiento, se intenta escalar a subdirección
sus notificaciones **Enviada sin confirmar** o **Reenviada**, sin esperar el plazo habitual.
El cambio a **Escalada** depende de que se envíe correctamente el aviso a un subdirector activo.

Si no hay subdirector activo o falla ese envío, no dé por realizada la gestión. Las notificaciones ya
confirmadas mantienen su acuse; las fallidas no se convierten en confirmadas al suspender o reactivar.
La asignación de otro responsable no le permite confirmar el enlace dirigido a la cuenta suspendida.

Para comprobar los estados, utilice [Consultar el Historial de alertas](#4-consultar-el-historial-de-alertas).
Como administrador verá conteos por alerta, sin identificar a cada destinatario. Esta pantalla contiene
alertas de demanda; no permite revisar del mismo modo los avisos ambientales pendientes.

### 5. Consultar y modificar manualmente los umbrales

1. Abra **Umbrales** y localice **Umbrales por centro**.
2. En **Centro a configurar**, seleccione el establecimiento.
3. Revise **Atención desde**, **Alerta desde** y el origen indicado en **Umbral vigente: manual** o **Umbral vigente: calculado**.
4. Introduzca los nuevos valores, expresados en consultas por semana, y complete **Motivo del cambio**.
5. Pulse **Guardar umbrales** y espere **Umbrales guardados.**
6. Compruebe los valores devueltos y el origen **manual**. Revise también el registro en
   [Consultar el historial de configuración](#9-consultar-el-historial-de-configuración).

<a id="figura-15"></a>

![Formularios independientes de umbrales y parámetros con motivos de ejemplo; esos textos no se guardaron.](imagenes/manual_usuario/12_umbrales_parametros.png)

**Figura 15.** Formularios independientes de umbrales y parámetros con motivos de ejemplo; esos textos no se guardaron.

Ambos valores deben ser números no negativos y **Atención desde** debe ser menor o igual que **Alerta desde**.
El motivo es obligatorio: los espacios solos no bastan. Si la validación falla, el cambio no se guarda.
**Este centro aún no tiene umbrales vigentes.** indica ausencia de configuración, no umbrales iguales a cero.

Aunque los campos se llamen **Atención desde** y **Alerta desde**, la clasificación requiere superar el umbral,
no igualarlo. Para el nivel Alerta también interviene el margen de seguridad configurado; consulte
[Consultar el pronóstico semanal](#2-consultar-el-pronóstico-semanal).

Al guardar se crea una nueva versión vigente. Se utiliza en la siguiente corrida de pronósticos; guardar no
ejecuta esa corrida ni cambia el nivel de un pronóstico ya guardado. Las alertas anteriores conservan sus
umbrales originales. Los umbrales manuales se mantienen en los recálculos anuales, independientemente de su
antigüedad, hasta que se restablezca explícitamente el cálculo automático.

### 6. Restablecer el cálculo automático

1. En **Umbrales por centro**, seleccione un centro cuyo origen sea **manual**.
2. Complete **Motivo del cambio** explicando por qué vuelve al cálculo automático.
3. Pulse **Restablecer cálculo automático**, disponible solo para umbrales manuales.
4. Espere **Cálculo automático restablecido.** y compruebe los valores devueltos y el origen **calculado**.
5. Revise en **Historial** el **Restablecimiento automático**, con sus valores anterior y nuevo y el motivo indicado.

<a id="figura-16"></a>

![Restablecimiento realizado en la prueba: valores 440 y 470, de origen calculado.](imagenes/manual_usuario/13_calculo_automatico_restablecido.png)

**Figura 16.** Restablecimiento realizado en la prueba: valores 440 y 470, de origen calculado.

Esta acción calcula un reemplazo con los datos y parámetros vigentes; no utiliza los números que haya escrito
en **Atención desde** o **Alerta desde** sin guardar. Necesita historia válida suficiente: con la configuración
actual, al menos 52 semanas. Si no puede calcular un reemplazo válido, muestra el error y conserva el umbral
manual, sin registrar un restablecimiento exitoso.

El nuevo umbral se utilizará en los pronósticos posteriores. La operación conserva las versiones anteriores y
el historial de alertas, y vuelve a incluir al centro en los recálculos automáticos. No ejecuta ni da por
completado el ciclo anual de toda la red.

### 7. Comprender el recálculo anual

El recálculo anual se activa después de una carga válida de consultas del DEIS realizada **a partir de marzo**.
No ocurre solo por llegar el 1 de marzo ni por abrir Administración. Utiliza las semanas válidas más recientes
disponibles y la ventana y cuantiles vigentes; excluye semanas incompletas y los años 2020 y 2021 con la
configuración actual. La ventana se cuenta en semanas válidas, no necesariamente en años calendario completos.

- Los centros con umbrales manuales conservan sus valores.
- Si un centro no alcanza las 52 semanas válidas requeridas actualmente, conserva su umbral anterior y se registra una advertencia. Si no tenía umbral, continúa sin uno.
- Si no existen centros con historia suficiente, el ciclo queda pendiente.
- Si la carga del DEIS quedó guardada y el sistema se interrumpió antes del recálculo, se recupera el ciclo pendiente al reiniciar el planificador, sin necesitar otra carga ni esperar al marzo siguiente.
- El control anual evita repetir un ciclo ya completado. Los fallos permiten reintentarlo; los pronósticos conservan el umbral anterior mientras no exista un reemplazo válido.

Puede comprobar el origen y los valores de cada centro en **Umbrales**, y los cambios registrados como
**Recálculo de umbral** en **Historial**. La interfaz no tiene un botón para ejecutar el ciclo anual ni un
panel para comprobar su finalización global. Si necesita revisar omisiones o fallos, solicítelo al responsable
técnico. Un recálculo o restablecimiento individual no acredita que el ciclo anual completo haya terminado.

### 8. Configurar parámetros y supuestos de dotación

El formulario **Parámetros editables** se muestra en la [figura 15](#figura-15). Cada formulario guarda
su ajuste por separado.

1. En la pestaña **Umbrales**, baje hasta **Parámetros editables**.
2. En **Parámetro a configurar**, elija el que necesita consultar o modificar.
3. Revise **Valor del parámetro**. **Valor vigente sin definir.** indica que todavía no hay un valor configurado; no significa cero.
4. Introduzca el nuevo valor y complete **Motivo del ajuste**.
5. Pulse **Guardar parámetro** y espere **Parámetro guardado.**
6. Compruebe el valor devuelto y su registro como **Ajuste de parámetro** en **Historial**.

Estos parámetros son comunes a la red: el **Centro a configurar** del formulario superior no limita su alcance.

| Parámetro mostrado | Efecto y momento de aplicación |
|---|---|
| Margen de alerta (k) | Ajusta el margen de incertidumbre utilizado para clasificar Alerta. Puede cambiar el nivel sin cambiar la cifra del pronóstico. Se usa en la siguiente corrida de pronósticos. |
| Cuantil de Atención / Cuantil de Alerta | Definen los puntos de corte de la distribución de consultas históricas para los umbrales calculados. Por ejemplo, 0,75 representa el percentil 75. Se usan en el próximo recálculo o restablecimiento; guardarlos no recalcula por sí solo los umbrales vigentes. |
| Ventana de umbrales (años) | Determina cuántas semanas válidas recientes se consideran: 52 por cada año indicado. Se usa en el próximo recálculo o restablecimiento. |
| Minutos por atención / Factor de hora punta / Espera objetivo (minutos) | Modifican los supuestos de la estimación de dotación para la siguiente corrida de pronósticos. No asignan personal ni turnos. |
| Horas semanales de un SAPU / Horas semanales de un SAR / Horas semanales de un SUR / Horas semanales de un hospital | Aplican a todos los centros del tipo indicado, no a un establecimiento individual. Se usan al estimar la dotación en la siguiente corrida de pronósticos. |
| Plazo de reenvío (horas) / Plazo de escalamiento (horas) | Se aplican en la siguiente revisión de seguimiento, incluso a notificaciones pendientes, contando desde su envío original. No retiran recordatorios ni escalamientos ya enviados. |

El motivo es obligatorio y el formulario admite valores numéricos no negativos. Además, el sistema exige:

- Cuantiles mayores que 0 y menores que 1, con Atención menor o igual que Alerta. Escriba una proporción, no 75 o 90.
- Una ventana de años entera y mayor que cero.
- Supuestos de dotación mayores que cero.
- Plazos mayores que cero, con reenvío anterior al escalamiento.
- Un margen **k** que permita calcular cifras válidas; cero es admisible.

Si se rechaza el ajuste, lea el mensaje y corrija el valor: no se guarda el cambio ni un registro de ajuste
exitoso. Para cambiar ambos cuantiles o plazos, respete también la relación con el otro valor vigente al
guardar cada uno.

Las validaciones numéricas no certifican la adecuación de los supuestos a la realidad del establecimiento.
Los horarios y demás supuestos de dotación siguen pendientes de validación; definir las horas de un SUR no
equivale a validarlas. Esta pantalla no permite marcar los supuestos como validados ni definir horarios por
establecimiento. Consulte las limitaciones de [Consultar la dotación estimada](#4-consultar-la-dotación-estimada).
Los cambios no reescriben las dotaciones ni los pronósticos ya guardados.

### 9. Consultar el historial de configuración

1. Abra **Administración** → **Historial**.
2. En **Historial de cambios**, revise los registros, ordenados del más reciente al más antiguo.
3. Si ya tenía la pestaña abierta, pulse **Actualizar historial** para obtener los últimos cambios.
4. Localice el centro o parámetro y compruebe **Fecha**, **Autor**, **Centro o parámetro**, **Valor anterior**, **Valor nuevo** y **Motivo**.
5. Verifique que los valores y el motivo coinciden con lo que guardó. Para comprobar la configuración actual, vuelva a **Umbrales** y seleccione nuevamente el centro o parámetro.

Las operaciones se identifican como **Umbral manual**, **Restablecimiento automático**, **Recálculo de umbral**
o **Ajuste de parámetro**. **Autor** puede mostrar el rol y un identificador, en lugar del nombre; **Sistema**
identifica cambios automáticos. Las fechas y horas se presentan en la hora de Chile.

**Sin valor** puede corresponder a una configuración que antes no existía. **Sin motivo registrado** puede
aparecer en registros históricos o automáticos; no significa que los formularios permitan omitir el motivo.
**Todavía no hay cambios registrados** indica un historial vacío. Ante un error de carga, utilice **Reintentar**.

Las altas, asignaciones, suspensiones, reactivaciones y bajas se registran en la auditoría del sistema, pero
no aparecen en esta pestaña. Su resultado visible se comprueba en **Usuarios y permisos**; la revisión de su
auditoría requiere apoyo técnico. Para estados de notificación, utilice
[Consultar el Historial de alertas](#4-consultar-el-historial-de-alertas).


<a id="figura-17"></a>

![Historial de operaciones reales de la prueba: autores, valores anteriores y nuevos, y motivos.](imagenes/manual_usuario/14_historial_configuracion.png)

**Figura 17.** Historial de operaciones reales de la prueba: autores, valores anteriores y nuevos, y motivos.

## Alcance de las comprobaciones

Las capturas y los recorridos se comprobaron en Chrome con datos sintéticos; no validan la precisión de
los pronósticos con datos reales. El [registro de validación](validacion_usuario.md)
distingue las operaciones completadas, las canceladas y los pendientes, incluida la revisión por otro integrante.
