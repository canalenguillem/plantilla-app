import { NavLink, Outlet, useNavigate } from 'react-router-dom'

import { useSesion } from '../auth/Sesion'
import { MENUS, NOMBRE_APP } from '../lib/menus'

export function Layout() {
  const { usuario, salir } = useSesion()
  const navegar = useNavigate()
  const visibles = MENUS.filter((m) => usuario?.menus.includes(m.clave))

  return (
    <div className="app">
      <header className="topbar">
        <div className="topbar__marca">
          <span className="topbar__logo" aria-hidden="true" />
          {NOMBRE_APP}
        </div>
        <nav className="topbar__nav">
          {visibles.map((m) => (
            <NavLink key={m.clave} to={m.ruta} end={m.ruta === '/'}>
              {m.nombre}
            </NavLink>
          ))}
          <NavLink to="/cuenta">Mi cuenta</NavLink>
          {usuario?.role === 'admin' && <NavLink to="/usuarios">Usuarios</NavLink>}
        </nav>
        <div className="topbar__usuario">
          <span className="muted">{usuario?.username}</span>
          <button
            type="button"
            className="btn btn--ghost"
            onClick={async () => {
              await salir()
              navegar('/entrar', { replace: true })
            }}
          >
            Salir
          </button>
        </div>
      </header>
      <main className="contenido">
        <Outlet />
      </main>
    </div>
  )
}
