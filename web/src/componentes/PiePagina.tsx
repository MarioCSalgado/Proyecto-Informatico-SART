// Pie del diseño de Figma. «SART informa, no decide»: el aviso del criterio clínico va en todas las pantallas.
// La marca de entorno de demostración solo aparece en desarrollo, para no presentar como oficiales datos de prueba.
export function AvisoEntorno() {
  if (!import.meta.env.DEV) return null
  return <span>Entorno de demostración · Datos no oficiales</span>
}

export function PiePagina() {
  return (
    <footer className="pie">
      <p className="pie__aviso">Herramienta de apoyo a la decisión; no reemplaza el criterio clínico</p>
      <p className="pie__datos">
        SART · Gran Concepción{import.meta.env.DEV && ' · '}<AvisoEntorno />
      </p>
      {/* Atribuciones que exigen las licencias de cada fuente: docs/licencias_fuentes.md */}
      <p className="pie__datos">
        Fuentes: DEIS-MINSAL (CC BY-NC), establecimientos MINSAL (CC0), SINCA-MMA (datos preliminares; de respaldo, vía el World Air Quality Index Project),
        Open-Meteo con datos de Copernicus (CC BY 4.0) y OpenStreetMap (ODbL) · uso no comercial
      </p>
    </footer>
  )
}
