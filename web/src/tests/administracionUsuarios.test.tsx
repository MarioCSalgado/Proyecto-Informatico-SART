import { cleanup, render, screen, within } from '@testing-library/react'
import { userEvent } from '@testing-library/user-event'
import { MemoryRouter } from 'react-router'
import { afterEach, describe, expect, it, vi } from 'vitest'
import App from '../App.tsx'
import { ProveedorSesion } from '../contexto/sesion.tsx'
import clienteApi from '../servicios/clienteApi.ts'

// RF-9 y RF-16 en la pantalla (TC-16): pestaña «Usuarios» de Administración conectada a la API.
const ACTIVA = { estado: 'activa', suspendida_en: null }
const CUENTAS = [
  {
    id: 1, nombre: 'Admin Demo', correo: 'admin@demo.sart', rol: 'administrador', mfa_activo: true, centros: [],
    ...ACTIVA,
  },
  {
    id: 2, nombre: 'Ana Pérez', correo: 'ana@demo.sart', rol: 'jefatura', mfa_activo: false,
    centros: [{ codigo_deis: 100001, nombre: 'SAR Uno' }], ...ACTIVA,
  },
]
// RF-9 (pendientes #67): una cuenta suspendida conserva sus datos y muestra la fecha de la suspensión
const SUSPENDIDA = {
  id: 3, nombre: 'Luis Soto', correo: 'luis@demo.sart', rol: 'subdirector', mfa_activo: false, centros: [],
  estado: 'suspendida', suspendida_en: '2026-12-06T15:00:00Z',
}
const AVISO = { centros_sin_jefatura: [{ codigo_deis: 100001, nombre: 'SAR Uno' }], sin_subdirector: false }
const REFERENCIAS = { mp25_niveles: [], comunas: [], finalidad_version: '2026-1', finalidad_texto: 'Texto de §5.3' }
const CENTROS = [100001, 100002].map((codigo, i) => ({
  centro: { codigo_deis: codigo, nombre: `SAR ${['Uno', 'Dos'][i]}` }, mp25: {}, ultimas_semanas: [],
}))

function abrir(cuentas: object[] = CUENTAS, aviso: object = AVISO) {
  vi.spyOn(clienteApi, 'get').mockImplementation(async (url: string) => {
    if (url === 'administracion/usuarios') return { data: cuentas }
    if (url.endsWith('/aviso-suspension')) return { data: aviso }
    if (url === 'referencias') return { data: REFERENCIAS }
    if (url === 'centros/estado') return { data: CENTROS }
    return { data: { usuario: { id: 1, nombre: 'Admin Demo', rol: 'Administrador' } } }
  })
  return render(
    <MemoryRouter initialEntries={['/administracion']}>
      <ProveedorSesion><App /></ProveedorSesion>
    </MemoryRouter>,
  )
}

describe('Administración · Usuarios (RF-9, RF-16)', () => {
  afterEach(() => {
    cleanup()
    vi.restoreAllMocks()
  })

  it('lista las cuentas con su rol y sus centros; el administrador no puede darse de baja', async () => {
    abrir()
    const tabla = await screen.findByRole('table', { name: /Usuarios y permisos/ })

    const filas = within(tabla).getAllByRole('row').slice(1)
    expect(filas[0]).toHaveTextContent('Toda la red')
    expect(filas[1]).toHaveTextContent('SAR Uno')
    expect(screen.queryByRole('button', { name: 'Dar de baja a Admin Demo' })).not.toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Dar de baja a Ana Pérez' })).toBeInTheDocument()
  })

  it('TC-16: sin marcar la aceptación de la finalidad no se puede crear la cuenta', async () => {
    const usuario = userEvent.setup()
    const post = vi.spyOn(clienteApi, 'post').mockResolvedValue({ data: CUENTAS[1] })
    abrir()
    await usuario.click(await screen.findByRole('button', { name: /Crear usuario/ }))
    const dialogo = await screen.findByRole('dialog', { name: 'Crear usuario' })
    await within(dialogo).findByText('Texto de §5.3')

    await usuario.type(within(dialogo).getByLabelText('Nombre'), 'Luis Soto')
    await usuario.type(within(dialogo).getByLabelText('Correo institucional'), 'luis@demo.sart')
    await usuario.type(within(dialogo).getByLabelText('Contraseña inicial'), 'una clave larga y segura')
    await usuario.click(within(dialogo).getByLabelText(/SAR Dos/))
    const crear = within(dialogo).getByRole('button', { name: 'Crear cuenta' })
    expect(crear).toBeDisabled()

    await usuario.click(within(dialogo).getByLabelText('El funcionario leyó y aceptó este texto'))
    await usuario.click(crear)

    expect(post).toHaveBeenCalledWith('administracion/usuarios', {
      nombre: 'Luis Soto', correo: 'luis@demo.sart', rol: 'jefatura', contrasena: 'una clave larga y segura',
      acepta_finalidad: true, version_texto: '2026-1', centros: [100002],
    })
  })

  it('cambia los centros de una jefatura y la da de baja tras confirmar', async () => {
    const usuario = userEvent.setup()
    const put = vi.spyOn(clienteApi, 'put').mockResolvedValue({ data: CUENTAS[1] })
    const borrar = vi.spyOn(clienteApi, 'delete').mockResolvedValue({ data: null })
    vi.spyOn(window, 'confirm').mockReturnValue(true)
    abrir()

    await usuario.click(await screen.findByRole('button', { name: 'Centros de Ana Pérez' }))
    const dialogo = await screen.findByRole('dialog', { name: 'Centros de Ana Pérez' })
    await usuario.click(within(dialogo).getByLabelText(/SAR Dos/))
    await usuario.click(within(dialogo).getByRole('button', { name: 'Guardar centros' }))
    expect(put).toHaveBeenCalledWith('administracion/usuarios/2/centros', { centros: [100001, 100002] })

    await usuario.click(screen.getByRole('button', { name: 'Dar de baja a Ana Pérez' }))
    expect(borrar).toHaveBeenCalledWith('administracion/usuarios/2')
  })

  it('RF-9: muestra el estado de cada cuenta con texto y la fecha de la suspensión', async () => {
    abrir([...CUENTAS, SUSPENDIDA])
    const tabla = await screen.findByRole('table', { name: /Usuarios y permisos/ })

    const filas = within(tabla).getAllByRole('row').slice(1)
    expect(filas[1]).toHaveTextContent('Activa')
    expect(filas[2]).toHaveTextContent('Suspendida')
    expect(filas[2]).toHaveTextContent('desde 06-12-2026')
    // el administrador no se suspende a sí mismo; la suspendida se reactiva, no se vuelve a suspender
    expect(screen.queryByRole('button', { name: 'Suspender a Admin Demo' })).not.toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Suspender a Ana Pérez' })).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Suspender a Luis Soto' })).not.toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Reactivar a Luis Soto' })).toBeInTheDocument()
  })

  it('RF-9: avisa qué centros quedan sin jefatura activa antes de suspender (pendientes #70)', async () => {
    const usuario = userEvent.setup()
    const post = vi.spyOn(clienteApi, 'post').mockResolvedValue({ data: { ...CUENTAS[1], estado: 'suspendida' } })
    abrir()

    await usuario.click(await screen.findByRole('button', { name: 'Suspender a Ana Pérez' }))
    const dialogo = await screen.findByRole('dialog', { name: 'Suspender a Ana Pérez' })
    expect(await within(dialogo).findByText('SAR Uno')).toBeInTheDocument()
    expect(dialogo).toHaveTextContent('Centros que quedarán sin jefatura activa')

    await usuario.click(within(dialogo).getByRole('button', { name: 'Suspender cuenta' }))
    expect(post).toHaveBeenCalledWith('administracion/usuarios/2/suspension')
  })

  it('RF-9: avisa al suspender al único Subdirector activo', async () => {
    const usuario = userEvent.setup()
    const subdirector = { ...SUSPENDIDA, ...ACTIVA, nombre: 'Rosa Díaz' }
    abrir([...CUENTAS, subdirector], { centros_sin_jefatura: [], sin_subdirector: true })

    await usuario.click(await screen.findByRole('button', { name: 'Suspender a Rosa Díaz' }))
    const dialogo = await screen.findByRole('dialog', { name: 'Suspender a Rosa Díaz' })

    expect(await within(dialogo).findByText(/único Subdirector activo/)).toBeInTheDocument()
    expect(within(dialogo).queryByText('Centros que quedarán sin jefatura activa')).not.toBeInTheDocument()
  })

  it('RF-9: reactiva una cuenta suspendida tras confirmar en el diálogo', async () => {
    const usuario = userEvent.setup()
    const borrar = vi.spyOn(clienteApi, 'delete').mockResolvedValue({ data: { ...SUSPENDIDA, ...ACTIVA } })
    const confirmar = vi.spyOn(window, 'confirm')
    abrir([...CUENTAS, SUSPENDIDA])

    await usuario.click(await screen.findByRole('button', { name: 'Reactivar a Luis Soto' }))
    const dialogo = await screen.findByRole('dialog', { name: 'Reactivar a Luis Soto' })
    expect(dialogo).toHaveTextContent('Las alertas emitidas mientras estuvo suspendida no se le envían')
    expect(borrar).not.toHaveBeenCalled()

    await usuario.click(within(dialogo).getByRole('button', { name: 'Reactivar cuenta' }))
    expect(borrar).toHaveBeenCalledWith('administracion/usuarios/3/suspension')
    expect(confirmar).not.toHaveBeenCalled()  // diálogo propio, no el del navegador
  })
})
