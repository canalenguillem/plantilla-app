import { Link } from 'react-router-dom'

import { useSesion } from '../auth/Sesion'
import { NOMBRE_APP } from '../lib/menus'

export function InicioPage() {
  const { usuario } = useSesion()
  return (
    <div className="stack">
      <h1>{NOMBRE_APP}</h1>
      <p>Hola, {usuario?.username}.</p>
      <p className="muted">
        Esto es la plantilla. Lo que tenga la app de verdad va aquí; las <Link to="/notas">Notas</Link> son
        el ejemplo a copiar (modelo, API, tests y pantalla).
      </p>
    </div>
  )
}
