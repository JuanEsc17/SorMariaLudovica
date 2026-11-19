<script setup>
/**
 * @file DeletePersonnelModal.vue
 * @description Modal de confirmación para dar de baja a una persona de tipo Personal Fijo del sector.
 * Comunica la regla de negocio: si la persona tiene historial de pedidos, pasa a estado Inactivo;
 * si no posee registros históricos asociados, se elimina definitivamente de la base de datos (`DELETE /api/personnel/:id`).
 */

import { ref, watch } from 'vue'
import { apiClient } from '@/services/apiClient'

/**
 * Propiedades del componente.
 * @property {boolean} show - Controla la visibilidad del modal.
 * @property {Object|null} person - Empleado que se desea dar de baja.
 * @property {string} sectorName - Nombre del sector al que pertenece.
 */
const props = defineProps({
  show: {
    type: Boolean,
    required: true,
  },
  person: {
    type: Object,
    default: null,
  },
  sectorName: {
    type: String,
    required: true,
  },
})

/**
 * Eventos emitidos por el componente.
 * @fires close - Solicita cerrar el modal.
 * @fires deleted - Notifica que la persona fue dada de baja con éxito junto al mensaje de la API.
 */
const emit = defineEmits(['close', 'deleted'])

const deleting = ref(false)
const errorMsg = ref(null)

watch(
  () => props.show,
  (isOpen) => {
    if (isOpen) {
      errorMsg.value = null
    }
  }
)

/**
 * Cierra el modal si no hay una operación de baja en curso.
 */
function closeModal() {
  if (deleting.value) return
  errorMsg.value = null
  emit('close')
}

/**
 * Envía la petición de eliminación a la API (`DELETE /api/personnel/:id`) y emite el resultado.
 *
 * @async
 * @returns {Promise<void>}
 */
async function handleConfirmDelete() {
  if (!props.person) return
  deleting.value = true
  errorMsg.value = null

  try {
    const res = await apiClient.delete(`/personnel/${props.person.id}`)
    emit('deleted', {
      id: props.person.id,
      message: res?.message || 'Personal dado de baja correctamente.',
    })
    emit('close')
  } catch (err) {
    console.error('Error al dar de baja personal:', err)
    errorMsg.value = err.message || 'No se pudo procesar la baja del personal.'
  } finally {
    deleting.value = false
  }
}
</script>

<template>
  <div v-if="show && person" class="modal-backdrop" @click.self="closeModal">
    <div class="modal-card delete-modal-card">
      <div class="modal-header header-danger">
        <div class="danger-header-wrapper">
          <div class="danger-icon-badge">⚠️</div>
          <div class="modal-title-box">
            <h3>Dar de Baja Personal</h3>
            <p>Sector {{ sectorName }}</p>
          </div>
        </div>
        <button class="btn-close-modal" @click="closeModal" :disabled="deleting" title="Cerrar">✕</button>
      </div>

      <div class="modal-body">
        <div v-if="errorMsg" class="form-error-banner">
          {{ errorMsg }}
        </div>

        <p class="confirm-question">
          ¿Estás seguro de que deseas dar de baja a
          <strong>{{ person.apellido }}, {{ person.nombre }}</strong> (DNI: {{ person.dni }})?
        </p>

        <div class="business-rule-note">
          <strong>Regla del sistema:</strong> Si esta persona posee pedidos o entregas históricas registradas, pasará a estado <em>Inactivo</em> para preservar la trazabilidad; de lo contrario, se eliminará definitivamente.
        </div>
      </div>

      <div class="modal-footer">
        <button type="button" class="btn-cancel" :disabled="deleting" @click="closeModal">
          Cancelar
        </button>
        <button type="button" class="btn-danger" :disabled="deleting" @click="handleConfirmDelete">
          {{ deleting ? 'Procesando baja...' : 'Confirmar Baja' }}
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

.delete-modal-card {
  background: #ffffff;
  border-radius: 14px;
  max-width: 500px;
  width: 100%;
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

.header-danger {
  background-color: #fef2f2;
  border-bottom: 1px solid #fecaca;
  padding: 1.25rem 1.5rem;
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
}

.danger-header-wrapper {
  display: flex;
  align-items: center;
  gap: 0.85rem;
}

.danger-icon-badge {
  width: 38px;
  height: 38px;
  border-radius: 50%;
  background-color: #fee2e2;
  border: 1px solid #fecaca;
  font-size: 1.15rem;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.modal-title-box h3 {
  margin: 0;
  font-size: 1.15rem;
  font-weight: 700;
  color: #991b1b;
}

.modal-title-box p {
  margin: 0.2rem 0 0;
  font-size: 0.8rem;
  color: #b91c1c;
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

.btn-close-modal:hover:not(:disabled) {
  color: #0f172a;
  background-color: rgba(0, 0, 0, 0.05);
}

.modal-body {
  padding: 1.5rem;
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.form-error-banner {
  background-color: #fef2f2;
  color: #991b1b;
  border: 1px solid #fecaca;
  padding: 0.65rem 0.85rem;
  border-radius: 8px;
  font-size: 0.825rem;
  font-weight: 600;
}

.confirm-question {
  margin: 0;
  font-size: 0.95rem;
  color: #1e293b;
  line-height: 1.5;
}

.business-rule-note {
  background-color: #f8fafc;
  border: 1px solid #e2e8f0;
  border-left: 4px solid #64748b;
  border-radius: 8px;
  padding: 0.75rem 0.95rem;
  font-size: 0.8rem;
  color: #475569;
  line-height: 1.45;
}

.modal-footer {
  padding: 0.95rem 1.5rem;
  background-color: #f8fafc;
  border-top: 1px solid #e2e8f0;
  display: flex;
  justify-content: flex-end;
  gap: 0.75rem;
}

.btn-cancel {
  background-color: #ffffff;
  color: #475569;
  border: 1px solid #cbd5e1;
  padding: 0.6rem 1.2rem;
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

.btn-danger {
  background-color: #dc2626;
  color: #ffffff;
  border: none;
  padding: 0.6rem 1.35rem;
  font-size: 0.875rem;
  font-weight: 700;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
  box-shadow: 0 2px 4px rgba(220, 38, 38, 0.2);
}

.btn-danger:hover:not(:disabled) {
  background-color: #b91c1c;
}

.btn-danger:disabled,
.btn-cancel:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}
</style>