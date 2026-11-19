<script setup>
/**
 * @file PersonnelOrderTable.vue
 * @description Tabla principal interactiva para la asignación nominada de comidas al personal del sector y residentes.
 * Incluye buscador dinámico con botón de limpieza, acciones masivas por columna (tipo de comida) o por fila
 * (persona), gestión de fichas (edición y baja de personal fijo), remoción de residentes, visualización de
 * viandas regulares vs. excepciones, y pie de página con botones de acción y manejo de errores/conflictos 409.
 */

import { ref, watch, nextTick } from 'vue'
import { formatDate } from '@/utils/dateAndText'

/**
 * Propiedades del componente.
 * @property {number} totalCount - Cantidad total de comensales en la nómina del pedido.
 * @property {Array<Object>} filteredPersonnel - Lista de comensales visible tras aplicar el filtro de búsqueda.
 * @property {string} searchQuery - Texto ingresado en el buscador rápido.
 * @property {Function} getItemStatus - Función `(person, mealKey) => 'REGULAR' | 'EXCEPCIÓN' | null`.
 * @property {boolean} [isSubmitting=false] - Indica si la petición de guardado está en curso.
 * @property {string|null} [submitError=null] - Mensaje de error devuelto por la API al confirmar el pedido.
 * @property {Array<{ fecha: string, request_id: number }>} [conflictingRequests=[]] - Lista de pedidos en conflicto (error 409).
 * @property {string|null} [personnelFeedbackMsg=null] - Mensaje informativo tras agregar, editar o dar de baja a una persona.
 * @property {boolean} [isEditMode=false] - Indica si se está editando un pedido previamente confirmado.
 */
const props = defineProps({
  totalCount: {
    type: Number,
    required: true,
  },
  filteredPersonnel: {
    type: Array,
    required: true,
  },
  searchQuery: {
    type: String,
    required: true,
  },
  getItemStatus: {
    type: Function,
    required: true,
  },
  isSubmitting: {
    type: Boolean,
    default: false,
  },
  submitError: {
    type: String,
    default: null,
  },
  conflictingRequests: {
    type: Array,
    default: () => [],
  },
  personnelFeedbackMsg: {
    type: String,
    default: null,
  },
  isEditMode: {
    type: Boolean,
    default: false,
  },
})

/**
 * Eventos emitidos por el componente.
 * @fires update:searchQuery - Emite el cambio en el término de búsqueda.
 * @fires open-modal - Solicita abrir el modal para incorporar nuevo personal o residente.
 * @fires toggle-col - Alterna una comida específica para toda la nómina.
 * @fires toggle-row - Alterna todas las comidas para una persona determinada.
 * @fires edit-person - Solicita abrir el modal de edición para una persona fija.
 * @fires delete-person - Solicita abrir el modal de baja para una persona fija.
 * @fires remove-resident - Solicita quitar a un residente del pedido actual.
 * @fires reset-meals - Solicita desmarcar todas las viandas de la tabla.
 * @fires submit - Solicita confirmar y persistir el pedido.
 * @fires dismiss-error - Solicita ocultar el banner de error de confirmación.
 * @fires dismiss-feedback - Solicita ocultar el banner de feedback de operaciones sobre personal.
 * @fires open-existing-request - Solicita abrir un pedido en conflicto para su edición.
 */
const emit = defineEmits([
  'update:searchQuery',
  'open-modal',
  'toggle-col',
  'toggle-row',
  'edit-person',
  'delete-person',
  'remove-resident',
  'reset-meals',
  'submit',
  'dismiss-error',
  'dismiss-feedback',
  'open-existing-request',
])

/** Claves canónicas de los tipos de comida admitidos. */
const MEALS = ['desayuno', 'almuerzo', 'merienda', 'cena']

/** @type {import('vue').Ref<HTMLElement|null>} Referencia al elemento HTML del banner de feedback para auto-scroll */
const feedbackBannerRef = ref(null)
/** @type {import('vue').Ref<HTMLElement|null>} Referencia al elemento HTML del banner de error para auto-scroll */
const submitErrorBannerRef = ref(null)

// Auto-desplazamiento suave al mostrar mensajes de feedback sobre operaciones de personal
watch(
  () => props.personnelFeedbackMsg,
  async (newMsg) => {
    if (!newMsg) return
    await nextTick()
    feedbackBannerRef.value?.scrollIntoView({
      behavior: 'smooth',
      block: 'center',
    })
  }
)

// Auto-desplazamiento suave al producirse un error de validación o conflicto en el envío
watch(
  () => props.submitError,
  async (newErr) => {
    if (!newErr) return
    await nextTick()
    submitErrorBannerRef.value?.scrollIntoView({
      behavior: 'smooth',
      block: 'center',
    })
  }
)
</script>

<template>
  <section class="card table-card">
    <!-- BARRA SUPERIOR DE LA TABLA -->
    <div class="table-toolbar">
      <div class="toolbar-info">
        <h2>Personal Incluido en el Pedido</h2>
        <span class="text-muted">
          {{ totalCount }} comensales en la nómina del pedido
        </span>
      </div>

      <div class="toolbar-actions">
        <div class="search-box">
          <span class="search-icon">🔍</span>
          <input
            type="text"
            :value="searchQuery"
            @input="emit('update:searchQuery', $event.target.value)"
            placeholder="Buscar por DNI o nombre..."
            class="search-input"
          />
          <button
            v-if="searchQuery"
            type="button"
            class="btn-clear-search-main"
            title="Limpiar búsqueda"
            @click="emit('update:searchQuery', '')"
          >
            ✕
          </button>
        </div>
        <button
          class="btn-primary btn-incorporate"
          type="button"
          @click="emit('open-modal')"
        >
          + Incorporar Personal
        </button>
      </div>
    </div>

    <!-- BANNER DE FEEDBACK AL EDITAR / DAR DE BAJA PERSONAL -->
    <div
      v-if="personnelFeedbackMsg"
      ref="feedbackBannerRef"
      class="personnel-feedback-banner"
    >
      <div class="feedback-content">
        <span>✓</span>
        <span>{{ personnelFeedbackMsg }}</span>
      </div>
      <button
        type="button"
        class="btn-dismiss-feedback"
        @click="emit('dismiss-feedback')"
        title="Cerrar aviso"
      >
        ✕
      </button>
    </div>

    <!-- ESTADO VACÍO -->
    <div v-if="totalCount === 0" class="empty-state">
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
              v-for="meal in MEALS"
              :key="meal"
              class="th-meal text-center"
            >
              <div class="th-meal-content">
                <span class="meal-title">{{ meal }}</span>
                <button
                  type="button"
                  class="btn-toggle-col"
                  @click="emit('toggle-col', meal)"
                  title="Marcar o desmarcar todos"
                >
                  Todos
                </button>
              </div>
            </th>
            <th class="th-manage text-center">Acciones</th>
          </tr>
        </thead>
        <tbody>
          <tr
            v-for="person in filteredPersonnel"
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
                @click="emit('toggle-row', person)"
                title="Alternar todas las comidas para esta persona"
              >
                Alternar
              </button>
            </td>

            <!-- Columnas de Comidas -->
            <td
              v-for="meal in MEALS"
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

            <!-- Acciones de gestión (Editar / Baja para Fijo, Quitar para Residente) -->
            <td class="td-manage text-center">
              <div v-if="person.tipo === 'Residente'" class="row-actions-group">
                <button
                  type="button"
                  class="btn-row-icon btn-remove-resident"
                  @click="emit('remove-resident', person.id)"
                  title="Quitar residente de este pedido"
                >
                  ✕ Quitar
                </button>
              </div>
              <div v-else class="row-actions-group">
                <button
                  type="button"
                  class="btn-row-icon btn-edit-person"
                  @click="emit('edit-person', person)"
                  title="Editar datos del personal"
                >
                  ✏️
                </button>
                <button
                  type="button"
                  class="btn-row-icon btn-delete-person"
                  @click="emit('delete-person', person)"
                  title="Dar de baja del sector"
                >
                  🗑️
                </button>
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- BANNER DE ERROR EN REGISTRO DE PEDIDO -->
    <div
      v-if="submitError"
      ref="submitErrorBannerRef"
      class="submit-error-banner"
    >
      <div class="error-content">
        <span class="error-icon">⚠️</span>
        <div class="error-text">
          <strong>No se pudo registrar el pedido</strong>
          <p>{{ submitError }}</p>

          <!-- Botones directos para abrir y editar pedidos existentes en conflicto -->
          <div v-if="conflictingRequests.length > 0" class="conflict-actions">
            <button
              v-for="conflict in conflictingRequests"
              :key="conflict.request_id"
              type="button"
              class="btn-open-conflict"
              @click="emit('open-existing-request', conflict.request_id)"
            >
              ✏️ Abrir y editar Pedido #{{ conflict.request_id }} ({{ formatDate(conflict.fecha) }})
            </button>
          </div>
        </div>
      </div>
      <button type="button" class="btn-dismiss-error" @click="emit('dismiss-error')" title="Descartar">✕</button>
    </div>

    <!-- FOOTER DE ACCIONES -->
    <div class="table-footer">
      <button
        type="button"
        class="btn-cancel"
        :disabled="isSubmitting"
        @click="emit('reset-meals')"
      >
        Limpiar Selección
      </button>
      <button
        type="button"
        class="btn-primary btn-submit-order"
        :disabled="totalCount === 0 || isSubmitting"
        @click="emit('submit')"
      >
        <span v-if="isSubmitting" class="spinner-inline"></span>
        <span>
          {{
            isSubmitting
              ? 'Guardando cambios...'
              : isEditMode
                ? '💾 Guardar Cambios del Pedido'
                : 'Confirmar y Guardar Pedido'
          }}
        </span>
      </button>
    </div>
  </section>
</template>

<style scoped>
.card {
  background: #ffffff;
  border: 1px solid #dde7e3;
  border-radius: 12px;
  box-shadow: 0 2px 6px rgba(0, 0, 0, 0.04);
}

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

/* Banner de feedback de personal */
.personnel-feedback-banner {
  margin: 0.85rem 1.5rem 0;
  padding: 0.65rem 1rem;
  background-color: #f0fdf4;
  border: 1px solid #bbf7d0;
  border-radius: 8px;
  color: #166534;
  font-size: 0.825rem;
  font-weight: 600;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
}

.feedback-content {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.btn-dismiss-feedback {
  background: none;
  border: none;
  color: #166534;
  font-size: 0.95rem;
  cursor: pointer;
  opacity: 0.7;
}

.btn-dismiss-feedback:hover {
  opacity: 1;
}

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

/* Acciones por fila */
.row-actions-group {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.35rem;
}

.btn-row-icon {
  border: 1px solid #cbd5e1;
  background-color: #ffffff;
  border-radius: 6px;
  padding: 0.28rem 0.5rem;
  font-size: 0.775rem;
  cursor: pointer;
  transition: all 0.15s ease;
  line-height: 1.1;
}

.btn-edit-person:hover {
  background-color: #e8efec;
  border-color: #14463f;
}

.btn-delete-person:hover {
  background-color: #fef2f2;
  border-color: #ef4444;
}

.btn-remove-resident {
  color: #6b21a8;
  background-color: #faf5ff;
  border-color: #e9d5ff;
  font-size: 0.7rem;
  font-weight: 600;
}

.btn-remove-resident:hover {
  background-color: #f3e8ff;
  border-color: #c084fc;
}

.table-footer {
  padding: 1rem 1.5rem;
  background-color: #f8fafc;
  border-top: 1px solid #e2e8f0;
  display: flex;
  justify-content: flex-end;
  align-items: center;
  gap: 0.85rem;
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

.btn-cancel:hover:not(:disabled) {
  background-color: #f1f5f9;
  color: #1e293b;
}

.btn-cancel:disabled {
  opacity: 0.5;
  cursor: not-allowed;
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

.text-center {
  text-align: center;
}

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

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

.conflict-actions {
  margin-top: 0.65rem;
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}

.btn-open-conflict {
  background-color: #ffffff;
  color: #991b1b;
  border: 1px solid #f87171;
  border-radius: 6px;
  padding: 0.35rem 0.75rem;
  font-size: 0.775rem;
  font-weight: 700;
  cursor: pointer;
  transition: all 0.15s ease;
}

.btn-open-conflict:hover {
  background-color: #fee2e2;
  border-color: #dc2626;
}

/* ==========================================================================
   ADAPTACIONES RESPONSIVE (3 resoluciones: Tablets 768px-1024px, Móviles <767px)
   ========================================================================== */
@media (min-width: 768px) and (max-width: 1024px) {
  .table-header {
    flex-direction: column;
    align-items: stretch;
    gap: 0.75rem;
  }

  .search-box {
    width: 100%;
  }

  .table-wrapper {
    overflow-x: auto;
  }
}

@media (max-width: 767px) {
  .table-header {
    flex-direction: column;
    align-items: stretch;
    gap: 0.75rem;
  }

  .search-box {
    width: 100%;
  }

  .table-wrapper {
    overflow-x: auto;
  }

  .table-footer {
    flex-direction: column;
    gap: 0.75rem;
  }

  .btn-cancel,
  .btn-submit-order {
    width: 100%;
  }
}
</style>