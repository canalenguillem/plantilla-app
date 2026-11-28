import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'

import * as Api from '../api'
import { useSesion } from '../auth/Sesion'
import { Alert } from '../components/Alert'
import type { Usuario } from '../types'

/** Solo el admin: crear usuarios, aprobar los que entran con Google por
 *  primera vez (quedan pendientes), cambiar rol y menus. */
export function UsuariosPage() {
  const { usuario: yo } = useSesion()
  const [lista, setLista] = useState<Usuario[]>([])
  const [menus, setMenus] = useState<{ clave: string; nombre: string }[]>([])
  const [error, setError] = useState<string | null>(null)
  const [nuevo, setNuevo] = useState({ username: '', password: '', email: '', role: 'user' })

  const cargar = () =>
    Promise.all([Api.usuarios(), Api.menusDisponibles()])
      .then(([u, m]) => (setLista(u), setMenus(m)))
      .catch((e) => setError(e instanceof Error ? e.message : 'No se pudo cargar.'))

  useEffect(() => {
    void cargar()
  }, [])

  async function cambiar(id: number, cambios: Parameters<typeof Api.cambiarUsuario>[1]) {
    setError(null)
    try {
      const actualizado = await Api.cambiarUsuario(id, cambios)
      setLista((l) => l.map((u) => (u.id === id ? actualizado : u)))
    } catch (e) {
      setError(e instanceof Error ? e.message : 'No se pudo cambiar.')
    }
  }

  async function crear(e: FormEvent) {
    e.preventDefault()
    setError(null)
    try {
      await Api.crearUsuario({ ...nuevo, email: nuevo.email.trim() || null })
      setNuevo({ username: '', password: '', email: '', role: 'user' })
      await cargar()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo crear.')
    }
  }

  const pendientes = lista.filter((u) => !u.is_active && !u.last_login_at)

  return (
    <div className="stack">
      <h1>Usuarios</h1>
      {error && <Alert tipo="error">{error}</Alert>}
      {pendientes.length > 0 && (
        <Alert>
          {pendientes.length === 1 ? 'Hay 1 cuenta pendiente' : `Hay ${pendientes.length} cuentas pendientes`} de
          aprobar (entraron con Google por primera vez).
        </Alert>
      )}

      <ul className="lista">
        {lista.map((u) => (
          <li key={u.id} className="card stack">
            <div className="fila">
              <strong>{u.username}</strong>
              <span className="muted">{u.email}</span>
              <span className={u.is_active ? 'badge badge--ok' : 'badge'}>{u.is_active ? 'activo' : 'desactivado'}</span>
              <span className="badge">{u.role}</span>
            </div>
            {u.id !== yo?.id && (
              <div className="fila">
                <button type="button" className="btn btn--ghost" onClick={() => void cambiar(u.id, { is_active: !u.is_active })}>
                  {u.is_active ? 'Desactivar' : 'Aprobar / activar'}
                </button>
                <button
                  type="button"
                  className="btn btn--ghost"
                  onClick={() => void cambiar(u.id, { role: u.role === 'admin' ? 'user' : 'admin' })}
                >
                  {u.role === 'admin' ? 'Quitar admin' : 'Hacer admin'}
                </button>
              </div>
            )}
            {u.role !== 'admin' && (
              <div className="fila">
                <span className="muted">Menús:</span>
                {menus.map((m) => (
                  <label key={m.clave} className="check">
                    <input
                      type="checkbox"
                      checked={u.menus.includes(m.clave)}
                      onChange={(e) =>
                        void cambiar(u.id, {
                          menus: e.target.checked ? [...u.menus, m.clave] : u.menus.filter((x) => x !== m.clave),
                        })
                      }
                    />
                    {m.nombre}
                  </label>
                ))}
              </div>
            )}
          </li>
        ))}
      </ul>

      <form className="card stack" onSubmit={crear}>
        <h2>Nuevo usuario</h2>
        <div className="rejilla">
          <label className="field">
            <span>Usuario</span>
            <input value={nuevo.username} onChange={(e) => setNuevo({ ...nuevo, username: e.target.value })} />
          </label>
          <label className="field">
            <span>Correo (opcional)</span>
            <input type="email" value={nuevo.email} onChange={(e) => setNuevo({ ...nuevo, email: e.target.value })} />
          </label>
          <label className="field">
            <span>Contraseña</span>
            <input type="password" value={nuevo.password} onChange={(e) => setNuevo({ ...nuevo, password: e.target.value })} />
          </label>
          <label className="field">
            <span>Rol</span>
            <select value={nuevo.role} onChange={(e) => setNuevo({ ...nuevo, role: e.target.value })}>
              <option value="user">Usuario</option>
              <option value="admin">Admin</option>
            </select>
          </label>
        </div>
        <div>
          <button type="submit" className="btn btn--primary" disabled={!nuevo.username || !nuevo.password}>
            Crear
          </button>
        </div>
      </form>
    </div>
  )
}
