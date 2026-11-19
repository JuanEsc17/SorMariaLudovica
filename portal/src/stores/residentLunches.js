import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { apiClient } from '@/services/apiClient'

export const useResidentLunchesStore = defineStore('residentLunches', () => {
  // ==========================================
  // ESTADO (STATE)
  // ==========================================
  const residentes = ref([])
  const excluidosIds = ref(new Set())
  const cargandoResidentes = ref(false)
  const generando = ref(false)
  const errorCarga = ref(false)
  const errorMsg = ref('')
  const warningMsg = ref('')
  const exitoMsg = ref('')
  const resultadoUltimo = ref(null)

  // ==========================================
  // GETTERS (COMPUTED)
  // ==========================================
  // Total de residentes activos disponibles
  const totalResidentes = computed(() => residentes.value.length)

  // Cantidad de residentes seleccionados para recibir almuerzo
  const cantidadIncluidos = computed(() => {
    return residentes.value.filter((r) => !excluidosIds.value.has(r.id)).length
  })

  // Cantidad de residentes excluidos manualmente
  const cantidadExcluidos = computed(() => {
    return excluidosIds.value.size
  })

  // ==========================================
  // ACCIONES (ACTIONS)
  // ==========================================
  function limpiarMensajes() {
    errorMsg.value = ''
    warningMsg.value = ''
    exitoMsg.value = ''
  }

  function limpiarResultado() {
    resultadoUltimo.value = null
    limpiarMensajes()
  }

  async function cargarResidentes() {
    cargandoResidentes.value = true
    errorCarga.value = false
    limpiarMensajes()

    try {
      // 1. Buscamos el catálogo de tipos de personal para obtener el ID de 'Residente'
      let tipoResidenteId = null
      try {
        const tipos = await apiClient.get('/personnel-types/')
        if (Array.isArray(tipos)) {
          const match = tipos.find(
            (t) => t.nombre && t.nombre.toLowerCase().includes('residente')
          )
          if (match) tipoResidenteId = match.id
        }
      } catch {
        // Si no responde el catálogo, continuamos con la búsqueda general
      }

      // 2. Consultamos el personal activo
      const queryParams = new URLSearchParams({
        per_page: '100',
        activo: 'true',
      })
      if (tipoResidenteId) {
        queryParams.append('tipo_personal_id', String(tipoResidenteId))
      }

      const res = await apiClient.get(`/personnel/?${queryParams.toString()}`)
      const items = Array.isArray(res?.items) ? res.items : Array.isArray(res) ? res : []

      // Asegurar que filtramos únicamente residentes activos
      residentes.value = items.filter((p) => {
        const esResidente =
          p.tipo_personal?.toLowerCase().includes('residente') ||
          p.tipo_personal_id === tipoResidenteId
        return esResidente && p.activo !== false
      })

      // Por defecto, ninguno está excluido (todos reciben almuerzo)
      excluidosIds.value = new Set()
      return true
    } catch (err) {
      errorCarga.value = true
      errorMsg.value = err.message || 'Error al cargar el listado de residentes.'
      residentes.value = []
      return false
    } finally {
      cargandoResidentes.value = false
    }
  }

  function toggleExclusion(personalId) {
    const id = Number(personalId)
    const nuevoSet = new Set(excluidosIds.value)
    if (nuevoSet.has(id)) {
      nuevoSet.delete(id)
    } else {
      nuevoSet.add(id)
    }
    excluidosIds.value = nuevoSet
  }

  function incluirTodos() {
    excluidosIds.value = new Set()
  }

  function excluirTodos() {
    excluidosIds.value = new Set(residentes.value.map((r) => r.id))
  }

  async function generarAlmuerzos({ fecha_desde, fecha_hasta, fecha }) {
    generando.value = true
    limpiarMensajes()
    resultadoUltimo.value = null

    try {
      const payload = {
        excluidos: Array.from(excluidosIds.value),
      }

      if (fecha) {
        payload.fecha = fecha
      } else {
        payload.fecha_desde = fecha_desde
        payload.fecha_hasta = fecha_hasta
      }

      const res = await apiClient.post('/resident-lunches', payload)
      resultadoUltimo.value = res
      const generados = res?.generados ?? 0

      if (generados === 0) {
        warningMsg.value =
          'No se generaron nuevos almuerzos porque todos los residentes seleccionados ya contaban con vianda asignada o fueron omitidos en el período.'
        exitoMsg.value = ''
      } else {
        exitoMsg.value = `¡Se generaron exitosamente ${generados} almuerzo(s) de residentes!`
        warningMsg.value = ''
      }

      return { success: true, data: res, zeroGenerated: generados === 0 }
    } catch (err) {
      const mensaje = err.message || 'Error al generar los almuerzos de residentes.'
      errorMsg.value = mensaje
      return { success: false, error: mensaje, status: err.status }
    } finally {
      generando.value = false
    }
  }

  return {
    // Estado
    residentes,
    excluidosIds,
    cargandoResidentes,
    generando,
    errorCarga,
    errorMsg,
    warningMsg,
    exitoMsg,
    resultadoUltimo,

    // Getters
    totalResidentes,
    cantidadIncluidos,
    cantidadExcluidos,

    // Acciones
    cargarResidentes,
    toggleExclusion,
    incluirTodos,
    excluirTodos,
    generarAlmuerzos,
    limpiarMensajes,
    limpiarResultado,
  }
})
