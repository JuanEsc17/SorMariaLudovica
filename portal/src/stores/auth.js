import { defineStore } from 'pinia'
import { apiClient } from '@/services/apiClient'

/**
 * Roles operativos válidos para el Portal según el PDF (Pág. 38):
 * - Jefe de Servicio
 * - Servicio de Alimentación
 * - Sector Comedor
 * 
 * Los usuarios con rol Administrador NO pueden ingresar al portal.
 */
const ROLES_OPERATIVOS = [
  'Jefe de Servicio',
  'Servicio de Alimentacion',
  'Servicio de Alimentación',
  'Sector Comedor',
]

export const useAuthStore = defineStore('auth', {
  state: () => ({
    token: localStorage.getItem('auth_token') || null,
    user: JSON.parse(localStorage.getItem('auth_user') || 'null'),
    loading: false,
    errorMessage: null,
  }),

  getters: {
    isAuthenticated: (state) => Boolean(state.token),
    userRole: (state) => state.user?.rol || null,
    userName: (state) => state.user ? `${state.user.nombre} ${state.user.apellido}` : '',
    userSector: (state) => state.user?.sector || null,
  },

  actions: {
    /**
     * Valida que el rol tenga acceso al portal web.
     */
    _validarRolPermitido(rol) {
      if (!rol || !ROLES_OPERATIVOS.includes(rol)) {
        this.logoutLocal()
        throw new Error('Acceso denegado. Este portal es exclusivo para roles operativos (Jefe de Servicio, Servicio de Alimentación y Sector Comedor).')
      }
    },

    /**
     * Guarda la sesión devuelta por la API.
     */
    _guardarSesion(token, user) {
      this._validarRolPermitido(user.rol)
      this.token = token
      this.user = user
      localStorage.setItem('auth_token', token)
      localStorage.setItem('auth_user', JSON.stringify(user))
    },

    /**
     * Iniciar sesión con email y contraseña.
     */
    async login(email, password) {
      this.loading = true
      this.errorMessage = null
      try {
        const data = await apiClient.post('/auth/login', { email, password })
        this._guardarSesion(data.access_token, data.user)
        return this.user
      } catch (err) {
        this.errorMessage = err.message || 'Error al iniciar sesión'
        throw err
      } finally {
        this.loading = false
      }
    },

    /**
     * Iniciar sesión con Google (recibe el id_token emitido por Google Identity Services).
     * Endpoint: POST /api/auth/google
     */
    async loginWithGoogle(idToken) {
      this.loading = true
      this.errorMessage = null
      try {
        const data = await apiClient.post('/auth/google', { id_token: idToken })
        this._guardarSesion(data.access_token, data.user)
        return this.user
      } catch (err) {
        this.errorMessage = err.message || 'Error al iniciar sesión con Google'
        throw err
      } finally {
        this.loading = false
      }
    },

    /**
     * Obtener los datos del usuario autenticado (GET /api/auth/me).
     */
    async fetchMe() {
      if (!this.token) return null
      try {
        const user = await apiClient.get('/auth/me')
        this.user = user
        localStorage.setItem('auth_user', JSON.stringify(user))
        return user
      } catch (err) {
        this.logoutLocal()
        throw err
      }
    },

    /**
     * Cerrar sesión.
     */
    async logout() {
      try {
        if (this.token) {
          await apiClient.post('/auth/logout', {})
        }
      } catch {
        // Ignoramos errores de red al cerrar sesión
      } finally {
        this.logoutLocal()
      }
    },

    logoutLocal() {
      this.token = null
      this.user = null
      this.errorMessage = null
      localStorage.removeItem('auth_token')
      localStorage.removeItem('auth_user')
    },

    /**
     * Devuelve la ruta inicial correspondiente a cada rol según el enunciado (Pág. 38-39):
     * - Jefe de Servicio -> pedidos
     * - Servicio de Alimentación -> autorizaciones
     * - Sector Comedor -> kiosco de comedor
     */
    getRutaInicialPorRol() {
      switch (this.userRole) {
        case 'Jefe de Servicio':
          return '/pedidos'
        case 'Servicio de Alimentacion':
        case 'Servicio de Alimentación':
          return '/autorizaciones'
        case 'Sector Comedor':
          return '/comedor'
        default:
          return '/'
      }
    },
  },
})

