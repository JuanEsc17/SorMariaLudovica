<script setup>
defineProps({
  periodicity: {
    type: String,
    required: true,
  },
  selectedDate: {
    type: String,
    required: true,
  },
  minDate: {
    type: String,
    required: true,
  },
  calculatedDateRange: {
    type: Object,
    required: true,
  },
  loadingPreviousTemplate: {
    type: Boolean,
    default: false,
  },
  templateFeedbackMsg: {
    type: String,
    default: null,
  },
  isEditMode: {
    type: Boolean,
    default: false,
  },
})

const emit = defineEmits([
  'update:periodicity',
  'update:selectedDate',
  'load-template',
])
</script>

<template>
  <section class="card params-card">
    <div class="form-grid">
      <div class="form-group">
        <label for="periodicitySelect">Periodicidad del Pedido</label>
        <select
          id="periodicitySelect"
          :value="periodicity"
          :disabled="isEditMode"
          @change="emit('update:periodicity', $event.target.value)"
          class="form-control"
        >
          <option value="diaria">Diaria (1 día)</option>
          <option value="semanal">Semanal (7 días)</option>
          <option value="mensual">Mensual (Mes completo)</option>
        </select>
        <small class="help-text">
          {{ isEditMode ? 'Bloqueado durante la edición de un pedido puntual' : 'Define el alcance temporal de las viandas solicitadas' }}
        </small>
      </div>

      <div class="form-group">
        <label for="dateInput">Fecha de Inicio</label>
        <input
          id="dateInput"
          type="date"
          :value="selectedDate"
          :disabled="isEditMode"
          @input="emit('update:selectedDate', $event.target.value)"
          :min="minDate"
          class="form-control"
        />
        <small class="help-text">
          <span v-if="isEditMode">Fecha fija del pedido en edición.</span>
          <span v-else-if="periodicity === 'diaria'">Fecha única del pedido. Mínima permitida: {{ minDate }}</span>
          <span v-else>
            Período: <strong>{{ calculatedDateRange.fecha_desde }}</strong> al
            <strong>{{ calculatedDateRange.fecha_hasta }}</strong> ({{ calculatedDateRange.dias }} días)
          </span>
        </small>
      </div>

      <div class="form-group form-actions-col">
        <button
          class="btn-secondary w-full"
          type="button"
          :disabled="loadingPreviousTemplate || isEditMode"
          @click="emit('load-template')"
        >
          {{ loadingPreviousTemplate ? 'Cargando plantilla...' : '📋 Cargar plantilla previa' }}
        </button>
        <small class="help-text">
          {{ isEditMode ? 'No disponible mientras editás un pedido existente' : 'Precarga las asignaciones del último pedido confirmado' }}
        </small>
      </div>
    </div>

    <!-- Banner informativo al cargar plantilla previa -->
    <div v-if="templateFeedbackMsg" class="template-feedback-banner">
      <span>ℹ️</span> {{ templateFeedbackMsg }}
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

.params-card {
  padding: 1.25rem 1.5rem;
}

.form-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
  gap: 1.25rem;
  align-items: end;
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

.help-text {
  font-size: 0.725rem;
  color: #64748b;
}

.form-actions-col {
  justify-content: flex-end;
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

.btn-secondary:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.w-full {
  width: 100%;
}

.template-feedback-banner {
  margin-top: 1rem;
  padding: 0.65rem 1rem;
  background-color: #f0fdf4;
  border: 1px solid #bbf7d0;
  border-radius: 8px;
  color: #166534;
  font-size: 0.85rem;
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.form-control:disabled {
  background-color: #f1f5f9;
  color: #64748b;
  border-color: #e2e8f0;
  cursor: not-allowed;
}

.btn-secondary:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}
</style>