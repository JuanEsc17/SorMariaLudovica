<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { apiClient } from '@/services/apiClient'
import { useAuthStore } from '@/stores/auth'
import { useConfigStore } from '@/stores/config'

const authStore = useAuthStore()
const configStore = useConfigStore()

// --- ESTADOS DE CARGA Y CONTROL ---
const loading = ref(true)
const loadingError = ref(null)

// --- ESTADOS DE LA VISTA ---
const periodicity = ref('diaria')
const selectedDate = ref('')
const minDate = ref('')

// Sector y horario de corte calculados desde los stores
const sectorName = computed(() => authStore.userSector || authStore.user?.sector || 'Quirófano')
const cutoffTime = computed(() => configStore.horarioCorte || '18:00')

// Cupos asignados al sector (se cargan desde GET /api/quotas)
const sectorQuotas = ref({
  desayuno: 0,
  almuerzo: 0,
  merienda: 0,
  cena: 0,
})

// Listado de personal del sector y residentes agregados
const personnelList = ref([])

// Buscador de personal en la tabla principal
const searchQuery = ref('')

// Catálogos auxiliares para el modal
const menuTypes = ref([])
const personnelTypes = ref([])

// --- MODAL DE INCORPORAR PERSONAL ---
const showPersonnelModal = ref(false)
const modalActiveTab = ref('residente') // 'residente' | 'fijo'

// Estados de la solapa "Buscar Residente"
const residentQuery = ref('')
const searchingResidents = ref(false)
const residentResults = ref([])
const residentSuccessMsg = ref(null)

// Estados de la solapa "Nuevo Personal Fijo"
const newPersonForm = ref({
  dni: '',
  nombre: '',
  apellido: '',
  tipo_menu_id: '',
})
const creatingPerson = ref(false)
const createPersonError = ref(null)
const createPersonSuccess = ref(null)

/**
 * Calcula la fecha mínima seleccionable según el horario de corte del sistema.
 */
function calculateMinDate(cutoffTimeString) {
  const now = new Date()
  const [cHours, cMinutes] = (cutoffTimeString || '18:00').split(':').map(Number)

  const cutoffToday = new Date()
  cutoffToday.setHours(cHours || 18, cMinutes || 0, 0, 0)

  const targetDate = new Date()
  if (now < cutoffToday) {
    targetDate.setDate(targetDate.getDate() + 1)
  } else {
    targetDate.setDate(targetDate.getDate() + 2)
  }

  return targetDate.toISOString().split('T')[0]
}

/**
 * Carga inicial de datos al entrar a la pantalla:
 */
async function loadInitialData() {
  loading.value = true
  loadingError.value = null

  try {
    // 1. Asegurar datos completos y actualizados del usuario y su sector
    if (!authStore.user?.sector || !authStore.user?.sector_id) {
      await authStore.fetchMe()
    }

    const sectorId = authStore.user?.sector_id
    if (!sectorId) {
      throw new Error('El usuario autenticado no tiene un sector asignado en el sistema.')
    }

    // 2. Obtener configuración general y horario de corte
    await configStore.fetchConfig()
    minDate.value = calculateMinDate(configStore.horarioCorte)
    if (!selectedDate.value || selectedDate.value < minDate.value) {
      selectedDate.value = minDate.value
    }

    // 3. Ejecutar peticiones en paralelo: cupos, personal y catálogos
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

    // Guardar catálogos
    if (Array.isArray(menusData) && menusData.length > 0) {
      menuTypes.value = menusData
      if (!newPersonForm.value.tipo_menu_id && menusData[0]?.id) {
        newPersonForm.value.tipo_menu_id = menusData[0].id
      }
    }
    if (Array.isArray(typesData) && typesData.length > 0) {
      personnelTypes.value = typesData
    }

    // Mapear cupos obtenidos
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

    // Mapear personal del sector
    if (Array.isArray(personnelData)) {
      personnelList.value = personnelData.map((person) => ({
        id: person.id,
        dni: person.dni,
        nombre: person.nombre,
        apellido: person.apellido,
        tipo: person.tipo_personal || 'Personal Fijo',
        menu: person.tipo_menu || 'General',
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

onMounted(() => {
  loadInitialData()
})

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

/**
 * Normaliza texto eliminando acentos/tildes, comillas y convirtiendo a minúsculas.
 */
function normalizeText(str) {
  if (!str) return ''
  return String(str)
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase()
    .replace(/['"""''`´]/g, '')
    .trim()
}

// Lista filtrada dinámicamente por el buscador principal.
// Insensible a mayúsculas, acentos y comillas. Soporta búsqueda multi-palabra.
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
 * Determina si una solicitud queda como REGULAR o EXCEPCIÓN según el cupo.
 * Usa la posición real en personnelList (no en filteredPersonnel) para respetar el orden de carga.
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

// Acción masiva por columna: alternar comida para todas las personas
function toggleColumnMeal(mealKey) {
  const allChecked = personnelList.value.every((p) => p.meals[mealKey])
  const targetValue = !allChecked
  personnelList.value.forEach((p) => {
    p.meals[mealKey] = targetValue
  })
}

// Acción masiva por fila: marcar/desmarcar todas las comidas de una persona
function togglePersonAllMeals(person) {
  const allSelected = Object.values(person.meals).every(Boolean)
  const targetValue = !allSelected
  Object.keys(person.meals).forEach((meal) => {
    person.meals[meal] = targetValue
  })
}

// --- FUNCIONES DEL MODAL DE INCORPORAR PERSONAL ---
async function openPersonnelModal() {
  residentSuccessMsg.value = null
  createPersonError.value = null
  createPersonSuccess.value = null
  showPersonnelModal.value = true

  // Asegurar catálogos cargados si estuviesen vacíos
  if (menuTypes.value.length === 0) {
    try {
      const m = await apiClient.get('/menu-types/')
      if (Array.isArray(m) && m.length > 0) {
        menuTypes.value = m
        if (!newPersonForm.value.tipo_menu_id && m[0]?.id) {
          newPersonForm.value.tipo_menu_id = m[0].id
        }
      }
    } catch (e) {
      console.warn('Reintento de carga /menu-types:', e)
    }
  }

  if (personnelTypes.value.length === 0) {
    try {
      const t = await apiClient.get('/personnel-types')
      if (Array.isArray(t) && t.length > 0) personnelTypes.value = t
    } catch (e) {
      console.warn('Reintento de carga /personnel-types:', e)
    }
  }

  // Si abrimos la solapa de residentes, buscamos residentes disponibles
  if (modalActiveTab.value === 'residente') {
    searchResidents()
  }
}

function closePersonnelModal() {
  showPersonnelModal.value = false
  residentSuccessMsg.value = null
  createPersonError.value = null
  createPersonSuccess.value = null
}

// 1. Solapa Buscar Residente
async function searchResidents() {
  if (residentDebounceTimer) {
    clearTimeout(residentDebounceTimer)
  }
  searchingResidents.value = true
  residentSuccessMsg.value = null
  try {
    const term = residentQuery.value.trim()
    const queryParams = new URLSearchParams()
    if (term) queryParams.set('q', term)
    queryParams.set('per_page', '100') // Solicitar suficiente para abarcar los residentes activos

    const endpoint = `/personnel?${queryParams.toString()}`
    const res = await apiClient.get(endpoint)
    const items = res?.items || (Array.isArray(res) ? res : [])

    // Filtramos solo los que son de tipo "Residente"
    residentResults.value = items.filter(
      (p) => (p.tipo_personal || '').toLowerCase() === 'residente'
    )
  } catch (err) {
    console.error('Error al buscar residentes:', err)
    residentResults.value = []
  } finally {
    searchingResidents.value = false
  }
}

let residentDebounceTimer = null

// Búsqueda dinámica en tiempo real:
// A medida que el usuario ingresa o borra caracteres, busca automáticamente con debounce de 250ms.
// Si el campo queda completamente vacío, refresca de inmediato la lista de todos los residentes.
watch(residentQuery, (newVal) => {
  if (residentDebounceTimer) {
    clearTimeout(residentDebounceTimer)
  }

  if (!newVal || newVal.trim() === '') {
    searchResidents()
    return
  }

  residentDebounceTimer = setTimeout(() => {
    searchResidents()
  }, 250)
})

function clearResidentSearch() {
  if (residentDebounceTimer) {
    clearTimeout(residentDebounceTimer)
  }
  residentQuery.value = ''
  searchResidents()
}

// Verifica si una persona ya está en la tabla de pedidos
function isPersonInList(personId) {
  return personnelList.value.some((p) => p.id === personId)
}

// Incorporar un residente a la tabla de comensales del pedido
function addResidentToOrder(resident) {
  if (isPersonInList(resident.id)) return

  personnelList.value.push({
    id: resident.id,
    dni: resident.dni,
    nombre: resident.nombre,
    apellido: resident.apellido,
    tipo: 'Residente',
    menu: resident.tipo_menu || 'General',
    meals: {
      desayuno: false,
      almuerzo: false,
      merienda: false,
      cena: false,
    },
  })

  residentSuccessMsg.value = `¡${resident.nombre} ${resident.apellido} fue incorporado al pedido!`
  setTimeout(() => {
    residentSuccessMsg.value = null
  }, 4000)
}

// 2. Solapa Crear Nuevo Personal Fijo
async function handleCreatePersonalFijo() {
  createPersonError.value = null
  createPersonSuccess.value = null

  // Validaciones del cliente
  if (!newPersonForm.value.dni || !newPersonForm.value.nombre || !newPersonForm.value.apellido) {
    createPersonError.value = 'Por favor complete todos los campos obligatorios.'
    return
  }

  if (!/^\d+$/.test(newPersonForm.value.dni.trim())) {
    createPersonError.value = 'El DNI debe contener únicamente números.'
    return
  }

  if (!newPersonForm.value.tipo_menu_id) {
    createPersonError.value = 'Debe seleccionar un tipo de menú por defecto.'
    return
  }

  // Encontrar el ID del tipo "Personal Fijo"
  const tipoFijoObj = personnelTypes.value.find(
    (t) => (t.nombre || '').toLowerCase().includes('fijo')
  )
  const tipoPersonalId = tipoFijoObj?.id || 1

  creatingPerson.value = true

  try {
    const payload = {
      dni: newPersonForm.value.dni.trim(),
      nombre: newPersonForm.value.nombre.trim(),
      apellido: newPersonForm.value.apellido.trim(),
      tipo_personal_id: tipoPersonalId,
      tipo_menu_id: Number(newPersonForm.value.tipo_menu_id),
      sector_id: authStore.user.sector_id,
    }

    const res = await apiClient.post('/personnel', payload)
    const nuevo = res?.personnel || res

    // Obtener nombre del menú
    const selectedMenu = menuTypes.value.find(
      (m) => m.id === Number(newPersonForm.value.tipo_menu_id)
    )

    // Agregarlo inmediatamente a la tabla del pedido
    personnelList.value.push({
      id: nuevo.id,
      dni: nuevo.dni,
      nombre: nuevo.nombre,
      apellido: nuevo.apellido,
      tipo: 'Personal Fijo',
      menu: selectedMenu ? selectedMenu.nombre : 'General',
      meals: {
        desayuno: false,
        almuerzo: false,
        merienda: false,
        cena: false,
      },
    })

    createPersonSuccess.value = `Personal registrado con éxito e incorporado al sector ${sectorName.value}.`

    // Resetear formulario
    newPersonForm.value = {
      dni: '',
      nombre: '',
      apellido: '',
      tipo_menu_id: menuTypes.value[0]?.id || '',
    }
  } catch (err) {
    console.error('Error al registrar nuevo personal:', err)
    createPersonError.value = err.message || 'Error al registrar personal.'
  } finally {
    creatingPerson.value = false
  }
}

// --- ESTADOS Y MÉTODOS DE ENVÍO DEL PEDIDO ---
const isSubmitting = ref(false)
const submitError = ref(null)
const showSuccessModal = ref(false)
const submitSuccessData = ref(null)
const loadingPreviousTemplate = ref(false)
const templateFeedbackMsg = ref(null)

/**
 * Calcula el rango de fechas (fecha_desde, fecha_hasta) según la periodicidad.
 * Cumple con las restricciones de la API:
 * - diaria: fecha_desde == fecha_hasta (1 día)
 * - semanal: fecha_hasta = fecha_desde + 6 días (7 días exactos)
 * - mensual: fecha_hasta = último día del mes corriente o máx 31 días.
 */
function calculateDateRange(period, startDateStr) {
  if (!startDateStr) return { fecha_desde: '', fecha_hasta: '', dias: 1 }

  const [year, month, day] = startDateStr.split('-').map(Number)
  const start = new Date(year, month - 1, day)

  if (period === 'diaria') {
    return {
      fecha_desde: startDateStr,
      fecha_hasta: startDateStr,
      dias: 1,
    }
  }

  if (period === 'semanal') {
    const end = new Date(start)
    end.setDate(end.getDate() + 6)
    const y = end.getFullYear()
    const m = String(end.getMonth() + 1).padStart(2, '0')
    const d = String(end.getDate()).padStart(2, '0')
    return {
      fecha_desde: startDateStr,
      fecha_hasta: `${y}-${m}-${d}`,
      dias: 7,
    }
  }

  if (period === 'mensual') {
    // Último día del mes corriente de la fecha inicial
    const lastDayOfMonth = new Date(year, month, 0)
    const diffDays = Math.round((lastDayOfMonth - start) / (1000 * 60 * 60 * 24)) + 1
    let end = lastDayOfMonth
    let totalDays = diffDays
    if (diffDays > 31) {
      end = new Date(start)
      end.setDate(end.getDate() + 30) // Máximo 31 días inclusive permitido por la API
      totalDays = 31
    }
    const y = end.getFullYear()
    const m = String(end.getMonth() + 1).padStart(2, '0')
    const d = String(end.getDate()).padStart(2, '0')
    return {
      fecha_desde: startDateStr,
      fecha_hasta: `${y}-${m}-${d}`,
      dias: totalDays,
    }
  }

  return { fecha_desde: startDateStr, fecha_hasta: startDateStr, dias: 1 }
}

const calculatedDateRange = computed(() => {
  return calculateDateRange(periodicity.value, selectedDate.value)
})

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

    // Limpiar selección actual antes de aplicar la plantilla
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

  // Armar objeto de comidas agrupando IDs de personas seleccionadas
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

    // El backend devuelve o un objeto Pedido serializado (si días == 1) o un array de Pedidos (si días > 1)
    const pedidosCreados = Array.isArray(res) ? res : [res]

    // Calcular estadísticas para el resumen de confirmación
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

    // Limpiar posibles referencias técnicas a endpoints (ej: PUT /api/requests/...)
    errorMsg = errorMsg
      .replace(/Para agregar comidas o personas use PUT \/api\/requests\/\{request_id\}\./gi, 'Para agregar comidas o modificar las viandas de esas fechas, edite el pedido existente.')
      .replace(/PUT \/api\/requests\/\{request_id\}/gi, 'la edición del pedido')

    // Si viene información de conflicto o corte con detalles y no estaba ya incluida en la descripción
    if (err.data?.details && !errorMsg.includes('Fechas afectadas') && !errorMsg.includes('siguientes fechas')) {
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
</script>

<template>
  <div class="request-page">
    <!-- ENCABEZADO DE LA VISTA -->
    <header class="page-header">
      <div class="header-titles">
        <div class="title-row">
          <h1>Carga de Pedido de Comidas</h1>
          <span class="sector-pill">{{ sectorName }}</span>
        </div>
        <p class="subtitle">
          Declaración y gestión nominada de viandas para el personal de su sector
        </p>
      </div>

      <!-- AVISO DE HORARIO DE CORTE -->
      <div class="cutoff-badge">
        <span class="cutoff-icon">⏱️</span>
        <div class="cutoff-text">
          <span class="cutoff-label">Horario límite de carga (día anterior):</span>
          <strong class="cutoff-time">{{ cutoffTime }} hs</strong>
        </div>
      </div>
    </header>

    <!-- ESTADO DE CARGA -->
    <div v-if="loading" class="state-card">
      <div class="spinner"></div>
      <p>Cargando cupos y personal del sector...</p>
    </div>

    <!-- ESTADO DE ERROR CON BOTÓN DE REINTENTO -->
    <div v-else-if="loadingError" class="alert-error-card">
      <div class="alert-info">
        <span class="alert-icon">⚠️</span>
        <div>
          <h3>No se pudieron cargar los datos del sector</h3>
          <p>{{ loadingError }}</p>
        </div>
      </div>
      <button class="btn-retry" @click="loadInitialData">Reintentar</button>
    </div>

    <!-- CONTENIDO PRINCIPAL -->
    <template v-else>
      <!-- PARÁMETROS DEL PEDIDO (PERIODICIDAD Y FECHA) -->
      <section class="card params-card">
        <div class="form-grid">
          <div class="form-group">
            <label for="periodicitySelect">Periodicidad del Pedido</label>
            <select id="periodicitySelect" v-model="periodicity" class="form-control">
              <option value="diaria">Diaria (1 día)</option>
              <option value="semanal">Semanal (7 días)</option>
              <option value="mensual">Mensual (Mes completo)</option>
            </select>
            <small class="help-text">Define el alcance temporal de las viandas solicitadas</small>
          </div>

          <div class="form-group">
            <label for="dateInput">Fecha de Inicio</label>
            <input
              id="dateInput"
              type="date"
              v-model="selectedDate"
              :min="minDate"
              class="form-control"
            />
            <small class="help-text">
              <span v-if="periodicity === 'diaria'">Fecha única del pedido. Mínima permitida: {{ minDate }}</span>
              <span v-else>
                Período: <strong>{{ calculatedDateRange.fecha_desde }}</strong> al <strong>{{ calculatedDateRange.fecha_hasta }}</strong> ({{ calculatedDateRange.dias }} días)
              </span>
            </small>
          </div>

          <div class="form-group form-actions-col">
            <button
              class="btn-secondary w-full"
              type="button"
              :disabled="loadingPreviousTemplate"
              @click="loadPreviousTemplate"
            >
              {{ loadingPreviousTemplate ? 'Cargando plantilla...' : '📋 Cargar plantilla previa' }}
            </button>
            <small class="help-text">Precarga las asignaciones del último pedido confirmado</small>
          </div>
        </div>

        <!-- Banner informativo al cargar plantilla previa -->
        <div v-if="templateFeedbackMsg" class="template-feedback-banner">
          <span>ℹ️</span> {{ templateFeedbackMsg }}
        </div>
      </section>

      <!-- TARJETAS DE INDICADORES DE CUPOS (KPIS) -->
      <section class="quotas-section">
        <div class="quotas-grid">
          <div
            v-for="(limit, meal) in sectorQuotas"
            :key="meal"
            class="quota-card"
            :class="{ 'quota-exceeded': totalsByMeal[meal] > limit && limit > 0 }"
          >
            <div class="quota-header">
              <span class="meal-name">{{ meal }}</span>
              <span class="quota-badge">Máx: {{ limit }}</span>
            </div>

            <div class="quota-body">
              <span class="quota-count">{{ totalsByMeal[meal] }}</span>
              <span class="quota-label">solicitadas</span>
            </div>

            <!-- BARRA DE PROGRESO DE CUPO -->
            <div class="progress-bar-bg">
              <div
                class="progress-bar-fill"
                :class="{ 'fill-warning': totalsByMeal[meal] > limit }"
                :style="{
                  width: limit > 0 ? Math.min((totalsByMeal[meal] / limit) * 100, 100) + '%' : '0%',
                }"
              ></div>
            </div>

            <div class="quota-footer">
              <span v-if="totalsByMeal[meal] <= limit" class="status-text text-success">
                Dentro del cupo
              </span>
              <span v-else class="status-text text-warning">
                {{ totalsByMeal[meal] - limit }} por excepción
              </span>
            </div>
          </div>
        </div>
      </section>

      <!-- TABLA PRINCIPAL DE PERSONAL Y COMENSALES -->
      <section class="card table-card">
        <!-- BARRA SUPERIOR DE LA TABLA -->
        <div class="table-toolbar">
          <div class="toolbar-info">
            <h2>Personal Incluido en el Pedido</h2>
            <span class="text-muted">
              {{ personnelList.length }} comensales en la nómina del pedido
            </span>
          </div>

          <div class="toolbar-actions">
            <div class="search-box">
              <span class="search-icon">🔍</span>
              <input
                type="text"
                v-model="searchQuery"
                placeholder="Buscar por DNI o nombre..."
                class="search-input"
              />
              <button
                v-if="searchQuery"
                type="button"
                class="btn-clear-search-main"
                title="Limpiar búsqueda"
                @click="searchQuery = ''"
              >
                ✕
              </button>
            </div>
            <!-- BOTÓN QUE ABRE EL MODAL CON LAS 2 SOLAPAS -->
            <button
              class="btn-primary btn-incorporate"
              type="button"
              @click="openPersonnelModal"
            >
              + Incorporar Personal
            </button>
          </div>
        </div>

        <!-- ESTADO VACÍO -->
        <div v-if="personnelList.length === 0" class="empty-state">
          <p class="empty-title">No hay comensales en la lista de este pedido.</p>
          <p class="empty-desc">Podés sumar empleados o residentes con el botón "+ Incorporar Personal".</p>
        </div>

        <!-- TABLA -->
        <div v-else class="table-wrapper">
          <table class="personnel-table">
            <thead>
              <tr>
                <th class="th-person">Persona / DNI</th>
                <th class="th-tipo">Tipo</th>
                <th class="th-menu">Menú</th>
                <th class="th-action text-center">Rápido</th>
                <th
                  v-for="meal in ['desayuno', 'almuerzo', 'merienda', 'cena']"
                  :key="meal"
                  class="th-meal text-center"
                >
                  <div class="th-meal-content">
                    <span class="meal-title">{{ meal }}</span>
                    <button
                      type="button"
                      class="btn-toggle-col"
                      @click="toggleColumnMeal(meal)"
                      title="Marcar o desmarcar todos"
                    >
                      Todos
                    </button>
                  </div>
                </th>
              </tr>
            </thead>
            <tbody>
              <tr
                v-for="(person, idx) in filteredPersonnel"
                :key="person.id"
                class="table-row"
              >
                <!-- Nombre y DNI -->
                <td class="td-person">
                  <div class="person-name">{{ person.apellido }}, {{ person.nombre }}</div>
                  <div class="person-dni">DNI: {{ person.dni }}</div>
                </td>

                <!-- Tipo de Personal -->
                <td class="td-tipo">
                  <span
                    class="badge-pill"
                    :class="person.tipo === 'Residente' ? 'badge-residente' : 'badge-fijo'"
                  >
                    {{ person.tipo }}
                  </span>
                </td>

                <!-- Tipo de Menú Predeterminado -->
                <td class="td-menu">
                  <span class="badge-pill badge-menu">
                    {{ person.menu }}
                  </span>
                </td>

                <!-- Acción rápida por persona -->
                <td class="td-action text-center">
                  <button
                    type="button"
                    class="btn-toggle-row"
                    @click="togglePersonAllMeals(person)"
                    title="Alternar todas las comidas para esta persona"
                  >
                    Alternar
                  </button>
                </td>

                <!-- Columnas de Comidas -->
                <td
                  v-for="meal in ['desayuno', 'almuerzo', 'merienda', 'cena']"
                  :key="meal"
                  class="td-meal text-center"
                >
                  <div class="meal-cell">
                    <label class="checkbox-container">
                      <input
                        type="checkbox"
                        v-model="person.meals[meal]"
                        class="meal-checkbox"
                      />
                    </label>

                    <span
                      v-if="person.meals[meal]"
                      class="condition-pill"
                      :class="
                        getItemStatus(person, meal) === 'EXCEPCIÓN'
                          ? 'cond-excepcion'
                          : 'cond-regular'
                      "
                    >
                      {{ getItemStatus(person, meal) }}
                    </span>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <!-- BANNER DE ERROR EN REGISTRO DE PEDIDO -->
        <div v-if="submitError" class="submit-error-banner">
          <div class="error-content">
            <span class="error-icon">⚠️</span>
            <div class="error-text">
              <strong>No se pudo registrar el pedido</strong>
              <p>{{ submitError }}</p>
            </div>
          </div>
          <button type="button" class="btn-dismiss-error" @click="submitError = null" title="Descartar">✕</button>
        </div>

        <!-- FOOTER DE ACCIONES -->
        <div class="table-footer">
          <button
            type="button"
            class="btn-cancel"
            :disabled="isSubmitting"
            @click="resetSelectedMeals"
          >
            Limpiar Selección
          </button>
          <button
            type="button"
            class="btn-primary btn-submit-order"
            :disabled="personnelList.length === 0 || isSubmitting"
            @click="submitRequest"
          >
            <span v-if="isSubmitting" class="spinner-inline"></span>
            <span>{{ isSubmitting ? 'Guardando pedido...' : 'Confirmar y Guardar Pedido' }}</span>
          </button>
        </div>
      </section>
    </template>

    <!-- ============================================================
         MODAL UNIFICADO: INCORPORAR PERSONAL AL PEDIDO
         Solapa 1: Buscar Residente | Solapa 2: Nuevo Personal Fijo
         ============================================================ -->
    <div v-if="showPersonnelModal" class="modal-backdrop" @click.self="closePersonnelModal">
      <div class="modal-card">
        
        <!-- Header del Modal -->
        <div class="modal-header">
          <div class="modal-title-box">
            <h3>Incorporar Personal</h3>
            <p>Sume residentes del hospital o registre un nuevo personal fijo</p>
          </div>
          <button class="btn-close-modal" @click="closePersonnelModal" title="Cerrar">✕</button>
        </div>

        <!-- Selector de Solapas (Tabs) -->
        <div class="modal-tabs">
          <button
            type="button"
            class="modal-tab-btn"
            :class="{ active: modalActiveTab === 'residente' }"
            @click="modalActiveTab = 'residente'"
          >
            🔍 Buscar Residente
          </button>
          <button
            type="button"
            class="modal-tab-btn"
            :class="{ active: modalActiveTab === 'fijo' }"
            @click="modalActiveTab = 'fijo'"
          >
            👤 Nuevo Personal Fijo
          </button>
        </div>

        <!-- CUERPO SOLAPA 1: BUSCAR RESIDENTE -->
        <div v-if="modalActiveTab === 'residente'" class="modal-tab-body">
          <div class="resident-search-bar">
            <div class="search-input-wrapper">
              <input
                type="text"
                v-model="residentQuery"
                placeholder="Buscar residente por DNI, nombre o apellido..."
                class="form-control"
                @keyup.enter="searchResidents"
              />
              <button
                v-if="residentQuery"
                type="button"
                class="btn-clear-search"
                title="Limpiar búsqueda"
                @click="clearResidentSearch"
              >
                ✕
              </button>
            </div>
            <button
              type="button"
              class="btn-primary"
              :disabled="searchingResidents"
              @click="searchResidents"
            >
              {{ searchingResidents ? 'Buscando...' : 'Buscar' }}
            </button>
          </div>

          <!-- Mensaje de éxito tras incorporar -->
          <div v-if="residentSuccessMsg" class="alert-success-banner">
            <span>✓</span> {{ residentSuccessMsg }}
          </div>

          <!-- Lista de Residentes Encontrados -->
          <div class="resident-results-list">
            <div v-if="searchingResidents" class="loading-results">
              <div class="spinner-small"></div>
              <span>Consultando padrón de residentes...</span>
            </div>

            <div v-else-if="residentResults.length === 0" class="no-results-msg">
              <p>No se encontraron residentes con el criterio ingresado.</p>
              <small>Verificá que el término coincida con el nombre o DNI del residente.</small>
            </div>

            <div
              v-else
              v-for="resident in residentResults"
              :key="resident.id"
              class="resident-result-item"
            >
              <div class="resident-info">
                <div class="resident-name">{{ resident.apellido }}, {{ resident.nombre }}</div>
                <div class="resident-meta">
                  <span>DNI: <strong>{{ resident.dni }}</strong></span>
                  <span>·</span>
                  <span class="resident-menu-badge">Menú: {{ resident.tipo_menu || 'General' }}</span>
                </div>
              </div>

              <!-- Botón incorporar o badge de ya agregado -->
              <div>
                <span v-if="isPersonInList(resident.id)" class="badge-already-added">
                  ✓ Ya en pedido
                </span>
                <button
                  v-else
                  type="button"
                  class="btn-secondary btn-sm"
                  @click="addResidentToOrder(resident)"
                >
                  + Incorporar
                </button>
              </div>
            </div>
          </div>
        </div>

        <!-- CUERPO SOLAPA 2: NUEVO PERSONAL FIJO -->
        <div v-else-if="modalActiveTab === 'fijo'" class="modal-tab-body">
          <form @submit.prevent="handleCreatePersonalFijo" class="new-person-form">
            <p class="form-instructions">
              El nuevo integrante quedará asignado permanentemente al sector
              <strong>{{ sectorName }}</strong> con el rol <strong>Personal Fijo</strong>.
            </p>

            <div v-if="createPersonError" class="form-error-banner">
              {{ createPersonError }}
            </div>
            <div v-if="createPersonSuccess" class="alert-success-banner">
              <span>✓</span> {{ createPersonSuccess }}
            </div>

            <div class="form-row-2">
              <div class="form-group">
                <label>Nombre *</label>
                <input
                  type="text"
                  v-model="newPersonForm.nombre"
                  required
                  placeholder="Ej: Marcelo"
                  class="form-control"
                />
              </div>

              <div class="form-group">
                <label>Apellido *</label>
                <input
                  type="text"
                  v-model="newPersonForm.apellido"
                  required
                  placeholder="Ej: Gómez"
                  class="form-control"
                />
              </div>
            </div>

            <div class="form-row-2">
              <div class="form-group">
                <label>DNI *</label>
                <input
                  type="text"
                  v-model="newPersonForm.dni"
                  required
                  maxlength="10"
                  placeholder="Solo números"
                  class="form-control"
                />
              </div>

              <div class="form-group">
                <label>Menú Predeterminado *</label>
                <select v-model="newPersonForm.tipo_menu_id" required class="form-control">
                  <option value="" disabled>Seleccione un menú</option>
                  <option v-for="m in menuTypes" :key="m.id" :value="m.id">
                    {{ m.nombre }}
                  </option>
                </select>
              </div>
            </div>

            <div class="form-footer-actions">
              <button
                type="submit"
                class="btn-primary w-full"
                :disabled="creatingPerson"
              >
                {{ creatingPerson ? 'Registrando...' : 'Registrar y Sumar al Pedido' }}
              </button>
            </div>
          </form>
        </div>

        <!-- Modal Footer -->
        <div class="modal-footer">
          <button type="button" class="btn-cancel" @click="closePersonnelModal">
            Cerrar
          </button>
        </div>

      </div>
    </div>

    <!-- ============================================================
         MODAL DE CONFIRMACIÓN DE PEDIDO REGISTRADO
         ============================================================ -->
    <div v-if="showSuccessModal && submitSuccessData" class="modal-backdrop">
      <div class="modal-card success-modal-card">
        
        <!-- Header del Modal de Éxito -->
        <div class="modal-header header-success">
          <div class="success-header-wrapper">
            <div class="success-icon-badge">✓</div>
            <div class="modal-title-box">
              <h3>¡Pedido Registrado con Éxito!</h3>
              <p>El pedido fue procesado e ingresado al sistema</p>
            </div>
          </div>
          <button class="btn-close-modal" @click="handleCloseSuccessModal" title="Cerrar">✕</button>
        </div>

        <!-- Cuerpo del Modal de Éxito -->
        <div class="modal-body-success">
          
          <!-- Tarjeta informativa del pedido -->
          <div class="order-summary-box">
            <div class="summary-row">
              <span class="summary-label">Sector solicitante:</span>
              <span class="summary-value font-bold">{{ sectorName }}</span>
            </div>
            <div class="summary-row">
              <span class="summary-label">Modalidad:</span>
              <span class="summary-value capitalize">{{ submitSuccessData.periodicidad }}</span>
            </div>
            <div class="summary-row">
              <span class="summary-label">Período de cobertura:</span>
              <span class="summary-value">
                <strong>{{ submitSuccessData.fechaDesde }}</strong>
                <span v-if="submitSuccessData.fechaDesde !== submitSuccessData.fechaHasta">
                  al <strong>{{ submitSuccessData.fechaHasta }}</strong> ({{ submitSuccessData.cantidadDias }} días)
                </span>
              </span>
            </div>
            <div class="summary-row">
              <span class="summary-label">Identificador:</span>
              <div class="summary-ids-list">
                <span
                  v-for="p in submitSuccessData.pedidos"
                  :key="p.id"
                  class="badge-order-id"
                >
                  Pedido #{{ p.id }}
                </span>
              </div>
            </div>
          </div>

          <!-- Desglose de viandas y excepciones -->
          <div class="breakdown-grid">
            <div class="breakdown-card card-regular">
              <div class="breakdown-number">{{ submitSuccessData.regulares }}</div>
              <div class="breakdown-title">Viandas Regulares</div>
              <small class="breakdown-desc">Confirmadas dentro del cupo habilitado para el sector</small>
            </div>

            <div class="breakdown-card card-excepcion">
              <div class="breakdown-number">{{ submitSuccessData.excepciones }}</div>
              <div class="breakdown-title">Viandas por Excepción</div>
              <small class="breakdown-desc">
                {{ submitSuccessData.excepciones > 0 ? 'Exceden el cupo y quedan pendientes de autorización' : 'No hubo comensales fuera de cupo' }}
              </small>
            </div>
          </div>

          <div v-if="submitSuccessData.excepciones > 0" class="exception-notice-alert">
            <span class="alert-info-icon">⚠️</span>
            <div class="exception-notice-content">
              <strong class="alert-notice-title">Requiere Autorización</strong>
              <p>
                Las viandas por excepción fueron registradas y deben ser autorizadas por el <strong>Servicio de Alimentación</strong> antes de su entrega.
              </p>
            </div>
          </div>

        </div>

        <!-- Footer del Modal de Éxito -->
        <div class="modal-footer success-modal-footer">
          <button type="button" class="btn-secondary" @click="handleCloseSuccessModal">
            Cerrar
          </button>
          <button type="button" class="btn-primary" @click="handleStartNewOrder">
            ➕ Cargar Otro Pedido
          </button>
        </div>

      </div>
    </div>

  </div>
</template>

<style scoped>
/* ============================================================
   ESTILOS INSTITUCIONALES LIMPIOS · SISTEMA DE ALIMENTACIÓN
   Alineados con AppLayout.vue y ReportsView.vue
   ============================================================ */

.request-page {
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
  width: 100%;
  color: #1e2d29;
  font-family: 'Figtree', system-ui, -apple-system, sans-serif;
}

/* --- ENCABEZADO --- */
.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 1.25rem;
}

.header-titles {
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
}

.title-row {
  display: flex;
  align-items: center;
  gap: 0.85rem;
  flex-wrap: wrap;
}

.title-row h1 {
  font-size: 1.65rem;
  font-weight: 700;
  color: #14463f;
  margin: 0;
  letter-spacing: -0.01em;
}

.sector-pill {
  background-color: #e3f1ec;
  color: #14463f;
  font-size: 0.775rem;
  font-weight: 700;
  padding: 0.25rem 0.75rem;
  border-radius: 9999px;
  border: 1px solid #c2e2d6;
}

.subtitle {
  color: #64748b;
  font-size: 0.875rem;
  margin: 0;
}

/* Badge de Horario de corte */
.cutoff-badge {
  background-color: #fffbeb;
  border: 1px solid #fde68a;
  border-radius: 10px;
  padding: 0.65rem 1rem;
  display: flex;
  align-items: center;
  gap: 0.75rem;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.03);
}

.cutoff-icon {
  font-size: 1.25rem;
}

.cutoff-text {
  display: flex;
  flex-direction: column;
  line-height: 1.25;
}

.cutoff-label {
  font-size: 0.75rem;
  color: #92400e;
  font-weight: 500;
}

.cutoff-time {
  font-size: 0.925rem;
  font-weight: 700;
  color: #b45309;
}

/* --- TARJETAS BASE --- */
.card {
  background: #ffffff;
  border: 1px solid #dde7e3;
  border-radius: 12px;
  box-shadow: 0 2px 6px rgba(0, 0, 0, 0.04);
}

/* --- PARÁMETROS DEL PEDIDO --- */
.params-card {
  padding: 1.25rem 1.5rem;
}

.form-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
  gap: 1.25rem;
  align-items: end;
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: 0.4rem;
}

.form-group label {
  font-size: 0.8rem;
  font-weight: 700;
  color: #334155;
  text-transform: uppercase;
  letter-spacing: 0.03em;
}

.form-control {
  width: 100%;
  padding: 0.65rem 0.85rem;
  font-size: 0.875rem;
  font-family: inherit;
  color: #1e2d29;
  background-color: #ffffff;
  border: 1px solid #cbd5e1;
  border-radius: 8px;
  outline: none;
  transition: all 0.2s;
  box-sizing: border-box;
}

.form-control:focus {
  border-color: #14463f;
  box-shadow: 0 0 0 3px rgba(20, 70, 63, 0.12);
}

.help-text {
  font-size: 0.725rem;
  color: #64748b;
}

.form-actions-col {
  justify-content: flex-end;
}

/* --- INDICADORES DE CUPOS (KPIS) --- */
.quotas-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 1rem;
}

.quota-card {
  background: #ffffff;
  border: 1px solid #dde7e3;
  border-radius: 12px;
  padding: 1rem 1.25rem;
  box-shadow: 0 2px 6px rgba(0, 0, 0, 0.04);
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
  border-top: 4px solid #14463f;
  transition: transform 0.15s ease;
}

.quota-card.quota-exceeded {
  border-top-color: #f59e0b;
}

.quota-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.meal-name {
  font-size: 0.8rem;
  font-weight: 700;
  color: #475569;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

.quota-badge {
  font-size: 0.75rem;
  font-weight: 600;
  color: #64748b;
  background: #f1f5f9;
  padding: 0.15rem 0.5rem;
  border-radius: 6px;
}

.quota-body {
  display: flex;
  align-items: baseline;
  gap: 0.4rem;
}

.quota-count {
  font-size: 1.85rem;
  font-weight: 800;
  color: #0f172a;
  line-height: 1;
}

.quota-label {
  font-size: 0.8rem;
  color: #64748b;
  font-weight: 500;
}

.progress-bar-bg {
  width: 100%;
  height: 6px;
  background-color: #e2e8f0;
  border-radius: 999px;
  overflow: hidden;
}

.progress-bar-fill {
  height: 100%;
  background-color: #10b981;
  border-radius: 999px;
  transition: width 0.3s ease;
}

.progress-bar-fill.fill-warning {
  background-color: #f59e0b;
}

.quota-footer {
  display: flex;
  justify-content: flex-end;
}

.status-text {
  font-size: 0.725rem;
  font-weight: 600;
}

.text-success {
  color: #166534;
}

.text-warning {
  color: #b45309;
}

/* --- TABLA Y TOOLBAR --- */
.table-card {
  overflow: hidden;
}

.table-toolbar {
  padding: 1rem 1.5rem;
  border-bottom: 1px solid #e2e8f0;
  background-color: #ffffff;
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 1rem;
}

.toolbar-info h2 {
  font-size: 1.05rem;
  font-weight: 700;
  color: #14463f;
  margin: 0;
}

.toolbar-info .text-muted {
  font-size: 0.775rem;
  color: #64748b;
}

.toolbar-actions {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  flex-wrap: wrap;
}

.search-box {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  background: #f8fafc;
  border: 1px solid #cbd5e1;
  border-radius: 8px;
  padding: 0.45rem 0.75rem;
}

.search-icon {
  font-size: 0.85rem;
}

.search-input {
  border: none;
  background: transparent;
  outline: none;
  font-size: 0.825rem;
  color: #1e2d29;
  width: 190px;
}

.btn-incorporate {
  padding: 0.55rem 1.1rem;
  font-size: 0.825rem;
  white-space: nowrap;
}

.btn-clear-search-main {
  background: none;
  border: none;
  color: #94a3b8;
  font-size: 0.85rem;
  cursor: pointer;
  padding: 0 0.2rem;
  line-height: 1;
  display: flex;
  align-items: center;
  transition: color 0.15s ease;
}

.btn-clear-search-main:hover {
  color: #1e293b;
}

/* Estructura de la Tabla */
.table-wrapper {
  overflow-x: auto;
  width: 100%;
}

.personnel-table {
  width: 100%;
  border-collapse: collapse;
  text-align: left;
  font-size: 0.875rem;
}

.personnel-table th {
  background-color: #f8fafc;
  color: #475569;
  font-weight: 700;
  font-size: 0.75rem;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  padding: 0.85rem 1rem;
  border-bottom: 1px solid #e2e8f0;
}

.personnel-table td {
  padding: 0.85rem 1rem;
  border-bottom: 1px solid #f1f5f9;
  vertical-align: middle;
}

.table-row:hover {
  background-color: #f8fafc;
}

/* Celdas específicas */
.person-name {
  font-weight: 700;
  color: #0f172a;
}

.person-dni {
  font-size: 0.75rem;
  color: #64748b;
  margin-top: 0.15rem;
}

.badge-pill {
  display: inline-block;
  font-size: 0.725rem;
  font-weight: 600;
  padding: 0.2rem 0.55rem;
  border-radius: 6px;
  white-space: nowrap;
}

.badge-fijo {
  background-color: #e3f1ec;
  color: #14463f;
  border: 1px solid #c2e2d6;
}

.badge-residente {
  background-color: #f3e8ff;
  color: #7e22ce;
  border: 1px solid #e9d5ff;
}

.badge-menu {
  background-color: #f1f5f9;
  color: #334155;
  border: 1px solid #e2e8f0;
}

/* Contenido Header de Comidas */
.th-meal-content {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.25rem;
}

.meal-title {
  color: #1e2d29;
  font-weight: 800;
}

.btn-toggle-col {
  font-size: 0.675rem;
  font-weight: 700;
  color: #14463f;
  background-color: #e8efec;
  border: 1px solid #c8d8d2;
  border-radius: 4px;
  padding: 0.1rem 0.45rem;
  cursor: pointer;
  transition: all 0.15s;
}

.btn-toggle-col:hover {
  background-color: #14463f;
  color: #ffffff;
}

.btn-toggle-row {
  font-size: 0.725rem;
  font-weight: 600;
  color: #475569;
  background: #f1f5f9;
  border: 1px solid #cbd5e1;
  border-radius: 6px;
  padding: 0.25rem 0.6rem;
  cursor: pointer;
  transition: all 0.15s;
}

.btn-toggle-row:hover {
  background: #e2e8f0;
  color: #0f172a;
}

/* Celdas con Checkbox y Condición */
.meal-cell {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 0.3rem;
  min-height: 48px;
}

.checkbox-container {
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
}

.meal-checkbox {
  width: 1.15rem;
  height: 1.15rem;
  cursor: pointer;
  accent-color: #14463f;
}

.condition-pill {
  font-size: 0.625rem;
  font-weight: 800;
  letter-spacing: 0.04em;
  padding: 0.1rem 0.35rem;
  border-radius: 4px;
  text-transform: uppercase;
}

.cond-regular {
  background-color: #dcfce7;
  color: #166534;
  border: 1px solid #bbf7d0;
}

.cond-excepcion {
  background-color: #fef3c7;
  color: #92400e;
  border: 1px solid #fde68a;
}

/* --- FOOTER DE ACCIONES --- */
.table-footer {
  padding: 1rem 1.5rem;
  background-color: #f8fafc;
  border-top: 1px solid #e2e8f0;
  display: flex;
  justify-content: flex-end;
  align-items: center;
  gap: 0.85rem;
}

/* --- BOTONES ESTILIZADOS --- */
.btn-primary {
  background-color: #14463f;
  color: #ffffff;
  padding: 0.65rem 1.5rem;
  font-size: 0.875rem;
  font-weight: 700;
  border: none;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
  box-shadow: 0 2px 4px rgba(20, 70, 63, 0.18);
}

.btn-primary:hover:not(:disabled) {
  background-color: #0f3630;
  box-shadow: 0 4px 8px rgba(20, 70, 63, 0.25);
}

.btn-primary:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.btn-secondary {
  background-color: #e8efec;
  color: #14463f;
  padding: 0.65rem 1.25rem;
  font-size: 0.875rem;
  font-weight: 600;
  border: 1px solid #c8d8d2;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
}

.btn-secondary:hover:not(:disabled) {
  background-color: #dce7e3;
}

.btn-sm {
  padding: 0.35rem 0.75rem;
  font-size: 0.775rem;
}

.btn-cancel {
  background-color: #ffffff;
  color: #475569;
  border: 1px solid #cbd5e1;
  padding: 0.65rem 1.25rem;
  font-size: 0.875rem;
  font-weight: 600;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
}

.btn-cancel:hover {
  background-color: #f1f5f9;
  color: #1e293b;
}

/* --- ESTADOS DE ESPERA Y VACÍO --- */
.state-card {
  background: #ffffff;
  border: 1px solid #dde7e3;
  border-radius: 12px;
  padding: 3.5rem 1.5rem;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 1rem;
  color: #64748b;
  font-weight: 600;
}

.spinner {
  width: 40px;
  height: 40px;
  border: 4px solid #e2e8f0;
  border-top-color: #14463f;
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

.spinner-small {
  width: 20px;
  height: 20px;
  border: 3px solid #e2e8f0;
  border-top-color: #14463f;
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

.alert-error-card {
  background-color: #fef2f2;
  border: 1px solid #fecaca;
  border-radius: 12px;
  padding: 1.25rem 1.5rem;
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 1rem;
}

.alert-info {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.alert-icon {
  font-size: 1.5rem;
}

.alert-info h3 {
  font-size: 0.95rem;
  font-weight: 700;
  color: #991b1b;
  margin: 0;
}

.alert-info p {
  font-size: 0.8rem;
  color: #b91c1c;
  margin: 0.2rem 0 0;
}

.btn-retry {
  background-color: #dc2626;
  color: #ffffff;
  padding: 0.5rem 1rem;
  font-size: 0.8rem;
  font-weight: 700;
  border: none;
  border-radius: 6px;
  cursor: pointer;
}

.empty-state {
  padding: 3rem 1.5rem;
  text-align: center;
  color: #64748b;
}

.empty-title {
  font-weight: 700;
  color: #334155;
  font-size: 0.95rem;
  margin: 0;
}

.empty-desc {
  font-size: 0.825rem;
  margin: 0.25rem 0 0;
}

/* --- MODAL FLOTANTE --- */
.modal-backdrop {
  position: fixed;
  inset: 0;
  background-color: rgba(15, 23, 42, 0.55);
  backdrop-filter: blur(4px);
  z-index: 100;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 1.25rem;
}

.modal-card {
  background: #ffffff;
  border-radius: 14px;
  max-width: 620px;
  width: 100%;
  max-height: 90vh;
  display: flex;
  flex-direction: column;
  box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.15), 0 10px 10px -5px rgba(0, 0, 0, 0.05);
  overflow: hidden;
  animation: modalFadeIn 0.2s ease-out;
}

@keyframes modalFadeIn {
  from {
    opacity: 0;
    transform: scale(0.97);
  }
  to {
    opacity: 1;
    transform: scale(1);
  }
}

.modal-header {
  padding: 1.25rem 1.5rem;
  border-bottom: 1px solid #e2e8f0;
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
}

.modal-title-box h3 {
  margin: 0;
  font-size: 1.2rem;
  font-weight: 700;
  color: #14463f;
}

.modal-title-box p {
  margin: 0.25rem 0 0;
  font-size: 0.8rem;
  color: #64748b;
}

.btn-close-modal {
  background: none;
  border: none;
  font-size: 1.15rem;
  color: #94a3b8;
  cursor: pointer;
  padding: 0.25rem;
  border-radius: 6px;
  line-height: 1;
}

.btn-close-modal:hover {
  color: #0f172a;
  background-color: #f1f5f9;
}

/* Solapas del Modal */
.modal-tabs {
  display: flex;
  border-bottom: 2px solid #f1f5f9;
  background-color: #f8fafc;
}

.modal-tab-btn {
  flex: 1;
  padding: 0.85rem 1rem;
  font-size: 0.85rem;
  font-weight: 700;
  color: #64748b;
  background: none;
  border: none;
  border-bottom: 3px solid transparent;
  cursor: pointer;
  transition: all 0.15s;
}

.modal-tab-btn:hover {
  color: #14463f;
  background-color: #f1f5f9;
}

.modal-tab-btn.active {
  color: #14463f;
  background-color: #ffffff;
  border-bottom-color: #14463f;
}

/* Cuerpo de Solapa */
.modal-tab-body {
  padding: 1.25rem 1.5rem;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

/* Buscador de Residentes */
.resident-search-bar {
  display: flex;
  gap: 0.5rem;
}

.search-input-wrapper {
  position: relative;
  flex: 1;
  display: flex;
  align-items: center;
}

.search-input-wrapper .form-control {
  width: 100%;
  padding-right: 2rem;
}

.btn-clear-search {
  position: absolute;
  right: 0.6rem;
  background: none;
  border: none;
  color: #94a3b8;
  font-size: 0.85rem;
  cursor: pointer;
  padding: 0.2rem 0.4rem;
  border-radius: 4px;
  line-height: 1;
}

.btn-clear-search:hover {
  color: #0f172a;
}

.resident-results-list {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  max-height: 280px;
  overflow-y: auto;
  padding-right: 0.25rem;
}

.resident-result-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0.75rem 1rem;
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  transition: all 0.15s;
}

.resident-result-item:hover {
  border-color: #cbd5e1;
  background-color: #f1f5f9;
}

.resident-name {
  font-weight: 700;
  font-size: 0.9rem;
  color: #0f172a;
}

.resident-meta {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  font-size: 0.75rem;
  color: #64748b;
  margin-top: 0.15rem;
}

.resident-menu-badge {
  color: #475569;
}

.badge-already-added {
  font-size: 0.725rem;
  font-weight: 700;
  color: #166534;
  background-color: #dcfce7;
  padding: 0.25rem 0.6rem;
  border-radius: 6px;
  border: 1px solid #bbf7d0;
}

.loading-results,
.no-results-msg {
  padding: 2rem 1rem;
  text-align: center;
  color: #64748b;
  font-size: 0.85rem;
}

.loading-results {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.6rem;
}

.alert-success-banner {
  background-color: #dcfce7;
  color: #166534;
  border: 1px solid #bbf7d0;
  padding: 0.6rem 0.85rem;
  border-radius: 8px;
  font-size: 0.825rem;
  font-weight: 600;
}

/* Formulario Nuevo Personal */
.new-person-form {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.form-instructions {
  font-size: 0.825rem;
  color: #64748b;
  margin: 0;
  line-height: 1.4;
}

.form-error-banner {
  background-color: #fef2f2;
  color: #991b1b;
  border: 1px solid #fecaca;
  padding: 0.6rem 0.85rem;
  border-radius: 8px;
  font-size: 0.825rem;
  font-weight: 600;
}

.form-row-2 {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 1rem;
}

.form-footer-actions {
  margin-top: 0.5rem;
}

.modal-footer {
  padding: 0.85rem 1.5rem;
  background-color: #f8fafc;
  border-top: 1px solid #e2e8f0;
  display: flex;
  justify-content: flex-end;
}

/* Helpers */
.text-center {
  text-align: center;
}

.w-full {
  width: 100%;
}

.capitalize {
  text-transform: capitalize;
}

.font-bold {
  font-weight: 700;
}

/* --- BANNER DE FEEDBACK DE PLANTILLA --- */
.template-feedback-banner {
  margin-top: 1rem;
  padding: 0.65rem 1rem;
  background-color: #f0fdf4;
  border: 1px solid #bbf7d0;
  border-radius: 8px;
  color: #166534;
  font-size: 0.85rem;
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

/* --- BANNER DE ERROR AL ENVIAR PEDIDO --- */
.submit-error-banner {
  margin: 1rem 1.5rem 0;
  padding: 0.85rem 1.25rem;
  background-color: #fef2f2;
  border: 1px solid #fecaca;
  border-left: 4px solid #ef4444;
  border-radius: 8px;
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 1rem;
}

.error-content {
  display: flex;
  align-items: flex-start;
  gap: 0.75rem;
}

.error-icon {
  font-size: 1.25rem;
  line-height: 1;
}

.error-text strong {
  display: block;
  color: #991b1b;
  font-size: 0.9rem;
  margin-bottom: 0.2rem;
}

.error-text p {
  margin: 0;
  color: #b91c1c;
  font-size: 0.825rem;
  line-height: 1.4;
}

.btn-dismiss-error {
  background: none;
  border: none;
  color: #991b1b;
  font-size: 1.1rem;
  cursor: pointer;
  padding: 0 0.25rem;
  line-height: 1;
  opacity: 0.7;
  transition: opacity 0.15s ease;
}

.btn-dismiss-error:hover {
  opacity: 1;
}

.btn-submit-order {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  min-width: 220px;
}

.spinner-inline {
  width: 14px;
  height: 14px;
  border: 2px solid rgba(255, 255, 255, 0.4);
  border-top-color: #ffffff;
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

/* --- MODAL DE ÉXITO --- */
.success-modal-card {
  max-width: 580px;
}

.header-success {
  background: linear-gradient(135deg, #f0fdf4 0%, #ecfdf5 100%);
  border-bottom: 1px solid #bbf7d0;
  padding: 1.25rem 1.5rem;
}

.success-header-wrapper {
  display: flex;
  align-items: center;
  gap: 0.85rem;
}

.success-icon-badge {
  width: 38px;
  height: 38px;
  border-radius: 50%;
  background-color: #14463f;
  color: #ffffff;
  font-size: 1.2rem;
  font-weight: 800;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  box-shadow: 0 2px 6px rgba(20, 70, 63, 0.2);
}

.modal-body-success {
  padding: 1.5rem;
  display: flex;
  flex-direction: column;
  gap: 1.25rem;
}

.order-summary-box {
  background-color: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  padding: 1rem 1.25rem;
  display: flex;
  flex-direction: column;
  gap: 0.65rem;
}

.summary-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 0.875rem;
}

.summary-label {
  color: #64748b;
  font-weight: 500;
}

.summary-value {
  color: #1e293b;
}

.summary-ids-list {
  display: flex;
  flex-wrap: wrap;
  gap: 0.4rem;
  justify-content: flex-end;
}

.badge-order-id {
  background-color: #e6f4ea;
  color: #14463f;
  padding: 0.2rem 0.55rem;
  border-radius: 6px;
  font-size: 0.8rem;
  font-weight: 700;
  border: 1px solid #b7e1cd;
}

.breakdown-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 1rem;
}

.breakdown-card {
  padding: 1rem;
  border-radius: 10px;
  text-align: center;
  display: flex;
  flex-direction: column;
  align-items: center;
}

.card-regular {
  background-color: #f0fdf4;
  border: 1px solid #bbf7d0;
}

.card-excepcion {
  background-color: #fffbeb;
  border: 1px solid #fde68a;
}

.breakdown-number {
  font-size: 1.8rem;
  font-weight: 800;
  line-height: 1;
  margin-bottom: 0.35rem;
}

.card-regular .breakdown-number {
  color: #166534;
}

.card-excepcion .breakdown-number {
  color: #b45309;
}

.breakdown-title {
  font-size: 0.85rem;
  font-weight: 700;
  color: #334155;
  margin-bottom: 0.35rem;
}

.breakdown-desc {
  font-size: 0.75rem;
  color: #64748b;
  line-height: 1.3;
}

.exception-notice-alert {
  background-color: #fefce8;
  border: 1px solid #fef08a;
  border-left: 4px solid #eab308;
  border-radius: 8px;
  padding: 0.85rem 1rem;
  display: flex;
  align-items: flex-start;
  gap: 0.75rem;
  font-size: 0.825rem;
  color: #854d0e;
}

.exception-notice-content {
  display: flex;
  flex-direction: column;
}

.alert-notice-title {
  display: block;
  margin-bottom: 0.2rem;
  color: #713f12;
  font-weight: 700;
}

.exception-notice-alert p {
  margin: 0;
  line-height: 1.4;
  color: #854d0e;
}

.exception-notice-alert p strong {
  display: inline;
  color: inherit;
  font-weight: 700;
}

.success-modal-footer {
  display: flex;
  justify-content: flex-end;
  gap: 0.75rem;
  padding: 1rem 1.5rem;
}
</style>
