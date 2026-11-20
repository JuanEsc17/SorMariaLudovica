<script setup>
/**
 * @file RequestCreateView.vue
 * @description Vista principal de "Carga de Pedido de Comidas" y "Modo Edición" para el rol Jefe de Servicio.
 * Permite confeccionar solicitudes nominadas de viandas (diaria, semanal o mensual), excluir días
 * puntuales, visualizar cupos y excepciones en tiempo real, incorporar residentes o nuevo personal fijo,
 * y editar pedidos confirmados antes de su horario de corte.
 */

import { ref, computed, watch, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useRequestOrder } from '@/composables/useRequestOrder'
import RequestParamsCard from '@/components/requests/RequestParamsCard.vue'
import QuotasSummaryGrid from '@/components/requests/QuotasSummaryGrid.vue'
import PersonnelOrderTable from '@/components/requests/PersonnelOrderTable.vue'
import IncorporatePersonnelModal from '@/components/requests/IncorporatePersonnelModal.vue'
import EditPersonnelModal from '@/components/requests/EditPersonnelModal.vue'
import DeletePersonnelModal from '@/components/requests/DeletePersonnelModal.vue'
import OrderSuccessModal from '@/components/requests/OrderSuccessModal.vue'
import { formatDate } from '@/utils/dateAndText'

const route = useRoute()
const router = useRouter()

const {
  loading,
  loadingError,
  editingRequestId,
  loadingEditRequest,
  isEditMode,
  periodicity,
  selectedDate,
  minDate,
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
} = useRequestOrder()

// --- ESTADOS DE CONTROL VISUAL DE MODALES DE PERSONAL ---
/** @type {import('vue').Ref<boolean>} Controla la visibilidad del modal para incorporar residentes o personal fijo */
const showPersonnelModal = ref(false)
/** @type {import('vue').Ref<Object|null>} Referencia a la persona seleccionada para edición de ficha */
const personToEdit = ref(null)
/** @type {import('vue').Ref<Object|null>} Referencia a la persona seleccionada para confirmación de baja */
const personToDelete = ref(null)
/** @type {import('vue').Ref<string|null>} Mensaje temporal de feedback tras operaciones de personal */
const personnelFeedbackMsg = ref(null)

/**
 * Arreglo con los IDs de todas las personas actualmente incorporadas al pedido.
 * Utilizado por el modal de incorporación para evitar duplicados en la lista activa.
 */
const existingPersonnelIds = computed(() => personnelList.value.map((p) => p.id))

/**
 * Muestra un mensaje temporal de confirmación o alerta en la barra de feedback de la tabla.
 *
 * @param {string} message - Texto informativo a desplegar.
 */
function showFeedback(message) {
  personnelFeedbackMsg.value = message
  setTimeout(() => {
    personnelFeedbackMsg.value = null
  }, 5000)
}

/**
 * Maneja la actualización de datos de una persona emitida por `EditPersonnelModal`.
 *
 * @param {Object} updatedData - Datos modificados del comensal.
 */
function handlePersonUpdated(updatedData) {
  updatePersonInOrderList(updatedData)
  showFeedback(`Datos de ${updatedData.apellido}, ${updatedData.nombre} actualizados correctamente.`)
}

/**
 * Maneja la confirmación de baja de una persona emitida por `DeletePersonnelModal`.
 *
 * @param {{ id: number|string, message: string }} payload - ID de la persona y mensaje de resultado de la API.
 */
function handlePersonDeleted({ id, message }) {
  removePersonFromOrderList(id)
  showFeedback(message)
}

/**
 * Quita a un comensal de tipo Residente de la lista transitoria del pedido en confección.
 *
 * @param {number|string} personId - Identificador único del residente.
 */
function handleRemoveResident(personId) {
  removePersonFromOrderList(personId)
  showFeedback('Residente quitado de la lista del pedido actual.')
}

/**
 * Carga un pedido existente para su edición y desplaza la vista hacia la parte superior.
 *
 * @async
 * @param {number|string} requestId - Identificador del pedido a editar.
 * @returns {Promise<void>}
 */
async function handleOpenExistingRequest(requestId) {
  await loadOrderForEdit(requestId)
  window.scrollTo({ top: 0, behavior: 'smooth' })
}

/**
 * Cancela el modo de edición y limpia el parámetro query `?edit=...` de la URL.
 */
function handleCancelEdit() {
  cancelEditMode()
  if (route.query.edit) {
    router.replace({ path: route.path })
  }
}

/**
 * Cierra el modal de éxito y limpia el parámetro query `?edit=...` de la URL si existiera.
 */
function onCloseSuccessModal() {
  handleCloseSuccessModal()
  if (route.query.edit) {
    router.replace({ path: route.path })
  }
}

/**
 * Prepara la pantalla para cargar un nuevo pedido tras cerrar el modal de éxito.
 */
function onStartNewOrder() {
  handleStartNewOrder()
  if (route.query.edit) {
    router.replace({ path: route.path })
  }
}

// Reaccionar si cambia el query ?edit=... estando ya dentro de la ruta
watch(
  () => route.query.edit,
  async (newEditId) => {
    if (newEditId && !loading.value) {
      await handleOpenExistingRequest(Number(newEditId))
    }
  }
)

onMounted(async () => {
  await loadInitialData()
  if (route.query.edit && !loadingError.value) {
    await loadOrderForEdit(Number(route.query.edit))
  }
})
</script>

<template>
  <div class="request-page">
    <!-- ENCABEZADO DE LA VISTA -->
    <header class="page-header">
      <div class="header-titles">
        <div class="title-row">
          <h1>
            {{ isEditMode ? `Edición de Pedido #${editingRequestId}` : 'Carga de Pedido de Comidas' }}
          </h1>
          <span class="sector-pill">{{ sectorName }}</span>
          <span v-if="isEditMode" class="edit-mode-pill">✏️ MODO EDICIÓN</span>
        </div>
        <p class="subtitle">
          {{
            isEditMode
              ? 'Modificación de comensales y viandas asignadas para el pedido seleccionado'
              : 'Declaración y gestión nominada de viandas para el personal de su sector'
          }}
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

    <!-- BANNER DISTINTIVO DE MODO EDICIÓN -->
    <div v-if="isEditMode" class="edit-mode-banner">
      <div class="edit-banner-info">
        <span class="edit-banner-icon">📝</span>
        <div>
          <strong>Estás editando el Pedido #{{ editingRequestId }} (Fecha: {{ formatDate(selectedDate) }})</strong>
          <p>
            Podés sumar o quitar comensales y cambiar sus viandas. Al guardar, se actualizará este pedido existente.
          </p>
        </div>
      </div>
      <button type="button" class="btn-exit-edit" @click="handleCancelEdit">
        ✕ Cancelar edición y crear pedido nuevo
      </button>
    </div>

    <!-- ESTADO DE CARGA -->
    <div v-if="loading || loadingEditRequest" class="state-card">
      <div class="spinner"></div>
      <p>{{ loadingEditRequest ? 'Cargando detalle del pedido para editar...' : 'Cargando cupos y personal del sector...' }}</p>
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
      <RequestParamsCard
        v-model:periodicity="periodicity"
        v-model:selected-date="selectedDate"
        :min-date="minDate"
        :calculated-date-range="calculatedDateRange"
        :period-days="periodDays"
        :active-dates-count="activeDates.length"
        :daily-menu-breakdown="dailyMenuBreakdown"
        :loading-previous-template="loadingPreviousTemplate"
        :template-feedback-msg="templateFeedbackMsg"
        :is-edit-mode="isEditMode"
        @load-template="loadPreviousTemplate"
        @toggle-day="toggleExcludedDate"
        @toggle-weekends="toggleWeekendsExclusion"
      />

      <QuotasSummaryGrid
        :sector-quotas="sectorQuotas"
        :totals-by-meal="totalsByMeal"
      />

      <PersonnelOrderTable
        v-model:search-query="searchQuery"
        :total-count="personnelList.length"
        :filtered-personnel="filteredPersonnel"
        :get-item-status="getItemStatus"
        :is-submitting="isSubmitting"
        :submit-error="submitError"
        :conflicting-requests="conflictingRequests"
        :personnel-feedback-msg="personnelFeedbackMsg"
        :is-edit-mode="isEditMode"
        @open-modal="showPersonnelModal = true"
        @toggle-col="toggleColumnMeal"
        @toggle-row="togglePersonAllMeals"
        @edit-person="personToEdit = $event"
        @delete-person="personToDelete = $event"
        @remove-resident="handleRemoveResident"
        @open-existing-request="handleOpenExistingRequest"
        @reset-meals="resetSelectedMeals"
        @submit="submitRequest"
        @dismiss-error="submitError = null"
        @dismiss-feedback="personnelFeedbackMsg = null"
      />
    </template>

    <!-- MODAL UNIFICADO: INCORPORAR PERSONAL AL PEDIDO -->
    <IncorporatePersonnelModal
      :show="showPersonnelModal"
      :sector-name="sectorName"
      :existing-ids="existingPersonnelIds"
      v-model:menu-types="menuTypes"
      v-model:personnel-types="personnelTypes"
      @close="showPersonnelModal = false"
      @add-person="addPersonToOrderList"
    />

    <!-- MODAL DE EDICIÓN DE PERSONAL FIJO -->
    <EditPersonnelModal
      :show="Boolean(personToEdit)"
      :person="personToEdit"
      :sector-name="sectorName"
      v-model:menu-types="menuTypes"
      v-model:personnel-types="personnelTypes"
      @close="personToEdit = null"
      @updated="handlePersonUpdated"
    />

    <!-- MODAL DE BAJA DE PERSONAL FIJO -->
    <DeletePersonnelModal
      :show="Boolean(personToDelete)"
      :person="personToDelete"
      :sector-name="sectorName"
      @close="personToDelete = null"
      @deleted="handlePersonDeleted"
    />

    <!-- MODAL DE CONFIRMACIÓN DE PEDIDO REGISTRADO / ACTUALIZADO -->
    <OrderSuccessModal
      :show="showSuccessModal"
      :sector-name="sectorName"
      :success-data="submitSuccessData"
      @close="onCloseSuccessModal"
      @start-new="onStartNewOrder"
    />
  </div>
</template>

<style scoped>
.request-page {
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
  width: 100%;
  color: #1e2d29;
  font-family: 'Figtree', system-ui, -apple-system, sans-serif;
}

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

.edit-mode-pill {
  background-color: #dbeafe;
  color: #1e40af;
  font-size: 0.75rem;
  font-weight: 800;
  padding: 0.25rem 0.75rem;
  border-radius: 9999px;
  border: 1px solid #93c5fd;
  letter-spacing: 0.03em;
}

/* Banner distintivo de Modo Edición */
.edit-mode-banner {
  background-color: #eff6ff;
  border: 1px solid #bfdbfe;
  border-left: 5px solid #2563eb;
  border-radius: 10px;
  padding: 1rem 1.25rem;
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 1rem;
  box-shadow: 0 2px 6px rgba(37, 99, 235, 0.08);
}

.edit-banner-info {
  display: flex;
  align-items: flex-start;
  gap: 0.75rem;
}

.edit-banner-icon {
  font-size: 1.35rem;
  line-height: 1.1;
}

.edit-banner-info strong {
  display: block;
  font-size: 0.925rem;
  color: #1e3a8a;
  margin-bottom: 0.15rem;
}

.edit-banner-info p {
  margin: 0;
  font-size: 0.8rem;
  color: #1d4ed8;
}

.btn-exit-edit {
  background-color: #ffffff;
  color: #1e40af;
  border: 1px solid #93c5fd;
  border-radius: 8px;
  padding: 0.5rem 1rem;
  font-size: 0.8rem;
  font-weight: 700;
  cursor: pointer;
  white-space: nowrap;
  transition: all 0.15s ease;
}

.btn-exit-edit:hover {
  background-color: #dbeafe;
  border-color: #3b82f6;
}

.subtitle {
  color: #64748b;
  font-size: 0.875rem;
  margin: 0;
}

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

/* ==========================================================================
   ADAPTACIONES RESPONSIVE (3 resoluciones: Tablets 768px-1024px, Móviles <767px)
   ========================================================================== */
@media (min-width: 768px) and (max-width: 1024px) {
  .page-header {
    flex-direction: column;
    align-items: stretch;
    gap: 1rem;
  }

  .cutoff-badge {
    align-self: flex-start;
  }

  .edit-mode-banner {
    flex-direction: column;
    align-items: flex-start;
    gap: 1rem;
  }

  .btn-exit-edit {
    width: 100%;
    text-align: center;
  }
}

@media (max-width: 767px) {
  .page-header {
    flex-direction: column;
    align-items: stretch;
    gap: 1rem;
  }

  .title-row {
    flex-direction: column;
    align-items: flex-start;
    gap: 0.5rem;
  }

  .cutoff-badge {
    justify-content: center;
    width: 100%;
  }

  .edit-mode-banner {
    flex-direction: column;
    align-items: flex-start;
    gap: 1rem;
  }

  .btn-exit-edit {
    width: 100%;
    text-align: center;
  }
}
</style>