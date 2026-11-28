import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { RouterProvider, createBrowserRouter } from 'react-router-dom'

import { ConMenu, ConSesion, SoloAdmin } from './auth/Guardas'
import { SesionProvider } from './auth/Sesion'
import { Layout } from './components/Layout'
import { CuentaPage } from './pages/Cuenta'
import { EntrarPage } from './pages/Entrar'
import { InicioPage } from './pages/Inicio'
import { NotasPage } from './pages/Notas'
import { UsuariosPage } from './pages/Usuarios'
import './styles.css'

const router = createBrowserRouter([
  { path: '/entrar', element: <EntrarPage /> },
  {
    element: <ConSesion />,
    children: [
      {
        element: <Layout />,
        children: [
          { path: '/', element: <ConMenu menu="inicio"><InicioPage /></ConMenu> },
          { path: '/notas', element: <ConMenu menu="notas"><NotasPage /></ConMenu> },
          { path: '/cuenta', element: <CuentaPage /> },
          { path: '/usuarios', element: <SoloAdmin><UsuariosPage /></SoloAdmin> },
          { path: '*', element: <p className="muted">Esta página no existe.</p> },
        ],
      },
    ],
  },
])

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <SesionProvider>
      <RouterProvider router={router} />
    </SesionProvider>
  </StrictMode>,
)
