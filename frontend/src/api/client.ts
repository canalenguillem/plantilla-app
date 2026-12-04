/** Cliente de la API.
 *
 *  El token de acceso vive solo en memoria (15 minutos). El de renovacion va
 *  en una cookie httpOnly que el navegador manda solo a /api/auth: el
 *  JavaScript no la ve, asi que un fallo XSS no puede robar la sesion. Si una
 *  peticion da 401, se renueva una vez y se repite. */

import type { Sesion } from '../types'

const API = '/api'

let token: string | null = null
export const SESION_CADUCADA = 'sesion-caducada'

export class ApiError extends Error {
  constructor(
    readonly status: number,
    message: string,
  ) {
    super(message)
  }
}

/** FastAPI devuelve `detail` como texto o como lista de errores de validacion. */
function mensaje(status: number, cuerpo: unknown): string {
  if (cuerpo && typeof cuerpo === 'object' && 'detail' in cuerpo) {
    const detail = (cuerpo as { detail: unknown }).detail
    if (typeof detail === 'string') return detail
    if (Array.isArray(detail) && detail[0]?.msg) return detail[0].msg as string
  }
  return status === 0 ? 'No se puede contactar con el servidor.' : `Error inesperado (${status}).`
}

export function guardarSesion(s: Sesion | null): void {
  token = s?.access_token ?? null
}

// Si varias peticiones caducan a la vez, todas esperan a la misma renovacion
let renovando: Promise<boolean> | null = null

/** Las pestanas renuevan de una en una: todas comparten la cookie, y si dos
 *  mandan la misma a la vez solo una gana. Con el cerrojo, la segunda espera y
 *  sale ya con la cookie nueva. */
async function enExclusiva<T>(fn: () => Promise<T>): Promise<T> {
  if (!('locks' in navigator)) return fn()
  return await navigator.locks.request('renovar-sesion', fn)
}

/** Pide un token nuevo con la cookie. false si no hay sesion. */
export function renovar(): Promise<boolean> {
  renovando ??= enExclusiva(() => fetch(`${API}/auth/refresh`, { method: 'POST', credentials: 'same-origin' }))
    .then(async (r) => {
      if (!r.ok) {
        guardarSesion(null)
        return false
      }
      guardarSesion((await r.json()) as Sesion)
      return true
    })
    .catch(() => false)
    .finally(() => {
      renovando = null
    })
  return renovando
}

interface Opciones {
  method?: string
  body?: unknown
  /** Sin el token (entrar, configuracion publica). */
  publica?: boolean
}

export async function api<T>(ruta: string, opciones: Opciones = {}, reintento = true): Promise<T> {
  const cabeceras: Record<string, string> = {}
  if (opciones.body !== undefined) cabeceras['Content-Type'] = 'application/json'
  if (token && !opciones.publica) cabeceras.Authorization = `Bearer ${token}`
  let r: Response
  try {
    r = await fetch(`${API}${ruta}`, {
      method: opciones.method ?? 'GET',
      headers: cabeceras,
      body: opciones.body === undefined ? undefined : JSON.stringify(opciones.body),
      credentials: 'same-origin',
    })
  } catch {
    throw new ApiError(0, mensaje(0, null))
  }
  if (r.status === 401 && !opciones.publica && reintento) {
    if (await renovar()) return api<T>(ruta, opciones, false)
    window.dispatchEvent(new Event(SESION_CADUCADA))
  }
  if (!r.ok) {
    const cuerpo = await r.json().catch(() => null)
    throw new ApiError(r.status, mensaje(r.status, cuerpo))
  }
  if (r.status === 204) return undefined as T
  return (await r.json()) as T
}
