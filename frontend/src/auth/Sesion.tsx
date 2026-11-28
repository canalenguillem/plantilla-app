import { createContext, useCallback, useContext, useEffect, useState } from 'react'
import type { ReactNode } from 'react'

import * as Api from '../api'
import { SESION_CADUCADA, renovar } from '../api/client'
import type { Usuario } from '../types'

interface Contexto {
  usuario: Usuario | null
  /** Mientras se mira si habia sesion (la cookie) al abrir la pagina. */
  cargando: boolean
  entrar: (usuario: string, contrasena: string) => Promise<void>
  entrarConGoogle: (credencial: string) => Promise<void>
  salir: () => Promise<void>
  refrescar: () => Promise<void>
}

const Ctx = createContext<Contexto | null>(null)

export function useSesion(): Contexto {
  const c = useContext(Ctx)
  if (!c) throw new Error('useSesion fuera de SesionProvider')
  return c
}

export function SesionProvider({ children }: { children: ReactNode }) {
  const [usuario, setUsuario] = useState<Usuario | null>(null)
  const [cargando, setCargando] = useState(true)

  const refrescar = useCallback(async () => setUsuario(await Api.yo()), [])

  // Al abrir: si la cookie sigue valida, se entra sin pedir nada
  useEffect(() => {
    renovar()
      .then(async (hay) => (hay ? setUsuario(await Api.yo()) : undefined))
      .catch(() => undefined)
      .finally(() => setCargando(false))
    const caducada = () => setUsuario(null)
    window.addEventListener(SESION_CADUCADA, caducada)
    return () => window.removeEventListener(SESION_CADUCADA, caducada)
  }, [])

  const valor: Contexto = {
    usuario,
    cargando,
    refrescar,
    entrar: async (u, c) => {
      await Api.entrar(u, c)
      await refrescar()
    },
    entrarConGoogle: async (credencial) => {
      await Api.entrarConGoogle(credencial)
      await refrescar()
    },
    salir: async () => {
      await Api.salir()
      setUsuario(null)
    },
  }
  return <Ctx.Provider value={valor}>{children}</Ctx.Provider>
}
