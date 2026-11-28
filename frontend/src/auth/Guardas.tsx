import type { ReactNode } from 'react'
import { Navigate, Outlet, useLocation } from 'react-router-dom'

import { useSesion } from './Sesion'

/** Sin sesion, a entrar (y despues se vuelve a donde se iba). */
export function ConSesion() {
  const { usuario, cargando } = useSesion()
  const donde = useLocation()
  if (cargando) return <p className="centro muted">Cargando…</p>
  if (!usuario) return <Navigate to="/entrar" replace state={{ desde: donde.pathname }} />
  return <Outlet />
}

/** El menu se comprueba tambien en el servidor; esto solo evita la pantalla. */
export function ConMenu({ menu, children }: { menu: string; children: ReactNode }) {
  const { usuario } = useSesion()
  if (!usuario?.menus.includes(menu)) return <Navigate to="/cuenta" replace />
  return <>{children}</>
}

export function SoloAdmin({ children }: { children: ReactNode }) {
  const { usuario } = useSesion()
  if (usuario?.role !== 'admin') return <Navigate to="/" replace />
  return <>{children}</>
}
