/**
 * Cliente HTTP centralizado para consumir la API de Flask.
 * 
 * - Toma la URL base desde la variable de entorno `VITE_API_URL`.
 * - Agrega automáticamente el token Bearer en el header Authorization si existe.
 * - Centraliza el manejo de errores HTTP y respuestas JSON.
 */

import { useToast } from '@/composables/useToast'

const BASE_URL = import.meta.env.VITE_API_URL || '/api'
const toast = useToast()

export class ApiError extends Error {
  constructor(message, status, data = null) {
    super(typeof message === 'string' ? message : JSON.stringify(message))
    this.name = 'ApiError'
    this.status = status
    this.data = data
    this.details = data?.error?.details ?? null
  }
}

function extraerMensajeDeError(responseData, status) {
  if (!responseData) {
    return status >= 500
      ? 'Error interno del servidor. Intentá nuevamente.'
      : `Error en la solicitud (${status})`
  }
  if (typeof responseData.error === 'string') return responseData.error
  if (responseData.error && typeof responseData.error === 'object') {
    return (
      responseData.error.description ||
      responseData.error.message ||
      JSON.stringify(responseData.error)
    )
  }
  if (typeof responseData.message === 'string') return responseData.message
  if (typeof responseData.description === 'string') return responseData.description
  return `Error en la solicitud (${status})`
}

async function request(endpoint, options = {}) {
  const url = `${BASE_URL}${endpoint.startsWith('/') ? endpoint : `/${endpoint}`}`

  const headers = {
    Accept: 'application/json',
    ...options.headers,
  }

  if (options.body && !(options.body instanceof FormData)) {
    headers['Content-Type'] = 'application/json'
    if (typeof options.body !== 'string') {
      options.body = JSON.stringify(options.body)
    }
  }

  const token = localStorage.getItem('auth_token')
  if (token) {
    headers['Authorization'] = `Bearer ${token}`
  }

  let response
  try {
    response = await fetch(url, { ...options, headers })
  } catch {
    const msg = 'No se pudo conectar con el servidor. Verificá tu conexión e intentá nuevamente.'
    if (!options.silent) toast.error(msg)
    throw new ApiError(msg, 0)
  }

  let responseData = null
  const contentType = response.headers.get('content-type') || ''
  if (contentType.includes('application/json')) {
    try {
      responseData = await response.json()
    } catch {
      responseData = null
    }
  } else if (contentType.includes('text/csv')) {
    responseData = await response.blob()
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
    } else if (response.status === 503) {
      window.dispatchEvent(new CustomEvent('app:maintenance', { detail: errorMsg }))
    } else if ((response.status === 403 || response.status >= 500) && !options.silent) {
      toast.error(errorMsg)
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