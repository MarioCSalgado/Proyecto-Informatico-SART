# SART · Sistema de Alerta Respiratoria Temprana

Pronóstico semanal de consultas respiratorias y alertas tempranas para los 33 centros de urgencia del Gran Concepción.
Proyecto Informático, Ingeniería Civil Informática, Universidad de Concepción, 2026.

Equipo: Benjamín Díaz Ulloa, Daniel Aburto Rivera, Juan Carvajal Ramírez, Joaquín Sandoval Reyes,
Mario Salgado Orellana, Jocabed López Flores.

SART incluye consultas por rol, mapa de centros, historial de alertas, administración, notificaciones y acuses,
descargas programadas y recálculo anual de umbrales. El estado de implementación y sus límites se registran en
[el avance](docs/avance.md) y [los casos de prueba](docs/estado_tc.md).

## 1. Preparación y configuración

Elige **Docker** para ejecutar todos los servicios, o **ejecución nativa** para desarrollar con Python y Node.
Ambas opciones describen un entorno local HTTP; no constituyen una guía de despliegue público.

Si aún no tienes el repositorio, instala Git y ejecuta:

```sh
git clone https://github.com/MarioCSalgado/Proyecto-Informatico-SART.git
cd Proyecto-Informatico-SART
```

Desde la raíz, copia la configuración **solo si no existe `.env`**, para conservar configuraciones anteriores:

**Windows (PowerShell):**

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

**Linux/macOS (Bash):**

```bash
if [ ! -f .env ]; then cp .env.example .env; fi
```

Edita `.env` antes de continuar. No se versiona y no debe incluirse en capturas ni compartirse.

| Configuración | Valor o acción necesaria |
|---|---|
| PostgreSQL | Cambia `POSTGRES_PASSWORD`. En nativo, actualiza también la contraseña de `DATABASE_URL` y conserva `127.0.0.1` como servidor local. Para evitar problemas de URL, usa una contraseña aleatoria alfanumérica. |
| `JWT_SECRET` | Sustituye el ejemplo por un secreto aleatorio propio. |
| `COOKIE_SEGURA` | Mantén `false` para este entorno local HTTP. En un despliegue HTTPS debe ser `true`. |
| `MFA_CODIGO_DESARROLLO` | El ejemplo `123456` sirve únicamente para iniciar sesión en pruebas locales. Debe eliminarse fuera de ese entorno. |
| Correo | Docker configura Mailpit automáticamente. En nativo, usa los valores de la sección 3. |
| `ANTHROPIC_API_KEY` | Opcional: sin clave, el boletín utiliza una plantilla con las mismas cifras. |
| R2 y cifrado | No son necesarios para arrancar. Las variables de respaldo externo están en `.env.example`; `respaldo.externo` en `config/parametros.yaml` permite desactivarlo. |

Para generar el secreto sin instalar Python en el equipo, con Docker disponible:

```sh
docker run --rm python:3.12-slim python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Copia el resultado en `JWT_SECRET`. La API lee el `.env` de la raíz; las variables del entorno tienen prioridad.
Los parámetros funcionales están en [`config/parametros.yaml`](config/parametros.yaml).

## 2. Instalación con Docker

**Requisitos:** Git, [Docker Desktop](https://www.docker.com/products/docker-desktop/) con contenedores Linux
o Docker Engine con Docker Compose actualizado, y acceso a Internet para construir las imágenes. No necesitas instalar
Python, Node ni PostgreSQL en el equipo.

Desde la raíz, después de configurar `.env`:

```sh
docker compose up -d --build
docker compose ps
docker compose exec db sh -c 'pg_isready -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
```

Se inician PostgreSQL 16, API, web, planificador y Mailpit. La API aplica las migraciones antes de arrancar;
el planificador ejecuta las tareas en los horarios configurados. Este arranque no carga datos ni crea cuentas.

| Dirección predeterminada | Comprobación |
|---|---|
| [http://localhost:8080](http://localhost:8080) | Aparece el inicio de sesión. |
| [http://localhost:8080/api/salud](http://localhost:8080/api/salud) | El JSON indica `estado: "ok"`, con parámetros y base de datos en `"ok"`. |
| [http://localhost:8025](http://localhost:8025) | Abre la bandeja de Mailpit; puede estar vacía. |

La API se accede por `/api` desde la web; el puerto 8000 no se publica al equipo en esta modalidad.
`/salud` responde HTTP 200 incluso si el estado es `"degradado"`: comprueba el contenido.
Swagger en `/api/docs` no funciona correctamente detrás del proxy actual: solicita el esquema en una ruta de la web.
El esquema JSON sí está en `/api/openapi.json`; la documentación directa nativa se indica en la sección 3.
El [hallazgo documentado](docs/hallazgos_instalacion.md#swagger-con-proxy) sigue pendiente de corrección.

Si un servicio no arranca, revisa `docker compose logs --tail 50 api planificador`.
Los datos de PostgreSQL persisten en un volumen; cambiar las credenciales de `.env` no actualiza una base ya creada.

**Puertos ocupados:** puedes definir `POSTGRES_PORT=5433` o `WEB_PORT=8081` en `.env`. Para la web en 8081,
añade también `SART_URL_PUBLICA_COMPOSE=http://localhost:8081`, para que los correos apunten a ella.
Dentro de Compose, la base sigue en `db:5432`. Mailpit utiliza los puertos fijos 1025 y 8025; si están ocupados,
no detengas servicios ajenos: usa un archivo de configuración local como el del ejemplo siguiente.

**Otra instalación independiente:** usa otro clon con su propio `.env`, un `COMPOSE_PROJECT_NAME` distinto,
otra base y puertos libres. Cada clon debe conservar sus propios directorios `datos/` y `respaldos/`.
Los nombres de imagen del Compose base son compartidos: deben distinguirse también para no reemplazar imágenes
de otra instalación. El [ejemplo de aislamiento](docs/validacion_instalacion.md#instalaciones-independientes)
incluye la configuración de imágenes y puertos SMTP. Cambiar solo el nombre de la base no aísla la instalación.

Compose reemplaza las variables SMTP del `.env` por su Mailpit interno: no envía correo externo.
Los archivos `datos/` y `respaldos/` se comparten con los contenedores; no se suben a Git.
Los cambios de `.env` requieren recrear los contenedores afectados; los cambios del YAML incluido en la imagen
requieren reconstruirla.

## 3. Ejecución nativa para desarrollo

**Requisitos:** Git, Python **3.12**, [uv](https://docs.astral.sh/uv/), Node **22.12 o posterior de la rama 22**
con npm y Docker con Compose para ejecutar PostgreSQL **16** y Mailpit con los comandos siguientes.
Elige esta modalidad en lugar del arranque completo anterior para evitar dos planificadores o APIs sobre la misma base.

Desde la raíz:

```sh
docker compose up -d db correo-prueba
docker compose exec db sh -c 'pg_isready -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
```

En `.env`, comprueba que `DATABASE_URL` coincide con las credenciales y el puerto publicado de PostgreSQL.
Si cambias `POSTGRES_PORT` a 5433, cambia también ese puerto en `DATABASE_URL`.
Para enviar únicamente a Mailpit, configura:

```dotenv
SMTP_HOST=127.0.0.1
SMTP_PORT=1025
SMTP_FROM=sart@sart.local
SMTP_USER=
SMTP_PASSWORD=
SMTP_STARTTLS=false
SART_URL_PUBLICA=http://localhost:5173
```

En una terminal desde la raíz, prepara y arranca el backend. No es necesario activar el entorno virtual.

**Windows (PowerShell):**

```powershell
cd backend
uv venv --python 3.12 .venv
uv pip install --python .venv/Scripts/python.exe -e ".[dev]"
.venv/Scripts/python.exe -m alembic upgrade head
.venv/Scripts/python.exe -m uvicorn sart.api.app:app --port 8000
```

**Linux/macOS (Bash):**

```bash
cd backend
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -e ".[dev]"
.venv/bin/python -m alembic upgrade head
.venv/bin/python -m uvicorn sart.api.app:app --port 8000
```

En **otra terminal**, desde la raíz, arranca la web (mismos comandos en ambas plataformas):

```sh
cd web
npm ci
npm run dev -- --port 5173 --strictPort
```

Abre [http://localhost:5173](http://localhost:5173). Vite reenvía `/api` a `127.0.0.1:8000`;
no necesitas crear `web/.env` ni modificar `VITE_API_URL` para esta configuración.
Verifica `estado: "ok"` en [la API](http://127.0.0.1:8000/salud) y
[a través de la web](http://localhost:5173/api/salud). La documentación de la API está en
[http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

Si 5173 está ocupado, desde `web/` puedes usar otro puerto libre:

```sh
npm run dev -- --port 25173 --strictPort
```

En ese caso, configura `SART_URL_PUBLICA=http://localhost:25173` en el `.env` de esa instalación y abre esa misma
dirección para que los enlaces de correo apunten a ella. El proxy de Vite sigue esperando la API en 8000;
cambiar también ese puerto requiere adaptar `web/vite.config.ts`. Esto se aplica tanto a `npm run dev` como
a `npm run preview`, que utiliza el mismo proxy al servir una compilación existente.
`VITE_API_URL` no cambia el destino del proxy.
En Docker, la variable equivalente para los enlaces es `SART_URL_PUBLICA_COMPOSE`, junto con `WEB_PORT`.

Uvicorn no inicia las tareas programadas. Si las necesitas, ejecuta en otra terminal, desde `backend/`,
`.venv/Scripts/python.exe -m sart.planificador` en Windows o `.venv/bin/python -m sart.planificador` en Linux/macOS.
Los clientes `pg_dump` y `pg_restore` se requieren para respaldar y restaurar fuera de los contenedores;
no son necesarios para abrir la aplicación.

## 4. Datos y primer acceso

### Instalación sin datos de prueba

Una base recién migrada no contiene centros, consultas ni cuentas. Un responsable debe proporcionar el catálogo
de establecimientos y cargar las fuentes reales antes de generar pronósticos. Los archivos reales no están en Git;
la descarga programada no sustituye la carga inicial del catálogo.

Para crear la primera cuenta administradora con Docker, usa un correo autorizado en lugar del ejemplo:

```sh
docker compose exec api python -m sart.cuentas crear --nombre "Administración SART" --correo admin@sart.local --rol administrador --acepta-finalidad
docker compose exec api python -m sart.cuentas activar-mfa --correo admin@sart.local
```

La creación solicita una contraseña de al menos 12 caracteres. `--acepta-finalidad` debe reflejar la aceptación
de la persona. El segundo comando muestra el secreto para agregar la cuenta en una aplicación autenticadora.
Completa la activación con el código **de esa aplicación**:

**PowerShell:**

```powershell
docker compose exec api python -m sart.cuentas confirmar-mfa --correo admin@sart.local --codigo (Read-Host "Código de la aplicación")
```

**Bash:**

```bash
read -r -p "Código de la aplicación: " codigo
docker compose exec api python -m sart.cuentas confirmar-mfa --correo admin@sart.local --codigo "$codigo"
```

Si elegiste la ejecución nativa, usa en cambio los siguientes comandos desde `backend/`, con un correo autorizado.

**PowerShell:**

```powershell
.venv/Scripts/python.exe -m sart.cuentas crear --nombre "Administración SART" --correo admin@sart.local --rol administrador --acepta-finalidad
.venv/Scripts/python.exe -m sart.cuentas activar-mfa --correo admin@sart.local
.venv/Scripts/python.exe -m sart.cuentas confirmar-mfa --correo admin@sart.local --codigo (Read-Host "Código de la aplicación")
```

**Bash:**

```bash
.venv/bin/python -m sart.cuentas crear --nombre "Administración SART" --correo admin@sart.local --rol administrador --acepta-finalidad
.venv/bin/python -m sart.cuentas activar-mfa --correo admin@sart.local
read -r -p "Código de la aplicación: " codigo
.venv/bin/python -m sart.cuentas confirmar-mfa --correo admin@sart.local --codigo "$codigo"
```

Agrega el secreto a la aplicación autenticadora antes del paso de confirmación. El código fijo de desarrollo
no sirve para esta activación. La ayuda de `sart.catalogo` y `sart.cuentas` se consulta con `--help`.

### Demostración con datos sintéticos

Utiliza una base local dedicada, distinta de cualquier base con información que debas conservar.
El comando demo escribe en la base configurada: **no crea ni aísla una base automáticamente**.
Usa los archivos versionados de `datos/prueba/`, calcula umbrales y pronósticos para 14 centros y crea tres cuentas.
No necesita descargar las fuentes reales y exige `COOKIE_SEGURA=false`.

Para una instalación Docker nueva dedicada a la demo, arranca **sin el planificador**, desde la raíz:

```sh
docker compose up -d --build db api web correo-prueba
docker compose exec api python -m sart.demo preparar
```

Seleccionar esos servicios no detiene un planificador que ya estuviera activo. No reutilices una instalación
habitual para esta demostración ni ejecutes el arranque completo de la sección 2 sobre la base sintética.

En nativo, con la base migrada, ejecuta desde `backend/`:

```powershell
# Windows
.venv/Scripts/python.exe -m sart.demo preparar
```

```bash
# Linux/macOS
.venv/bin/python -m sart.demo preparar
```

| Rol | Correo | Contraseña de prueba |
|---|---|---|
| Jefatura, centro 100001 | `jefatura.capturas@demo.sart` | `demo-WYDVvVkcQmq_jO4I` |
| Subdirector | `subdirector.capturas@demo.sart` | `demo-WYDVvVkcQmq_jO4I` |
| Administrador | `admin@demo.sart` | `demo-WYDVvVkcQmq_jO4I` |

El administrador tiene MFA activado:
puede iniciar sesión con `123456` si se mantiene `MFA_CODIGO_DESARROLLO=123456` y `COOKIE_SEGURA=false`.
Estas credenciales son públicas y exclusivas de la demostración. Las cuentas existentes conservan su contraseña.

Comprueba el acceso a **Mi centro**, **Red de centros** y **Administración**, respectivamente.
Abre el puerto **8080 con Docker** o **5173 con ejecución nativa**; el mensaje del comando demo solo menciona 5173.
Los datos sintéticos terminan en septiembre de 2026: los avisos de datos y pronósticos antiguos son esperables.
Puede haber cero alertas y cero correos; las cuentas se crean después del pronóstico. La repetición no duplica
cuentas, pero no se garantiza que toda la corrida carezca de efectos adicionales.

Preparar estos datos comprueba el acceso y los pronósticos, no el envío SMTP. Para validar el correo se necesita
además una alerta controlada con destinatarios existentes y una corrida que la notifique hacia Mailpit.
El [registro de validación](docs/validacion_instalacion.md) distingue ambos escenarios; no provoques alertas
modificando umbrales de una base habitual.

## 5. Validación de las instrucciones

El 6–7/12/2026 se comprobaron instalaciones aisladas con Docker y nativo Windows: migraciones, compilación,
accesos y MFA por HTTP, demo, correo local, acuse por API, puertos alternativos y persistencia.
El 7–8/12/2026 se comprobaron los recorridos de los tres roles en Chrome y se aprobaron 17 capturas sobre una
demostración sintética con esquema `0010`, después de integrar `main` en `d22e1bd`. El
[registro visual](docs/validacion_usuario.md) distingue las operaciones realizadas, las canceladas y los hallazgos.
Esto no es una nueva instalación completa. Los ensayos posteriores de
[supervisión y recuperación Docker](docs/validacion_operacion.md#validación-docker-aislada-54) aprobaron
los comandos locales y las tres pruebas originales de TC-14 con datos sintéticos.
Siguen pendientes Linux/macOS nativo, R2 real, validación representativa de producción y la revisión independiente
de los manuales de usuario y operación. Mario comprobó la instalación Docker según el registro enlazado.
Consulta el [alcance y los resultados](docs/validacion_instalacion.md) y los
[hallazgos de Swagger y dependencias](docs/hallazgos_instalacion.md); no se declara una validación completa.

## 6. Documentación y contribuciones

- [Manual de usuario](docs/manual_usuario.md): acceso y funciones de jefatura, subdirección y administración, con capturas sintéticas.
- [Manual de operación](docs/manual_operacion.md): supervisión, corridas, fallos, respaldos y restauración para el responsable técnico.
- [CONTRIBUTING.md](CONTRIBUTING.md): pruebas, ramas y revisión de cambios; no es necesario ejecutar toda la suite para arrancar SART.
- [Arquitectura](docs/arquitectura.md) y [especificación](docs/especificacion/).
- [Avance](docs/avance.md), [tareas y responsables](docs/tareas_equipo.md) y [estado de los TC](docs/estado_tc.md).
- [Pruebas de integración](docs/pruebas_integracion.md), [validación de umbrales anuales](docs/validacion_umbrales_anuales.md) y [rollback](docs/resultados/tc13_rollback.md).
- [Decisiones y cambios del informe](docs/pendientes_informe.md).
- [Diseño visual](DESIGN.md); para asistentes de código: [CLAUDE.md](CLAUDE.md) y [PASOS.md](PASOS.md).
- [Licencias y atribuciones](docs/licencias_fuentes.md). El frontend reutiliza ing-software2 ([licencia MIT](web/LICENSE-ing-software2)).

Fuentes de datos: DEIS/MINSAL (CC BY-NC), establecimientos (CC0), SINCA/MMA y Open-Meteo;
las condiciones y atribuciones se detallan en el documento de licencias.

## 7. Pruebas de carga y Lighthouse (TC-08)

Estos procedimientos son para desarrollo y medición de rendimiento; no son necesarios para instalar SART.

### Prueba de carga

Desde la raíz del proyecto, con Docker Desktop abierto y `.env` configurado:

```powershell
docker compose up -d --build --wait db api web
.\herramientas\ejecutar_prueba_carga_tc08.ps1 -UsarCuentaDemo
```

La corrida predeterminada dura 300 segundos y prepara 70 sesiones distintas usando la cuenta demo documentada
arriba. Para una preliminar de 30 segundos, agrega `-DuracionSegundos 30`; para ejecutar la línea base anterior,
agrega `-Escenario api`.

El escenario predeterminado `vista-red` mide la apertura de `/red` y sus consultas API; no envía boletines por
correo. La carga y Lighthouse son mediciones distintas. El [estado y alcance de TC-08](docs/estado_tc.md)
ya registra mediciones completas; repetir los comandos en otra instalación exige comprobar allí los umbrales.

### Lighthouse móvil

Instala las dependencias de la web una vez, si todavía no están instaladas:

```powershell
npm --prefix web ci
```

Levanta PostgreSQL y la API local en una terminal:

```powershell
docker compose up -d db
Set-Location backend
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn sart.api.app:app --host 127.0.0.1 --port 8000
```

En otra terminal, desde la raíz del proyecto, ejecuta:

```powershell
npm --prefix web run lighthouse
```

El comando construye la web, inicia su servidor de preview, inicia sesión con la cuenta demo de Subdirector y
audita `/red` tres veces en modo móvil con red simulada. Los informes locales quedan en `web/.lighthouseci/`.

En Compose, la API se conecta a PostgreSQL por `db:5432`. Para una API ejecutada directamente en el equipo, usa
en `DATABASE_URL` `127.0.0.1:5432` si el puerto publicado es 5432; el puerto local se configura con
`POSTGRES_PORT` en `.env`.
