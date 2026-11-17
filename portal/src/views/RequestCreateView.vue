<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRequestOrder } from '@/composables/useRequestOrder'
import RequestParamsCard from '@/components/requests/RequestParamsCard.vue'
import QuotasSummaryGrid from '@/components/requests/QuotasSummaryGrid.vue'
import PersonnelOrderTable from '@/components/requests/PersonnelOrderTable.vue'
import IncorporatePersonnelModal from '@/components/requests/IncorporatePersonnelModal.vue'
import EditPersonnelModal from '@/components/requests/EditPersonnelModal.vue'
import DeletePersonnelModal from '@/components/requests/DeletePersonnelModal.vue'
import OrderSuccessModal from '@/components/requests/OrderSuccessModal.vue'

const {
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
} = useRequestOrder()

// Control visual de modales de personal
const showPersonnelModal = ref(false)
const personToEdit = ref(null)
const personToDelete = ref(null)
const personnelFeedbackMsg = ref(null)

const existingPersonnelIds = computed(() => personnelList.value.map((p) => p.id))

function showFeedback(message) {
  personnelFeedbackMsg.value = message
  setTimeout(() => {
    personnelFeedbackMsg.value = null
  }, 5000)
}

function handlePersonUpdated(updatedData) {
  updatePersonInOrderList(updatedData)
  showFeedback(`Datos de ${updatedData.apellido}, ${updatedData.nombre} actualizados correctamente.`)
}

function handlePersonDeleted({ id, message }) {
  removePersonFromOrderList(id)
  showFeedback(message)
}

function handleRemoveResident(personId) {
  removePersonFromOrderList(personId)
  showFeedback('Residente quitado de la lista del pedido actual.')
}

onMounted(() => {
  loadInitialData()
})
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
      <RequestParamsCard
        v-model:periodicity="periodicity"
        v-model:selected-date="selectedDate"
        :min-date="minDate"
        :calculated-date-range="calculatedDateRange"
        :loading-previous-template="loadingPreviousTemplate"
        :template-feedback-msg="templateFeedbackMsg"
        @load-template="loadPreviousTemplate"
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
        :personnel-feedback-msg="personnelFeedbackMsg"
        @open-modal="showPersonnelModal = true"
        @toggle-col="toggleColumnMeal"
        @toggle-row="togglePersonAllMeals"
        @edit-person="personToEdit = $event"
        @delete-person="personToDelete = $event"
        @remove-resident="handleRemoveResident"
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

    <!-- MODAL DE CONFIRMACIÓN DE PEDIDO REGISTRADO -->
    <OrderSuccessModal
      :show="showSuccessModal"
      :sector-name="sectorName"
      :success-data="submitSuccessData"
      @close="handleCloseSuccessModal"
      @start-new="handleStartNewOrder"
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
</style>