import { ref, reactive, computed } from 'vue'
import { apiClient } from '@/services/apiClient'
import { useAuthStore } from '@/stores/auth'
import { useConfigStore } from '@/stores/config'
import { calculateMinDate } from '@/utils/dateAndText'

export function useRequestHistory() {
    const authStore = useAuthStore()
    const configStore = useConfigStore()

    // --- ESTADOS PRINCIPALES ---
    const loading = ref(true)
    const loadingError = ref(null)
    const items = ref([])
    const menuTypes = ref([])

    // --- PAGINACIÓN DEL SERVIDOR ---
    const pagination = reactive({
        page: 1,
        pages: 1,
        total: 0,
        per_page: 10,
    })

    // --- FILTROS DE BÚSQUEDA ---
    const filters = reactive({
        fecha_desde: '',
        fecha_hasta: '',
        estado: '',
        tipo_comida: '',
        tipo_menu_id: '',
    })

    // --- CONTEXTO DE SECTOR Y HORARIO DE CORTE ---
    const minEditableDate = ref('')
    const sectorName = computed(() => authStore.userSector || authStore.user?.sector || 'Sector')
    const cutoffTime = computed(() => configStore.horarioCorte || '18:00')

    // --- MODAL DE DETALLE DE PEDIDO ---
    const selectedOrder = ref(null)
    const loadingDetail = ref(false)
    const detailError = ref(null)

    // --- MODAL DE ELIMINACIÓN ---
    const orderToDelete = ref(null)
    const isDeleting = ref(false)
    const deleteError = ref(null)
    const feedbackMessage = ref(null)

    /**
     * Determina si un pedido todavía puede modificarse o eliminarse:
     * - Debe estar en estado 'confirmado'
     * - Su fecha_desde no debe haber superado el horario de corte (>= minEditableDate)
     */
    function canModifyOrDelete(order) {
        if (!order || order.estado !== 'confirmado') return false
        if (!minEditableDate.value) return true
        return order.fecha_desde >= minEditableDate.value
    }

    /**
     * Inicializa datos de usuario, configuración de corte y catálogo de menús.
     */
    async function initHistory() {
        loading.value = true
        loadingError.value = null

        try {
            if (!authStore.user?.sector || !authStore.user?.sector_id) {
                await authStore.fetchMe()
            }

            await configStore.fetchConfig()
            minEditableDate.value = calculateMinDate(configStore.horarioCorte)

            const menusData = await apiClient.get('/menu-types/').catch((err) => {
                console.warn('No se pudo cargar /menu-types en historial:', err)
                return []
            })
            if (Array.isArray(menusData)) {
                menuTypes.value = menusData
            }

            await fetchRequests(1)
        } catch (err) {
            console.error('Error al inicializar historial de pedidos:', err)
            loadingError.value = err.message || 'No se pudo cargar el historial de pedidos.'
            loading.value = false
        }
    }

    /**
     * Consulta paginada a GET /api/requests con los filtros activos.
     */
    async function fetchRequests(targetPage = pagination.page) {
        loading.value = true
        loadingError.value = null

        try {
            const params = new URLSearchParams()
            params.set('page', String(targetPage))

            if (filters.fecha_desde) params.set('fecha_desde', filters.fecha_desde)
            if (filters.fecha_hasta) params.set('fecha_hasta', filters.fecha_hasta)
            if (filters.estado) params.set('estado', filters.estado)
            if (filters.tipo_comida) params.set('tipo_comida', filters.tipo_comida)
            if (filters.tipo_menu_id) params.set('tipo_menu_id', String(filters.tipo_menu_id))

            const res = await apiClient.get(`/requests?${params.toString()}`)

            items.value = Array.isArray(res?.items) ? res.items : []
            pagination.page = res?.page || targetPage
            pagination.pages = res?.pages || 1
            pagination.total = res?.total || 0
            pagination.per_page = res?.per_page || 10
        } catch (err) {
            console.error('Error al consultar listado de pedidos:', err)
            const errorPayload = err.data?.error || err.data
            loadingError.value =
                errorPayload?.description || err.message || 'Error al obtener los pedidos del sector.'
        } finally {
            loading.value = false
        }
    }

    function applyFilters() {
        fetchRequests(1)
    }

    function resetFilters() {
        filters.fecha_desde = ''
        filters.fecha_hasta = ''
        filters.estado = ''
        filters.tipo_comida = ''
        filters.tipo_menu_id = ''
        fetchRequests(1)
    }

    function changePage(newPage) {
        if (newPage < 1 || newPage > pagination.pages || newPage === pagination.page) return
        fetchRequests(newPage)
    }

    /**
     * Obtiene el detalle completo de un pedido (GET /api/requests/<id>).
     */
    async function openOrderDetail(requestId) {
        loadingDetail.value = true
        detailError.value = null
        selectedOrder.value = { id: requestId }

        try {
            const detail = await apiClient.get(`/requests/${requestId}`)
            selectedOrder.value = detail
        } catch (err) {
            console.error(`Error al cargar detalle del pedido #${requestId}:`, err)
            const errorPayload = err.data?.error || err.data
            detailError.value =
                errorPayload?.description || err.message || 'No se pudo cargar el detalle del pedido.'
        } finally {
            loadingDetail.value = false
        }
    }

    function closeOrderDetail() {
        selectedOrder.value = null
        detailError.value = null
    }

    /**
     * Abre y ejecuta la eliminación de un pedido (DELETE /api/requests/<id>).
     */
    function promptDeleteOrder(order) {
        deleteError.value = null
        orderToDelete.value = order
    }

    function closeDeleteModal() {
        if (isDeleting.value) return
        orderToDelete.value = null
        deleteError.value = null
    }

    async function confirmDeleteOrder() {
        if (!orderToDelete.value) return
        const targetId = orderToDelete.value.id
        const targetDate = orderToDelete.value.fecha_desde

        isDeleting.value = true
        deleteError.value = null

        try {
            await apiClient.delete(`/requests/${targetId}`)
            orderToDelete.value = null
            feedbackMessage.value = `El pedido #${targetId} (${targetDate}) fue eliminado correctamente.`
            setTimeout(() => {
                feedbackMessage.value = null
            }, 5000)

            // Si borramos el último ítem de una página > 1, retrocedemos una página
            const nextPage = items.value.length === 1 && pagination.page > 1 ? pagination.page - 1 : pagination.page
            await fetchRequests(nextPage)
        } catch (err) {
            console.error(`Error al eliminar pedido #${targetId}:`, err)
            const errorPayload = err.data?.error || err.data
            deleteError.value =
                errorPayload?.description || err.message || 'No se pudo eliminar el pedido.'
        } finally {
            isDeleting.value = false
        }
    }

    return {
        // Estados
        loading,
        loadingError,
        items,
        menuTypes,
        pagination,
        filters,
        minEditableDate,
        sectorName,
        cutoffTime,
        selectedOrder,
        loadingDetail,
        detailError,
        orderToDelete,
        isDeleting,
        deleteError,
        feedbackMessage,

        // Acciones y helpers
        canModifyOrDelete,
        initHistory,
        fetchRequests,
        applyFilters,
        resetFilters,
        changePage,
        openOrderDetail,
        closeOrderDetail,
        promptDeleteOrder,
        closeDeleteModal,
        confirmDeleteOrder,
    }
}