# Hallazgos de la validación de instalación

Detectados el **6–7/12/2026**, sobre la base `d65f117`, durante la
[validación aislada del README](validacion_instalacion.md). Se registran para coordinación con el equipo:
**no se corrigió código ni se actualizaron dependencias**.

## Swagger con proxy

**Defecto funcional confirmado por HTTP.** La página `/api/docs` llega al backend, pero su HTML contiene
`url: '/openapi.json'`. El navegador solicita entonces el esquema en la raíz del frontend, que devuelve HTML
de React en lugar de JSON. Se observó tanto detrás de nginx (Docker) como del proxy Vite (nativo).

| Petición al origen web | Estado observado | Contenido |
|---|---|---|
| `/api/salud` | 200 | JSON con `estado: "ok"`. |
| `/api/docs` | 200 | HTML de Swagger con la URL del esquema sin `/api`. |
| `/api/openapi.json` | 200 | JSON OpenAPI correcto. |
| `/openapi.json` | 200 | `text/html`, documento del frontend. |

Para reproducir con una instalación propia activa (ejemplo Bash; en PowerShell usa `curl.exe`):

```bash
curl -sS http://localhost:28080/api/docs
curl -sS -D - http://localhost:28080/openapi.json
curl -sS -D - http://localhost:28080/api/openapi.json
```

Adapta 28080 al puerto de tu web. La respuesta 200 de `/api/docs` no demuestra que Swagger pueda cargar su
esquema. La documentación directa nativa en `http://127.0.0.1:8000/docs` referencia el esquema JSON correcto;
no se completó la revisión visual de ninguna de estas páginas por desconexión de la herramienta.

Referencias de código: [aplicación FastAPI](../backend/sart/api/app.py),
[proxy nginx](../web/nginx.conf) y [proxy Vite](../web/vite.config.ts). Los proxies eliminan `/api` al reenviar;
la configuración de FastAPI no ajusta ese prefijo en la URL del esquema de Swagger.

**Impacto y seguimiento:** afecta al uso de la documentación interactiva por el origen web, no a las rutas
JSON comprobadas. El equipo debe coordinar y probar la corrección de prefijos en las dos modalidades, sin
romper las llamadas actuales de la interfaz. El README informa de la limitación y ofrece la dirección nativa.

## Alertas de dependencias de npm

**Alertas del análisis de dependencias; no una explotación reproducida en SART.** En la instalación nativa
limpia con Node 22.23.5 y npm 10.9.9, `npm ci` terminó correctamente y reportó 11 vulnerabilidades. Un
`npm audit --json` posterior confirmó el desglose: **9 moderadas, una alta y una crítica**.

Se utilizó el [archivo de bloqueo versionado](../web/package-lock.json), sin modificaciones, con SHA-256:

```text
6c5ccc48c5c75afbbde07addbfbaeb70cbb32c51371d6eb3db14afc6338433b9
```

| Dependencia instalada | Severidad informada | Evidencia del informe npm |
|---|---|---|
| `cross-spawn` 7.0.6 | Crítica | Inyección de comandos en Windows al ejecutar archivos batch: [GHSA-ghv9-86vm-4v8m](https://github.com/advisories/GHSA-ghv9-86vm-4v8m). También informó [GHSA-m6qr-m48x-3xhh](https://github.com/advisories/GHSA-m6qr-m48x-3xhh) y [GHSA-w3gc-668g-rf8f](https://github.com/advisories/GHSA-w3gc-668g-rf8f), de severidad alta. |
| `ws` 8.21.0 | Alta | Agotamiento de memoria por respuestas pong automáticas sin límite: [GHSA-37g9-w4hg-h9qr](https://github.com/advisories/GHSA-37g9-w4hg-h9qr). |

Ambas son transitivas y figuran como dependencias de desarrollo en el archivo de bloqueo; no se demostró su
exposición en la web compilada ni una vía de explotación en el despliegue SART. Esto no elimina el riesgo
para las herramientas de desarrollo y requiere evaluación.

Las nueve entradas moderadas fueron `@eslint/config-array`, `@typescript-eslint/eslint-plugin`,
`@typescript-eslint/parser`, `@typescript-eslint/type-utils`, `@typescript-eslint/typescript-estree`,
`@typescript-eslint/utils`, `eslint`, `minimatch` y `typescript-eslint`. El total corresponde a entradas de
dependencias afectadas, no necesariamente a once vulnerabilidades independientes.

Para obtener evidencia actualizada, desde `web/` de una copia de pruebas ya instalada:

```sh
npm audit --json
npm explain cross-spawn ws
```

El catálogo de avisos puede cambiar aunque el archivo de bloqueo sea el mismo. La instalación y
`npm run build` pasaron; no se ejecutó `npm audit fix`. El equipo debe revisar las cadenas de dependencias,
la aplicabilidad de los avisos y una actualización compatible en una tarea separada, con sus pruebas.

## Seguimiento tras integrar main en fase 5

Revisión documental del **08/12/2026**, sobre el código integrado de `main` en `d22e1bd`:

- **Swagger:** se reprodujo por HTTP el mismo problema en la demo: `/api/docs` solicita `/openapi.json`,
  que devuelve HTML, mientras `/api/openapi.json` devuelve el esquema correcto. No se corrigió el prefijo.
  El bloqueo de recursos externos de Swagger en la demo restringida es una limitación adicional y distinta.
- **Dependencias:** el bloqueo incorporado contiene `ws` **8.23.1**, fuera del rango afectado por
  [GHSA-37g9-w4hg-h9qr](https://github.com/advisories/GHSA-37g9-w4hg-h9qr), que termina antes de 8.23.0.
  `cross-spawn` sigue en **7.0.6**, dentro del rango de
  [GHSA-ghv9-86vm-4v8m](https://github.com/advisories/GHSA-ghv9-86vm-4v8m), corregido en 7.1.0.
  Se contrastaron versiones y avisos públicos; **no se ejecutó un nuevo `npm audit`**. Las 11 entradas
  anteriores siguen siendo evidencia histórica, no un total vigente. No se demostró explotación en SART.

Las 17 capturas y los recorridos posteriores constan en la [validación visual](validacion_usuario.md).
No completan la revisión visual de Swagger, una nueva instalación ni el análisis integral de dependencias.
