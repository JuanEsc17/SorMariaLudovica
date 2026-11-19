<script setup>
/**
 * @file RequestDetailModal.vue
 * @description Modal de detalle completo y nominativo de un pedido de comidas (`GET /api/requests/:id`).
 * Presenta metadatos del pedido, resumen cuantitativo por comida, desglose regular vs. excepción,
 * nómina de personas con sus tipos de menú y viandas solicitadas, y si ya fue revisado por Alimentación,
 * el estado de autorización o motivo de rechazo correspondiente.
 */

import { computed } from 'vue'
import { formatDate } from '@/utils/dateAndText'

/**
 * Propiedades del componente.
 * @property {boolean} [show=false] - Controla la visibilidad del modal.
 * @property {Object|null} [order=null] - Detalle completo del pedido obtenido de la API.
 * @property {boolean} [loading=false] - Indica si la petición de detalle está en curso.
 * @property {string|null} [errorMessage=null] - Mensaje de error si falla la consulta del pedido.
 * @property {boolean} [canEdit=false] - Indica si el pedido todavía puede ser editado por corte y estado.
 */
const props = defineProps({
  show: {
    type: Boolean,
    default: false,
  },
  order: {
    type: Object,
    default: null,
  },
  loading: {
    type: Boolean,
    default: false,
  },
  errorMessage: {
    type: String,
    default: null,
  },
  canEdit: {
    type: Boolean,
    default: false,
  },
})

/**
 * Eventos emitidos por el componente.
 * @fires close - Solicita cerrar el modal de detalle.
 * @fires edit - Solicita abrir la pantalla de edición para el pedido actual.
 */
const emit = defineEmits(['close', 'edit'])

/**
 * Mapeo de nombres legibles para los tipos de comida.
 * @type {Record<string, string>}
 */
const MEAL_LABELS = {
  desayuno: 'Desayuno',
  almuerzo: 'Almuerzo',
  merienda: 'Merienda',
  cena: 'Cena',
}

/**
 * Configuración visual y etiquetas legibles por estado del pedido.
 * @type {Record<string, { label: string, badgeClass: string }>}
 */
const STATUS_META = {
  confirmado: { label: 'Confirmado (Pendiente de revisión)', badgeClass: 'badge-confirmed' },
  autorizado: { label: 'Autorizado', badgeClass: 'badge-authorized' },
  parcialmente_autorizado: { label: 'Parcialmente Autorizado', badgeClass: 'badge-partial' },
  rechazado: { label: 'Rechazado', badgeClass: 'badge-rejected' },
}

/**
 * Indica si el pedido ya fue auditado por el Servicio de Alimentación (autorizado, parcial o rechazado).
 */
const isReviewed = computed(() => {
  return props.order?.estado && props.order.estado !== 'confirmado'
})

/**
 * Retorna la etiqueta legible en español para un tipo de comida.
 *
 * @param {string} meal - Clave de comida ('desayuno', 'almuerzo', etc.).
 * @returns {string} Nombre capitalizado de la comida.
 */
function formatMeal(meal) {
  return MEAL_LABELS[(meal || '').toLowerCase()] || meal
}

/**
 * Obtiene la configuración de texto y clase CSS según el estado del pedido.
 *
 * @param {string} estado - Clave de estado.
 * @returns {{ label: string, badgeClass: string }}
 */
function getStatusInfo(estado) {
  return STATUS_META[estado] || { label: estado || 'Desconocido', badgeClass: 'badge-confirmed' }
}

/**
 * Formatea el estado de autorización de una vianda nominada.
 *
 * @param {('autorizada'|'no_autorizada'|string)} state - Estado de autorización devuelto por la API.
 * @returns {{ text: string, cls: string }} Texto legible y clase CSS asociada.
 */
function formatAuthState(state) {
  if (state === 'autorizada') return { text: 'Autorizada', cls: 'auth-ok' }
  if (state === 'no_autorizada') return { text: 'No autorizada', cls: 'auth-no' }
  return { text: 'Pendiente', cls: 'auth-pending' }
}
</script>

<template>
  <div v-if="show" class="modal-backdrop" @click.self="emit('close')">
    <div class="modal-card">
      <!-- ENCABEZADO -->
      <div class="modal-header">
        <div class="header-left">
          <h3>Detalle del Pedido #{{ order?.id }}</h3>
          <span
            v-if="order?.estado"
            class="status-badge"
            :class="getStatusInfo(order.estado).badgeClass"
          >
            {{ getStatusInfo(order.estado).label }}
          </span>
        </div>
        <button type="button" class="btn-close" @click="emit('close')" title="Cerrar">✕</button>
      </div>

      <!-- CUERPO -->
      <div class="modal-body">
        <!-- Cargando -->
        <div v-if="loading" class="loading-box">
          <div class="spinner"></div>
          <p>Cargando detalle completo del pedido...</p>
        </div>

        <!-- Error -->
        <div v-else-if="errorMessage" class="error-banner">
          <span>⚠️</span> {{ errorMessage }}
        </div>

        <!-- Contenido del Pedido -->
        <template v-else-if="order">
          <!-- Metadatos generales -->
          <div class="meta-grid">
            <div class="meta-item">
              <span class="meta-label">Fecha del Servicio</span>
              <strong class="meta-value">{{ formatDate(order.fecha_desde) }}</strong>
            </div>
            <div class="meta-item">
              <span class="meta-label">Periodicidad de Carga</span>
              <strong class="meta-value capitalize">{{ order.periodicidad }}</strong>
            </div>
            <div class="meta-item">
              <span class="meta-label">Registrado por</span>
              <strong class="meta-value">{{ order.creado_por || '—' }}</strong>
            </div>
            <div class="meta-item">
              <span class="meta-label">Comensales / Viandas</span>
              <strong class="meta-value">{{ order.detalles?.length || 0 }} viandas</strong>
            </div>
          </div>

          <!-- MOTIVO DE RECHAZO (si fue rechazado) -->
          <div v-if="order.estado === 'rechazado'" class="rejection-box">
            <div class="rejection-title">❌ Motivo de rechazo (Servicio de Alimentación)</div>
            <p>{{ order.motivo_rechazo || 'No se especificó un motivo de rechazo.' }}</p>
          </div>

          <!-- COMPARATIVA DE TOTALES: LO PEDIDO VS LO AUTORIZADO (SOLO LECTURA) -->
          <div class="totals-section" :class="{ 'two-cols': isReviewed }">
            <!-- Bloque 1: Lo Solicitado -->
            <div class="summary-card">
              <h4>📋 Totales Solicitados</h4>
              <div v-if="order.totales?.length" class="chips-list">
                <div
                  v-for="(t, idx) in order.totales"
                  :key="`req-${idx}`"
                  class="summary-chip"
                >
                  <span class="chip-meal">{{ formatMeal(t.tipo_comida) }}</span>
                  <span class="chip-menu">{{ t.tipo_menu }}</span>
                  <strong class="chip-qty">{{ t.cantidad }}</strong>
                </div>
              </div>
              <p v-else class="empty-note">Sin totales registrados.</p>
            </div>

            <!-- Bloque 2: Lo Autorizado (solo lectura, visible cuando ya fue revisado) -->
            <div v-if="isReviewed" class="summary-card authorized-card">
              <div class="auth-card-header">
                <h4>✅ Totales Autorizados</h4>
                <span class="readonly-tag">Solo lectura</span>
              </div>
              <div v-if="order.totales_autorizados?.length" class="chips-list">
                <div
                  v-for="(t, idx) in order.totales_autorizados"
                  :key="`auth-${idx}`"
                  class="summary-chip chip-authorized"
                >
                  <span class="chip-meal">{{ formatMeal(t.tipo_comida) }}</span>
                  <span class="chip-menu">{{ t.tipo_menu }}</span>
                  <strong class="chip-qty">{{ t.cantidad }}</strong>
                </div>
              </div>
              <p v-else class="empty-note">0 viandas autorizadas.</p>
            </div>
          </div>

          <!-- TABLA NOMINADA DE COMENSALES -->
          <div class="table-section">
            <h4>Nómina de Viandas Solicitadas</h4>
            <div class="table-wrapper">
              <table class="detail-table">
                <thead>
                  <tr>
                    <th>Comensal</th>
                    <th>DNI</th>
                    <th>Tipo</th>
                    <th>Comida</th>
                    <th>Menú</th>
                    <th>Condición</th>
                    <th>Autorización</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="det in order.detalles" :key="det.id">
                    <td class="font-semibold">{{ det.apellido }}, {{ det.nombre }}</td>
                    <td class="text-muted">{{ det.dni || '—' }}</td>
                    <td>
                      <span
                        class="type-pill"
                        :class="det.tipo_personal === 'Residente' ? 'type-residente' : 'type-fijo'"
                      >
                        {{ det.tipo_personal || 'Personal' }}
                      </span>
                    </td>
                    <td>{{ formatMeal(det.tipo_comida) }}</td>
                    <td>{{ det.tipo_menu || 'General' }}</td>
                    <td>
                      <span
                        class="cond-pill"
                        :class="det.condicion === 'regular' ? 'cond-regular' : 'cond-excepcion'"
                      >
                        {{ det.condicion === 'regular' ? 'Regular' : 'Excepción' }}
                      </span>
                    </td>
                    <td>
                      <span
                        class="auth-pill"
                        :class="formatAuthState(det.estado_autorizacion).cls"
                      >
                        {{ formatAuthState(det.estado_autorizacion).text }}
                      </span>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </template>
      </div>

      <!-- PIE DEL MODAL -->
      <div class="modal-footer">
        <button
          v-if="canEdit && order && !loading"
          type="button"
          class="btn-edit"
          @click="emit('edit', order.id)"
        >
          ✏️ Editar este pedido
        </button>
        <button type="button" class="btn-secondary" @click="emit('close')">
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
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 1rem;
  z-index: 60;
}

.modal-card {
  background: #ffffff;
  border-radius: 14px;
  width: 100%;
  max-width: 900px;
  max-height: 90vh;
  display: flex;
  flex-direction: column;
  box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.15);
  border: 1px solid #dde7e3;
  overflow: hidden;
}

.modal-header {
  padding: 1.15rem 1.5rem;
  border-bottom: 1px solid #e2e8f0;
  display: flex;
  justify-content: space-between;
  align-items: center;
  background-color: #f8fafc;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 0.85rem;
  flex-wrap: wrap;
}

.header-left h3 {
  margin: 0;
  font-size: 1.15rem;
  font-weight: 700;
  color: #14463f;
}

.btn-close {
  background: none;
  border: none;
  font-size: 1.15rem;
  color: #64748b;
  cursor: pointer;
  padding: 0.25rem 0.5rem;
}

.modal-body {
  padding: 1.5rem;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 1.25rem;
}

.loading-box {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 2.5rem 1rem;
  gap: 0.75rem;
  color: #64748b;
}

.spinner {
  width: 34px;
  height: 34px;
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

.error-banner {
  background-color: #fef2f2;
  border: 1px solid #fecaca;
  color: #b91c1c;
  padding: 0.9rem 1rem;
  border-radius: 8px;
  font-size: 0.875rem;
  font-weight: 600;
}

.meta-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
  gap: 0.85rem;
  background-color: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  padding: 0.95rem 1.1rem;
}

.meta-item {
  display: flex;
  flex-direction: column;
  gap: 0.2rem;
}

.meta-label {
  font-size: 0.725rem;
  color: #64748b;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.02em;
}

.meta-value {
  font-size: 0.925rem;
  color: #1e293b;
}

.capitalize {
  text-transform: capitalize;
}

.rejection-box {
  background-color: #fef2f2;
  border: 1px solid #fecaca;
  border-left: 4px solid #dc2626;
  border-radius: 8px;
  padding: 0.9rem 1.1rem;
}

.rejection-title {
  font-size: 0.85rem;
  font-weight: 700;
  color: #991b1b;
  margin-bottom: 0.3rem;
}

.rejection-box p {
  margin: 0;
  font-size: 0.875rem;
  color: #7f1d1d;
}

.totals-section {
  display: grid;
  grid-template-columns: 1fr;
  gap: 1rem;
}

.totals-section.two-cols {
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
}

.summary-card {
  background-color: #ffffff;
  border: 1px solid #dde7e3;
  border-radius: 10px;
  padding: 1rem;
}

.summary-card h4 {
  margin: 0 0 0.75rem;
  font-size: 0.875rem;
  font-weight: 700;
  color: #14463f;
}

.authorized-card {
  background-color: #f0fdf4;
  border-color: #bbf7d0;
}

.auth-card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 0.75rem;
}

.auth-card-header h4 {
  margin: 0;
  color: #166534;
}

.readonly-tag {
  font-size: 0.7rem;
  font-weight: 700;
  background-color: #dcfce7;
  color: #15803d;
  padding: 0.15rem 0.5rem;
  border-radius: 9999px;
  border: 1px solid #86efac;
}

.chips-list {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}

.summary-chip {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  background-color: #f1f5f9;
  border: 1px solid #cbd5e1;
  border-radius: 8px;
  padding: 0.35rem 0.65rem;
  font-size: 0.8rem;
}

.chip-authorized {
  background-color: #ffffff;
  border-color: #86efac;
}

.chip-meal {
  font-weight: 700;
  color: #1e293b;
}

.chip-menu {
  color: #64748b;
}

.chip-qty {
  background-color: #14463f;
  color: #ffffff;
  padding: 0.1rem 0.45rem;
  border-radius: 9999px;
  font-size: 0.75rem;
}

.empty-note {
  margin: 0;
  font-size: 0.8rem;
  color: #64748b;
}

.table-section h4 {
  margin: 0 0 0.65rem;
  font-size: 0.925rem;
  font-weight: 700;
  color: #1e293b;
}

.table-wrapper {
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  overflow-x: auto;
}

.detail-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.825rem;
  text-align: left;
}

.detail-table th {
  background-color: #f8fafc;
  padding: 0.65rem 0.85rem;
  font-weight: 700;
  color: #475569;
  border-bottom: 1px solid #e2e8f0;
  white-space: nowrap;
}

.detail-table td {
  padding: 0.65rem 0.85rem;
  border-bottom: 1px solid #f1f5f9;
  color: #1e293b;
}

.detail-table tr:last-child td {
  border-bottom: none;
}

.font-semibold {
  font-weight: 600;
}

.text-muted {
  color: #64748b;
}

/* Badges */
.status-badge {
  font-size: 0.75rem;
  font-weight: 700;
  padding: 0.25rem 0.7rem;
  border-radius: 9999px;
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

.type-pill {
  font-size: 0.72rem;
  font-weight: 600;
  padding: 0.15rem 0.5rem;
  border-radius: 6px;
}

.type-fijo {
  background-color: #f1f5f9;
  color: #475569;
}

.type-residente {
  background-color: #ede9fe;
  color: #5b21b6;
}

.cond-pill {
  font-size: 0.72rem;
  font-weight: 700;
  padding: 0.15rem 0.55rem;
  border-radius: 9999px;
}

.cond-regular {
  background-color: #dcfce7;
  color: #166534;
}

.cond-excepcion {
  background-color: #fef3c7;
  color: #92400e;
}

.auth-pill {
  font-size: 0.72rem;
  font-weight: 700;
  padding: 0.15rem 0.55rem;
  border-radius: 9999px;
}

.auth-ok {
  background-color: #dcfce7;
  color: #15803d;
}

.auth-no {
  background-color: #fee2e2;
  color: #b91c1c;
}

.auth-pending {
  background-color: #f1f5f9;
  color: #64748b;
}

.modal-footer {
  padding: 1rem 1.5rem;
  background-color: #f8fafc;
  border-top: 1px solid #e2e8f0;
  display: flex;
  justify-content: flex-end;
  gap: 0.75rem;
}

.btn-edit {
  background-color: #2563eb;
  color: #ffffff;
  border: none;
  padding: 0.55rem 1.1rem;
  border-radius: 8px;
  font-size: 0.85rem;
  font-weight: 700;
  cursor: pointer;
}

.btn-edit:hover {
  background-color: #1d4ed8;
}

.btn-secondary {
  background-color: #ffffff;
  border: 1px solid #cbd5e1;
  color: #334155;
  padding: 0.55rem 1.1rem;
  border-radius: 8px;
  font-size: 0.85rem;
  font-weight: 600;
  cursor: pointer;
}

.btn-secondary:hover {
  background-color: #f1f5f9;
}
</style>