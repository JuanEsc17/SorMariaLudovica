/**
 * @file useRequestOrder.js
 * @module composables/useRequestOrder
 * @description Composable central para la gestión del flujo de carga y edición de pedidos nominados
 * de comidas (rol Jefe de Servicio). Maneja estados reactivos de cupos, nómina de comensales,
 * cálculo de viandas regulares vs. excepciones, exclusión de días puntuales y persistencia contra la API.
 */

import { ref, computed, watch } from 'vue'
import { apiClient } from '@/services/apiClient'
import { useAuthStore } from '@/stores/auth'
import { useConfigStore } from '@/stores/config'
import {
    calculateMinDate,
    calculateDateRange,
    expandDateRange,
    groupConsecutiveDates,
    normalizeText,
    formatDate,
} from '@/utils/dateAndText'

/**
 * Composable para orquestar la carga y edición de pedidos de comidas.
 *
 * @function useRequestOrder
 * @returns {Object} Estados reactivos, propiedades computadas y métodos operativos para pedidos.
 */
export function useRequestOrder() {
    const authStore = useAuthStore()
    const configStore = useConfigStore()

    // --- ESTADOS DE CARGA Y CONTROL ---
    const loading = ref(true)
    const loadingError = ref(null)

    // --- MODO EDICIÓN ---
    const editingRequestId = ref(null)
    const loadingEditRequest = ref(false)
    const isEditMode = computed(() => Boolean(editingRequestId.value))

    // --- PARÁMETROS DEL PEDIDO Y EXCLUSIÓN DE DÍAS ---
    const periodicity = ref('diaria')
    const selectedDate = ref('')
    const minDate = ref('')
    const excludedDates = ref([])

    const sectorName = computed(() => authStore.userSector || authStore.user?.sector || 'Quirófano')
    const cutoffTime = computed(() => configStore.horarioCorte || '18:00')

    const calculatedDateRange = computed(() => {
        return calculateDateRange(periodicity.value, selectedDate.value)
    })

    // Días detallados del período actual con estado incluido/excluido
    const periodDays = computed(() => {
        const range = calculatedDateRange.value
        const days = expandDateRange(range.fecha_desde, range.fecha_hasta)
        return days.map((d) => ({
            ...d,
            excluded: excludedDates.value.includes(d.date),
        }))
    })

    // Fechas ISO efectivamente activas (no excluidas)
    const activeDates = computed(() => {
        return periodDays.value.filter((d) => !d.excluded).map((d) => d.date)
    })

    // Al cambiar periodicidad o fecha base, limpiamos exclusiones previas
    watch([periodicity, selectedDate], () => {
        excludedDates.value = []
    })

    /**
     * Alterna la exclusión de una fecha específica del período semanal o mensual.
     * No aplica durante el modo de edición de un pedido puntual.
     *
     * @param {string} isoDate - Fecha en formato ISO 'YYYY-MM-DD'.
     */
    function toggleExcludedDate(isoDate) {
        if (isEditMode.value) return
        if (excludedDates.value.includes(isoDate)) {
            excludedDates.value = excludedDates.value.filter((d) => d !== isoDate)
        } else {
            excludedDates.value = [...excludedDates.value, isoDate]
        }
    }

    /**
     * Alterna masivamente la exclusión de todos los días de fin de semana (sábados y domingos)
     * comprendidos dentro del período seleccionado.
     */
    function toggleWeekendsExclusion() {
        if (isEditMode.value) return
        const weekendDates = periodDays.value.filter((d) => d.isWeekend).map((d) => d.date)
        if (weekendDates.length === 0) return

        const allWeekendsExcluded = weekendDates.every((d) => excludedDates.value.includes(d))
        if (allWeekendsExcluded) {
            excludedDates.value = excludedDates.value.filter((d) => !weekendDates.includes(d))
        } else {
            const merged = new Set([...excludedDates.value, ...weekendDates])
            excludedDates.value = Array.from(merged)
        }
    }

    // --- CUPOS, PERSONAL Y CATÁLOGOS ---
    const sectorQuotas = ref({
        desayuno: 0,
        almuerzo: 0,
        merienda: 0,
        cena: 0,
    })

    const baseSectorPersonnel = ref([])
    const personnelList = ref([])
    const searchQuery = ref('')
    const menuTypes = ref([])
    const personnelTypes = ref([])

    // --- ESTADOS DE ENVÍO Y PLANTILLA ---
    const isSubmitting = ref(false)
    const submitError = ref(null)
    const conflictingRequests = ref([])
    const showSuccessModal = ref(false)
    const submitSuccessData = ref(null)
    const loadingPreviousTemplate = ref(false)
    const templateFeedbackMsg = ref(null)

    /**
     * Carga inicial de datos al ingresar a la pantalla de pedidos:
     * - Datos de sesión del usuario y sector asignado.
     * - Configuración general y horario de corte (`calculateMinDate`).
     * - Cupos del sector (`GET /api/quotas`), personal del sector (`GET /api/sectors/:id/personnel`),
     *   catálogo de tipos de menú (`GET /api/menu-types/`) y tipos de personal (`GET /api/personnel-types`).
     *
     * @async
     * @returns {Promise<void>}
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
                const mapped = personnelData.map((person) => ({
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
                baseSectorPersonnel.value = mapped
                personnelList.value = mapped.map((p) => ({ ...p, meals: { ...p.meals } }))
            }
        } catch (err) {
            console.error('Error al cargar datos iniciales de pedidos:', err)
            loadingError.value = err.message || 'Error al comunicarse con el servidor.'
        } finally {
            loading.value = false
        }
    }

    /**
     * Consulta el detalle completo de un pedido existente (`GET /api/requests/:id`) y activa el Modo Edición:
     * - Valida que el pedido se encuentre en estado 'confirmado'.
     * - Setea la periodicidad en 'diaria' y la fecha correspondiente al pedido.
     * - Precarga en memoria los comensales y viandas previamente asignadas (incluyendo residentes incorporados).
     *
     * @async
     * @param {number|string} requestId - Identificador numérico del pedido a editar.
     * @returns {Promise<void>}
     */
    async function loadOrderForEdit(requestId) {
        if (!requestId) return
        loadingEditRequest.value = true
        submitError.value = null
        conflictingRequests.value = []
        templateFeedbackMsg.value = null

        try {
            const pedido = await apiClient.get(`/requests/${requestId}`)

            if (pedido.estado && pedido.estado !== 'confirmado') {
                throw new Error(
                    `El pedido #${requestId} ya se encuentra en estado '${pedido.estado}' y no puede editarse.`
                )
            }

            editingRequestId.value = pedido.id
            periodicity.value = 'diaria'
            selectedDate.value = pedido.fecha_desde
            excludedDates.value = []

            const workingList = baseSectorPersonnel.value.map((p) => ({
                ...p,
                meals: { desayuno: false, almuerzo: false, merienda: false, cena: false },
            }))

            const detalles = Array.isArray(pedido.detalles) ? pedido.detalles : []

            detalles.forEach((det) => {
                let person = workingList.find((p) => p.id === det.personal_id)

                if (!person) {
                    person = {
                        id: det.personal_id,
                        dni: det.dni || '',
                        nombre: det.nombre || '',
                        apellido: det.apellido || '',
                        tipo: det.tipo_personal || 'Residente',
                        tipo_personal_id: null,
                        menu: det.tipo_menu || 'General',
                        tipo_menu_id: det.tipo_menu_id || null,
                        meals: { desayuno: false, almuerzo: false, merienda: false, cena: false },
                    }
                    workingList.push(person)
                }

                const mealKey = (det.tipo_comida || '').toLowerCase()
                if (mealKey in person.meals) {
                    person.meals[mealKey] = true
                }
            })

            personnelList.value = workingList
            searchQuery.value = ''
        } catch (err) {
            console.error(`Error al cargar el pedido #${requestId} para edición:`, err)
            const errorPayload = err.data?.error || err.data
            submitError.value =
                errorPayload?.description ||
                err.message ||
                `No se pudo abrir el pedido #${requestId} para editar.`
        } finally {
            loadingEditRequest.value = false
        }
    }

    /**
     * Sale del Modo Edición descartando cambios no guardados y resetea el formulario
     * a su estado de nueva carga con la fecha mínima permitida y personal fijo del sector.
     */
    function cancelEditMode() {
        editingRequestId.value = null
        submitError.value = null
        conflictingRequests.value = []
        templateFeedbackMsg.value = null
        excludedDates.value = []
        periodicity.value = 'diaria'
        selectedDate.value = minDate.value
        personnelList.value = baseSectorPersonnel.value.map((p) => ({
            ...p,
            meals: { desayuno: false, almuerzo: false, merienda: false, cena: false },
        }))
    }

    // --- CÁLCULOS EN TIEMPO REAL ---
    /**
     * Cantidad total de viandas seleccionadas agrupadas por tipo de comida (desayuno, almuerzo, merienda, cena).
     * @type {import('vue').ComputedRef<{ desayuno: number, almuerzo: number, merienda: number, cena: number }>}
     */
    const totalsByMeal = computed(() => {
        const totals = { desayuno: 0, almuerzo: 0, merienda: 0, cena: 0 }
        personnelList.value.forEach((person) => {
            Object.keys(person.meals).forEach((meal) => {
                if (person.meals[meal]) totals[meal]++
            })
        })
        return totals
    })

    /**
     * Resumen diario discriminado por tipo de comida y tipo de menú (General, Celíaco, Vegetariano).
     * Empleado para la vista previa detallada antes de confirmar el pedido.
     * @type {import('vue').ComputedRef<Array<{ meal: string, menu: string, count: number }>>}
     */
    const dailyMenuBreakdown = computed(() => {
        const mealsOrder = ['desayuno', 'almuerzo', 'merienda', 'cena']
        const result = []

        mealsOrder.forEach((meal) => {
            const byMenu = {}
            personnelList.value.forEach((p) => {
                if (p.meals[meal]) {
                    const menuLabel = p.menu || 'General'
                    byMenu[menuLabel] = (byMenu[menuLabel] || 0) + 1
                }
            })
            Object.entries(byMenu).forEach(([menu, count]) => {
                result.push({ meal, menu, count })
            })
        })

        return result
    })

    /**
     * Lista de comensales filtrada dinámicamente según el término de búsqueda ingresado.
     * Insensible a mayúsculas, tildes/acentos y comillas. Soporta múltiples palabras.
     * @type {import('vue').ComputedRef<Array<Object>>}
     */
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

    /**
     * Determina si la vianda asignada a una persona queda categorizada como 'REGULAR' o 'EXCEPCIÓN'.
     * Las asignaciones se consideran regulares en el orden de incorporación de la nómina hasta
     * completar el cupo del sector para esa comida; las que excedan el límite pasan a ser excepciones.
     *
     * @param {Object} person - Objeto del comensal.
     * @param {('desayuno'|'almuerzo'|'merienda'|'cena')} mealKey - Tipo de comida.
     * @returns {('REGULAR'|'EXCEPCIÓN'|null)} Estado de cupo de la vianda o null si no fue solicitada.
     */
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

    /**
     * Alterna la selección de una comida específica para todos los comensales de la tabla.
     * Si todos la tienen seleccionada, la desmarca para todos; caso contrario, la marca.
     *
     * @param {('desayuno'|'almuerzo'|'merienda'|'cena')} mealKey - Clave de la comida.
     */
    function toggleColumnMeal(mealKey) {
        const allChecked = personnelList.value.every((p) => p.meals[mealKey])
        const targetValue = !allChecked
        personnelList.value.forEach((p) => {
            p.meals[mealKey] = targetValue
        })
    }

    /**
     * Alterna la selección de todas las comidas para una persona determinada.
     * Si tiene las cuatro comidas marcadas, las desmarca todas; caso contrario, marca las cuatro.
     *
     * @param {Object} person - Comensal cuyas viandas se desean alternar.
     */
    function togglePersonAllMeals(person) {
        const allSelected = Object.values(person.meals).every(Boolean)
        const targetValue = !allSelected
        Object.keys(person.meals).forEach((meal) => {
            person.meals[meal] = targetValue
        })
    }

    /**
     * Añade una nueva persona (personal fijo o residente) a la lista activa del pedido.
     * Si es personal fijo, también se persiste en la lista base de planta del sector.
     *
     * @param {Object} personItem - Datos de la persona a incorporar.
     */
    function addPersonToOrderList(personItem) {
        if (personnelList.value.some((p) => p.id === personItem.id)) return
        const newEntry = {
            id: personItem.id,
            dni: personItem.dni,
            nombre: personItem.nombre,
            apellido: personItem.apellido,
            tipo: personItem.tipo,
            tipo_personal_id: personItem.tipo_personal_id || null,
            menu: personItem.menu || 'General',
            tipo_menu_id: personItem.tipo_menu_id || null,
            meals: {
                desayuno: false,
                almuerzo: false,
                merienda: false,
                cena: false,
            },
        }
        personnelList.value.push(newEntry)
        if (personItem.tipo !== 'Residente') {
            baseSectorPersonnel.value.push({ ...newEntry, meals: { ...newEntry.meals } })
        }
    }

    /**
     * Actualiza los datos nominativos y tipo de menú de una persona en la nómina del pedido.
     *
     * @param {Object} updatedData - Datos editados (id, nombre, apellido, dni, menu, tipo_menu_id).
     */
    function updatePersonInOrderList(updatedData) {
        const updateEntry = (list) => {
            const index = list.findIndex((p) => p.id === updatedData.id)
            if (index === -1) return

            const current = list[index]
            list[index] = {
                ...current,
                dni: updatedData.dni,
                nombre: updatedData.nombre,
                apellido: updatedData.apellido,
                menu: updatedData.menu,
                tipo_menu_id: updatedData.tipo_menu_id,
                tipo_personal_id: updatedData.tipo_personal_id ?? current.tipo_personal_id,
            }
        }

        updateEntry(personnelList.value)
        updateEntry(baseSectorPersonnel.value)
    }

    /**
     * Quita a una persona de la lista del pedido actual y de la lista base del sector.
     *
     * @param {number|string} personId - Identificador único de la persona.
     */
    function removePersonFromOrderList(personId) {
        personnelList.value = personnelList.value.filter((p) => p.id !== personId)
        baseSectorPersonnel.value = baseSectorPersonnel.value.filter((p) => p.id !== personId)
    }

    /**
     * Desmarca todas las comidas seleccionadas para todos los comensales y limpia mensajes de error.
     */
    function resetSelectedMeals() {
        submitError.value = null
        conflictingRequests.value = []
        personnelList.value.forEach((p) => {
            p.meals.desayuno = false
            p.meals.almuerzo = false
            p.meals.merienda = false
            p.meals.cena = false
        })
    }

    /**
     * Cierra el modal de confirmación de éxito. Si estaba en modo edición, sale de dicho modo.
     */
    function handleCloseSuccessModal() {
        showSuccessModal.value = false
        if (isEditMode.value) {
            cancelEditMode()
        }
    }

    /**
     * Cierra el modal de éxito e inicializa la vista para confeccionar un nuevo pedido en blanco.
     */
    function handleStartNewOrder() {
        showSuccessModal.value = false
        if (isEditMode.value) {
            cancelEditMode()
        } else {
            resetSelectedMeals()
        }
    }

    /**
     * Precarga la selección de comidas a partir del último pedido registrado del sector (`GET /api/requests?per_page=1`).
     * Permite agilizar la carga diaria recuperando las viandas del personal del pedido previo.
     *
     * @async
     * @returns {Promise<void>}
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
     * Valida, construye el payload nominado y envía la solicitud a la API:
     * - En creación: envía `POST /api/requests`. Si se excluyeron días intermedios, particiona
     *   el período en bloques consecutivos y previene cargas parciales si detecta colisiones de fechas.
     * - En edición: envía `PUT /api/requests/:id` actualizando las viandas del pedido confirmado.
     * - Procesa respuestas exitosas (`201` / `200`) calculando estadísticas de viandas regulares y excepciones.
     * - Maneja errores de negocio (400 corte superado, 409 pedidos en conflicto con sus IDs y fechas).
     *
     * @async
     * @returns {Promise<void>}
     */
    async function submitRequest() {
        submitError.value = null
        conflictingRequests.value = []

        if (!selectedDate.value) {
            submitError.value = 'Debe seleccionar una fecha de inicio para el pedido.'
            return
        }

        if (selectedDate.value < minDate.value) {
            submitError.value = `La fecha mínima permitida para registrar pedidos es ${minDate.value} debido al horario de corte.`
            return
        }

        if (!isEditMode.value && activeDates.value.length === 0) {
            submitError.value = 'Debe mantener al menos un día activo en el período seleccionado.'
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
            submitError.value =
                'Debe seleccionar al menos una comida para al menos un comensal antes de confirmar el pedido.'
            return
        }

        isSubmitting.value = true

        try {
            let pedidosCreados = []
            let fechaDesdeFinal = selectedDate.value
            let fechaHastaFinal = selectedDate.value

            if (isEditMode.value) {
                const payload = {
                    periodicidad: 'diaria',
                    fecha_desde: selectedDate.value,
                    fecha_hasta: selectedDate.value,
                    comidas: comidasPayload,
                }
                const res = await apiClient.put(`/requests/${editingRequestId.value}`, payload)
                pedidosCreados = Array.isArray(res) ? res : [res]
            } else {
                const fechasActivas = activeDates.value
                fechaDesdeFinal = fechasActivas[0]
                fechaHastaFinal = fechasActivas[fechasActivas.length - 1]
                const blocks = groupConsecutiveDates(fechasActivas)

                // Si hay más de un bloque por exclusión de días intermedios, pre-verificamos
                // que ninguno de los días activos tenga ya un pedido existente para evitar cargas parciales.
                if (blocks.length > 1) {
                    const checkRes = await apiClient
                        .get(`/requests?fecha_desde=${fechaDesdeFinal}&fecha_hasta=${fechaHastaFinal}&per_page=100`)
                        .catch(() => null)

                    const existentes = (checkRes?.items || []).filter(
                        (p) => p.estado !== 'rechazado' && fechasActivas.includes(p.fecha_desde)
                    )

                    if (existentes.length > 0) {
                        conflictingRequests.value = existentes.map((p) => ({
                            fecha: p.fecha_desde,
                            request_id: p.id,
                        }))
                        const desc = existentes.map((p) => `${formatDate(p.fecha_desde)} (pedido #${p.id})`).join(', ')
                        submitError.value = `Ya existen pedidos registrados para este sector en las siguientes fechas: ${desc}. Puede abrir el pedido existente desde los botones inferiores para editar sus viandas.`
                        return
                    }
                }

                for (const block of blocks) {
                    const blockPayload = {
                        periodicidad: block.dias === 1 ? 'diaria' : periodicity.value,
                        fecha_desde: block.fecha_desde,
                        fecha_hasta: block.fecha_hasta,
                        comidas: comidasPayload,
                    }
                    const res = await apiClient.post('/requests', blockPayload)
                    const creadosBloque = Array.isArray(res) ? res : [res]
                    pedidosCreados.push(...creadosBloque)
                }
            }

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
                isEdit: isEditMode.value,
                pedidos: pedidosCreados,
                cantidadDias: pedidosCreados.length,
                fechaDesde: fechaDesdeFinal,
                fechaHasta: fechaHastaFinal,
                totalViandas: totalViandasSeleccionadas * pedidosCreados.length,
                regulares: totalRegulares,
                excepciones: totalExcepciones,
                periodicidad: periodicity.value,
            }

            showSuccessModal.value = true
        } catch (err) {
            console.error('Error al registrar pedido en la API:', err)
            let errorMsg = isEditMode.value
                ? 'No se pudo actualizar el pedido.'
                : 'No se pudo registrar el pedido.'

            const errorPayload = err.data?.error || err.data

            if (errorPayload?.description) {
                errorMsg = errorPayload.description
            } else if (err.message) {
                errorMsg = err.message
            }

            const rawDetails = errorPayload?.details
            if (Array.isArray(rawDetails)) {
                conflictingRequests.value = rawDetails.filter(
                    (d) => typeof d === 'object' && d?.request_id
                )
            }

            if (conflictingRequests.value.length === 0) {
                const matches = [...errorMsg.matchAll(/(\d{4}-\d{2}-\d{2})\s*\(pedido\s*#(\d+)\)/gi)]
                if (matches.length > 0) {
                    conflictingRequests.value = matches.map((m) => ({
                        fecha: m[1],
                        request_id: Number(m[2]),
                    }))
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
        editingRequestId,
        loadingEditRequest,
        isEditMode,
        periodicity,
        selectedDate,
        minDate,
        excludedDates,
        periodDays,
        activeDates,
        sectorName,
        cutoffTime,
        calculatedDateRange,
        sectorQuotas,
        personnelList,
        searchQuery,
        menuTypes,
        personnelTypes,
        totalsByMeal,
        dailyMenuBreakdown,
        filteredPersonnel,
        isSubmitting,
        submitError,
        conflictingRequests,
        showSuccessModal,
        submitSuccessData,
        loadingPreviousTemplate,
        templateFeedbackMsg,

        // Acciones
        loadInitialData,
        loadOrderForEdit,
        cancelEditMode,
        toggleExcludedDate,
        toggleWeekendsExclusion,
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