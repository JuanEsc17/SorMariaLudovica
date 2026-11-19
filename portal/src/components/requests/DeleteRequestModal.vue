<script setup>
/**
 * @file DeleteRequestModal.vue
 * @description Modal de confirmación para eliminar de forma permanente un pedido de comidas (`DELETE /api/requests/:id`).
 * Solo habilitado para pedidos en estado 'confirmado' que no hayan superado el horario de corte.
 */

import { formatDate } from '@/utils/dateAndText'

/**
 * Propiedades del componente.
 * @property {boolean} [show=false] - Controla la visibilidad del modal.
 * @property {Object|null} [order=null] - Pedido que se solicita anular.
 * @property {boolean} [isDeleting=false] - Indica si la petición de eliminación está en proceso.
 * @property {string|null} [errorMessage=null] - Mensaje de error devuelto por la API si falla la operación.
 */
defineProps({
  show: {
    type: Boolean,
    default: false,
  },
  order: {
    type: Object,
    default: null,
  },
  isDeleting: {
    type: Boolean,
    default: false,
  },
  errorMessage: {
    type: String,
    default: null,
  },
})

/**
 * Eventos emitidos por el componente.
 * @fires close - Solicita cancelar y cerrar el modal.
 * @fires confirm - Confirma la baja del pedido para proceder con la llamada a la API.
 */
const emit = defineEmits(['close', 'confirm'])
</script>

<template>
  <div v-if="show && order" class="modal-backdrop" @click.self="emit('close')">
    <div class="modal-card">
      <div class="modal-header">
        <div class="header-title">
          <span class="warning-icon">🗑️</span>
          <h3>Eliminar Pedido #{{ order.id }}</h3>
        </div>
        <button
          type="button"
          class="btn-close"
          :disabled="isDeleting"
          @click="emit('close')"
        >
          ✕
        </button>
      </div>

      <div class="modal-body">
        <p class="confirm-text">
          ¿Estás seguro de que deseás eliminar permanentemente el
          <strong>Pedido #{{ order.id }}</strong> correspondiente al día
          <strong>{{ formatDate(order.fecha_desde) }}</strong>?
        </p>

        <div class="info-box">
          <p>
            Esta acción anulará todas las viandas solicitadas para esa fecha. Podrás volver a cargar un pedido para ese día siempre que no se supere el horario de corte.
          </p>
        </div>

        <div v-if="errorMessage" class="error-box">
          <span>⚠️</span> {{ errorMessage }}
        </div>
      </div>

      <div class="modal-footer">
        <button
          type="button"
          class="btn-secondary"
          :disabled="isDeleting"
          @click="emit('close')"
        >
          Cancelar
        </button>
        <button
          type="button"
          class="btn-danger"
          :disabled="isDeleting"
          @click="emit('confirm')"
        >
          {{ isDeleting ? 'Eliminando pedido...' : 'Sí, eliminar pedido' }}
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
  border-radius: 12px;
  width: 100%;
  max-width: 460px;
  box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.15);
  overflow: hidden;
  border: 1px solid #e2e8f0;
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 1.1rem 1.35rem;
  border-bottom: 1px solid #f1f5f9;
  background-color: #fef2f2;
}

.header-title {
  display: flex;
  align-items: center;
  gap: 0.6rem;
}

.warning-icon {
  font-size: 1.25rem;
}

.header-title h3 {
  margin: 0;
  font-size: 1.05rem;
  font-weight: 700;
  color: #991b1b;
}

.btn-close {
  background: none;
  border: none;
  font-size: 1.1rem;
  color: #64748b;
  cursor: pointer;
  padding: 0.2rem 0.4rem;
}

.modal-body {
  padding: 1.35rem;
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.confirm-text {
  margin: 0;
  font-size: 0.925rem;
  color: #1e293b;
  line-height: 1.5;
}

.info-box {
  background-color: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  padding: 0.75rem 0.95rem;
}

.info-box p {
  margin: 0;
  font-size: 0.8rem;
  color: #475569;
  line-height: 1.4;
}

.error-box {
  background-color: #fef2f2;
  border: 1px solid #fecaca;
  color: #b91c1c;
  border-radius: 8px;
  padding: 0.75rem;
  font-size: 0.825rem;
  font-weight: 600;
}

.modal-footer {
  padding: 1rem 1.35rem;
  background-color: #f8fafc;
  border-top: 1px solid #e2e8f0;
  display: flex;
  justify-content: flex-end;
  gap: 0.75rem;
}

.btn-secondary {
  background-color: #ffffff;
  border: 1px solid #cbd5e1;
  color: #334155;
  padding: 0.55rem 1rem;
  border-radius: 8px;
  font-size: 0.85rem;
  font-weight: 600;
  cursor: pointer;
}

.btn-secondary:hover:not(:disabled) {
  background-color: #f1f5f9;
}

.btn-danger {
  background-color: #dc2626;
  border: none;
  color: #ffffff;
  padding: 0.55rem 1.1rem;
  border-radius: 8px;
  font-size: 0.85rem;
  font-weight: 700;
  cursor: pointer;
}

.btn-danger:hover:not(:disabled) {
  background-color: #b91c1c;
}

.btn-secondary:disabled,
.btn-danger:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}
</style>