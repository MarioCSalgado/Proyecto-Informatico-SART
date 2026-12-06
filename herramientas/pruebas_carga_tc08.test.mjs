import assert from 'node:assert/strict'
import { createServer } from 'node:http'
import { describe, it } from 'node:test'
import {
  ejecutarCarga,
  percentil95,
  programarProximaSolicitud,
  resumenEndpoint,
  validarCookies,
  validarDestinoLocal,
  validarEscenario,
  validarFlujoVistaRed,
  validarObjetivos,
  objetivosDelUsuario,
} from './pruebas_carga_tc08.mjs'

describe('TC-08 · arnés de carga', () => {
  it('solo permite destinos de loopback para evitar cargar servicios externos', () => {
    assert.equal(validarDestinoLocal('http://127.0.0.1:8000/centros/estado').pathname, '/centros/estado')
    assert.throws(() => validarDestinoLocal('https://ejemplo.com/'), /solo admite destinos locales/)
    assert.throws(() => validarDestinoLocal('http://usuario:clave@127.0.0.1/'), /No incluyas credenciales/)
  })

  it('valida una mezcla de objetivos locales RF-7 sin aceptar destinos externos', () => {
    const objetivos = validarObjetivos([
      'http://127.0.0.1:8000/auth/yo',
      'http://127.0.0.1:8000/referencias',
      'http://127.0.0.1:8000/centros/estado',
    ])
    assert.deepEqual(
      objetivos.map((objetivo) => objetivo.pathname),
      ['/auth/yo', '/referencias', '/centros/estado'],
    )
    assert.throws(() => validarObjetivos([]), /al menos un endpoint/)
    assert.throws(
      () => validarObjetivos(['http://127.0.0.1:8000/centros/estado', 'https://ejemplo.com/']),
      /solo admite destinos locales/,
    )
  })

  it('valida el flujo local que abre /red y carga sus datos RF-7', () => {
    const rutas = ['/red', '/api/auth/yo', '/api/referencias', '/api/centros/estado']
    const flujo = validarFlujoVistaRed(rutas.map((ruta) => `http://127.0.0.1:8080${ruta}`))

    assert.deepEqual(flujo.map((objetivo) => objetivo.pathname), rutas)
    assert.deepEqual(
      objetivosDelUsuario(flujo, 0, 'vista-red').map((objetivo) => objetivo.pathname),
      rutas,
    )
    assert.deepEqual(
      objetivosDelUsuario(flujo, 1, 'api').map((objetivo) => objetivo.pathname),
      ['/api/auth/yo'],
    )
    assert.equal(validarEscenario('vista-red'), 'vista-red')
    assert.throws(() => validarEscenario('correo'), /SART_ESCENARIO/)
  })

  it('rechaza un flujo de red incompleto, fuera de orden o con varios orígenes', () => {
    const rutas = ['/red', '/api/auth/yo', '/api/referencias', '/api/centros/estado']
    assert.throws(
      () => validarFlujoVistaRed(rutas.slice(1).map((ruta) => `http://127.0.0.1:8080${ruta}`)),
      /debe incluir/,
    )
    assert.throws(
      () => validarFlujoVistaRed([
        'http://127.0.0.1:8080/red',
        'http://127.0.0.1:8080/api/auth/yo',
        'http://127.0.0.1:8080/api/centros/estado',
        'http://127.0.0.1:8080/api/referencias',
      ]),
      /debe incluir/,
    )
    assert.throws(
      () => validarFlujoVistaRed(rutas.map((ruta, indice) =>
        `http://127.0.0.1:${indice === 3 ? '8081' : '8080'}${ruta}`,
      )),
      /un solo origen/,
    )
  })

  it('cada usuario completa la secuencia /red y sus solicitudes API', async () => {
    const solicitudes = new Map()
    const servidor = createServer((peticion, respuesta) => {
      solicitudes.set(peticion.url, (solicitudes.get(peticion.url) ?? 0) + 1)
      respuesta.writeHead(200, { 'Content-Type': 'text/plain' })
      respuesta.end('ok')
    })
    await new Promise((resolver, rechazar) => {
      servidor.once('error', rechazar)
      servidor.listen(0, '127.0.0.1', resolver)
    })

    try {
      const { port } = servidor.address()
      const rutas = ['/red', '/api/auth/yo', '/api/referencias', '/api/centros/estado']
      const objetivos = validarFlujoVistaRed(rutas.map((ruta) => `http://127.0.0.1:${port}${ruta}`))
      const resultado = await ejecutarCarga({
        objetivos,
        cookies: Array(70).fill('sart_sesion=token'),
        sesionesUnicas: false,
        duracion: 1,
        escenario: 'vista-red',
      })

      assert.equal(resultado.fallidas, 0)
      assert.ok(resultado.aperturasExitosas > 0)
      assert.equal(resultado.aperturasFallidas, 0)
      assert.ok(resultado.p95Flujo !== null)
      assert.ok(rutas.every((ruta) => (solicitudes.get(ruta) ?? 0) > 0))
    } finally {
      await new Promise((resolver, rechazar) => {
        servidor.close((error) => error ? rechazar(error) : resolver())
      })
    }
  })

  it('calcula p95 con rango cercano superior y admite una muestra vacía', () => {
    assert.equal(percentil95([50, 10, 40, 20, 30]), 50)
    assert.equal(percentil95([]), null)
  })

  it('resume p95, errores y solicitudes por segundo para una ruta TC-08', () => {
    const resumen = resumenEndpoint(
      { latencias: [10, 20, 100], exitosas: 2, fallidas: 1 },
      2,
    )
    assert.deepEqual(resumen, {
      p95: 100,
      exitosas: 2,
      fallidas: 1,
      solicitudesPorSegundo: 1,
    })
  })

  it('mantiene el intervalo de cada escenario cuando un usuario se atrasa', () => {
    assert.equal(programarProximaSolicitud(10_000, 10_001, 'vista-red', 4), 36_001)
    assert.equal(programarProximaSolicitud(10_000, 10_001, 'api', 3), 16_501)
    assert.equal(programarProximaSolicitud(10_002, 10_001, 'vista-red', 4), 10_002)
  })

  it('exige 70 cookies de sesión distintas para una corrida completa', () => {
    const cookies = Array.from({ length: 70 }, (_, indice) => `sart_sesion=token-${indice}`)
    assert.equal(validarCookies(cookies).length, 70)
    assert.throws(() => validarCookies(cookies.slice(1)), /Se requieren 70 cookies/)
    assert.throws(() => validarCookies(Array(70).fill(cookies[0])), /sesiones distintas/)
  })
})
