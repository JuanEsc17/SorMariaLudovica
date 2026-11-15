/**
 * Cliente HTTP centralizado para consumir la API de Flask.
 * 
 * - Toma la URL base desde la variable de entorno `VITE_API_URL`.
 * - Agrega automáticamente el token Bearer en el header Authorization si existe.
 * - Centraliza el manejo de errores HTTP y respuestas JSON.
 */

const BASE_URL = import.meta.env.VITE_API_URL || '/api'

export class ApiError extends Error {
  constructor(message, status, data = null) {
    super(typeof message === 'string' ? message : JSON.stringify(message))
    this.name = 'ApiError'
    this.status = status
    this.data = data
  }
}

/**
 * Extrae un mensaje de texto legible a partir de la respuesta de error de la API.
 * Soporta tanto errores en formato string como estructuras { error: { message, description } }.
 */
function extraerMensajeDeError(responseData, status) {
  if (!responseData) {
    return `Error en la solicitud (${status})`
  }

  // 1. Si el backend devuelve { error: "texto..." }
  if (typeof responseData.error === 'string') {
    return responseData.error
  }

  // 2. Si el backend devuelve { error: { description: "...", message: "..." } } (como errors.py)
  if (responseData.error && typeof responseData.error === 'object') {
    return (
      responseData.error.description ||
      responseData.error.message ||
      JSON.stringify(responseData.error)
    )
  }

  // 3. Si devuelve { message: "..." } o { description: "..." }
  if (typeof responseData.message === 'string') {
    return responseData.message
  }
  if (typeof responseData.description === 'string') {
    return responseData.description
  }

  return `Error en la solicitud (${status})`
}

async function request(endpoint, options = {}) {
  const url = `${BASE_URL}${endpoint.startsWith('/') ? endpoint : `/${endpoint}`}`

  const headers = {
    'Accept': 'application/json',
    ...options.headers,
  }

  // Si enviamos body y no es FormData, fijamos Content-Type JSON
  if (options.body && !(options.body instanceof FormData)) {
    headers['Content-Type'] = 'application/json'
    if (typeof options.body !== 'string') {
      options.body = JSON.stringify(options.body)
    }
  }

  // Inyectar token Bearer si existe en localStorage
  const token = localStorage.getItem('auth_token')
  if (token) {
    headers['Authorization'] = `Bearer ${token}`
  }

  const response = await fetch(url, {
    ...options,
    headers,
  })

  // Interpretar respuesta JSON si está presente
  let responseData = null
  const contentType = response.headers.get('content-type') || ''
  if (contentType.includes('application/json')) {
    try {
      responseData = await response.json()
    } catch {
      responseData = null
    }
  }

  if (!response.ok) {
    const errorMsg = extraerMensajeDeError(responseData, response.status)

    // Solo si el endpoint de verificación de usuario (/auth/me) falla con 401,
    // significa que el token realmente venció o es inválido en el servidor,
    // por lo que limpiamos la sesión y notificamos.
    if (response.status === 401 && endpoint.includes('/auth/me')) {
      localStorage.removeItem('auth_token')
      localStorage.removeItem('auth_user')
      window.dispatchEvent(new CustomEvent('auth:unauthorized'))
    }

    throw new ApiError(errorMsg, response.status, responseData)
  }

  return responseData
}

export const apiClient = {
  get: (endpoint, options = {}) => request(endpoint, { method: 'GET', ...options }),
  post: (endpoint, body, options = {}) => request(endpoint, { method: 'POST', body, ...options }),
  put: (endpoint, body, options = {}) => request(endpoint, { method: 'PUT', body, ...options }),
  delete: (endpoint, options = {}) => request(endpoint, { method: 'DELETE', ...options }),
}
