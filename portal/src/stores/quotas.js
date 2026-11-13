import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { apiClient } from '@/services/apiClient'

export const useQuotasStore = defineStore('quotas', () => {
  // ==========================================
  // ESTADO (STATE)
  // ==========================================
  const cupos = ref([])
  const sectores = ref([])
  const cargando = ref(false)
  const guardando = ref(false)
  const eliminando = ref(false)
  const errorMsg = ref('')
  const exitoMsg = ref('')

  const filtros = ref({
    sector_id: '',
    tipo_comida: '',
  })

  // ==========================================
  // GETTERS (COMPUTED)
  // ==========================================
  // Lista de sectores activos (para selects de creación/edición)
  const sectoresActivos = computed(() => {
    return sectores.value.filter((s) => s.activo)
  })

  // ==========================================
  // ACCIONES (ACTIONS)
  // ==========================================
  function limpiarMensajes() {
    errorMsg.value = ''
    exitoMsg.value = ''
  }

  async function cargarSectores() {
    try {
      const data = await apiClient.get('/sectors/')
      sectores.value = Array.isArray(data) ? data : []
    } catch (err) {
      console.error('Error al cargar sectores:', err)
    }
  }

  async function cargarCupos(options = {}) {
    cargando.value = true
    if (!options.mantenerMensajes) {
      limpiarMensajes()
    }

    try {
      const queryParams = new URLSearchParams()
      if (filtros.value.sector_id) {
        queryParams.append('sector_id', filtros.value.sector_id)
      }
      if (filtros.value.tipo_comida) {
        queryParams.append('tipo_comida', filtros.value.tipo_comida)
      }

      const queryString = queryParams.toString()
      const url = `/quotas${queryString ? `?${queryString}` : ''}`
      const data = await apiClient.get(url)

      cupos.value = Array.isArray(data) ? data : []
      return true
    } catch (err) {
      errorMsg.value = err.message || 'Error al obtener el listado de cupos.'
      cupos.value = []
      return false
    } finally {
      cargando.value = false
    }
  }

  async function crearCupo({ sector_id, tipo_comida, cantidad }) {
    guardando.value = true
    limpiarMensajes()

    try {
      const payload = {
        sector_id: Number(sector_id),
        tipo_comida: String(tipo_comida).toLowerCase(),
        cantidad: Number(cantidad),
      }

      const resp = await apiClient.post('/quotas', payload)
      await cargarCupos({ mantenerMensajes: true })
      exitoMsg.value = resp?.mensaje || 'Cupo creado exitosamente.'
      return { success: true, data: resp }
    } catch (err) {
      const mensaje = err.message || 'Error al crear el cupo.'
      errorMsg.value = mensaje
      return { success: false, error: mensaje, status: err.status }
    } finally {
      guardando.value = false
    }
  }

  async function actualizarCupo(id, { sector_id, tipo_comida, cantidad }) {
    guardando.value = true
    limpiarMensajes()

    try {
      const payload = {
        sector_id: Number(sector_id),
        tipo_comida: String(tipo_comida).toLowerCase(),
        cantidad: Number(cantidad),
      }

      const resp = await apiClient.put(`/quotas/${id}`, payload)
      await cargarCupos({ mantenerMensajes: true })
      exitoMsg.value = resp?.mensaje || 'Cupo actualizado exitosamente.'
      return { success: true, data: resp }
    } catch (err) {
      const mensaje = err.message || 'Error al actualizar el cupo.'
      errorMsg.value = mensaje
      return { success: false, error: mensaje, status: err.status }
    } finally {
      guardando.value = false
    }
  }

  async function eliminarCupo(id) {
    eliminando.value = true
    limpiarMensajes()

    try {
      const resp = await apiClient.delete(`/quotas/${id}`)
      exitoMsg.value = resp?.mensaje || 'Cupo eliminado exitosamente.'
      // Remover de la lista local o recargar
      cupos.value = cupos.value.filter((c) => c.id !== id)
      return { success: true }
    } catch (err) {
      const mensaje = err.message || 'Error al eliminar el cupo.'
      errorMsg.value = mensaje
      return { success: false, error: mensaje, status: err.status }
    } finally {
      eliminando.value = false
    }
  }

  function resetFiltros() {
    filtros.value.sector_id = ''
    filtros.value.tipo_comida = ''
    return cargarCupos()
  }

  return {
    // Estado
    cupos,
    sectores,
    sectoresActivos,
    cargando,
    guardando,
    eliminando,
    errorMsg,
    exitoMsg,
    filtros,

    // Acciones
    cargarSectores,
    cargarCupos,
    crearCupo,
    actualizarCupo,
    eliminarCupo,
    limpiarMensajes,
    resetFiltros,
  }
})

