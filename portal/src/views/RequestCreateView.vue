<script setup>
import { ref, computed, onMounted } from 'vue'
import { apiClient } from '@/services/apiClient'
import { useAuthStore } from '@/stores/auth'
import { useConfigStore } from '@/stores/config'

const authStore = useAuthStore()
const configStore = useConfigStore()

// --- ESTADOS DE CARGA Y CONTROL ---
const loading = ref(true)
const loadingError = ref(null)

// --- ESTADOS DE LA VISTA ---
const periodicity = ref('diaria')
const selectedDate = ref('')
const minDate = ref('')

// Sector y horario de corte calculados desde los stores
const sectorName = computed(() => authStore.userSector || authStore.user?.sector || 'Quirófano')
const cutoffTime = computed(() => configStore.horarioCorte || '18:00')

// Cupos asignados al sector (se cargan desde GET /api/quotas)
const sectorQuotas = ref({
  desayuno: 0,
  almuerzo: 0,
  merienda: 0,
  cena: 0,
})

// Listado de personal del sector y residentes agregados
const personnelList = ref([])

// Buscador de personal / residentes
const searchQuery = ref('')

/**
 * Calcula la fecha mínima seleccionable según el horario de corte del sistema.
 * Regla (Págs. 55-56):
 * - Los pedidos de una fecha solo pueden cargarse hasta el horario de corte del DÍA ANTERIOR.
 * - Si la hora actual es previa al corte de hoy, se puede pedir a partir de mañana (hoy + 1).
 * - Si la hora actual ya superó o igualó el corte de hoy, el pedido de mañana ya venció,
 *   por lo que la fecha mínima habilitada pasa a ser pasado mañana (hoy + 2).
 */
function calculateMinDate(cutoffTimeString) {
  const now = new Date()
  const [cHours, cMinutes] = (cutoffTimeString || '18:00').split(':').map(Number)

  const cutoffToday = new Date()
  cutoffToday.setHours(cHours || 18, cMinutes || 0, 0, 0)

  const targetDate = new Date()
  if (now < cutoffToday) {
    targetDate.setDate(targetDate.getDate() + 1)
  } else {
    targetDate.setDate(targetDate.getDate() + 2)
  }

  return targetDate.toISOString().split('T')[0]
}

/**
 * Carga inicial de datos al entrar a la pantalla:
 * 1. Verifica y actualiza datos de usuario y sector (`/api/auth/me`).
 * 2. Carga la configuración del sistema y horario de corte (`/api/configuration/`).
 * 3. Consulta los cupos asignados al sector (`/api/quotas`).
 * 4. Consulta el personal asignado al sector (`/api/sectors/{sector_id}/personnel`).
 */
async function loadInitialData() {
  loading.value = true
  loadingError.value = null

  try {
    // 1. Asegurar datos completos y actualizados del usuario y su sector
    if (!authStore.user?.sector || !authStore.user?.sector_id) {
      await authStore.fetchMe()
    }

    const sectorId = authStore.user?.sector_id
    if (!sectorId) {
      throw new Error('El usuario autenticado no tiene un sector asignado en el sistema.')
    }

    // 2. Obtener configuración general y horario de corte
    await configStore.fetchConfig()
    minDate.value = calculateMinDate(configStore.horarioCorte)
    if (!selectedDate.value || selectedDate.value < minDate.value) {
      selectedDate.value = minDate.value
    }

    // 3. Ejecutar peticiones en paralelo: cupos del sector y personal del sector
    const [quotasData, personnelData] = await Promise.all([
      apiClient.get('/quotas'),
      apiClient.get(`/sectors/${sectorId}/personnel`),
    ])

    // Mapear cupos obtenidos
    const mappedQuotas = { desayuno: 0, almuerzo: 0, merienda: 0, cena: 0 }
    if (Array.isArray(quotasData)) {
      quotasData.forEach((q) => {
        const mealKey = (q.tipo_comida || '').toLowerCase()
        if (mealKey in mappedQuotas) {
          mappedQuotas[mealKey] = Number(q.cantidad) || 0
        }
      })
    }
    sectorQuotas.value = mappedQuotas

    // Mapear personal del sector
    if (Array.isArray(personnelData)) {
      personnelList.value = personnelData.map((person) => ({
        id: person.id,
        dni: person.dni,
        nombre: person.nombre,
        apellido: person.apellido,
        tipo: person.tipo_personal || 'Personal Fijo',
        menu: person.tipo_menu || 'General',
        meals: {
          desayuno: false,
          almuerzo: false,
          merienda: false,
          cena: false,
        },
      }))
    }
  } catch (err) {
    console.error('Error al cargar datos iniciales de pedidos:', err)
    loadingError.value = err.message || 'Error al comunicarse con el servidor.'
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  loadInitialData()
})

// --- CÁLCULOS EN TIEMPO REAL ---
const totalsByMeal = computed(() => {
  const totals = { desayuno: 0, almuerzo: 0, merienda: 0, cena: 0 }
  personnelList.value.forEach((person) => {
    Object.keys(person.meals).forEach((meal) => {
      if (person.meals[meal]) totals[meal]++
    })
  })
  return totals
})

// Lista filtrada por el buscador
const filteredPersonnel = computed(() => {
  const q = searchQuery.value.trim().toLowerCase()
  if (!q) return personnelList.value

  return personnelList.value.filter((p) => {
    const full = `${p.nombre} ${p.apellido} ${p.dni}`.toLowerCase()
    return full.includes(q)
  })
})

/**
 * Determina si una solicitud queda como REGULAR o EXCEPCIÓN según el cupo
 * y el orden de incorporación en la lista.
 */
function getItemStatus(personIndex, mealKey) {
  if (!personnelList.value[personIndex].meals[mealKey]) return null

  let countBefore = 0
  for (let i = 0; i < personIndex; i++) {
    if (personnelList.value[i].meals[mealKey]) {
      countBefore++
    }
  }

  const quotaLimit = sectorQuotas.value[mealKey] || 0
  return countBefore < quotaLimit ? 'REGULAR' : 'EXCEPCIÓN'
}

// Acción masiva por columna: alternar comida para todas las personas
function toggleColumnMeal(mealKey) {
  const allChecked = personnelList.value.every((p) => p.meals[mealKey])
  const targetValue = !allChecked
  personnelList.value.forEach((p) => {
    p.meals[mealKey] = targetValue
  })
}

// Acción masiva por fila: marcar/desmarcar todas las comidas de una persona
function togglePersonAllMeals(person) {
  const allSelected = Object.values(person.meals).every(Boolean)
  const targetValue = !allSelected
  Object.keys(person.meals).forEach((meal) => {
    person.meals[meal] = targetValue
  })
}

// Envío placeholder (se conectará al paso de POST)
function submitRequest() {
  console.log('Enviando pedido a la API...', {
    periodicity: periodicity.value,
    date: selectedDate.value,
    personnel: personnelList.value,
  })
}
</script>

<template>
  <div class="request-page">
    <!-- ENCABEZADO DE LA VISTA -->
    <header class="page-header">
      <div class="header-titles">
        <div class="title-row">
          <h1>Carga de Pedido de Comidas</h1>
          <span class="sector-pill">{{ sectorName }}</span>
        </div>
        <p class="subtitle">
          Declaración y gestión nominada de viandas para el personal de su sector
        </p>
      </div>

      <!-- AVISO DE HORARIO DE CORTE -->
      <div class="cutoff-badge">
        <span class="cutoff-icon">⏱️</span>
        <div class="cutoff-text">
          <span class="cutoff-label">Horario límite de carga (día anterior):</span>
          <strong class="cutoff-time">{{ cutoffTime }} hs</strong>
        </div>
      </div>
    </header>

    <!-- ESTADO DE CARGA -->
    <div v-if="loading" class="state-card">
      <div class="spinner"></div>
      <p>Cargando cupos y personal del sector...</p>
    </div>

    <!-- ESTADO DE ERROR CON BOTÓN DE REINTENTO -->
    <div v-else-if="loadingError" class="alert-error-card">
      <div class="alert-info">
        <span class="alert-icon">⚠️</span>
        <div>
          <h3>No se pudieron cargar los datos del sector</h3>
          <p>{{ loadingError }}</p>
        </div>
      </div>
      <button class="btn-retry" @click="loadInitialData">Reintentar</button>
    </div>

    <!-- CONTENIDO PRINCIPAL -->
    <template v-else>
      <!-- PARÁMETROS DEL PEDIDO (PERIODICIDAD Y FECHA) -->
      <section class="card params-card">
        <div class="form-grid">
          <div class="form-group">
            <label for="periodicitySelect">Periodicidad del Pedido</label>
            <select id="periodicitySelect" v-model="periodicity" class="form-control">
              <option value="diaria">Diaria (1 día)</option>
              <option value="semanal">Semanal (7 días)</option>
              <option value="mensual">Mensual (Mes completo)</option>
            </select>
            <small class="help-text">Define el alcance temporal de las viandas solicitadas</small>
          </div>

          <div class="form-group">
            <label for="dateInput">Fecha de Inicio</label>
            <input
              id="dateInput"
              type="date"
              v-model="selectedDate"
              :min="minDate"
              class="form-control"
            />
            <small class="help-text">Fecha mínima permitida: {{ minDate }}</small>
          </div>

          <div class="form-group form-actions-col">
            <button class="btn-secondary w-full" type="button">
              📋 Cargar plantilla previa
            </button>
            <small class="help-text">Precarga las asignaciones del último pedido confirmado</small>
          </div>
        </div>
      </section>

      <!-- TARJETAS DE INDICADORES DE CUPOS (KPIS) -->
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

      <!-- TABLA PRINCIPAL DE PERSONAL Y COMENSALES -->
      <section class="card table-card">
        <!-- BARRA SUPERIOR DE LA TABLA -->
        <div class="table-toolbar">
          <div class="toolbar-info">
            <h2>Personal Incluido en el Pedido</h2>
            <span class="text-muted">
              {{ personnelList.length }} comensales activos registrados
            </span>
          </div>

          <div class="toolbar-actions">
            <div class="search-box">
              <span class="search-icon">🔍</span>
              <input
                type="text"
                v-model="searchQuery"
                placeholder="Buscar por DNI o nombre..."
                class="search-input"
              />
            </div>
            <button class="btn-secondary btn-resident" type="button">
              + Agregar Residente
            </button>
          </div>
        </div>

        <!-- ESTADO VACÍO -->
        <div v-if="personnelList.length === 0" class="empty-state">
          <p class="empty-title">No hay personal activo en este sector.</p>
          <p class="empty-desc">Podés incorporar residentes mediante el botón superior.</p>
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
                  v-for="meal in ['desayuno', 'almuerzo', 'merienda', 'cena']"
                  :key="meal"
                  class="th-meal text-center"
                >
                  <div class="th-meal-content">
                    <span class="meal-title">{{ meal }}</span>
                    <button
                      type="button"
                      class="btn-toggle-col"
                      @click="toggleColumnMeal(meal)"
                      title="Marcar o desmarcar todos"
                    >
                      Todos
                    </button>
                  </div>
                </th>
              </tr>
            </thead>
            <tbody>
              <tr
                v-for="(person, idx) in filteredPersonnel"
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
                    @click="togglePersonAllMeals(person)"
                    title="Alternar todas las comidas para esta persona"
                  >
                    Alternar
                  </button>
                </td>

                <!-- Columnas de Comidas -->
                <td
                  v-for="meal in ['desayuno', 'almuerzo', 'merienda', 'cena']"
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
                        getItemStatus(idx, meal) === 'EXCEPCIÓN'
                          ? 'cond-excepcion'
                          : 'cond-regular'
                      "
                    >
                      {{ getItemStatus(idx, meal) }}
                    </span>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <!-- FOOTER DE ACCIONES -->
        <div class="table-footer">
          <button type="button" class="btn-cancel">
            Cancelar
          </button>
          <button
            type="button"
            class="btn-primary"
            :disabled="personnelList.length === 0"
            @click="submitRequest"
          >
            Confirmar y Guardar Pedido
          </button>
        </div>
      </section>
    </template>
  </div>
</template>

<style scoped>
/* ============================================================
   ESTILOS INSTITUCIONALES LIMPIOS · SISTEMA DE ALIMENTACIÓN
   Alineados con AppLayout.vue y ReportsView.vue
   ============================================================ */

.request-page {
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
  width: 100%;
  color: #1e2d29;
  font-family: 'Figtree', system-ui, -apple-system, sans-serif;
}

/* --- 1. ENCABEZADO --- */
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
  letter-spacing: -0.01em;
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

/* Badge de Horario de corte */
.cutoff-badge {
  background-color: #fffbeb;
  border: 1px solid #fde68a;
  border-radius: 10px;
  padding: 0.65rem 1rem;
  display: flex;
  align-items: center;
  gap: 0.75rem;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.03);
}

.cutoff-icon {
  font-size: 1.25rem;
}

.cutoff-text {
  display: flex;
  flex-direction: column;
  line-height: 1.25;
}

.cutoff-label {
  font-size: 0.75rem;
  color: #92400e;
  font-weight: 500;
}

.cutoff-time {
  font-size: 0.925rem;
  font-weight: 700;
  color: #b45309;
}

/* --- 2. TARJETAS BASE --- */
.card {
  background: #ffffff;
  border: 1px solid #dde7e3;
  border-radius: 12px;
  box-shadow: 0 2px 6px rgba(0, 0, 0, 0.04);
}

/* --- 3. PARÁMETROS DEL PEDIDO --- */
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

/* --- 4. INDICADORES DE CUPOS (KPIS) --- */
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

/* --- 5. TABLA Y TOOLBAR --- */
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

.btn-resident {
  padding: 0.5rem 0.9rem;
  font-size: 0.8rem;
  white-space: nowrap;
}

/* Estructura de la Tabla */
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

/* Celdas específicas */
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

/* Contenido Header de Comidas */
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

/* Celdas con Checkbox y Condición */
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

/* --- 6. FOOTER DE ACCIONES --- */
.table-footer {
  padding: 1rem 1.5rem;
  background-color: #f8fafc;
  border-top: 1px solid #e2e8f0;
  display: flex;
  justify-content: flex-end;
  align-items: center;
  gap: 0.85rem;
}

/* --- 7. BOTONES ESTILIZADOS --- */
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

.btn-secondary:hover {
  background-color: #dce7e3;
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

.btn-cancel:hover {
  background-color: #f1f5f9;
  color: #1e293b;
}

/* --- 8. ESTADOS DE ESPERA Y VACÍO --- */
.state-card {
  background: #ffffff;
  border: 1px solid #dde7e3;
  border-radius: 12px;
  padding: 3.5rem 1.5rem;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 1rem;
  color: #64748b;
  font-weight: 600;
}

.spinner {
  width: 40px;
  height: 40px;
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
  flex-wrap: wrap;
  gap: 1rem;
}

.alert-info {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.alert-icon {
  font-size: 1.5rem;
}

.alert-info h3 {
  font-size: 0.95rem;
  font-weight: 700;
  color: #991b1b;
  margin: 0;
}

.alert-info p {
  font-size: 0.8rem;
  color: #b91c1c;
  margin: 0.2rem 0 0;
}

.btn-retry {
  background-color: #dc2626;
  color: #ffffff;
  padding: 0.5rem 1rem;
  font-size: 0.8rem;
  font-weight: 700;
  border: none;
  border-radius: 6px;
  cursor: pointer;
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

/* Helpers */
.text-center {
  text-align: center;
}

.w-full {
  width: 100%;
}
</style>
