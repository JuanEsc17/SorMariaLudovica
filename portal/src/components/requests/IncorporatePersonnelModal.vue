<script setup>
/**
 * @file IncorporatePersonnelModal.vue
 * @description Modal unificado con doble solapa para incorporar comensales al pedido:
 * 1. "Buscar Residente": Búsqueda dinámica en tiempo real sobre el padrón del hospital para sumar residentes rotativos al pedido en curso.
 * 2. "Nuevo Personal Fijo": Registro y alta permanente de nuevo personal asignado al sector (`POST /api/personnel`), sumándolo de inmediato a la nómina del pedido.
 */

import { ref, watch } from 'vue'
import { apiClient } from '@/services/apiClient'
import { useAuthStore } from '@/stores/auth'

/**
 * Propiedades del componente.
 * @property {boolean} show - Controla la visibilidad del modal.
 * @property {string} sectorName - Nombre del sector del usuario autenticado.
 * @property {Array<number|string>} [existingIds=[]] - Lista de IDs de personas ya incorporadas para evitar duplicados.
 * @property {Array<Object>} [menuTypes=[]] - Catálogo de tipos de menú disponibles.
 * @property {Array<Object>} [personnelTypes=[]] - Catálogo de tipos de personal disponibles.
 */
const props = defineProps({
  show: {
    type: Boolean,
    required: true,
  },
  sectorName: {
    type: String,
    required: true,
  },
  existingIds: {
    type: Array,
    default: () => [],
  },
  menuTypes: {
    type: Array,
    default: () => [],
  },
  personnelTypes: {
    type: Array,
    default: () => [],
  },
})

/**
 * Eventos emitidos por el componente.
 * @fires close - Solicita cerrar el modal.
 * @fires add-person - Notifica la incorporación de una persona al pedido (residente o nuevo personal fijo).
 * @fires update:menuTypes - Emite la actualización del catálogo de menús si se recargó internamente.
 * @fires update:personnelTypes - Emite la actualización del catálogo de tipos de personal si se recargó internamente.
 */
const emit = defineEmits([
  'close',
  'add-person',
  'update:menuTypes',
  'update:personnelTypes',
])

const authStore = useAuthStore()

// Control de solapa activa: 'residente' | 'fijo'
const modalActiveTab = ref('residente')

// Estados de la solapa "Buscar Residente"
const residentQuery = ref('')
const searchingResidents = ref(false)
const residentResults = ref([])
const residentSuccessMsg = ref(null)
let residentDebounceTimer = null

// Estados de la solapa "Nuevo Personal Fijo"
const newPersonForm = ref({
  dni: '',
  nombre: '',
  apellido: '',
  tipo_menu_id: props.menuTypes[0]?.id || '',
})
const creatingPerson = ref(false)
const createPersonError = ref(null)
const createPersonSuccess = ref(null)

// Sincronizar menú por defecto cuando se cargan los catálogos
watch(
  () => props.menuTypes,
  (newMenus) => {
    if (!newPersonForm.value.tipo_menu_id && newMenus.length > 0 && newMenus[0]?.id) {
      newPersonForm.value.tipo_menu_id = newMenus[0].id
    }
  },
  { immediate: true }
)

// Al abrir el modal: resetear mensajes, asegurar catálogos y buscar residentes si corresponde
watch(
  () => props.show,
  async (isOpen) => {
    if (!isOpen) return

    residentSuccessMsg.value = null
    createPersonError.value = null
    createPersonSuccess.value = null

    if (props.menuTypes.length === 0) {
      try {
        const m = await apiClient.get('/menu-types/')
        if (Array.isArray(m) && m.length > 0) {
          emit('update:menuTypes', m)
          if (!newPersonForm.value.tipo_menu_id && m[0]?.id) {
            newPersonForm.value.tipo_menu_id = m[0].id
          }
        }
      } catch (e) {
        console.warn('Reintento de carga /menu-types:', e)
      }
    }

    if (props.personnelTypes.length === 0) {
      try {
        const t = await apiClient.get('/personnel-types')
        if (Array.isArray(t) && t.length > 0) {
          emit('update:personnelTypes', t)
        }
      } catch (e) {
        console.warn('Reintento de carga /personnel-types:', e)
      }
    }

    if (modalActiveTab.value === 'residente') {
      searchResidents()
    }
  }
)

/**
 * Cierra el modal y limpia los mensajes de estado y alertas temporales.
 */
function closeModal() {
  residentSuccessMsg.value = null
  createPersonError.value = null
  createPersonSuccess.value = null
  emit('close')
}

// 1. Solapa Buscar Residente
/**
 * Consulta en la API (`GET /api/personnel?q=...&per_page=100`) y filtra únicamente a los comensales de tipo 'Residente'.
 *
 * @async
 * @returns {Promise<void>}
 */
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
    queryParams.set('per_page', '100')

    const endpoint = `/personnel?${queryParams.toString()}`
    const res = await apiClient.get(endpoint)
    const items = res?.items || (Array.isArray(res) ? res : [])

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

/**
 * Limpia el campo de búsqueda de residentes y refresca la lista completa.
 */
function clearResidentSearch() {
  if (residentDebounceTimer) {
    clearTimeout(residentDebounceTimer)
  }
  residentQuery.value = ''
  searchResidents()
}

/**
 * Verifica si una persona ya fue incorporada a la lista activa del pedido.
 *
 * @param {number|string} personId - Identificador del comensal.
 * @returns {boolean} True si ya está en la nómina del pedido; false en caso contrario.
 */
function isPersonInList(personId) {
  return props.existingIds.includes(personId)
}

/**
 * Emite la incorporación de un residente a la nómina del pedido y muestra feedback visual.
 *
 * @param {Object} resident - Datos del residente encontrado en la búsqueda.
 */
function addResidentToOrder(resident) {
  if (isPersonInList(resident.id)) return

  emit('add-person', {
    id: resident.id,
    dni: resident.dni,
    nombre: resident.nombre,
    apellido: resident.apellido,
    tipo: 'Residente',
    menu: resident.tipo_menu || 'General',
  })

  residentSuccessMsg.value = `¡${resident.nombre} ${resident.apellido} fue incorporado al pedido!`
  setTimeout(() => {
    residentSuccessMsg.value = null
  }, 4000)
}

// 2. Solapa Crear Nuevo Personal Fijo
/**
 * Registra un nuevo empleado de planta fija en el sector (`POST /api/personnel`),
 * lo asigna permanentemente al sector del usuario y lo incorpora de inmediato a la nómina del pedido.
 *
 * @async
 * @returns {Promise<void>}
 */
async function handleCreatePersonalFijo() {
  createPersonError.value = null
  createPersonSuccess.value = null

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

  const tipoFijoObj = props.personnelTypes.find((t) =>
    (t.nombre || '').toLowerCase().includes('fijo')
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

    const selectedMenu = props.menuTypes.find(
      (m) => m.id === Number(newPersonForm.value.tipo_menu_id)
    )

    emit('add-person', {
      id: nuevo.id,
      dni: nuevo.dni,
      nombre: nuevo.nombre,
      apellido: nuevo.apellido,
      tipo: 'Personal Fijo',
      menu: selectedMenu ? selectedMenu.nombre : 'General',
      tipo_menu_id: Number(newPersonForm.value.tipo_menu_id),
      tipo_personal_id: tipoPersonalId
    })

    createPersonSuccess.value = `Personal registrado con éxito e incorporado al sector ${props.sectorName}.`

    newPersonForm.value = {
      dni: '',
      nombre: '',
      apellido: '',
      tipo_menu_id: props.menuTypes[0]?.id || '',
    }
  } catch (err) {
    console.error('Error al registrar nuevo personal:', err)
    createPersonError.value = err.message || 'Error al registrar personal.'
  } finally {
    creatingPerson.value = false
  }
}
</script>

<template>
  <div v-if="show" class="modal-backdrop" @click.self="closeModal">
    <div class="modal-card">
      <!-- Header del Modal -->
      <div class="modal-header">
        <div class="modal-title-box">
          <h3>Incorporar Personal</h3>
          <p>Sume residentes del hospital o registre un nuevo personal fijo</p>
        </div>
        <button class="btn-close-modal" @click="closeModal" title="Cerrar">✕</button>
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
        <button type="button" class="btn-cancel" @click="closeModal">
          Cerrar
        </button>
      </div>
    </div>
  </div>
</template>

<style scoped>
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

.modal-tab-body {
  padding: 1.25rem 1.5rem;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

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

.alert-success-banner {
  background-color: #dcfce7;
  color: #166534;
  border: 1px solid #bbf7d0;
  padding: 0.6rem 0.85rem;
  border-radius: 8px;
  font-size: 0.825rem;
  font-weight: 600;
}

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

.w-full {
  width: 100%;
}
</style>