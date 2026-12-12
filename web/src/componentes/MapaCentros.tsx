import { useEffect, useMemo, useState } from 'react'
import { divIcon } from 'leaflet'
import { MapContainer, Marker, Popup, TileLayer, useMap, useMapEvents } from 'react-leaflet'
import { Link } from 'react-router'
import type { EstadoCentro, NivelAlerta } from '../tipos/index.ts'
import 'leaflet/dist/leaflet.css'

type Posicion = [number, number]

// RNF-U-1: el nivel va en la forma del punto (círculo con visto, círculo con «!», triángulo con «!»), como
// IconoNivel, y no en rótulos de texto: con 33 centros los rótulos se tapaban entre sí en Concepción.
const NIVELES: Record<NivelAlerta, { etiqueta: string; simbolo: string }> = {
  normal: { etiqueta: 'Normal', simbolo: '✓' },
  atencion: { etiqueta: 'Atención', simbolo: '!' },
  alerta: { etiqueta: 'Alerta', simbolo: '!' },
}

const SIN_NIVEL = { etiqueta: 'Sin nivel', simbolo: '?' }

// Diámetro del punto en píxeles: dos centros más cerca que esto se tapan al zoom actual
const SOLAPE_PX = 22

const ICONOS = Object.fromEntries(
  (['normal', 'atencion', 'alerta', 'sin-nivel'] as const).map((clave) => [
    clave,
    divIcon({
      className: `mapa-centros__punto mapa-centros__punto--${clave}`,
      html: `<span aria-hidden="true">${clave === 'sin-nivel' ? SIN_NIVEL.simbolo : NIVELES[clave].simbolo}</span>`,
      iconSize: [22, 22],
      popupAnchor: [0, -11],
    }),
  ]),
)

function ajustarVista(posiciones: Posicion[]) {
  const latitudes = posiciones.map(([latitud]) => latitud)
  const longitudes = posiciones.map(([, longitud]) => longitud)
  const suroeste: Posicion = [Math.min(...latitudes), Math.min(...longitudes)]
  const noreste: Posicion = [Math.max(...latitudes), Math.max(...longitudes)]
  return [suroeste, noreste] as const
}

function AjustarVista({ posiciones }: { posiciones: Posicion[] }) {
  const mapa = useMap()

  useEffect(() => {
    const [suroeste, noreste] = ajustarVista(posiciones)
    if (
      posiciones.length === 1 ||
      (suroeste[0] === noreste[0] && suroeste[1] === noreste[1])
    ) {
      mapa.setView(posiciones[0]!, 13)
    } else {
      mapa.fitBounds([suroeste, noreste], { padding: [28, 28], maxZoom: 12 })
    }
  }, [mapa, posiciones])

  return null
}

type CentroConPosicion = EstadoCentro & {
  centro: EstadoCentro['centro'] & { latitud: number; longitud: number }
}

// Donde los puntos se tapan (Concepción), un clic no sabe a cuál apunta: la ficha lista todos los de ese lugar.
function Marcadores({ centros }: { centros: CentroConPosicion[] }) {
  const mapa = useMap()
  const [zoom, setZoom] = useState(() => mapa.getZoom())
  useMapEvents({ zoomend: () => setZoom(mapa.getZoom()) })
  const vecinos = useMemo(() => {
    const puntos = centros.map(({ centro }) => mapa.project([centro.latitud, centro.longitud], zoom))
    return puntos.map((punto) => centros.filter((_, j) => punto.distanceTo(puntos[j]!) < SOLAPE_PX))
  }, [centros, mapa, zoom])

  return centros.map((estado, i) => {
    const nivel = estado.pronostico?.nivel
    const estilo = nivel ? NIVELES[nivel] : SIN_NIVEL
    const juntos = vecinos[i]!

    return (
      <Marker
        key={estado.centro.codigo_deis}
        position={[estado.centro.latitud, estado.centro.longitud]}
        icon={ICONOS[nivel ?? 'sin-nivel']!}
        // donde los puntos se juntan (Concepción), la Alerta y la Atención quedan encima de los Normal
        zIndexOffset={nivel === 'alerta' ? 2000 : nivel === 'atencion' ? 1000 : 0}
        title={`${estado.centro.nombre}: ${estilo.etiqueta}`}
      >
        <Popup>
          {juntos.length > 1 ? (
            <>
              <strong>{juntos.length} centros en este lugar</strong>
              <ul className="mapa-centros__grupo">
                {juntos.map(({ centro, pronostico }) => (
                  <li key={centro.codigo_deis}>
                    <Link to={`/red/${centro.codigo_deis}`}>{centro.nombre}</Link>
                    {' · '}{(pronostico?.nivel ? NIVELES[pronostico.nivel] : SIN_NIVEL).etiqueta}
                  </li>
                ))}
              </ul>
              <p>Acerca el mapa para separarlos.</p>
            </>
          ) : (
            <>
              <strong>{estado.centro.nombre}</strong>
              <p>{estado.centro.comuna} · {estado.centro.tipo}</p>
              <p>Nivel: {estilo.etiqueta}</p>
              <p>Estación asignada: {estado.centro.estacion_asignada}</p>
              {/* RF-7 paso 3: el mapa solo se ve en /red (administrador y subdirector), igual que el detalle */}
              <Link to={`/red/${estado.centro.codigo_deis}`}>Ver detalle del centro</Link>
            </>
          )}
        </Popup>
      </Marker>
    )
  })
}

function esPosicionValida(estado: EstadoCentro): estado is CentroConPosicion {
  const { latitud, longitud } = estado.centro
  return latitud !== null && longitud !== null &&
    Number.isFinite(latitud) && Number.isFinite(longitud) &&
    Math.abs(latitud) <= 90 && Math.abs(longitud) <= 180
}

export function MapaCentros({ centros }: { centros: EstadoCentro[] }) {
  const centrosConPosicion = useMemo(() => centros.filter(esPosicionValida), [centros])
  const posiciones = useMemo(
    () => centrosConPosicion.map(({ centro }) => [centro.latitud, centro.longitud] as Posicion),
    [centrosConPosicion],
  )

  if (centros.length === 0) {
    return <p className="mapa-centros__vacio">No hay centros para mostrar en el mapa con esos filtros.</p>
  }

  if (centrosConPosicion.length === 0) {
    return <p className="mapa-centros__vacio" role="status">No hay centros con coordenadas válidas para mostrar.</p>
  }

  const centroInicial: Posicion = [
    posiciones.reduce((suma, [latitud]) => suma + latitud, 0) / posiciones.length,
    posiciones.reduce((suma, [, longitud]) => suma + longitud, 0) / posiciones.length,
  ]

  return (
    <div className="mapa-centros">
      <div className="mapa-centros__marco">
        <MapContainer
          center={centroInicial}
          zoom={11}
          scrollWheelZoom={false}
          className="mapa-centros__lienzo"
        >
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
            url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
          />
          <AjustarVista posiciones={posiciones} />
          <Marcadores centros={centrosConPosicion} />
        </MapContainer>
      </div>
      {centrosConPosicion.length < centros.length && (
        <p className="mapa-centros__aviso" role="status">
          No se muestran {centros.length - centrosConPosicion.length} centros porque no tienen coordenadas válidas.
        </p>
      )}
      <ul className="mapa-centros__leyenda" aria-label="Leyenda del mapa">
        {(Object.entries(NIVELES) as [NivelAlerta, (typeof NIVELES)[NivelAlerta]][]).map(([nivel, estilo]) => (
          <li key={nivel}>
            <span className={`mapa-centros__punto mapa-centros__punto--${nivel}`} aria-hidden="true">
              <span>{estilo.simbolo}</span>
            </span>
            {estilo.etiqueta}
          </li>
        ))}
        <li>
          <span className="mapa-centros__punto mapa-centros__punto--sin-nivel" aria-hidden="true">
            <span>{SIN_NIVEL.simbolo}</span>
          </span>
          Sin nivel
        </li>
      </ul>
      <p className="nota">
        {/* instrucción según el dispositivo: con cursor o táctil (App.scss, «hover») */}
        <span className="solo-cursor">Pasa el cursor sobre un punto para ver el centro; haz clic para ver su nivel, su estación asignada y el enlace a su detalle. </span>
        <span className="solo-tactil">Toca un punto para ver el centro, su nivel, su estación asignada y el enlace a su detalle. </span>
        Mapa base: OpenStreetMap.
      </p>
    </div>
  )
}
