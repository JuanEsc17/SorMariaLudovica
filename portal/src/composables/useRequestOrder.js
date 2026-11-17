import { ref, computed } from 'vue'
import { apiClient } from '@/services/apiClient'
import { useAuthStore } from '@/stores/auth'
import { useConfigStore } from '@/stores/config'
import { calculateMinDate, calculateDateRange, normalizeText } from '@/utils/dateAndText'

export function useRequestOrder() {
    const authStore = useAuthStore()
    const configStore = useConfigStore()

    // --- ESTADOS DE CARGA Y CONTROL ---
    const loading = ref(true)
    const loadingError = ref(null)

    // --- PARÁMETROS DEL PEDIDO ---
    const periodicity = ref('diaria')
    const selectedDate = ref('')
    const minDate = ref('')

    const sectorName = computed(() => authStore.userSector || authStore.user?.sector || 'Quirófano')
    const cutoffTime = computed(() => configStore.horarioCorte || '18:00')

    const calculatedDateRange = computed(() => {
        return calculateDateRange(periodicity.value, selectedDate.value)
    })

    // --- CUPOS, PERSONAL Y CATÁLOGOS ---
    const sectorQuotas = ref({
        desayuno: 0,
        almuerzo: 0,
        merienda: 0,
        cena: 0,
    })

    const personnelList = ref([])
    const searchQuery = ref('')
    const menuTypes = ref([])
    const personnelTypes = ref([])

    // --- ESTADOS DE ENVÍO Y PLANTILLA ---
    const isSubmitting = ref(false)
    const submitError = ref(null)
    const showSuccessModal = ref(false)
    const submitSuccessData = ref(null)
    const loadingPreviousTemplate = ref(false)
    const templateFeedbackMsg = ref(null)

    /**
     * Carga inicial de datos al entrar a la pantalla.
     */
    async function loadInitialData() {
        loading.value = true
        loadingError.value = null

        try {
            if (!authStore.user?.sector || !authStore.user?.sector_id) {
                await authStore.fetchMe()
            }

            const sectorId = authStore.user?.sector_id
            if (!sectorId) {
                throw new Error('El usuario autenticado no tiene un sector asignado en el sistema.')
            }

            await configStore.fetchConfig()
            minDate.value = calculateMinDate(configStore.horarioCorte)
            if (!selectedDate.value || selectedDate.value < minDate.value) {
                selectedDate.value = minDate.value
            }

            const [quotasData, personnelData, menusData, typesData] = await Promise.all([
                apiClient.get('/quotas'),
                apiClient.get(`/sectors/${sectorId}/personnel`),
                apiClient.get('/menu-types/').catch((err) => {
                    console.warn('No se pudo cargar /menu-types en carga inicial:', err)
                    return []
                }),
                apiClient.get('/personnel-types').catch((err) => {
                    console.warn('No se pudo cargar /personnel-types en carga inicial:', err)
                    return []
                }),
            ])

            if (Array.isArray(menusData) && menusData.length > 0) {
                menuTypes.value = menusData
            }
            if (Array.isArray(typesData) && typesData.length > 0) {
                personnelTypes.value = typesData
            }

            const mappedQuotas = { desayuno: 0, almuerzo: 0, merienda: 0, cena: 0 }
            if (Array.isArray(quotasData)) {
                quotasData.forEach((q) => {
                    const mealKey = (q.tipo_comida || '').toLowerCase()
                    if (mealKey in mappedQuotas) {
                        mappedQuotas[mealKey] = Number(q.cantidad) || 0
                    }
                })
            }
            sectorQuotas.value = mappedQuotas

            if (Array.isArray(personnelData)) {
                personnelList.value = personnelData.map((person) => ({
                    id: person.id,
                    dni: person.dni,
                    nombre: person.nombre,
                    apellido: person.apellido,
                    tipo: person.tipo_personal || 'Personal Fijo',
                    tipo_personal_id: person.tipo_personal_id || null,
                    menu: person.tipo_menu || 'General',
                    tipo_menu_id: person.tipo_menu_id || null,
                    meals: {
                        desayuno: false,
                        almuerzo: false,
                        merienda: false,
                        cena: false,
                    },
                }))
            }
        } catch (err) {
            console.error('Error al cargar datos iniciales de pedidos:', err)
            loadingError.value = err.message || 'Error al comunicarse con el servidor.'
        } finally {
            loading.value = false
        }
    }

    // --- CÁLCULOS EN TIEMPO REAL ---
    const totalsByMeal = computed(() => {
        const totals = { desayuno: 0, almuerzo: 0, merienda: 0, cena: 0 }
        personnelList.value.forEach((person) => {
            Object.keys(person.meals).forEach((meal) => {
                if (person.meals[meal]) totals[meal]++
            })
        })
        return totals
    })

    const filteredPersonnel = computed(() => {
        const q = normalizeText(searchQuery.value)
        if (!q) return personnelList.value

        const words = q.split(/\s+/).filter(Boolean)

        return personnelList.value.filter((p) => {
            const haystack = normalizeText(
                `${p.nombre} ${p.apellido} ${p.apellido} ${p.nombre} ${p.dni} ${p.tipo} ${p.menu}`
            )
            return words.every((word) => haystack.includes(word))
        })
    })

    function getItemStatus(person, mealKey) {
        if (!person || !person.meals || !person.meals[mealKey]) return null

        const personIndex = personnelList.value.findIndex((p) => p.id === person.id)
        if (personIndex === -1) return null

        let countBefore = 0
        for (let i = 0; i < personIndex; i++) {
            if (personnelList.value[i].meals[mealKey]) {
                countBefore++
            }
        }

        const quotaLimit = sectorQuotas.value[mealKey] || 0
        return countBefore < quotaLimit ? 'REGULAR' : 'EXCEPCIÓN'
    }

    function toggleColumnMeal(mealKey) {
        const allChecked = personnelList.value.every((p) => p.meals[mealKey])
        const targetValue = !allChecked
        personnelList.value.forEach((p) => {
            p.meals[mealKey] = targetValue
        })
    }

    function togglePersonAllMeals(person) {
        const allSelected = Object.values(person.meals).every(Boolean)
        const targetValue = !allSelected
        Object.keys(person.meals).forEach((meal) => {
            person.meals[meal] = targetValue
        })
    }

    function addPersonToOrderList(personItem) {
        if (personnelList.value.some((p) => p.id === personItem.id)) return
        personnelList.value.push({
            id: personItem.id,
            dni: personItem.dni,
            nombre: personItem.nombre,
            apellido: personItem.apellido,
            tipo: personItem.tipo,
            menu: personItem.menu || 'General',
            meals: {
                desayuno: false,
                almuerzo: false,
                merienda: false,
                cena: false,
            },
        })
    }

    function updatePersonInOrderList(updatedData) {
        const index = personnelList.value.findIndex((p) => p.id === updatedData.id)
        if (index === -1) return

        const current = personnelList.value[index]
        personnelList.value[index] = {
            ...current,
            dni: updatedData.dni,
            nombre: updatedData.nombre,
            apellido: updatedData.apellido,
            menu: updatedData.menu,
            tipo_menu_id: updatedData.tipo_menu_id,
            tipo_personal_id: updatedData.tipo_personal_id ?? current.tipo_personal_id,
        }
    }

    function removePersonFromOrderList(personId) {
        personnelList.value = personnelList.value.filter((p) => p.id !== personId)
    }

    function resetSelectedMeals() {
        submitError.value = null
        personnelList.value.forEach((p) => {
            p.meals.desayuno = false
            p.meals.almuerzo = false
            p.meals.merienda = false
            p.meals.cena = false
        })
    }

    function handleCloseSuccessModal() {
        showSuccessModal.value = false
    }

    function handleStartNewOrder() {
        showSuccessModal.value = false
        resetSelectedMeals()
    }

    /**
     * Precarga la selección de comidas a partir del último pedido registrado del sector.
     */
    async function loadPreviousTemplate() {
        templateFeedbackMsg.value = null
        loadingPreviousTemplate.value = true

        try {
            const res = await apiClient.get('/requests?per_page=1')
            const items = res?.items || (Array.isArray(res) ? res : [])

            if (items.length === 0) {
                templateFeedbackMsg.value = 'No se encontraron pedidos previos registrados para este sector.'
                setTimeout(() => {
                    templateFeedbackMsg.value = null
                }, 4000)
                return
            }

            const lastRequestId = items[0].id
            const pedidoCompleto = await apiClient.get(`/requests/${lastRequestId}`)
            const detalles = pedidoCompleto?.detalles || []

            if (detalles.length === 0) {
                templateFeedbackMsg.value = `El pedido anterior (#${lastRequestId}) no contiene comensales.`
                setTimeout(() => {
                    templateFeedbackMsg.value = null
                }, 4000)
                return
            }

            resetSelectedMeals()

            let viandasMarcadas = 0
            detalles.forEach((det) => {
                const person = personnelList.value.find((p) => p.id === det.personal_id)
                const mealKey = (det.tipo_comida || '').toLowerCase()
                if (person && mealKey in person.meals) {
                    person.meals[mealKey] = true
                    viandasMarcadas++
                }
            })

            templateFeedbackMsg.value = `¡Plantilla cargada con éxito del pedido #${lastRequestId}! Se marcaron ${viandasMarcadas} viandas.`
            setTimeout(() => {
                templateFeedbackMsg.value = null
            }, 4500)
        } catch (err) {
            console.warn('Error al cargar plantilla previa:', err)
            templateFeedbackMsg.value = 'No se pudo cargar la plantilla previa del pedido.'
            setTimeout(() => {
                templateFeedbackMsg.value = null
            }, 4000)
        } finally {
            loadingPreviousTemplate.value = false
        }
    }

    /**
     * Confirmar y persistir el pedido en el backend vía POST /api/requests
     */
    async function submitRequest() {
        submitError.value = null

        if (!selectedDate.value) {
            submitError.value = 'Debe seleccionar una fecha de inicio para el pedido.'
            return
        }

        if (selectedDate.value < minDate.value) {
            submitError.value = `La fecha mínima permitida para registrar pedidos es ${minDate.value} debido al horario de corte.`
            return
        }

        const comidasPayload = {
            desayuno: [],
            almuerzo: [],
            merienda: [],
            cena: [],
        }

        let totalViandasSeleccionadas = 0

        personnelList.value.forEach((person) => {
            ;['desayuno', 'almuerzo', 'merienda', 'cena'].forEach((mealKey) => {
                if (person.meals[mealKey]) {
                    comidasPayload[mealKey].push(person.id)
                    totalViandasSeleccionadas++
                }
            })
        })

        if (totalViandasSeleccionadas === 0) {
            submitError.value = 'Debe seleccionar al menos una comida para al menos un comensal antes de confirmar el pedido.'
            return
        }

        const dateRange = calculatedDateRange.value
        const payload = {
            periodicidad: periodicity.value,
            fecha_desde: dateRange.fecha_desde,
            fecha_hasta: dateRange.fecha_hasta,
            comidas: comidasPayload,
        }

        isSubmitting.value = true

        try {
            const res = await apiClient.post('/requests', payload)
            const pedidosCreados = Array.isArray(res) ? res : [res]

            let totalRegulares = 0
            let totalExcepciones = 0

            pedidosCreados.forEach((p) => {
                if (Array.isArray(p.detalles)) {
                    p.detalles.forEach((d) => {
                        if (d.condicion === 'regular') totalRegulares++
                        else if (d.condicion === 'excepcion') totalExcepciones++
                    })
                }
            })

            submitSuccessData.value = {
                pedidos: pedidosCreados,
                cantidadDias: pedidosCreados.length,
                fechaDesde: dateRange.fecha_desde,
                fechaHasta: dateRange.fecha_hasta,
                totalViandas: totalViandasSeleccionadas * pedidosCreados.length,
                regulares: totalRegulares,
                excepciones: totalExcepciones,
                periodicidad: periodicity.value,
            }

            showSuccessModal.value = true
        } catch (err) {
            console.error('Error al registrar pedido en la API:', err)
            let errorMsg = 'No se pudo registrar el pedido.'

            if (err.data?.description) {
                errorMsg = err.data.description
            } else if (err.message) {
                errorMsg = err.message
            }

            errorMsg = errorMsg
                .replace(
                    /Para agregar comidas o personas use PUT \/api\/requests\/\{request_id\}\./gi,
                    'Para agregar comidas o modificar las viandas de esas fechas, edite el pedido existente.'
                )
                .replace(/PUT \/api\/requests\/\{request_id\}/gi, 'la edición del pedido')

            if (
                err.data?.details &&
                !errorMsg.includes('Fechas afectadas') &&
                !errorMsg.includes('siguientes fechas')
            ) {
                if (typeof err.data.details === 'string') {
                    errorMsg += ` Detalle: ${err.data.details}`
                } else if (Array.isArray(err.data.details)) {
                    const detailsStr = err.data.details
                        .map((d) => (typeof d === 'object' && d?.fecha ? `${d.fecha} (pedido #${d.request_id})` : d))
                        .join(', ')
                    errorMsg += ` Fechas afectadas: ${detailsStr}`
                }
            }

            submitError.value = errorMsg
        } finally {
            isSubmitting.value = false
        }
    }

    return {
        // Estados
        loading,
        loadingError,
        periodicity,
        selectedDate,
        minDate,
        sectorName,
        cutoffTime,
        calculatedDateRange,
        sectorQuotas,
        personnelList,
        searchQuery,
        menuTypes,
        personnelTypes,
        totalsByMeal,
        filteredPersonnel,
        isSubmitting,
        submitError,
        showSuccessModal,
        submitSuccessData,
        loadingPreviousTemplate,
        templateFeedbackMsg,

        // Acciones
        loadInitialData,
        getItemStatus,
        toggleColumnMeal,
        togglePersonAllMeals,
        addPersonToOrderList,
        updatePersonInOrderList,
        removePersonFromOrderList,
        resetSelectedMeals,
        handleCloseSuccessModal,
        handleStartNewOrder,
        loadPreviousTemplate,
        submitRequest,
    }
}