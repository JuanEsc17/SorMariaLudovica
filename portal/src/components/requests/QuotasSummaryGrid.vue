<script setup>
/**
 * @file QuotasSummaryGrid.vue
 * @description Cuadrícula de tarjetas de cupos (KPIs) por tipo de comida (desayuno, almuerzo, merienda, cena).
 * Muestra el límite máximo asignado al sector, la cantidad de viandas solicitadas en tiempo real,
 * la barra de progreso de consumo de cupo y el indicador visual de viandas regulares vs. por excepción.
 */

/**
 * Propiedades del componente.
 * @property {{ desayuno: number, almuerzo: number, merienda: number, cena: number }} sectorQuotas - Cupos asignados al sector.
 * @property {{ desayuno: number, almuerzo: number, merienda: number, cena: number }} totalsByMeal - Viandas solicitadas actualmente.
 */
defineProps({
  sectorQuotas: {
    type: Object,
    required: true,
  },
  totalsByMeal: {
    type: Object,
    required: true,
  },
})
</script>

<template>
  <section class="quotas-section">
    <div class="quotas-grid">
      <div
        v-for="(limit, meal) in sectorQuotas"
        :key="meal"
        class="quota-card"
        :class="{ 'quota-exceeded': totalsByMeal[meal] > limit && limit > 0 }"
      >
        <div class="quota-header">
          <span class="meal-name">{{ meal }}</span>
          <span class="quota-badge">Máx: {{ limit }}</span>
        </div>

        <div class="quota-body">
          <span class="quota-count">{{ totalsByMeal[meal] }}</span>
          <span class="quota-label">solicitadas</span>
        </div>

        <!-- BARRA DE PROGRESO DE CUPO -->
        <div class="progress-bar-bg">
          <div
            class="progress-bar-fill"
            :class="{ 'fill-warning': totalsByMeal[meal] > limit }"
            :style="{
              width: limit > 0 ? Math.min((totalsByMeal[meal] / limit) * 100, 100) + '%' : '0%',
            }"
          ></div>
        </div>

        <div class="quota-footer">
          <span v-if="totalsByMeal[meal] <= limit" class="status-text text-success">
            Dentro del cupo
          </span>
          <span v-else class="status-text text-warning">
            {{ totalsByMeal[meal] - limit }} por excepción
          </span>
        </div>
      </div>
    </div>
  </section>
</template>

<style scoped>
.quotas-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 1rem;
}

.quota-card {
  background: #ffffff;
  border: 1px solid #dde7e3;
  border-radius: 12px;
  padding: 1rem 1.25rem;
  box-shadow: 0 2px 6px rgba(0, 0, 0, 0.04);
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
  border-top: 4px solid #14463f;
  transition: transform 0.15s ease;
}

.quota-card.quota-exceeded {
  border-top-color: #f59e0b;
}

.quota-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.meal-name {
  font-size: 0.8rem;
  font-weight: 700;
  color: #475569;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

.quota-badge {
  font-size: 0.75rem;
  font-weight: 600;
  color: #64748b;
  background: #f1f5f9;
  padding: 0.15rem 0.5rem;
  border-radius: 6px;
}

.quota-body {
  display: flex;
  align-items: baseline;
  gap: 0.4rem;
}

.quota-count {
  font-size: 1.85rem;
  font-weight: 800;
  color: #0f172a;
  line-height: 1;
}

.quota-label {
  font-size: 0.8rem;
  color: #64748b;
  font-weight: 500;
}

.progress-bar-bg {
  width: 100%;
  height: 6px;
  background-color: #e2e8f0;
  border-radius: 999px;
  overflow: hidden;
}

.progress-bar-fill {
  height: 100%;
  background-color: #10b981;
  border-radius: 999px;
  transition: width 0.3s ease;
}

.progress-bar-fill.fill-warning {
  background-color: #f59e0b;
}

.quota-footer {
  display: flex;
  justify-content: flex-end;
}

.status-text {
  font-size: 0.725rem;
  font-weight: 600;
}

.text-success {
  color: #166534;
}

.text-warning {
  color: #b45309;
}

/* ==========================================================================
   ADAPTACIONES RESPONSIVE (3 resoluciones: Tablets 768px-1024px, Móviles <767px)
   ========================================================================== */
@media (min-width: 768px) and (max-width: 1024px) {
  .quotas-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (max-width: 767px) {
  .quotas-grid {
    grid-template-columns: 1fr;
  }
}
</style>