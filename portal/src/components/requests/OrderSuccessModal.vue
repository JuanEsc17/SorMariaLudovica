<script setup>
/**
 * @file OrderSuccessModal.vue
 * @description Modal de confirmación y resumen de éxito tras registrar o actualizar un pedido nominado de comidas.
 * Presenta el sector solicitante, la modalidad, el rango de fechas de cobertura, los IDs de pedidos generados,
 * el desglose de viandas regulares vs. excepciones y el aviso de autorización pendiente por Alimentación.
 */

import { formatDate } from '@/utils/dateAndText'

/**
 * Propiedades del componente.
 * @property {boolean} show - Controla la visibilidad del modal de éxito.
 * @property {string} sectorName - Nombre del sector al que pertenece el pedido.
 * @property {Object|null} successData - Objeto con estadísticas y datos de los pedidos creados/actualizados.
 * @property {boolean} [successData.isEdit] - Indica si se trató de una edición o una nueva carga.
 * @property {Array<Object>} [successData.pedidos] - Lista de pedidos devueltos por la API.
 * @property {string} [successData.periodicidad] - Modalidad del pedido ('diaria', 'semanal', 'mensual').
 * @property {string} [successData.fechaDesde] - Fecha inicial de cobertura.
 * @property {string} [successData.fechaHasta] - Fecha final de cobertura.
 * @property {number} [successData.cantidadDias] - Cantidad de días cubiertos.
 * @property {number} [successData.regulares] - Cantidad de viandas dentro de cupo.
 * @property {number} [successData.excepciones] - Cantidad de viandas que excedieron cupo.
 */
defineProps({
  show: {
    type: Boolean,
    required: true,
  },
  sectorName: {
    type: String,
    required: true,
  },
  successData: {
    type: Object,
    default: null,
  },
})

/**
 * Eventos emitidos por el componente.
 * @fires close - Solicita cerrar el modal de éxito.
 * @fires start-new - Solicita cerrar el modal y limpiar el formulario para iniciar un nuevo pedido.
 */
const emit = defineEmits(['close', 'start-new'])
</script>

<template>
  <div v-if="show && successData" class="modal-backdrop">
    <div class="modal-card success-modal-card">
      <!-- Header del Modal de Éxito -->
      <div class="modal-header header-success">
        <div class="success-header-wrapper">
          <div class="success-icon-badge">✓</div>
          <div class="modal-title-box">
            <h3>
              {{ successData.isEdit ? '¡Pedido Actualizado con Éxito!' : '¡Pedido Registrado con Éxito!' }}
            </h3>
            <p>El pedido fue procesado e ingresado al sistema</p>
          </div>
        </div>
        <button class="btn-close-modal" @click="emit('close')" title="Cerrar">✕</button>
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
            <span class="summary-value capitalize">{{ successData.periodicidad }}</span>
          </div>
          <div class="summary-row">
            <span class="summary-label">Período de cobertura:</span>
            <span class="summary-value">
              <strong>{{ formatDate(successData.fechaDesde) }}</strong>
              <span v-if="successData.fechaDesde !== successData.fechaHasta">
                al <strong>{{ formatDate(successData.fechaHasta) }}</strong> ({{ successData.cantidadDias }} días)
              </span>
            </span>
          </div>
          <div class="summary-row">
            <span class="summary-label">Identificador:</span>
            <div class="summary-ids-list">
              <span
                v-for="p in successData.pedidos"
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
            <div class="breakdown-number">{{ successData.regulares }}</div>
            <div class="breakdown-title">Viandas Regulares</div>
            <small class="breakdown-desc">Confirmadas dentro del cupo habilitado para el sector</small>
          </div>

          <div class="breakdown-card card-excepcion">
            <div class="breakdown-number">{{ successData.excepciones }}</div>
            <div class="breakdown-title">Viandas por Excepción</div>
            <small class="breakdown-desc">
              {{ successData.excepciones > 0 ? 'Exceden el cupo y quedan pendientes de autorización' : 'No hubo comensales fuera de cupo' }}
            </small>
          </div>
        </div>

        <div v-if="successData.excepciones > 0" class="exception-notice-alert">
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
        <button type="button" class="btn-secondary" @click="emit('close')">
          Cerrar
        </button>
        <button type="button" class="btn-primary" @click="emit('start-new')">
          ➕ Cargar Otro Pedido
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
  max-width: 580px;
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

.header-success {
  background: linear-gradient(135deg, #f0fdf4 0%, #ecfdf5 100%);
  border-bottom: 1px solid #bbf7d0;
  padding: 1.25rem 1.5rem;
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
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
  background-color: #f8fafc;
  border-top: 1px solid #e2e8f0;
  display: flex;
  justify-content: flex-end;
  gap: 0.75rem;
  padding: 1rem 1.5rem;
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

.capitalize {
  text-transform: capitalize;
}

.font-bold {
  font-weight: 700;
}
</style>