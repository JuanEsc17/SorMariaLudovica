<script setup>
/**
 * @file RequestHistoryView.vue
 * @description Vista "Mis Pedidos" para el rol Jefe de Servicio.
 * Presenta el listado paginado de pedidos del sector con filtros combinados por fechas, estado,
 * tipo de comida y menú. Permite consultar el detalle discriminado de viandas, navegar a la edición
 * de pedidos vigentes y dar de baja pedidos que no hayan superado el horario de corte.
 */

import { onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useRequestHistory } from '@/composables/useRequestHistory'
import { formatDate } from '@/utils/dateAndText'
import RequestDetailModal from '@/components/requests/RequestDetailModal.vue'
import DeleteRequestModal from '@/components/requests/DeleteRequestModal.vue'

const router = useRouter()

const {
  loading,
  loadingError,
  items,
  menuTypes,
  pagination,
  filters,
  sectorName,
  cutoffTime,
  selectedOrder,
  loadingDetail,
  detailError,
  orderToDelete,
  isDeleting,
  deleteError,
  feedbackMessage,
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
} = useRequestHistory()

/**
 * Metadatos de presentación visual para cada estado posible de un pedido.
 * @type {Record<string, { label: string, cls: string }>}
 */
const STATUS_LABELS = {
  confirmado: { label: 'Confirmado', cls: 'badge-confirmed' },
  autorizado: { label: 'Autorizado', cls: 'badge-authorized' },
  parcialmente_autorizado: { label: 'Parcialmente Autorizado', cls: 'badge-partial' },
  rechazado: { label: 'Rechazado', cls: 'badge-rejected' },
}

/**
 * Mapeo de nombres legibles para los tipos de comida.
 * @type {Record<string, string>}
 */
const MEAL_SHORT = {
  desayuno: 'Desayuno',
  almuerzo: 'Almuerzo',
  merienda: 'Merienda',
  cena: 'Cena',
}

/**
 * Obtiene la configuración de texto y clase CSS de la insignia según el estado del pedido.
 *
 * @param {string} estado - Clave de estado ('confirmado', 'autorizado', 'rechazado', etc.).
 * @returns {{ label: string, cls: string }} Configuración de la insignia visual.
 */
function getStatusBadge(estado) {
  return STATUS_LABELS[estado] || { label: estado, cls: 'badge-confirmed' }
}

/**
 * Redirige a la pantalla de carga en Modo Edición para el pedido indicado (`/pedidos?edit=:id`).
 *
 * @param {number|string} orderId - Identificador del pedido a editar.
 */
function goToEditOrder(orderId) {
  closeOrderDetail()
  router.push({ path: '/pedidos', query: { edit: orderId } })
}

/**
 * Redirige a la pantalla de confección de un nuevo pedido (`/pedidos`).
 */
function goToCreateOrder() {
  router.push('/pedidos')
}

onMounted(() => {
  initHistory()
})
</script>

<template>
  <div class="history-page">
    <!-- ENCABEZADO -->
    <header class="page-header">
      <div class="header-titles">
        <div class="title-row">
          <h1>Mis Pedidos</h1>
          <span class="sector-pill">{{ sectorName }}</span>
        </div>
        <p class="subtitle">
          Historial de solicitudes de comidas del sector, estado de autorización y gestión de pedidos vigentes
        </p>
      </div>

      <div class="header-actions">
        <div class="cutoff-badge">
          <span class="cutoff-icon">⏱️</span>
          <div class="cutoff-text">
            <span class="cutoff-label">Corte de edición/baja (día anterior):</span>
            <strong class="cutoff-time">{{ cutoffTime }} hs</strong>
          </div>
        </div>

        <button type="button" class="btn-primary" @click="goToCreateOrder">
          ➕ Nuevo Pedido
        </button>
      </div>
    </header>

    <!-- BANNER DE FEEDBACK (ej. pedido eliminado) -->
    <div v-if="feedbackMessage" class="feedback-banner">
      <span>✅ {{ feedbackMessage }}</span>
      <button type="button" class="btn-close-banner" @click="feedbackMessage = null">✕</button>
    </div>

    <!-- TARJETA DE FILTROS -->
    <section class="card filters-card">
      <form class="filters-grid" @submit.prevent="applyFilters">
        <div class="form-group">
          <label for="filterDesde">Fecha Desde</label>
          <input
            id="filterDesde"
            v-model="filters.fecha_desde"
            type="date"
            class="form-control"
          />
        </div>

        <div class="form-group">
          <label for="filterHasta">Fecha Hasta</label>
          <input
            id="filterHasta"
            v-model="filters.fecha_hasta"
            type="date"
            class="form-control"
          />
        </div>

        <div class="form-group">
          <label for="filterEstado">Estado</label>
          <select id="filterEstado" v-model="filters.estado" class="form-control">
            <option value="">Todos los estados</option>
            <option value="confirmado">Confirmado</option>
            <option value="autorizado">Autorizado</option>
            <option value="parcialmente_autorizado">Parcialmente Autorizado</option>
            <option value="rechazado">Rechazado</option>
          </select>
        </div>

        <div class="form-group">
          <label for="filterComida">Tipo de Comida</label>
          <select id="filterComida" v-model="filters.tipo_comida" class="form-control">
            <option value="">Todas las comidas</option>
            <option value="desayuno">Desayuno</option>
            <option value="almuerzo">Almuerzo</option>
            <option value="merienda">Merienda</option>
            <option value="cena">Cena</option>
          </select>
        </div>

        <div class="form-group">
          <label for="filterMenu">Tipo de Menú</label>
          <select id="filterMenu" v-model="filters.tipo_menu_id" class="form-control">
            <option value="">Todos los menús</option>
            <option v-for="menu in menuTypes" :key="menu.id" :value="menu.id">
              {{ menu.nombre }}
            </option>
          </select>
        </div>

        <div class="filter-buttons">
          <button type="submit" class="btn-filter" :disabled="loading">
            🔍 Filtrar
          </button>
          <button type="button" class="btn-clear" :disabled="loading" @click="resetFilters">
            Limpiar
          </button>
        </div>
      </form>
    </section>

    <!-- ESTADO DE CARGA -->
    <div v-if="loading" class="state-card">
      <div class="spinner"></div>
      <p>Cargando historial de pedidos...</p>
    </div>

    <!-- ESTADO DE ERROR -->
    <div v-else-if="loadingError" class="alert-error-card">
      <div class="alert-info">
        <span class="alert-icon">⚠️</span>
        <div>
          <h3>No se pudo cargar el historial</h3>
          <p>{{ loadingError }}</p>
        </div>
      </div>
      <button type="button" class="btn-retry" @click="fetchRequests(pagination.page)">
        Reintentar
      </button>
    </div>

    <!-- LISTADO VACÍO -->
    <div v-else-if="items.length === 0" class="empty-card">
      <span class="empty-icon">📭</span>
      <h3>No se encontraron pedidos</h3>
      <p>No hay solicitudes registradas para este sector con los filtros seleccionados.</p>
      <button type="button" class="btn-primary" @click="goToCreateOrder">
        ➕ Crear primer pedido
      </button>
    </div>

    <!-- TABLA DE PEDIDOS -->
    <section v-else class="card table-card">
      <div class="table-header-bar">
        <span class="results-count">
          Mostrando <strong>{{ items.length }}</strong> de <strong>{{ pagination.total }}</strong> pedidos
        </span>
      </div>

      <div class="table-responsive">
        <table class="orders-table">
          <thead>
            <tr>
              <th>Pedido</th>
              <th>Fecha del Servicio</th>
              <th>Estado</th>
              <th>Resumen de Viandas Pedidas</th>
              <th>Creado por</th>
              <th class="text-right">Acciones</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="order in items" :key="order.id">
              <td class="font-bold text-primary">#{{ order.id }}</td>

              <td>
                <div class="date-cell">
                  <strong>{{ formatDate(order.fecha_desde) }}</strong>
                  <small class="capitalize text-muted">Carga {{ order.periodicidad }}</small>
                </div>
              </td>

              <td>
                <span class="status-badge" :class="getStatusBadge(order.estado).cls">
                  {{ getStatusBadge(order.estado).label }}
                </span>
                <p v-if="order.estado === 'rechazado' && order.motivo_rechazo" class="rejection-hint">
                  Motivo: {{ order.motivo_rechazo }}
                </p>
              </td>

              <td>
                <div v-if="order.totales?.length" class="totales-pills">
                  <span
                    v-for="(t, idx) in order.totales"
                    :key="idx"
                    class="total-pill"
                  >
                    {{ MEAL_SHORT[t.tipo_comida] || t.tipo_comida }} ({{ t.tipo_menu }}):
                    <strong>{{ t.cantidad }}</strong>
                  </span>
                </div>
                <span v-else class="text-muted">Sin detalles</span>
              </td>

              <td class="text-muted">{{ order.creado_por }}</td>

              <td class="actions-cell">
                <div class="actions-group">
                  <button
                    type="button"
                    class="btn-action btn-view"
                    title="Ver detalle completo"
                    @click="openOrderDetail(order.id)"
                  >
                    👁️ Detalle
                  </button>

                  <button
                    type="button"
                    class="btn-action btn-edit"
                    :disabled="!canModifyOrDelete(order)"
                    :title="
                      canModifyOrDelete(order)
                        ? 'Editar pedido'
                        : 'Solo editable en estado confirmado antes del horario de corte'
                    "
                    @click="goToEditOrder(order.id)"
                  >
                    ✏️ Editar
                  </button>

                  <button
                    type="button"
                    class="btn-action btn-delete"
                    :disabled="!canModifyOrDelete(order)"
                    :title="
                      canModifyOrDelete(order)
                        ? 'Eliminar pedido'
                        : 'Solo eliminable en estado confirmado antes del horario de corte'
                    "
                    @click="promptDeleteOrder(order)"
                  >
                    🗑️
                  </button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <!-- PAGINACIÓN -->
      <div v-if="pagination.pages > 1" class="pagination-bar">
        <button
          type="button"
          class="btn-page"
          :disabled="pagination.page <= 1"
          @click="changePage(pagination.page - 1)"
        >
          ← Anterior
        </button>

        <span class="page-info">
          Página <strong>{{ pagination.page }}</strong> de <strong>{{ pagination.pages }}</strong>
        </span>

        <button
          type="button"
          class="btn-page"
          :disabled="pagination.page >= pagination.pages"
          @click="changePage(pagination.page + 1)"
        >
          Siguiente →
        </button>
      </div>
    </section>

    <!-- MODAL DE DETALLE COMPLETO -->
    <RequestDetailModal
      :show="Boolean(selectedOrder)"
      :order="selectedOrder"
      :loading="loadingDetail"
      :error-message="detailError"
      :can-edit="selectedOrder ? canModifyOrDelete(selectedOrder) : false"
      @close="closeOrderDetail"
      @edit="goToEditOrder"
    />

    <!-- MODAL DE CONFIRMACIÓN DE ELIMINACIÓN -->
    <DeleteRequestModal
      :show="Boolean(orderToDelete)"
      :order="orderToDelete"
      :is-deleting="isDeleting"
      :error-message="deleteError"
      @close="closeDeleteModal"
      @confirm="confirmDeleteOrder"
    />
  </div>
</template>

<style scoped>
.history-page {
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

.header-actions {
  display: flex;
  align-items: center;
  gap: 1rem;
  flex-wrap: wrap;
}

.cutoff-badge {
  background-color: #fffbeb;
  border: 1px solid #fde68a;
  border-radius: 10px;
  padding: 0.55rem 0.9rem;
  display: flex;
  align-items: center;
  gap: 0.65rem;
}

.cutoff-text {
  display: flex;
  flex-direction: column;
  line-height: 1.2;
}

.cutoff-label {
  font-size: 0.72rem;
  color: #92400e;
}

.cutoff-time {
  font-size: 0.875rem;
  font-weight: 700;
  color: #b45309;
}

.btn-primary {
  background-color: #14463f;
  color: #ffffff;
  border: none;
  border-radius: 8px;
  padding: 0.65rem 1.15rem;
  font-size: 0.875rem;
  font-weight: 700;
  cursor: pointer;
  transition: background-color 0.15s ease;
}

.btn-primary:hover {
  background-color: #0f352f;
}

.feedback-banner {
  background-color: #f0fdf4;
  border: 1px solid #bbf7d0;
  color: #166534;
  border-radius: 10px;
  padding: 0.85rem 1.15rem;
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 0.875rem;
  font-weight: 600;
}

.btn-close-banner {
  background: none;
  border: none;
  color: #166534;
  cursor: pointer;
  font-weight: 700;
}

.card {
  background: #ffffff;
  border: 1px solid #dde7e3;
  border-radius: 12px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.03);
}

.filters-card {
  padding: 1.15rem 1.35rem;
}

.filters-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
  gap: 0.9rem;
  align-items: end;
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
}

.form-group label {
  font-size: 0.775rem;
  font-weight: 700;
  color: #334155;
}

.form-control {
  padding: 0.5rem 0.7rem;
  border: 1px solid #cbd5e1;
  border-radius: 8px;
  font-size: 0.85rem;
  color: #1e293b;
  background-color: #ffffff;
}

.form-control:focus {
  outline: none;
  border-color: #14463f;
}

.filter-buttons {
  display: flex;
  gap: 0.5rem;
}

.btn-filter {
  flex: 1;
  background-color: #14463f;
  color: #ffffff;
  border: none;
  border-radius: 8px;
  padding: 0.55rem 0.9rem;
  font-size: 0.85rem;
  font-weight: 700;
  cursor: pointer;
}

.btn-filter:hover:not(:disabled) {
  background-color: #0f352f;
}

.btn-clear {
  background-color: #f8fafc;
  color: #475569;
  border: 1px solid #cbd5e1;
  border-radius: 8px;
  padding: 0.55rem 0.85rem;
  font-size: 0.85rem;
  font-weight: 600;
  cursor: pointer;
}

.btn-clear:hover:not(:disabled) {
  background-color: #f1f5f9;
}

.state-card,
.empty-card {
  background: #ffffff;
  border: 1px solid #dde7e3;
  border-radius: 12px;
  padding: 3.5rem 1.5rem;
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  gap: 0.85rem;
  color: #64748b;
}

.empty-icon {
  font-size: 2.5rem;
}

.empty-card h3 {
  margin: 0;
  color: #1e293b;
  font-size: 1.1rem;
}

.empty-card p {
  margin: 0 0 0.5rem;
  font-size: 0.875rem;
}

.spinner {
  width: 38px;
  height: 38px;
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
  gap: 1rem;
}

.alert-info {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.alert-info h3 {
  margin: 0;
  font-size: 0.95rem;
  color: #991b1b;
}

.alert-info p {
  margin: 0.2rem 0 0;
  font-size: 0.8rem;
  color: #b91c1c;
}

.btn-retry {
  background-color: #dc2626;
  color: #ffffff;
  border: none;
  border-radius: 6px;
  padding: 0.5rem 1rem;
  font-size: 0.8rem;
  font-weight: 700;
  cursor: pointer;
}

.table-card {
  overflow: hidden;
}

.table-header-bar {
  padding: 0.85rem 1.25rem;
  border-bottom: 1px solid #e2e8f0;
  background-color: #f8fafc;
  font-size: 0.825rem;
  color: #475569;
}

.table-responsive {
  overflow-x: auto;
}

.orders-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.85rem;
  text-align: left;
}

.orders-table th {
  background-color: #f8fafc;
  padding: 0.75rem 1.15rem;
  font-weight: 700;
  color: #475569;
  border-bottom: 1px solid #e2e8f0;
  white-space: nowrap;
}

.orders-table td {
  padding: 0.85rem 1.15rem;
  border-bottom: 1px solid #f1f5f9;
  vertical-align: middle;
}

.orders-table tr:hover td {
  background-color: #fbfdfc;
}

.font-bold {
  font-weight: 700;
}

.text-primary {
  color: #14463f;
}

.text-muted {
  color: #64748b;
}

.text-right {
  text-align: right;
}

.capitalize {
  text-transform: capitalize;
}

.date-cell {
  display: flex;
  flex-direction: column;
  gap: 0.15rem;
}

.date-cell small {
  font-size: 0.75rem;
}

.status-badge {
  display: inline-block;
  font-size: 0.75rem;
  font-weight: 700;
  padding: 0.25rem 0.65rem;
  border-radius: 9999px;
  white-space: nowrap;
}

.badge-confirmed {
  background-color: #dbeafe;
  color: #1e40af;
}

.badge-authorized {
  background-color: #dcfce7;
  color: #166534;
}

.badge-partial {
  background-color: #fef3c7;
  color: #92400e;
}

.badge-rejected {
  background-color: #fee2e2;
  color: #991b1b;
}

.rejection-hint {
  margin: 0.3rem 0 0;
  font-size: 0.75rem;
  color: #b91c1c;
  max-width: 220px;
}

.totales-pills {
  display: flex;
  flex-wrap: wrap;
  gap: 0.35rem;
}

.total-pill {
  background-color: #f1f5f9;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  padding: 0.2rem 0.5rem;
  font-size: 0.75rem;
  color: #334155;
}

.actions-cell {
  text-align: right;
  white-space: nowrap;
}

.actions-group {
  display: inline-flex;
  align-items: center;
  justify-content: flex-end;
  gap: 0.45rem;
}

.btn-action {
  border-radius: 6px;
  padding: 0.4rem 0.65rem;
  font-size: 0.775rem;
  font-weight: 600;
  cursor: pointer;
  border: 1px solid transparent;
  transition: all 0.15s ease;
}

.btn-view {
  background-color: #f8fafc;
  border-color: #cbd5e1;
  color: #1e293b;
}

.btn-view:hover {
  background-color: #e2e8f0;
}

.btn-edit {
  background-color: #eff6ff;
  border-color: #bfdbfe;
  color: #1d4ed8;
}

.btn-edit:hover:not(:disabled) {
  background-color: #dbeafe;
}

.btn-delete {
  background-color: #fef2f2;
  border-color: #fecaca;
  color: #dc2626;
}

.btn-delete:hover:not(:disabled) {
  background-color: #fee2e2;
}

.btn-action:disabled {
  opacity: 0.45;
  cursor: not-allowed;
}

.pagination-bar {
  padding: 0.9rem 1.25rem;
  border-top: 1px solid #e2e8f0;
  background-color: #f8fafc;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.btn-page {
  background-color: #ffffff;
  border: 1px solid #cbd5e1;
  color: #334155;
  border-radius: 6px;
  padding: 0.4rem 0.85rem;
  font-size: 0.8rem;
  font-weight: 600;
  cursor: pointer;
}

.btn-page:hover:not(:disabled) {
  background-color: #f1f5f9;
}

.btn-page:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.page-info {
  font-size: 0.825rem;
  color: #475569;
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

  .header-actions {
    justify-content: flex-start;
  }

  .filters-grid {
    grid-template-columns: repeat(2, 1fr);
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

  .header-actions {
    flex-direction: column;
    align-items: stretch;
  }

  .cutoff-badge {
    justify-content: center;
  }

  .filters-grid {
    grid-template-columns: 1fr;
  }

  .filter-buttons {
    flex-direction: column;
  }

  .table-header-bar {
    flex-direction: column;
    align-items: flex-start;
    gap: 0.5rem;
  }

  .pagination-bar {
    flex-direction: column;
    gap: 0.75rem;
    align-items: stretch;
    text-align: center;
  }

  .btn-page {
    width: 100%;
  }
}
</style>