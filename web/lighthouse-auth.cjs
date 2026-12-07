const fs = require('node:fs')
const path = require('node:path')

function credencialesDemo() {
  const readme = fs.readFileSync(path.resolve(__dirname, '../README.md'), 'utf8')
  const fila = readme.match(/^\s*\|\s*Subdirector\s*\|\s*`([^`]+)`\s*\|\s*`([^`]+)`\s*\|\s*$/m)
  if (!fila) {
    throw new Error('No se encontraron las credenciales locales de Subdirector en README.md.')
  }
  return { correo: fila[1], contrasena: fila[2] }
}

module.exports = async (browser, { url }) => {
  const { correo, contrasena } = credencialesDemo()
  const pagina = await browser.newPage()

  try {
    await pagina.goto(new URL('/login', url).href, { waitUntil: 'domcontentloaded' })
    await pagina.waitForSelector('#correo')
    await pagina.type('#correo', correo)
    await pagina.type('#contrasena', contrasena)
    await pagina.click('button[type="submit"]')
    await pagina.waitForFunction(
      () => window.location.pathname === '/red' || Boolean(document.querySelector('.acceso__error')),
      { timeout: 45_000 },
    )

    if ((await pagina.evaluate(() => window.location.pathname)) !== '/red') {
      throw new Error('No se pudo iniciar sesión con la cuenta demo de Subdirector.')
    }

    await pagina.waitForSelector('.tabla tbody tr', { timeout: 45_000 })
    await pagina.waitForSelector('.leaflet-container', { timeout: 45_000 })
  } finally {
    await pagina.close()
  }
}
