// Rutas de la API de SART.
const RUTAS_API = {
  SALUD: "salud",
  REFERENCIAS: "referencias",  // GET: escala de MP2,5 y comunas (parametros.yaml)
  HISTORIAL_ALERTAS: "alertas/historial",
  CENTROS: {
    ESTADO: "centros/estado",  // GET: estado de los centros que el usuario puede ver (RF-7)
    DETALLE: (codigo: number) => `centros/${codigo}/estado`,  // GET: un centro (403 si es ajeno)
  },
  ADMINISTRACION: {
    USUARIOS: "administracion/usuarios",  // GET lista, POST alta (RF-9, RF-16)
    USUARIO: (id: number) => `administracion/usuarios/${id}`,  // DELETE: baja (RF-16 E2)
    CENTROS: (id: number) => `administracion/usuarios/${id}/centros`,  // PUT: centros asignados (RF-9)
    SUSPENSION: (id: number) => `administracion/usuarios/${id}/suspension`,  // POST suspende, DELETE reactiva (RF-9)
    AVISO_SUSPENSION: (id: number) => `administracion/usuarios/${id}/aviso-suspension`,  // GET (pendientes #70)
  },
  ACUSE: {
    VER: (token: string) => `acuse/${token}`,  // GET: la alerta y el estado; no registra nada (RF-15)
    CONFIRMAR: (token: string) => `acuse/${token}/confirmar`,  // POST: botón «Confirmar lectura»
  },
  AUTH: {
    SESION: "auth/sesion",          // POST: inicia sesión y pone la cookie
    CERRAR: "auth/cerrar-sesion",   // POST: borra la cookie
    YO: "auth/yo",                  // GET: usuario de la sesión actual
  },
} as const;

export default RUTAS_API;
