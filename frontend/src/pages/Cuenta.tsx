import { useState } from 'react'
import type { FormEvent } from 'react'

import * as Api from '../api'
import { useSesion } from '../auth/Sesion'
import { AiKeysPanel } from '../components/AiKeysPanel'
import { Alert } from '../components/Alert'

export function CuentaPage() {
  const { usuario, refrescar } = useSesion()
  const [correo, setCorreo] = useState(usuario?.email ?? '')
  const [actual, setActual] = useState('')
  const [nueva, setNueva] = useState('')
  const [repetida, setRepetida] = useState('')
  const [aviso, setAviso] = useState<{ tipo: 'ok' | 'error'; texto: string } | null>(null)

  async function hacer(accion: () => Promise<void>, ok: string) {
    setAviso(null)
    try {
      await accion()
      setAviso({ tipo: 'ok', texto: ok })
    } catch (e) {
      setAviso({ tipo: 'error', texto: e instanceof Error ? e.message : 'No se pudo guardar.' })
    }
  }

  return (
    <div className="stack">
      <h1>Mi cuenta</h1>
      {aviso && <Alert tipo={aviso.tipo}>{aviso.texto}</Alert>}

      <form
        className="card stack"
        onSubmit={(e: FormEvent) => {
          e.preventDefault()
          void hacer(async () => {
            await Api.cambiarCorreo(correo.trim() || null)
            await refrescar()
          }, 'Correo guardado.')
        }}
      >
        <h2>Correo</h2>
        <p className="muted">Sirve para entrar con él y con Google. Déjalo vacío para quitarlo.</p>
        <label className="field">
          <span>Correo electrónico</span>
          <input type="email" value={correo} onChange={(e) => setCorreo(e.target.value)} />
        </label>
        <div>
          <button type="submit" className="btn btn--primary">Guardar correo</button>
        </div>
      </form>

      <form
        className="card stack"
        onSubmit={(e: FormEvent) => {
          e.preventDefault()
          if (nueva !== repetida) {
            setAviso({ tipo: 'error', texto: 'La nueva contraseña y su repetición no coinciden.' })
            return
          }
          void hacer(async () => {
            await Api.cambiarContrasena(actual, nueva)
            setActual('')
            setNueva('')
            setRepetida('')
          }, 'Contraseña cambiada. Las demás sesiones se han cerrado.')
        }}
      >
        <h2>Cambiar la contraseña</h2>
        <label className="field">
          <span>Contraseña actual</span>
          <input type="password" value={actual} autoComplete="current-password" onChange={(e) => setActual(e.target.value)} />
        </label>
        <label className="field">
          <span>Nueva contraseña (10 caracteres como mínimo)</span>
          <input type="password" value={nueva} autoComplete="new-password" onChange={(e) => setNueva(e.target.value)} />
        </label>
        <label className="field">
          <span>Repite la nueva</span>
          <input type="password" value={repetida} autoComplete="new-password" onChange={(e) => setRepetida(e.target.value)} />
        </label>
        <div>
          <button type="submit" className="btn btn--primary" disabled={!actual || !nueva}>Cambiar contraseña</button>
        </div>
      </form>

      <AiKeysPanel />
    </div>
  )
}
