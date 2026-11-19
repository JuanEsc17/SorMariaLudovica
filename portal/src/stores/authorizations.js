import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { apiClient } from '@/services/apiClient'

function aFechaISO(d) {
  const anio = d.getFullYear()
  const mes = String(d.getMonth() + 1).padStart(2, '0')
  const dia = String(d.getDate()).padStart(2, '0')
  return `${anio}-${mes}-${dia}`
}

export const useAuthorizationsStore = defineStore('authorizations', () => {
  // ==========================================
  // ESTADO (STATE)
  // ==========================================
  const pedidos = ref([])
  const total = ref(0)
  const page = ref(1)
  const pages = ref(1)
  const perPage = ref(10)

  // Fechas que tienen pedidos para iluminar el calendario
  const fechasConPedidos = ref({}) // Mapa { 'YYYY-MM-DD': { pendientes, autorizados, rechazados, total } }

  // Detalle del pedido en modal / panel de autorización
  const pedidoSeleccionado = ref(null)
  const decisiones = ref({}) // { [detalle_id]: boolean }

  // Catálogos
  const sectores = ref([])
  const tiposMenu = ref([])

  // Flags de carga y operación
  const cargandoPedidos = ref(false)
  const cargandoFechas = ref(false)
  const cargandoDetalle = ref(false)
  const guardando = ref(false)
  const rechazando = ref(false)
  const exportandoCsv = ref(false)

  // Mensajes de feedback
  const errorMsg = ref('')
  const exitoMsg = ref('')

  // Modo de navegación del calendario ('dia' | 'semana')
  const vistaModo = ref('dia')
  const fechaSeleccionada = ref(aFechaISO(new Date()))

  // Filtros de búsqueda
  const filtros = ref({
    sector_id: '',
    estado: '',
    tipo_comida: '',
    tipo_menu_id: '',
  })

  // ==========================================
  // GETTERS (COMPUTED)
  // ==========================================
  const sectoresActivos = computed(() => {
    return sectores.value.filter((s) => s.activo)
  })

  const rangoActual = computed(() => {
    if (vistaModo.value === 'dia') {
      return {
        desde: fechaSeleccionada.value,
        hasta: fechaSeleccionada.value,
      }
    }
    // Vista semanal: lunes a domingo de la semana de la fecha seleccionada
    const partes = fechaSeleccionada.value.split('-').map(Number)
    const base = new Date(partes[0], partes[1] - 1, partes[2])
    const dayOfWeek = base.getDay() // 0=Dom, 1=Lun...
    const diffToMonday = dayOfWeek === 0 ? -6 : 1 - dayOfWeek

    const lunes = new Date(base)
    lunes.setDate(base.getDate() + diffToMonday)

    const domingo = new Date(lunes)
    domingo.setDate(lunes.getDate() + 6)

    return {
      desde: aFechaISO(lunes),
      hasta: aFechaISO(domingo),
    }
  })

  // KPIs de la selección actual en el modal de detalle
  const kpisDetalle = computed(() => {
    if (!pedidoSeleccionado.value || !pedidoSeleccionado.value.detalles) {
      return { total: 0, regulares: 0, excepciones: 0, autorizados: 0, desautorizados: 0 }
    }
    const detalles = pedidoSeleccionado.value.detalles
    let autorizados = 0
    let regulares = 0
    let excepciones = 0

    detalles.forEach((d) => {
      if (d.condicion === 'regular') regulares++
      else excepciones++
      if (decisiones.value[d.id] === true) autorizados++
    })

    return {
      total: detalles.length,
      regulares,
      excepciones,
      autorizados,
      desautorizados: detalles.length - autorizados,
    }
  })

  // ==========================================
  // ACCIONES (ACTIONS)
  // ==========================================
  function limpiarMensajes() {
    errorMsg.value = ''
    exitoMsg.value = ''
  }

  async function cargarCatalogos() {
    try {
      const [resSectores, resMenus] = await Promise.allSettled([
        apiClient.get('/sectors/'),
        apiClient.get('/menu-types/'),
      ])

      if (resSectores.status === 'fulfilled' && Array.isArray(resSectores.value)) {
        sectores.value = resSectores.value
      }
      if (resMenus.status === 'fulfilled' && Array.isArray(resMenus.value)) {
        tiposMenu.value = resMenus.value
      }
    } catch (err) {
      console.error('Error al cargar catálogos:', err)
    }
  }

  /**
   * Consulta las fechas con pedidos para resaltar en el calendario del mes o rango.
   */
  async function cargarFechasConPedidos(fechaDesde, fechaHasta) {
    cargandoFechas.value = true
    try {
      const queryParams = new URLSearchParams({
        fecha_desde: fechaDesde,
        fecha_hasta: fechaHasta,
      })
      if (filtros.value.sector_id) queryParams.append('sector_id', filtros.value.sector_id)
      if (filtros.value.estado) queryParams.append('estado', filtros.value.estado)

      const data = await apiClient.get(`/authorization-dates?${queryParams.toString()}`)
      const mapa = {}
      if (Array.isArray(data)) {
        data.forEach((item) => {
          mapa[item.fecha] = item
        })
      }
      fechasConPedidos.value = mapa
    } catch (err) {
      console.error('Error al cargar fechas con pedidos:', err)
    } finally {
      cargandoFechas.value = false
    }
  }

  /**
   * Carga la lista paginada de pedidos según el período y los filtros activos.
   */
  async function cargarPedidos(nuevaPagina = 1, options = {}) {
    cargandoPedidos.value = true
    if (!options.mantenerMensajes) {
      limpiarMensajes()
    }

    try {
      const rango = rangoActual.value
      const queryParams = new URLSearchParams({
        fecha_desde: rango.desde,
        fecha_hasta: rango.hasta,
        page: String(nuevaPagina),
      })

      if (filtros.value.sector_id) queryParams.append('sector_id', filtros.value.sector_id)
      if (filtros.value.estado) queryParams.append('estado', filtros.value.estado)
      if (filtros.value.tipo_comida) queryParams.append('tipo_comida', filtros.value.tipo_comida)
      if (filtros.value.tipo_menu_id) queryParams.append('tipo_menu_id', filtros.value.tipo_menu_id)

      const res = await apiClient.get(`/authorizations?${queryParams.toString()}`)
      pedidos.value = res.items || []
      total.value = res.total || 0
      page.value = res.page || 1
      pages.value = res.pages || 1
      perPage.value = res.per_page || 10
    } catch (err) {
      errorMsg.value = err.message || 'Error al cargar los pedidos de comida.'
      pedidos.value = []
    } finally {
      cargandoPedidos.value = false
    }
  }

  /**
   * Carga el detalle completo nominado de un pedido específico.
   */
  async function cargarDetallePedido(id) {
    cargandoDetalle.value = true
    limpiarMensajes()
    try {
      const data = await apiClient.get(`/authorizations/${id}`)
      pedidoSeleccionado.value = data

      // Inicializar decisiones
      const mapaDecisiones = {}
      if (Array.isArray(data.detalles)) {
        data.detalles.forEach((d) => {
          // Si ya está autorizada -> true
          // Si no está autorizada -> false
          // Si está pendiente -> por defecto true para agilizar autorización
          mapaDecisiones[d.id] = d.estado_autorizacion !== 'no_autorizada'
        })
      }
      decisiones.value = mapaDecisiones
      return data
    } catch (err) {
      errorMsg.value = err.message || 'Error al obtener el detalle del pedido.'
      throw err
    } finally {
      cargandoDetalle.value = false
    }
  }

  // Atajos para modificar decisiones dentro del modal
  function autorizarTodos() {
    if (!pedidoSeleccionado.value?.detalles) return
    const nuevo = { ...decisiones.value }
    pedidoSeleccionado.value.detalles.forEach((d) => {
      nuevo[d.id] = true
    })
    decisiones.value = nuevo
  }

  function desmarcarTodos() {
    if (!pedidoSeleccionado.value?.detalles) return
    const nuevo = { ...decisiones.value }
    pedidoSeleccionado.value.detalles.forEach((d) => {
      nuevo[d.id] = false
    })
    decisiones.value = nuevo
  }

  function autorizarSoloRegulares() {
    if (!pedidoSeleccionado.value?.detalles) return
    const nuevo = { ...decisiones.value }
    pedidoSeleccionado.value.detalles.forEach((d) => {
      nuevo[d.id] = d.condicion === 'regular'
    })
    decisiones.value = nuevo
  }

  function setDecision(detalleId, autorizar) {
    decisiones.value = {
      ...decisiones.value,
      [detalleId]: autorizar,
    }
  }

  function toggleDecision(detalleId) {
    const estadoActual = !!decisiones.value[detalleId]
    decisiones.value = {
      ...decisiones.value,
      [detalleId]: !estadoActual,
    }
  }

  /**
   * Envía la autorización nominada con las decisiones marcadas.
   */
  async function guardarAutorizacion() {
    if (!pedidoSeleccionado.value) return
    guardando.value = true
    limpiarMensajes()

    try {
      const detallesPayload = (pedidoSeleccionado.value.detalles || []).map((d) => ({
        detalle_id: d.id,
        autorizado: Boolean(decisiones.value[d.id]),
      }))

      const payload = {
        detalles: detallesPayload,
        fecha_modificacion: pedidoSeleccionado.value.fecha_modificacion,
      }

      const eraAutorizado = pedidoSeleccionado.value.estado === 'autorizado'
      const idPedido = pedidoSeleccionado.value.id
      const cantAut = detallesPayload.filter((d) => d.autorizado).length
      const cantNoAut = detallesPayload.length - cantAut

      const res = await apiClient.put(
        `/authorizations/${idPedido}`,
        payload
      )

      if (cantAut === 0) {
        exitoMsg.value = `Pedido #${idPedido} actualizado: todas las solicitudes (${cantNoAut}) quedaron marcadas como no autorizadas.`
      } else if (eraAutorizado) {
        exitoMsg.value = `Autorización del pedido #${idPedido} corregida exitosamente (${cantAut} autorizadas, ${cantNoAut} no autorizadas).`
      } else {
        exitoMsg.value = `Pedido #${idPedido} autorizado exitosamente (${cantAut} autorizadas, ${cantNoAut} no autorizadas).`
      }
      pedidoSeleccionado.value = null

      // Recargar pedidos y fechas del calendario manteniendo el mensaje de éxito
      await Promise.all([
        cargarPedidos(page.value, { mantenerMensajes: true }),
        recargarCalendarioMes(),
      ])

      return res
    } catch (err) {
      const mensajeError = err.message || 'Error al autorizar el pedido.'
      if (err.status === 409 && pedidoSeleccionado.value?.id) {
        const idPedido = pedidoSeleccionado.value.id
        try {
          await Promise.all([
            cargarDetallePedido(idPedido),
            cargarPedidos(page.value, { mantenerMensajes: true }),
          ])
        } catch {
          // Si falla la recarga, conservamos el error original
        }
      }
      errorMsg.value = mensajeError
      throw err
    } finally {
      guardando.value = false
    }
  }

  /**
   * Rechaza el pedido completo con un motivo obligatorio.
   */
  async function rechazarPedido(id, motivo) {
    if (!motivo || !motivo.trim()) {
      errorMsg.value = 'Debe indicar obligatoriamente el motivo del rechazo.'
      return
    }

    rechazando.value = true
    limpiarMensajes()

    try {
      const res = await apiClient.post(`/authorizations/${id}/reject`, {
        motivo: motivo.trim(),
      })

      exitoMsg.value = `El pedido #${id} fue rechazado correctamente.`
      pedidoSeleccionado.value = null

      await Promise.all([
        cargarPedidos(page.value, { mantenerMensajes: true }),
        recargarCalendarioMes(),
      ])

      return res
    } catch (err) {
      errorMsg.value = err.message || 'Error al rechazar el pedido.'
      throw err
    } finally {
      rechazando.value = false
    }
  }

  function descargarBlobCSV(blob, nombreArchivo) {
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = nombreArchivo
    document.body.appendChild(link)
    link.click()
    link.remove()
    URL.revokeObjectURL(url)
  }

  /**
   * Exporta a CSV el detalle nominado de personas autorizadas para el período y filtros activos.
   */
  async function exportarPersonasCSV() {
    exportandoCsv.value = true
    limpiarMensajes()
    try {
      const rango = rangoActual.value
      const params = new URLSearchParams({
        fecha_desde: rango.desde,
        fecha_hasta: rango.hasta,
        formato: 'csv',
      })
      if (filtros.value.sector_id) params.append('sector_id', filtros.value.sector_id)
      if (filtros.value.tipo_comida) params.append('tipo_comida', filtros.value.tipo_comida)

      const blob = await apiClient.get(`/authorized-meals?${params.toString()}`)
      descargarBlobCSV(blob, `comidas_autorizadas_${rango.desde}_${rango.hasta}.csv`)
      exitoMsg.value = 'Listado de personas autorizadas exportado a CSV.'
    } catch (err) {
      errorMsg.value = err.message || 'No se pudo exportar el listado de personas autorizadas.'
    } finally {
      exportandoCsv.value = false
    }
  }

  /**
   * Exporta a CSV los totales pedidos vs. autorizados por sector respetando los filtros activos.
   */
  async function exportarTotalesCSV() {
    exportandoCsv.value = true
    limpiarMensajes()
    try {
      const rango = rangoActual.value
      const params = new URLSearchParams({
        fecha_desde: rango.desde,
        fecha_hasta: rango.hasta,
        agrupar_por: 'sector',
        formato: 'csv',
      })
      if (filtros.value.sector_id) params.append('sector_id', filtros.value.sector_id)
      if (filtros.value.tipo_comida) params.append('tipo_comida', filtros.value.tipo_comida)
      if (filtros.value.tipo_menu_id) params.append('tipo_menu_id', filtros.value.tipo_menu_id)
      if (filtros.value.estado) params.append('estado', filtros.value.estado)

      const blob = await apiClient.get(`/summaries/authorizations?${params.toString()}`)
      descargarBlobCSV(blob, `resumen_autorizaciones_${rango.desde}_${rango.hasta}.csv`)
      exitoMsg.value = 'Resumen de totales exportado a CSV.'
    } catch (err) {
      errorMsg.value = err.message || 'No se pudo exportar el resumen de totales.'
    } finally {
      exportandoCsv.value = false
    }
  }

  /**
   * Recarga las fechas del mes correspondiente a la fecha actual seleccionada.
   */
  async function recargarCalendarioMes() {
    const partes = fechaSeleccionada.value.split('-').map(Number)
    const primerDiaMes = new Date(partes[0], partes[1] - 1, 1)
    const ultimoDiaMes = new Date(partes[0], partes[1], 0)

    // Agregamos margen de una semana antes y después para calendarios de cuadrícula
    const desde = new Date(primerDiaMes)
    desde.setDate(desde.getDate() - 7)
    const hasta = new Date(ultimoDiaMes)
    hasta.setDate(hasta.getDate() + 7)

    await cargarFechasConPedidos(aFechaISO(desde), aFechaISO(hasta))
  }

  return {
    // State
    pedidos,
    total,
    page,
    pages,
    perPage,
    fechasConPedidos,
    pedidoSeleccionado,
    decisiones,
    sectores,
    tiposMenu,
    cargandoPedidos,
    cargandoFechas,
    cargandoDetalle,
    guardando,
    rechazando,
    exportandoCsv,
    errorMsg,
    exitoMsg,
    vistaModo,
    fechaSeleccionada,
    filtros,

    // Getters
    sectoresActivos,
    rangoActual,
    kpisDetalle,

    // Actions
    limpiarMensajes,
    cargarCatalogos,
    cargarFechasConPedidos,
    cargarPedidos,
    cargarDetallePedido,
    autorizarTodos,
    desmarcarTodos,
    autorizarSoloRegulares,
    setDecision,
    toggleDecision,
    guardarAutorizacion,
    rechazarPedido,
    exportarPersonasCSV,
    exportarTotalesCSV,
    recargarCalendarioMes,
  }
})

