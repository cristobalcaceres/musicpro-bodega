const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000/api/v0'

let alExpirarSesion = () => {}
export function configurarSesionExpirada(fn) {
  alExpirarSesion = fn
}

export class ApiError extends Error {
  constructor(status, mensaje, campos = null) {
    super(mensaje)
    this.status = status
    this.campos = campos
  }
}

const MENSAJES = {
  400: 'Revisa los datos ingresados.',
  401: 'Tu sesión expiró. Inicia sesión nuevamente.',
  403: 'Acceso denegado: no tienes permisos para esta acción.',
  404: 'El registro solicitado no existe.',
  409: 'La operación no se puede realizar en el estado actual.',
  500: 'Ocurrió un error en el servidor. Intenta más tarde.',
  502: 'El sistema externo (MP Shop) respondió con un error.',
  503: 'El sistema externo (MP Shop) no está disponible.',
}

export const tokens = {
  get access() { return sessionStorage.getItem('access') },
  get refresh() { return sessionStorage.getItem('refresh') },
  guardar(access, refresh) {
    sessionStorage.setItem('access', access)
    if (refresh) sessionStorage.setItem('refresh', refresh)
  },
  borrar() {
    sessionStorage.removeItem('access')
    sessionStorage.removeItem('refresh')
  },
}

async function renovarToken() {
  if (!tokens.refresh) return false
  const r = await fetch(`${API_URL}/auth/refresh/`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ refresh: tokens.refresh }),
  })
  if (!r.ok) return false
  const datos = await r.json()
  tokens.guardar(datos.access, datos.refresh)
  return true
}

async function aError(r) {
  let datos = {}
  try { datos = await r.json() } catch {  }
  const mensaje = r.status >= 500 && r.status < 502
    ? MENSAJES[500]
    : (datos.error || MENSAJES[r.status] || `Error ${r.status}`)
  return new ApiError(r.status, mensaje, r.status === 400 ? datos.detalle : null)
}

export async function solicitar(ruta, { method = 'GET', body, reintento = true } = {}) {
  let r
  try {
    r = await fetch(`${API_URL}${ruta}`, {
      method,
      headers: {
        'Content-Type': 'application/json',
        ...(tokens.access ? { Authorization: `Bearer ${tokens.access}` } : {}),
      },
      body: body ? JSON.stringify(body) : undefined,
    })
  } catch {
    throw new ApiError(0, 'No se pudo conectar con el backend Django. ¿Está encendido?')
  }

  if (r.status === 401 && reintento) {
    if (await renovarToken()) return solicitar(ruta, { method, body, reintento: false })
    tokens.borrar()
    alExpirarSesion()
    throw new ApiError(401, MENSAJES[401])
  }
  if (!r.ok) throw await aError(r)
  if (r.status === 204) return null
  return r.json()
}

export async function iniciarSesion(username, password) {
  const r = await fetch(`${API_URL}/auth/login/`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username, password }),
  }).catch(() => { throw new ApiError(0, 'No se pudo conectar con el backend Django.') })
  if (r.status === 401) throw new ApiError(401, 'Usuario o contraseña incorrectos.')
  if (!r.ok) throw await aError(r)
  const datos = await r.json()
  tokens.guardar(datos.access, datos.refresh)
  return datos.usuario
}

export const productosApi = {
  listar: (q = '') => solicitar(`/productos/${q ? `?q=${encodeURIComponent(q)}` : ''}`),
  obtener: (id) => solicitar(`/productos/${id}/`),
  crear: (datos) => solicitar('/productos/', { method: 'POST', body: datos }),
  reemplazar: (id, datos) => solicitar(`/productos/${id}/`, { method: 'PUT', body: datos }),
  modificar: (id, datos) => solicitar(`/productos/${id}/`, { method: 'PATCH', body: datos }),
  eliminar: (id) => solicitar(`/productos/${id}/`, { method: 'DELETE' }),
}

export const formatoCLP = (n) =>
  new Intl.NumberFormat('es-CL', { style: 'currency', currency: 'CLP' }).format(n ?? 0)
