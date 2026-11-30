#!/usr/bin/env node
/**
 * Arnés local de carga para TC-08 (RF-7, RNF-R-1 y RNF-R-2).
 * No admite destinos fuera del equipo local ni imprime cookies o parámetros de URL.
 */

import { setTimeout as esperar } from 'node:timers/promises'
import { readFile } from 'node:fs/promises'
import { resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { performance } from 'node:perf_hooks'

const USUARIOS_VIRTUALES = 70
const INTERVALO_USUARIO_MS = 6_500
const ESPACIADO_INICIAL_MS = 100
const DURACION_TC08_SEGUNDOS = 300
const UMBRAL_P95_MS = 2_000
const UMBRAL_SOLICITUDES_SEGUNDO = 10
const TIEMPO_LIMITE_SOLICITUD_MS = 10_000

export function validarDestinoLocal(valor) {
  let url
  try {
    url = new URL(valor)
  } catch {
    throw new Error('SART_URL_OBJETIVO debe ser una URL válida.')
  }

  if (!['http:', 'https:'].includes(url.protocol)) {
    throw new Error('SART_URL_OBJETIVO debe usar HTTP o HTTPS.')
  }
  if (url.hostname !== '127.0.0.1' && url.hostname !== '[::1]') {
    throw new Error('Por seguridad, la prueba solo admite destinos locales (127.0.0.1 o [::1]).')
  }
  if (url.username || url.password) {
    throw new Error('No incluyas credenciales en la URL objetivo.')
  }
  return url
}

export function validarObjetivos(valores) {
  if (!Array.isArray(valores) || valores.length === 0) {
    throw new Error('Configura al menos un endpoint objetivo para TC-08.')
  }
  if (valores.length > USUARIOS_VIRTUALES || valores.some((valor) => typeof valor !== 'string')) {
    throw new Error(`Configura entre 1 y ${USUARIOS_VIRTUALES} endpoints locales válidos.`)
  }
  return valores.map(validarDestinoLocal)
}

export function validarEscenario(valor) {
  if (valor !== 'api' && valor !== 'vista-red') {
    throw new Error('SART_ESCENARIO debe ser "api" o "vista-red".')
  }
  return valor
}

export function validarFlujoVistaRed(valores) {
  const objetivos = validarObjetivos(valores)
  const rutasEsperadas = ['/red', '/api/auth/yo', '/api/referencias', '/api/centros/estado']
  if (
    objetivos.length !== rutasEsperadas.length ||
    objetivos.some((objetivo, indice) => objetivo.pathname !== rutasEsperadas[indice])
  ) {
    throw new Error('El escenario vista-red debe incluir /red y sus tres solicitudes API en orden.')
  }
  if (new Set(objetivos.map((objetivo) => objetivo.origin)).size !== 1) {
    throw new Error('El escenario vista-red debe usar un solo origen local para mantener la sesión.')
  }
  return objetivos
}

export function objetivosDelUsuario(objetivos, indice, escenario) {
  return escenario === 'vista-red' ? objetivos : [objetivos[indice % objetivos.length]]
}

export function percentil95(valores) {
  if (valores.length === 0) return null
  const ordenados = [...valores].sort((a, b) => a - b)
  return ordenados[Math.ceil(ordenados.length * 0.95) - 1]
}

export function resumenEndpoint(resultados, duracion) {
  return {
    p95: percentil95(resultados.latencias),
    exitosas: resultados.exitosas,
    fallidas: resultados.fallidas,
    solicitudesPorSegundo: resultados.exitosas / duracion,
  }
}

export function programarProximaSolicitud(proximaSolicitud, ahora, escenario, cantidadObjetivos) {
  const intervaloUsuario = INTERVALO_USUARIO_MS * (escenario === 'vista-red' ? cantidadObjetivos : 1)
  return proximaSolicitud < ahora ? ahora + intervaloUsuario : proximaSolicitud
}

export function validarCookies(cookies) {
  if (cookies.length !== USUARIOS_VIRTUALES) {
    throw new Error(`Se requieren ${USUARIOS_VIRTUALES} cookies de sesión para simular usuarios distintos.`)
  }
  if (cookies.some((cookie) => !/^sart_sesion=[A-Za-z0-9._~-]+$/.test(cookie))) {
    throw new Error('Cada entrada debe ser una cookie sart_sesion válida, sin otros atributos.')
  }
  if (new Set(cookies).size !== USUARIOS_VIRTUALES) {
    throw new Error('Las 70 cookies deben corresponder a sesiones distintas.')
  }
  return cookies
}

async function configuracion() {
  const escenario = validarEscenario(process.env.SART_ESCENARIO ?? 'api')
  const urlObjetivos = process.env.SART_URLS_OBJETIVO ?? ''
  const urlObjetivo = process.env.SART_URL_OBJETIVO ?? ''
  if (urlObjetivos && urlObjetivo) {
    throw new Error('Usa SART_URLS_OBJETIVO o SART_URL_OBJETIVO, pero no ambos.')
  }
  let objetivos
  if (urlObjetivos) {
    let valores
    try {
      valores = JSON.parse(urlObjetivos)
    } catch {
      throw new Error('SART_URLS_OBJETIVO debe ser un arreglo JSON de URLs.')
    }
    objetivos = escenario === 'vista-red' ? validarFlujoVistaRed(valores) : validarObjetivos(valores)
  } else {
    const valores = [validarDestinoLocal(urlObjetivo)]
    objetivos = escenario === 'vista-red' ? validarFlujoVistaRed(valores) : valores
  }

  const duracion = Number(process.env.SART_DURACION_SEGUNDOS ?? DURACION_TC08_SEGUNDOS)
  if (!Number.isInteger(duracion) || duracion < 1 || duracion > DURACION_TC08_SEGUNDOS) {
    throw new Error(`SART_DURACION_SEGUNDOS debe ser un entero entre 1 y ${DURACION_TC08_SEGUNDOS}.`)
  }

  const archivoCookies = process.env.SART_COOKIES_ARCHIVO
  const cookie = process.env.SART_COOKIE ?? ''
  if (archivoCookies && cookie) {
    throw new Error('Usa SART_COOKIES_ARCHIVO o SART_COOKIE, pero no ambos.')
  }
  if (/[\r\n]/.test(cookie)) {
    throw new Error('SART_COOKIE no puede contener saltos de línea.')
  }

  if (archivoCookies) {
    const contenido = await readFile(resolve(archivoCookies), 'utf8')
    const cookies = contenido.split(/\r?\n/).map((linea) => linea.trim()).filter(Boolean)
    return { objetivos, duracion, cookies: validarCookies(cookies), sesionesUnicas: true, escenario }
  }
  if (cookie && !/^sart_sesion=[A-Za-z0-9._~-]+$/.test(cookie)) {
    throw new Error('SART_COOKIE debe contener solo la cookie sart_sesion.')
  }
  return {
    objetivos,
    duracion,
    cookies: Array(USUARIOS_VIRTUALES).fill(cookie),
    sesionesUnicas: false,
    escenario,
  }
}

function identificarObjetivo(objetivo) {
  return `${objetivo.origin}${objetivo.pathname}`
}

async function cargarUsuario(objetivos, cookie, indice, inicio, fin, resultados, escenario) {
  const objetivosUsuario = objetivosDelUsuario(objetivos, indice, escenario)
  // El flujo hace cuatro solicitudes; conservar el ritmo agregado de la línea base evita cuadruplicar la carga.
  const factorRitmo = escenario === 'vista-red' ? objetivosUsuario.length : 1
  const intervaloUsuario = INTERVALO_USUARIO_MS * factorRitmo
  const inicioUsuario = inicio + indice * ESPACIADO_INICIAL_MS * factorRitmo
  if (inicioUsuario >= fin) return
  await esperar(Math.max(0, inicioUsuario - performance.now()))

  let proximaSolicitud = inicioUsuario
  while (performance.now() < fin) {
    const inicioFlujo = performance.now()
    let flujoExitoso = true
    for (const objetivo of objetivosUsuario) {
      const estadisticasObjetivo = resultados.porObjetivo.get(identificarObjetivo(objetivo))
      const partida = performance.now()
      const opciones = { signal: AbortSignal.timeout(TIEMPO_LIMITE_SOLICITUD_MS) }
      if (cookie) opciones.headers = { Cookie: cookie }

      try {
        const respuesta = await fetch(objetivo, opciones)
        await respuesta.arrayBuffer()
        const latencia = performance.now() - partida
        if (escenario === 'vista-red' || performance.now() <= fin) {
          resultados.latencias.push(latencia)
          estadisticasObjetivo.latencias.push(latencia)
          if (respuesta.ok) {
            resultados.exitosas += 1
            estadisticasObjetivo.exitosas += 1
          } else {
            flujoExitoso = false
            resultados.fallidas += 1
            estadisticasObjetivo.fallidas += 1
            resultados.errores.push(`HTTP ${respuesta.status}`)
          }
        }
      } catch (error) {
        flujoExitoso = false
        if (escenario === 'vista-red' || performance.now() <= fin) {
          const latencia = performance.now() - partida
          resultados.latencias.push(latencia)
          estadisticasObjetivo.latencias.push(latencia)
          resultados.fallidas += 1
          estadisticasObjetivo.fallidas += 1
          resultados.errores.push(error instanceof Error ? error.name : 'Error')
        }
      }
    }
    if (escenario === 'vista-red' && inicioFlujo < fin) {
      resultados.latenciasFlujo.push(performance.now() - inicioFlujo)
      if (flujoExitoso) resultados.aperturasExitosas += 1
      else resultados.aperturasFallidas += 1
    }

    proximaSolicitud += intervaloUsuario
    const ahora = performance.now()
    proximaSolicitud = programarProximaSolicitud(proximaSolicitud, ahora, escenario, objetivosUsuario.length)
    const tiempoHastaProxima = proximaSolicitud - performance.now()
    const tiempoRestante = fin - performance.now()
    if (tiempoRestante > 0) await esperar(Math.min(tiempoHastaProxima, tiempoRestante))
  }
}

export async function ejecutarCarga({ objetivos, cookies, sesionesUnicas, duracion, escenario = 'api' }) {
  const inicio = performance.now()
  const fin = inicio + duracion * 1_000
  const resultados = {
    latencias: [],
    latenciasFlujo: [],
    aperturasExitosas: 0,
    aperturasFallidas: 0,
    exitosas: 0,
    fallidas: 0,
    errores: [],
    porObjetivo: new Map(
      objetivos.map((objetivo) => [
        identificarObjetivo(objetivo),
        { latencias: [], exitosas: 0, fallidas: 0 },
      ]),
    ),
  }

  await Promise.all(
    Array.from({ length: USUARIOS_VIRTUALES }, (_, indice) =>
      cargarUsuario(objetivos, cookies[indice], indice, inicio, fin, resultados, escenario),
    ),
  )

  const p95 = percentil95(resultados.latencias)
  const p95Flujo = percentil95(resultados.latenciasFlujo)
  const porObjetivo = Object.fromEntries(
    [...resultados.porObjetivo].map(([objetivo, estadisticas]) => [
      objetivo,
      resumenEndpoint(estadisticas, duracion),
    ]),
  )
  const solicitudesPorSegundo = resultados.exitosas / duracion
  const cumpleMetricas =
    resultados.fallidas === 0 &&
    p95 !== null &&
    p95 <= UMBRAL_P95_MS &&
    solicitudesPorSegundo >= UMBRAL_SOLICITUDES_SEGUNDO &&
    (escenario !== 'vista-red' ||
      (p95Flujo !== null && p95Flujo <= UMBRAL_P95_MS && resultados.aperturasFallidas === 0)) &&
    Object.values(porObjetivo).every((resumen) => resumen.p95 !== null && resumen.p95 <= UMBRAL_P95_MS)
  const corridaCompleta = duracion === DURACION_TC08_SEGUNDOS

  console.log(`Escenario: ${escenario === 'vista-red' ? 'apertura de la vista de red' : 'carga de endpoints API'}`)
  console.log(`Destinos locales: ${objetivos.map((objetivo) => objetivo.origin).join(', ')}`)
  console.log(`Duración: ${duracion} s${corridaCompleta ? '' : ' (preliminar)'}`)
  console.log(`Usuarios virtuales: ${USUARIOS_VIRTUALES}`)
  const autenticacion = sesionesUnicas
    ? '70 sesiones únicas'
    : cookies[0] ? 'sesión compartida entre usuarios virtuales' : 'sin cookie configurada'
  console.log(`Autenticación: ${autenticacion}`)
  console.log(`Solicitudes exitosas: ${resultados.exitosas}`)
  console.log(`Solicitudes fallidas: ${resultados.fallidas}`)
  for (const [objetivo, resumen] of Object.entries(porObjetivo)) {
    console.log(
      `${objetivo}: ${resumen.exitosas} exitosas, ${resumen.fallidas} fallidas, ` +
        `${resumen.solicitudesPorSegundo.toFixed(2)} solicitudes/s, ` +
        `p95 ${resumen.p95 === null ? 'sin datos' : `${resumen.p95.toFixed(0)} ms`}`,
    )
  }
  if (resultados.errores.length > 0) {
    const resumenErrores = Object.groupBy(resultados.errores, (error) => error)
    const errores = Object.entries(resumenErrores)
      .map(([error, ocurrencias]) => `${error} (${ocurrencias.length})`)
      .join(', ')
    console.log(`Errores: ${errores}`)
  }
  console.log(`Solicitudes exitosas por segundo: ${solicitudesPorSegundo.toFixed(2)} (mínimo ${UMBRAL_SOLICITUDES_SEGUNDO})`)
  console.log(`Latencia p95: ${p95 === null ? 'sin datos' : `${p95.toFixed(0)} ms`} (máximo ${UMBRAL_P95_MS} ms)`)
  if (escenario === 'vista-red') {
    console.log(
      `Aperturas de vista: ${resultados.aperturasExitosas} exitosas, ${resultados.aperturasFallidas} fallidas`,
    )
    console.log(
      `p95 de apertura (incluye fallidas): ${p95Flujo === null ? 'sin datos' : `${p95Flujo.toFixed(0)} ms`} ` +
        `(máximo ${UMBRAL_P95_MS} ms)`,
    )
  }

  if (cumpleMetricas && corridaCompleta) {
    console.log(
      `Resultado: ${escenario === 'vista-red' ? 'flujo de la vista de red' : 'carga de endpoints'} ` +
        'cumple las métricas de TC-08',
    )
  } else if (cumpleMetricas) {
    console.log('Resultado: línea base preliminar; la ejecución de 5 minutos aún está pendiente.')
  } else {
    console.log('Resultado: no cumple las métricas de rendimiento de TC-08.')
  }

  return {
    escenario,
    cumpleMetricas,
    corridaCompleta,
    ...resultados,
    porObjetivo,
    p95,
    p95Flujo,
    solicitudesPorSegundo,
  }
}

async function principal() {
  try {
    const resultado = await ejecutarCarga(await configuracion())
    if (!resultado.cumpleMetricas) process.exitCode = 1
  } catch (error) {
    console.error(`No se pudo ejecutar la prueba TC-08: ${error.message}`)
    process.exitCode = 1
  }
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  await principal()
}
