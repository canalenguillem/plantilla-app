export type Rol = 'admin' | 'user'

export interface Usuario {
  id: number
  username: string
  email: string | null
  role: Rol
  is_active: boolean
  /** Claves de menu que puede ver, ya resueltas. */
  menus: string[]
  last_login_at: string | null
  created_at: string
}

export interface Sesion {
  access_token: string
  expires_in: number
}

export interface ConfigAuth {
  app_nombre: string
  google_client_id: string | null
}

export interface Nota {
  id: number
  titulo: string
  texto: string
  created_at: string
  updated_at: string
}

export interface ProveedorIa {
  id: 'openai' | 'anthropic' | 'grok'
  name: string
  default_model: string
  console_url: string
  configured: boolean
  key_hint: string | null
  model: string | null
}

export interface AjustesIa {
  selected: ProveedorIa['id'] | null
  providers: ProveedorIa[]
}
