import { useState } from 'react'
import type { FormEvent } from 'react'
import { Navigate, useLocation, useNavigate } from 'react-router-dom'

import { Alert } from '../components/Alert'
import { GoogleButton } from '../components/GoogleButton'
import { useSesion } from '../auth/Sesion'
import { NOMBRE_APP } from '../lib/menus'

export function EntrarPage() {
  const { usuario, entrar, entrarConGoogle } = useSesion()
  const navegar = useNavigate()
  const desde = (useLocation().state as { desde?: string } | null)?.desde ?? '/'
  const [nombre, setNombre] = useState('')
  const [clave, setClave] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [enviando, setEnviando] = useState(false)

  if (usuario) return <Navigate to={desde} replace />

  async function intentar(accion: () => Promise<void>) {
    setError(null)
    setEnviando(true)
    try {
      await accion()
      navegar(desde, { replace: true })
    } catch (e) {
      setError(e instanceof Error ? e.message : 'No se pudo entrar.')
    } finally {
      setEnviando(false)
    }
  }

  return (
    <div className="login">
      <form
        className="card login__caja"
        onSubmit={(e: FormEvent) => {
          e.preventDefault()
          void intentar(() => entrar(nombre.trim(), clave))
        }}
      >
        <h1>{NOMBRE_APP}</h1>
        {error && <Alert tipo="error">{error}</Alert>}
        <label className="field">
          <span>Usuario o correo</span>
          <input value={nombre} autoComplete="username" autoFocus onChange={(e) => setNombre(e.target.value)} />
        </label>
        <label className="field">
          <span>Contraseña</span>
          <input type="password" value={clave} autoComplete="current-password" onChange={(e) => setClave(e.target.value)} />
        </label>
        <button type="submit" className="btn btn--primary" disabled={enviando || !nombre.trim() || !clave}>
          {enviando ? 'Entrando…' : 'Entrar'}
        </button>
        <GoogleButton onCredential={(c) => void intentar(() => entrarConGoogle(c))} />
      </form>
    </div>
  )
}
