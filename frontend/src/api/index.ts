import type { AjustesIa, ConfigAuth, Nota, ProveedorIa, Sesion, Usuario } from '../types'
import { api, guardarSesion } from './client'

// --- Sesion ---
export const configAuth = () => api<ConfigAuth>('/auth/config', { publica: true })

export async function entrar(username: string, password: string): Promise<void> {
  guardarSesion(await api<Sesion>('/auth/login', { method: 'POST', body: { username, password }, publica: true }))
}

export async function entrarConGoogle(credential: string): Promise<void> {
  guardarSesion(await api<Sesion>('/auth/google', { method: 'POST', body: { credential }, publica: true }))
}

export async function salir(): Promise<void> {
  await api<void>('/auth/logout', { method: 'POST', publica: true }).catch(() => undefined)
  guardarSesion(null)
}

export const yo = () => api<Usuario>('/auth/me')

export async function cambiarContrasena(current_password: string, new_password: string): Promise<void> {
  guardarSesion(await api<Sesion>('/auth/me/password', { method: 'PATCH', body: { current_password, new_password } }))
}

export const cambiarCorreo = (email: string | null) => api<Usuario>('/auth/me/email', { method: 'PATCH', body: { email } })

// --- Usuarios (admin) ---
export const usuarios = () => api<Usuario[]>('/users')
export const menusDisponibles = () => api<{ clave: string; nombre: string }[]>('/users/menus')
export const crearUsuario = (datos: { username: string; password: string; email?: string | null; role: string }) =>
  api<Usuario>('/users', { method: 'POST', body: datos })
export const cambiarUsuario = (id: number, cambios: Partial<{ is_active: boolean; role: string; menus: string[] }>) =>
  api<Usuario>(`/users/${id}`, { method: 'PATCH', body: cambios })

// --- Notas (el ejemplo) ---
export const notas = () => api<Nota[]>('/notas')
export const crearNota = (titulo: string, texto: string) => api<Nota>('/notas', { method: 'POST', body: { titulo, texto } })
export const editarNota = (id: number, titulo: string, texto: string) =>
  api<Nota>(`/notas/${id}`, { method: 'PUT', body: { titulo, texto } })
export const borrarNota = (id: number) => api<void>(`/notas/${id}`, { method: 'DELETE' })

// --- Claves de IA ---
export const ajustesIa = () => api<AjustesIa>('/me/ai')
export const guardarClaveIa = (p: ProveedorIa['id'], api_key: string | null, model: string | null) =>
  api<AjustesIa>(`/me/ai/${p}`, { method: 'PUT', body: { api_key, model } })
export const borrarClaveIa = (p: ProveedorIa['id']) => api<AjustesIa>(`/me/ai/${p}`, { method: 'DELETE' })
export const elegirIa = (provider: ProveedorIa['id']) => api<AjustesIa>('/me/ai/selected', { method: 'PUT', body: { provider } })
export const probarIa = (p: ProveedorIa['id']) => api<{ ok: boolean; message: string }>(`/me/ai/${p}/test`, { method: 'POST' })
