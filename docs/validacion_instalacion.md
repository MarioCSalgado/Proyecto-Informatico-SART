# Validación de instalación y configuración

Comprobaciones de la subtarea 1.2, realizadas el **6–7/12/2026** sobre la base `d65f117` y el borrador del
README de `docs/manuales-sart`. En la subtarea 1.3 se comprobaron enlaces, anclas y sintaxis PowerShell;
`docker compose config` validó la autodetección del override, imágenes y volumen separados, puertos SMTP
y URL pública del ejemplo, sin iniciar servicios. No se presenta como una segunda instalación completa.
Este registro complementa el [README](../README.md).

## Entornos y resultados

Se usaron dos copias independientes, sin copiar el `.env` habitual, con bases PostgreSQL 16 nuevas, proyectos
Compose, volúmenes, cachés, imágenes y directorios propios. Herramientas: Python 3.12.10, uv 0.13.13,
Node 22.23.5, npm 10.9.9 y Docker Compose 5.7.0. Las imágenes se construyeron con `--no-cache`.

| Modalidad | Base | Puertos publicados de prueba |
|---|---|---|
| Docker | `sart_readme_docker` | PostgreSQL 25432; SMTP 21025; Mailpit 28025; web 28080, después 28081. |
| Nativa Windows | `sart_readme_native` | PostgreSQL 25433; SMTP 21026; Mailpit 28026; API 8000; web 5173 y 25173. |

| Comprobación ejecutada | Resultado |
|---|---|
| Instalación | Construcción de backend y frontend Docker; arranque de los cinco servicios. En nativo, entorno virtual nuevo, instalación editable con dependencias de desarrollo, `npm ci` y `npm run build` correctos. |
| Migraciones | Ambas bases vacías llegaron a `0009 (head)`. |
| Primera cuenta y MFA | Alta y activación TOTP por CLI en ambas bases; acceso TOTP por HTTP en nativo. Para automatizar, la contraseña se pasó por entrada estándar y el código se generó por software; no se utilizó un teléfono. |
| Acceso por rol | Inicio de sesión, consulta de sesión e historial por HTTP para los tres roles. Configuración: 403 para jefatura/subdirector, 200 para administrador. MFA demo: requerido sin código, 401 con código incorrecto y acceso con el código fijo local. |
| API e interfaz | Salud `ok`, HTML, JavaScript y esquema JSON accesibles. `/docs` y `/openapi.json` correctos por HTTP en la API nativa directa. No se completó el renderizado visual. |
| Datos demo | Por base: 14 centros y 14 pronósticos iniciales de 2026-SE40; cero alertas y cero correos. Avisos de antigüedad esperables. |
| Correo y acuse | Escenario adicional descrito debajo: dos correos por entorno, enlaces con origen correcto, consulta sin confirmación y confirmación por API visible en T8 con fecha. Repetirla no agregó otra auditoría. |
| Puertos y persistencia | Puertos web alternativos y nuevos enlaces correctos. Reinicio de DB/API/web Docker y DB nativa sin pérdida de registros ni del acuse. |

Para comprobar SMTP se bajó **solo en las bases sintéticas** el umbral del centro 100001 a atención 1 y alerta 2,
mediante la API de administración con motivo, y se ejecutó `python -m sart.tareas semanal --prueba` con el
intérprete de cada modalidad. Cada corrida generó una alerta y dos notificaciones hacia su propio Mailpit.
Se envió además un correo de comprobación por entorno para verificar el enlace en el puerto alternativo.
Este escenario amplía la preparación demo; no se propone como instrucción de uso sobre una base habitual.

Los conteos antes y después del reinicio fueron idénticos en ambas bases: 14 centros, 4 cuentas (una inicial
y tres demo), 329.140 registros de consultas, 28 versiones de pronóstico, una alerta, dos notificaciones,
una confirmada y 36 registros de auditoría.

Se desactivó R2 en las copias y se añadieron guardas de proceso que rechazaban SMTP externo, el cliente S3/R2
y conexiones externas por socket; sus pruebas negativas pasaron. Se permitieron los sockets locales internos
que necesita asyncio en Windows. No se descargaron fuentes reales ni se accedió al R2 habitual.
El planificador arrancó y se detuvo antes de la demo; esto no valida todas sus tareas programadas.
Al finalizar se detuvieron únicamente los servicios temporales, conservando sus volúmenes y las evidencias.

## Pendiente de comprobar

- Renderizado, navegación, formularios y clic de confirmación en navegador: la herramienta perdió la conexión.
- Instalación nativa Linux/macOS; los contenedores Linux no sustituyen esa prueba.
- Docker con todos los puertos predeterminados, ocupados por servicios existentes; se usaron alternativos.
- Seguimiento autónomo del README por otro integrante y activación con una aplicación autenticadora física.

Las descargas reales y la transferencia/restauración R2 no formaron parte de esta validación aislada.
Los [hallazgos de Swagger y npm audit](hallazgos_instalacion.md) se registran por separado, sin correcciones de código.

## Instalaciones independientes

Para ejecutar otra instalación en el mismo equipo, usa **otro clon**, sin copiar `.env`, `datos/` ni
`respaldos/` de una instalación existente. Configura secretos propios siguiendo el README y elige un nombre
de proyecto y puertos libres. Por ejemplo, agrega o ajusta en el `.env` de ese clon:

```dotenv
COMPOSE_PROJECT_NAME=sart-demo-readme
POSTGRES_DB=sart_demo_readme
POSTGRES_PORT=25432
WEB_PORT=28080
SART_URL_PUBLICA_COMPOSE=http://localhost:28080
```

El proyecto distinto separa contenedores, red y volumen PostgreSQL; el clon distinto separa los directorios
montados. Para no reemplazar las imágenes de otro proyecto ni ocupar sus puertos Mailpit, crea en ese clon
un archivo local **`docker-compose.override.yml`**:

```yaml
services:
  api:
    image: ${COMPOSE_PROJECT_NAME}-backend:local
  planificador:
    image: ${COMPOSE_PROJECT_NAME}-backend:local
  web:
    image: ${COMPOSE_PROJECT_NAME}-web:local
  correo-prueba:
    ports: !override
      - "127.0.0.1:21025:1025"
      - "127.0.0.1:28025:8025"
```

Se necesita Compose con soporte para `!override` (validado con 5.7.0). La etiqueta
[reemplaza la lista de puertos](https://docs.docker.com/reference/compose-file/merge/#replace-value);
sin ella, se pueden conservar también los puertos originales. El archivo es configuración local, no debe
incorporarse al PR. Compose lo combina automáticamente con `docker-compose.yml`.

Desde la raíz de ese clon, comprueba la configuración y usa el arranque demo sin planificador:

```sh
docker compose config --quiet
docker compose up -d --build db api web correo-prueba
docker compose exec api python -m sart.demo preparar
```

La web estará en `http://localhost:28080` y Mailpit en `http://localhost:28025`; SMTP entre contenedores sigue
en `correo-prueba:1025`. Para usar ese SMTP desde el backend nativo, configura `SMTP_PORT=21025`; su
`DATABASE_URL` debe apuntar a `127.0.0.1:25432/sart_demo_readme`, con las credenciales propias de ese clon.
En una demo local, deja vacías las credenciales R2 y configura `respaldo.externo: false` antes de construir.
Este ejemplo separa recursos locales; no incorpora las guardas adicionales usadas en la validación 1.2.

## Revisión pendiente del README tras actualizar main

El 07/12/2026 se incorporó `origin/main` en `7ba2602` a `docs/manuales-sart`, sin conflictos, mediante el
commit de integración `215ca0e`. Se conserva el commit documental `aa0c951`. No se repitieron instalaciones ni se
intervinieron servicios: los resultados anteriores corresponden a `d65f117`, no acreditan los cambios nuevos.

| Cambio incorporado | Revisión documental necesaria |
|---|---|
| Suspensión y reactivación de cuentas; migración `0010` | El comando `alembic upgrade head` sigue siendo correcto. Los registros de validación en `0009` son evidencia histórica; queda comprobar la nueva migración y el rechazo de cuentas suspendidas en el entorno aislado de esta documentación antes de ampliar su validación. |
| `SART_FECHA_DEMO` y herramienta `iniciar_demo.bat` | Distinguir la demo sintética del README del ensayo basado en `sart_real`. La herramienta presupone una base real y recrea `sart_ensayo`, puede cerrar procesos y vaciar Mailpit; no presentarla como instalación inicial ni ejecutarla sobre servicios habituales. Los avisos de antigüedad pueden variar si se configura una fecha simulada. |
| Prevención de alertas repetidas y nuevos correos | Revisar el texto sobre repetir la demo y las capturas futuras. Evitar afirmar idempotencia de toda la preparación: siguen generándose versiones de pronóstico y registros de ejecución. |
| Cambios visuales de mapa, acuses y usuarios | Actualizar las futuras capturas sobre la versión integrada. La validación HTTP previa no sustituye una comprobación visual de estas pantallas. |

No se detectó una instrucción del README que impida continuar la redacción. Se conserva sin cambios hasta
la revisión final. La redacción del manual de usuario está completa, pero sus capturas, comprobaciones
visuales y revisión por otro integrante siguen pendientes para la fase 5.
