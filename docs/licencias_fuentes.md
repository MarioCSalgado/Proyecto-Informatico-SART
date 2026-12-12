# Licencias de las fuentes de datos (para el capítulo de ética)

Revisado el 04/12/2026 en el sitio de cada proveedor (para datos.gob.cl, en su API de metadatos
`/api/3/action/package_show`, porque la página del conjunto no muestra la licencia). Complementa §5 «Licenciamiento
de fuentes de datos» de la especificación (`docs/especificacion/05_datos.md`).

## Cuadro

| Fuente | Qué usa SART | Licencia o condición | ¿Uso comercial? | Qué exige | Dónde lo cumple SART |
|---|---|---|---|---|---|
| DEIS/MINSAL: «Atenciones de urgencias de causas respiratorias por semana epidemiológica» (datos.gob.cl) | Consultas semanales por centro (RF-1) | Creative Commons Atribución-NoComercial (CC BY-NC 2.0) | No | Citar al MINSAL y no usarlo con fines comerciales | Pie de todas las pantallas, CSV exportado (columna `fuente`, RF-11) y boletín (RF-8): «DEIS… licencia CC BY-NC»; proyecto académico sin fines de lucro |
| DEIS/MINSAL: «Establecimientos de Salud» (datos.gob.cl) | Nombre, tipo, comuna y coordenadas de los centros | Creative Commons CC0 (dominio público) | Sí | Nada (citar es buena práctica) | Pie de las pantallas y README |
| SINCA, Ministerio del Medio Ambiente | MP2,5 diario de 6 estaciones del Gran Concepción (RF-4) | Sin licencia publicada; el sitio dice «Todos los derechos reservados» y que los datos son **preliminares, no validados** | No declarado | Ninguna cita exigida; los datos pueden cambiar | Pie de las pantallas («datos preliminares»), la escala de MP2,5, el CSV y el boletín |
| World Air Quality Index Project (WAQI, aqicn.org) | MP2,5 de las mismas 6 estaciones de SINCA, solo cuando SINCA bloquea la descarga (pendientes #74) | Condiciones de la API: gratuita, uso no comercial, no vender ni redistribuir datos archivados | No | Citar a WAQI y a la fuente original (SINCA); avisar por correo antes del uso público por una entidad sin fines de lucro | Pie de las pantallas y escala de MP2,5 |
| Open-Meteo, API histórica de clima (ERA5, Copernicus) | Temperatura y clima por comuna (RF-2) | CC BY 4.0. La API gratuita es **solo para uso no comercial** (< 10.000 llamadas al día) | No en la API gratuita | Citar a Open-Meteo; para ERA5, «Generated using Copernicus Climate Change Service information» | Pie de las pantallas, CSV y boletín: «Open-Meteo (con datos de Copernicus)» |
| Open-Meteo, API de calidad del aire (CAMS, Copernicus) | Pronóstico de MP2,5 guardado para medir TC-12 (no se muestra ni alerta; RF-4 usa SINCA) | CC BY 4.0, API gratuita solo no comercial | No en la API gratuita | «Atribución clara a CAMS y referencia a Open-Meteo» | Hoy no se publica a usuarios; si RF-4 llegara a usarlo, citar a CAMS |
| OpenStreetMap (mapa base de RF-12) | Teselas del mapa de la red | Datos: Open Database License (ODbL). Teselas: política de uso de la OSMF | Sí (los datos); las teselas, sin garantía y con límites de uso | «© OpenStreetMap contributors» visible con enlace a la licencia; enviar Referer; no descarga masiva ni uso sin conexión | El mapa muestra «© OpenStreetMap contributors» con enlace a `/copyright` y pide las teselas a `tile.openstreetmap.org`; nginx envía el Referer (#25); el pie nombra la ODbL |

## Software y servicios

| Componente | Licencia o condición | Qué implica para SART |
|---|---|---|
| ing-software2 (base del frontend) | MIT | Conservar el aviso: `web/LICENSE-ing-software2` |
| FastAPI, React, SQLAlchemy, MUI, axios | MIT | Conservar los avisos de licencia |
| statsmodels, NumPy, pandas, SciPy | BSD-3 | Conservar los avisos de licencia |
| Leaflet 1.9 (mapa) | BSD-2 | Conservar el aviso |
| react-leaflet 5.0 (mapa en React) | **Hippocratic License 2.1** | No es una licencia de código abierto estándar: permite el uso siempre que respete los derechos humanos (Declaración Universal de la ONU y Pacto Global) y exige entregar la licencia a quien reciba una copia. SART la cumple (salud pública, sin datos de pacientes); declararla en el informe |
| Claude Haiku (API de Anthropic) para el boletín, RF-8 | Servicio pagado, bajo los términos comerciales de Anthropic | Solo recibe cifras agregadas, nunca nombres ni correos (TC-18); sin clave, sale la plantilla |

Revisado en `web/node_modules/*/package.json` y `LICENSE` el 05/12/2026.

## Conclusiones para el informe

1. **SART debe seguir siendo no comercial.** Dos fuentes lo exigen: las urgencias del DEIS (CC BY-NC) y la API
   gratuita de Open-Meteo. Si el sistema se adoptara en producción en el Servicio de Salud, el uso del DEIS por un
   organismo público sin cobro sigue siendo no comercial, pero Open-Meteo pide revisar su plan (los organismos
   públicos e investigación están en su lista de usos no comerciales; un servicio pagado no).
2. **SINCA no publica licencia.** Se usa con fines académicos, citando la fuente, y el sistema ya trata el dato
   como preliminar (RNF-Q-4, aviso «no validado»). Para producción convendría pedir autorización al MMA.
3. **Atribuciones corregidas el 05/12/2026** (rama `docs/licencias-fuentes`):
   - Copernicus (ERA5) junto a Open-Meteo en el CSV y el boletín;
   - «© OpenStreetMap contributors» en el mapa y teselas desde `tile.openstreetmap.org` sin subdominio, como pide
     la política de uso actual;
   - un pie en todas las pantallas con cada fuente y su licencia, y el recordatorio de uso no comercial.

## Fuentes consultadas

- datos.gob.cl, API: `package_show?id=606ef5bb-11d1-475b-b69f-b980da5757f4` (license_id `cc-nc`) y conjunto
  `establecimientos-de-salud-vigentes` (license_id `cc-zero`).
- SINCA: https://sinca.mma.gob.cl/ (aviso de datos preliminares y pie «Todos los derechos reservados»).
- Open-Meteo: https://open-meteo.com/en/terms, https://open-meteo.com/en/docs/historical-weather-api y
  https://open-meteo.com/en/docs/air-quality-api.
- OpenStreetMap: https://www.openstreetmap.org/copyright y https://operations.osmfoundation.org/policies/tiles/.
