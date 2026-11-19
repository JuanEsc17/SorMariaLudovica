<script setup>
/**
 * @file RequestParamsCard.vue
 * @description Tarjeta de configuración de parámetros del pedido (rol Jefe de Servicio).
 * Permite seleccionar la periodicidad (diaria, semanal, mensual), la fecha de inicio,
 * visualizar el rango de días calculado, excluir fechas puntuales (francos, fines de semana),
 * consultar la vista previa del consumo diario por tipo de menú y precargar la plantilla previa.
 */

import { computed } from 'vue'
import { formatDate } from '@/utils/dateAndText'

/**
 * Propiedades del componente.
 * @property {('diaria'|'semanal'|'mensual')} periodicity - Periodicidad seleccionada.
 * @property {string} selectedDate - Fecha de inicio seleccionada ('YYYY-MM-DD').
 * @property {string} minDate - Fecha mínima permitida calculada por el horario de corte.
 * @property {{ fecha_desde: string, fecha_hasta: string, dias: number }} calculatedDateRange - Rango de fechas calculado.
 * @property {Array<{ date: string, dayName: string, shortDate: string, isWeekend: boolean, excluded: boolean }>} [periodDays] - Días expandidos con estado de exclusión.
 * @property {number} [activeDatesCount=1] - Cantidad de días activos no excluidos.
 * @property {Array<{ meal: string, menu: string, count: number }>} [dailyMenuBreakdown] - Resumen de viandas por comida y tipo de menú.
 * @property {boolean} [loadingPreviousTemplate=false] - Indica si se está consultando la plantilla del pedido anterior.
 * @property {string|null} [templateFeedbackMsg=null] - Mensaje informativo del resultado de cargar la plantilla previa.
 * @property {boolean} [isEditMode=false] - Indica si el componente se encuentra en modo edición de un pedido puntual.
 */
const props = defineProps({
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
  periodDays: {
    type: Array,
    default: () => [],
  },
  activeDatesCount: {
    type: Number,
    default: 1,
  },
  dailyMenuBreakdown: {
    type: Array,
    default: () => [],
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

/**
 * Eventos emitidos por el componente.
 * @fires update:periodicity - Emite el cambio de periodicidad.
 * @fires update:selectedDate - Emite el cambio de fecha de inicio.
 * @fires load-template - Solicita cargar la plantilla del último pedido confirmado.
 * @fires toggle-day - Solicita alternar la exclusión de una fecha específica.
 * @fires toggle-weekends - Solicita alternar la exclusión masiva de fines de semana.
 */
const emit = defineEmits([
  'update:periodicity',
  'update:selectedDate',
  'load-template',
  'toggle-day',
  'toggle-weekends',
])

/**
 * Etiquetas en español para los tipos de comida.
 * @type {Record<string, string>}
 */
const MEAL_LABELS = {
  desayuno: 'Desayuno',
  almuerzo: 'Almuerzo',
  merienda: 'Merienda',
  cena: 'Cena',
}

/** Indica si el período seleccionado contiene al menos un día de fin de semana (sábado o domingo). */
const hasWeekendsInRange = computed(() => props.periodDays.some((d) => d.isWeekend))

/** Indica si todos los días de fin de semana del período se encuentran actualmente excluidos. */
const allWeekendsExcluded = computed(() => {
  const weekends = props.periodDays.filter((d) => d.isWeekend)
  return weekends.length > 0 && weekends.every((d) => d.excluded)
})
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
          {{
            isEditMode
              ? 'Bloqueado durante la edición de un pedido puntual'
              : 'Define el alcance temporal de las viandas solicitadas'
          }}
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
          <span v-else-if="periodicity === 'diaria'">Fecha única del pedido. Mínima permitida: {{ formatDate(minDate) }}</span>
          <span v-else>
            Rango: <strong>{{ formatDate(calculatedDateRange.fecha_desde) }}</strong> al
            <strong>{{ formatDate(calculatedDateRange.fecha_hasta) }}</strong> ·
            <strong>{{ activeDatesCount }}</strong> de {{ calculatedDateRange.dias }} días activos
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
          {{
            isEditMode
              ? 'No disponible mientras editás un pedido existente'
              : 'Precarga las asignaciones del último pedido confirmado'
          }}
        </small>
      </div>
    </div>

    <!-- SELECTOR DE DÍAS ACTIVOS / EXCLUSIÓN DE DÍAS PUNTUALES (SEMANAL O MENSUAL) -->
    <div v-if="periodicity !== 'diaria' && !isEditMode && periodDays.length > 0" class="days-selector-box">
      <div class="days-selector-header">
        <div>
          <strong>📅 Días incluidos en la carga ({{ activeDatesCount }} activos)</strong>
          <small>Hacé clic sobre un día puntual para excluirlo (ej. francos o fines de semana)</small>
        </div>

        <button
          v-if="hasWeekendsInRange"
          type="button"
          class="btn-weekend-toggle"
          @click="emit('toggle-weekends')"
        >
          {{ allWeekendsExcluded ? '✓ Incluir fines de semana' : '🚫 Excluir fines de semana (Sáb/Dom)' }}
        </button>
      </div>

      <div class="days-chips-grid">
        <button
          v-for="day in periodDays"
          :key="day.date"
          type="button"
          class="day-chip"
          :class="{
            'day-excluded': day.excluded,
            'day-weekend': day.isWeekend && !day.excluded,
          }"
          :title="day.excluded ? 'Clic para volver a incluir este día' : 'Clic para excluir este día'"
          @click="emit('toggle-day', day.date)"
        >
          <span class="day-name">{{ day.dayName }}</span>
          <span class="day-date">{{ day.shortDate }}</span>
          <span class="day-status">{{ day.excluded ? '✕' : '✓' }}</span>
        </button>
      </div>
    </div>

    <!-- VISTA PREVIA POR DÍA Y TIPO DE MENÚ ANTES DE CONFIRMAR -->
    <div v-if="dailyMenuBreakdown.length > 0" class="daily-preview-box">
      <span class="preview-title">
        🧾 Detalle por día a registrar{{ !isEditMode && activeDatesCount > 1 ? ` (se aplicará a ${activeDatesCount} días)` : '' }}:
      </span>
      <div class="preview-pills">
        <span v-for="(item, idx) in dailyMenuBreakdown" :key="idx" class="preview-pill">
          {{ MEAL_LABELS[item.meal] || item.meal }} · {{ item.menu }}:
          <strong>{{ item.count }}</strong>
        </span>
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
  padding: 1.25rem 1.5rem;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.03);
}

.form-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 1.25rem;
  align-items: start;
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: 0.4rem;
}

.form-group label {
  font-size: 0.8rem;
  font-weight: 700;
  color: #1e2d29;
}

.form-control {
  padding: 0.55rem 0.75rem;
  border: 1px solid #cbd5e1;
  border-radius: 8px;
  font-size: 0.875rem;
  color: #1e293b;
  background-color: #ffffff;
}

.form-control:focus {
  outline: none;
  border-color: #14463f;
}

.form-control:disabled {
  background-color: #f1f5f9;
  color: #64748b;
  border-color: #e2e8f0;
  cursor: not-allowed;
}

.form-actions-col {
  justify-content: flex-end;
  padding-top: 1.35rem;
}

.w-full {
  width: 100%;
}

.btn-secondary {
  background-color: #f8fafc;
  color: #14463f;
  border: 1px solid #cbd5e1;
  border-radius: 8px;
  padding: 0.55rem 1rem;
  font-size: 0.85rem;
  font-weight: 700;
  cursor: pointer;
  transition: all 0.15s ease;
}

.btn-secondary:hover:not(:disabled) {
  background-color: #e3f1ec;
  border-color: #14463f;
}

.btn-secondary:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.help-text {
  font-size: 0.75rem;
  color: #64748b;
}

/* Caja de exclusión de días puntuales */
.days-selector-box {
  margin-top: 1.15rem;
  padding-top: 1.05rem;
  border-top: 1px solid #e2e8f0;
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

.days-selector-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.75rem;
}

.days-selector-header strong {
  display: block;
  font-size: 0.85rem;
  color: #14463f;
}

.days-selector-header small {
  display: block;
  font-size: 0.75rem;
  color: #64748b;
}

.btn-weekend-toggle {
  background-color: #f8fafc;
  border: 1px solid #cbd5e1;
  color: #334155;
  border-radius: 8px;
  padding: 0.4rem 0.75rem;
  font-size: 0.775rem;
  font-weight: 700;
  cursor: pointer;
  transition: all 0.15s ease;
}

.btn-weekend-toggle:hover {
  background-color: #e2e8f0;
}

.days-chips-grid {
  display: flex;
  flex-wrap: wrap;
  gap: 0.45rem;
}

.day-chip {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  padding: 0.35rem 0.65rem;
  border-radius: 8px;
  border: 1px solid #bbf7d0;
  background-color: #f0fdf4;
  color: #166534;
  font-size: 0.775rem;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.15s ease;
}

.day-chip.day-weekend {
  border-color: #bfdbfe;
  background-color: #eff6ff;
  color: #1e40af;
}

.day-chip.day-excluded {
  border-color: #fecaca;
  background-color: #fef2f2;
  color: #991b1b;
  text-decoration: line-through;
  opacity: 0.75;
}

.day-name {
  font-weight: 700;
}

.day-status {
  font-size: 0.7rem;
  font-weight: 800;
}

/* Vista previa por día y menú */
.daily-preview-box {
  margin-top: 1rem;
  padding: 0.75rem 0.95rem;
  background-color: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.6rem;
}

.preview-title {
  font-size: 0.8rem;
  font-weight: 700;
  color: #334155;
}

.preview-pills {
  display: flex;
  flex-wrap: wrap;
  gap: 0.4rem;
}

.preview-pill {
  background-color: #ffffff;
  border: 1px solid #cbd5e1;
  border-radius: 6px;
  padding: 0.2rem 0.55rem;
  font-size: 0.75rem;
  color: #1e293b;
}

.template-feedback-banner {
  margin-top: 1rem;
  background-color: #eff6ff;
  border: 1px solid #bfdbfe;
  color: #1e40af;
  border-radius: 8px;
  padding: 0.65rem 0.9rem;
  font-size: 0.825rem;
  font-weight: 600;
}

/* ==========================================================================
   ADAPTACIONES RESPONSIVE (3 resoluciones: Tablets 768px-1024px, Móviles <767px)
   ========================================================================== */
@media (min-width: 768px) and (max-width: 1024px) {
  .form-grid {
    grid-template-columns: repeat(2, 1fr);
  }

  .form-actions-col {
    grid-column: span 2;
  }
}

@media (max-width: 767px) {
  .form-grid {
    grid-template-columns: 1fr;
  }

  .days-selector-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 0.5rem;
  }

  .btn-weekend-toggle {
    width: 100%;
    text-align: center;
  }

  .days-chips-grid {
    grid-template-columns: repeat(auto-fill, minmax(70px, 1fr));
  }
}
</style>