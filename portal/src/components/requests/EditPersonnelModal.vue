<script setup>
/**
 * @file EditPersonnelModal.vue
 * @description Modal para la edición de fichas de personal fijo perteneciente al sector del Jefe de Servicio.
 * Permite modificar nombre, apellido, DNI y tipo de menú predeterminado (`PUT /api/personnel/:id`).
 */

import { ref, watch } from 'vue'
import { apiClient } from '@/services/apiClient'
import { useAuthStore } from '@/stores/auth'

/**
 * Propiedades del componente.
 * @property {boolean} show - Controla la visibilidad del modal.
 * @property {Object|null} person - Comensal seleccionado para modificar.
 * @property {string} sectorName - Nombre del sector asignado.
 * @property {Array<Object>} [menuTypes=[]] - Catálogo de tipos de menú disponibles.
 * @property {Array<Object>} [personnelTypes=[]] - Catálogo de tipos de personal disponibles.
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
 * @fires close - Solicita cerrar el modal sin guardar cambios.
 * @fires updated - Notifica que los datos del comensal fueron modificados con éxito.
 * @fires update:menuTypes - Emite la actualización del catálogo de menús.
 * @fires update:personnelTypes - Emite la actualización del catálogo de tipos de personal.
 */
const emit = defineEmits(['close', 'updated', 'update:menuTypes', 'update:personnelTypes'])

const authStore = useAuthStore()

const form = ref({
  dni: '',
  nombre: '',
  apellido: '',
  tipo_menu_id: '',
})

const saving = ref(false)
const errorMsg = ref(null)

// Precargar datos cuando se abre el modal con una persona
watch(
  () => [props.show, props.person],
  async ([isOpen, targetPerson]) => {
    if (!isOpen || !targetPerson) return

    errorMsg.value = null

    // Asegurar catálogo de menús si estuviera vacío
    let availableMenus = props.menuTypes
    if (availableMenus.length === 0) {
      try {
        const m = await apiClient.get('/menu-types/')
        if (Array.isArray(m) && m.length > 0) {
          availableMenus = m
          emit('update:menuTypes', m)
        }
      } catch (e) {
        console.warn('Error al cargar /menu-types en edición:', e)
      }
    }

    if (props.personnelTypes.length === 0) {
      try {
        const t = await apiClient.get('/personnel-types')
        if (Array.isArray(t) && t.length > 0) {
          emit('update:personnelTypes', t)
        }
      } catch (e) {
        console.warn('Error al cargar /personnel-types en edición:', e)
      }
    }

    // Resolver tipo_menu_id directo o buscándolo por nombre en el catálogo
    let resolvedMenuId = targetPerson.tipo_menu_id
    if (!resolvedMenuId && availableMenus.length > 0) {
      const matched = availableMenus.find(
        (m) => (m.nombre || '').toLowerCase() === (targetPerson.menu || '').toLowerCase()
      )
      resolvedMenuId = matched ? matched.id : availableMenus[0].id
    }

    form.value = {
      dni: String(targetPerson.dni || ''),
      nombre: targetPerson.nombre || '',
      apellido: targetPerson.apellido || '',
      tipo_menu_id: resolvedMenuId || '',
    }
  },
  { immediate: true }
)

/**
 * Cierra el modal descartando modificaciones si no hay un guardado en curso.
 */
function closeModal() {
  if (saving.value) return
  errorMsg.value = null
  emit('close')
}

/**
 * Valida los campos del formulario y envía la actualización a la API (`PUT /api/personnel/:id`).
 *
 * @async
 * @returns {Promise<void>}
 */
async function handleSave() {
  if (!props.person) return
  errorMsg.value = null

  if (!form.value.dni.trim() || !form.value.nombre.trim() || !form.value.apellido.trim()) {
    errorMsg.value = 'Por favor complete todos los campos obligatorios.'
    return
  }

  if (!/^\d+$/.test(form.value.dni.trim())) {
    errorMsg.value = 'El DNI debe contener únicamente números.'
    return
  }

  if (!form.value.tipo_menu_id) {
    errorMsg.value = 'Debe seleccionar un tipo de menú predeterminado.'
    return
  }

  // Resolver tipo_personal_id (Personal Fijo)
  const tipoFijoObj = props.personnelTypes.find((t) =>
    (t.nombre || '').toLowerCase().includes('fijo')
  )
  const tipoPersonalId = props.person.tipo_personal_id || tipoFijoObj?.id || 1

  saving.value = true

  try {
    const payload = {
      dni: form.value.dni.trim(),
      nombre: form.value.nombre.trim(),
      apellido: form.value.apellido.trim(),
      tipo_personal_id: tipoPersonalId,
      tipo_menu_id: Number(form.value.tipo_menu_id),
      sector_id: authStore.user?.sector_id,
    }

    const res = await apiClient.put(`/personnel/${props.person.id}`, payload)
    const updatedFromApi = res?.personnel || res

    const selectedMenu = props.menuTypes.find(
      (m) => m.id === Number(form.value.tipo_menu_id)
    )

    emit('updated', {
      id: props.person.id,
      dni: updatedFromApi?.dni || payload.dni,
      nombre: updatedFromApi?.nombre || payload.nombre,
      apellido: updatedFromApi?.apellido || payload.apellido,
      tipo_menu_id: Number(form.value.tipo_menu_id),
      tipo_personal_id: tipoPersonalId,
      menu: updatedFromApi?.tipo_menu || (selectedMenu ? selectedMenu.nombre : props.person.menu),
    })

    emit('close')
  } catch (err) {
    console.error('Error al actualizar personal:', err)
    errorMsg.value = err.data?.details?.[0] || err.message || 'No se pudo actualizar el personal.'
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <div v-if="show && person" class="modal-backdrop" @click.self="closeModal">
    <div class="modal-card">
      <div class="modal-header">
        <div class="modal-title-box">
          <h3>Editar Datos del Personal</h3>
          <p>Modificando integrante fijo del sector <strong>{{ sectorName }}</strong></p>
        </div>
        <button class="btn-close-modal" @click="closeModal" :disabled="saving" title="Cerrar">✕</button>
      </div>

      <form @submit.prevent="handleSave" class="modal-body">
        <div v-if="errorMsg" class="form-error-banner">
          {{ errorMsg }}
        </div>

        <div class="form-row-2">
          <div class="form-group">
            <label>Nombre *</label>
            <input
              type="text"
              v-model="form.nombre"
              required
              placeholder="Ej: Marcelo"
              class="form-control"
            />
          </div>

          <div class="form-group">
            <label>Apellido *</label>
            <input
              type="text"
              v-model="form.apellido"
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
              v-model="form.dni"
              required
              maxlength="10"
              placeholder="Solo números"
              class="form-control"
            />
          </div>

          <div class="form-group">
            <label>Menú Predeterminado *</label>
            <select v-model="form.tipo_menu_id" required class="form-control">
              <option value="" disabled>Seleccione un menú</option>
              <option v-for="m in menuTypes" :key="m.id" :value="m.id">
                {{ m.nombre }}
              </option>
            </select>
          </div>
        </div>

        <div class="modal-footer-inline">
          <button type="button" class="btn-cancel" :disabled="saving" @click="closeModal">
            Cancelar
          </button>
          <button type="submit" class="btn-primary" :disabled="saving">
            {{ saving ? 'Guardando cambios...' : 'Guardar Cambios' }}
          </button>
        </div>
      </form>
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
  max-width: 560px;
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

.btn-close-modal:hover:not(:disabled) {
  color: #0f172a;
  background-color: #f1f5f9;
}

.modal-body {
  padding: 1.5rem;
  display: flex;
  flex-direction: column;
  gap: 1.1rem;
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

.modal-footer-inline {
  margin-top: 0.5rem;
  padding-top: 1rem;
  border-top: 1px solid #e2e8f0;
  display: flex;
  justify-content: flex-end;
  gap: 0.75rem;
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
</style>