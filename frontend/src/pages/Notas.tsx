import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'

import * as Api from '../api'
import { Alert } from '../components/Alert'
import type { Nota } from '../types'

/** El ejemplo de la plantilla: crear, editar y borrar lo de cada usuario. */
export function NotasPage() {
  const [notas, setNotas] = useState<Nota[] | null>(null)
  const [titulo, setTitulo] = useState('')
  const [texto, setTexto] = useState('')
  const [editando, setEditando] = useState<number | null>(null)
  const [error, setError] = useState<string | null>(null)

  const cargar = () =>
    Api.notas()
      .then(setNotas)
      .catch((e) => setError(e instanceof Error ? e.message : 'No se pudieron cargar.'))

  useEffect(() => {
    void cargar()
  }, [])

  async function guardar(e: FormEvent) {
    e.preventDefault()
    setError(null)
    try {
      if (editando === null) await Api.crearNota(titulo, texto)
      else await Api.editarNota(editando, titulo, texto)
      setTitulo('')
      setTexto('')
      setEditando(null)
      await cargar()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo guardar.')
    }
  }

  return (
    <div className="stack">
      <h1>Notas</h1>
      {error && <Alert tipo="error">{error}</Alert>}
      <form className="card stack" onSubmit={guardar}>
        <label className="field">
          <span>Título</span>
          <input value={titulo} onChange={(e) => setTitulo(e.target.value)} maxLength={200} />
        </label>
        <label className="field">
          <span>Texto</span>
          <textarea value={texto} rows={3} onChange={(e) => setTexto(e.target.value)} />
        </label>
        <div className="fila">
          <button type="submit" className="btn btn--primary" disabled={!titulo.trim()}>
            {editando === null ? 'Añadir' : 'Guardar cambios'}
          </button>
          {editando !== null && (
            <button type="button" className="btn btn--ghost" onClick={() => (setEditando(null), setTitulo(''), setTexto(''))}>
              Cancelar
            </button>
          )}
        </div>
      </form>
      {notas === null ? (
        <p className="muted">Cargando…</p>
      ) : notas.length === 0 ? (
        <p className="muted">Todavía no hay notas.</p>
      ) : (
        <ul className="lista">
          {notas.map((n) => (
            <li key={n.id} className="card">
              <strong>{n.titulo}</strong>
              {n.texto && <p className="muted">{n.texto}</p>}
              <div className="fila">
                <button type="button" className="btn btn--ghost" onClick={() => (setEditando(n.id), setTitulo(n.titulo), setTexto(n.texto))}>
                  Editar
                </button>
                <button
                  type="button"
                  className="btn btn--ghost btn--peligro"
                  onClick={async () => {
                    if (!window.confirm(`¿Borrar «${n.titulo}»?`)) return
                    await Api.borrarNota(n.id)
                    await cargar()
                  }}
                >
                  Borrar
                </button>
              </div>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
