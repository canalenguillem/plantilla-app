/** Los apartados del menu, los mismos que backend/app/core/menus.py (que es
 *  el que manda: el servidor corta lo que no se puede ver). */
export const MENUS: { clave: string; ruta: string; nombre: string }[] = [
  { clave: 'inicio', ruta: '/', nombre: 'Inicio' },
  { clave: 'notas', ruta: '/notas', nombre: 'Notas' },
]

export const NOMBRE_APP = import.meta.env.VITE_APP_NOMBRE || 'Plantilla'
