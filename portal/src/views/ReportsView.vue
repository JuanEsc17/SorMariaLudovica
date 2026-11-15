<script setup>
import { ref, computed, onMounted, nextTick, onBeforeUnmount } from 'vue'
import { storeToRefs } from 'pinia'
import Chart from 'chart.js/auto'
import { useReportsStore } from '@/stores/reports'

const reportsStore = useReportsStore()
const {
  filtros,
  sectores,
  tiposMenu,
  filas,
  porSector,
  porMenu,
  evolucion,
  kpis,
  cargando,
  errorMsg,
  tasaRetiro,
} = storeToRefs(reportsStore)

const barCanvas = ref(null)
const sectorCanvas = ref(null)
const menuCanvas = ref(null)
const lineCanvas = ref(null)
let charts = []

const menuUsaAutorizadas = computed(() => porMenu.value.some((m) => m.autorizadas > 0))

function destruirGraficos() {
  charts.forEach((c) => c.destroy())
  charts = []
}

async function aplicarFiltros() {
  await reportsStore.consultar()
  await nextTick()
  renderCharts()
}

async function seleccionarPreset(tipo) {
  reportsStore.aplicarPreset(tipo)
  await aplicarFiltros()
}

async function resetearFiltros() {
  reportsStore.limpiarFiltros()
  await aplicarFiltros()
}

function renderCharts() {
  destruirGraficos()
  if (!filas.value.length) return

  const optsBase = () => ({ responsive: true, maintainAspectRatio: false })

  if (barCanvas.value) {
    charts.push(
      new Chart(barCanvas.value, {
        type: 'bar',
        data: {
          labels: filas.value.map((f) => f.etiqueta),
          datasets: [
            { label: 'Pedidas', data: filas.value.map((f) => f.pedidas), backgroundColor: '#64748b' },
            { label: 'Autorizadas', data: filas.value.map((f) => f.autorizadas), backgroundColor: '#14463f' },
            { label: 'Entregadas', data: filas.value.map((f) => f.entregadas), backgroundColor: '#10b981' },
          ],
        },
        options: optsBase(),
      })
    )
  }

  if (sectorCanvas.value) {
    charts.push(
      new Chart(sectorCanvas.value, {
        type: 'bar',
        data: {
          labels: porSector.value.map((s) => s.etiqueta),
          datasets: [
            { label: 'Pedidas', data: porSector.value.map((s) => s.pedidas), backgroundColor: '#64748b' },
            { label: 'Autorizadas', data: porSector.value.map((s) => s.autorizadas), backgroundColor: '#14463f' },
            { label: 'Entregadas', data: porSector.value.map((s) => s.entregadas), backgroundColor: '#10b981' },
          ],
        },
        options: { ...optsBase(), indexAxis: 'y' },
      })
    )
  }

  if (menuCanvas.value) {
    const porAuth = menuUsaAutorizadas.value
    charts.push(
      new Chart(menuCanvas.value, {
        type: 'doughnut',
        data: {
          labels: porMenu.value.map((m) => m.etiqueta),
          datasets: [
            {
              label: porAuth ? 'Autorizadas' : 'Pedidas',
              data: porMenu.value.map((m) => (porAuth ? m.autorizadas : m.pedidas)),
              backgroundColor: ['#14463f', '#10b981', '#0ea5e9', '#f59e0b', '#6366f1', '#ec4899'],
            },
          ],
        },
        options: optsBase(),
      })
    )
  }

  if (lineCanvas.value) {
    charts.push(
      new Chart(lineCanvas.value, {
        type: 'line',
        data: {
          labels: evolucion.value.map((e) => e.etiqueta),
          datasets: [
            { label: 'Pedidas', data: evolucion.value.map((e) => e.pedidas), borderColor: '#64748b', tension: 0.25 },
            { label: 'Autorizadas', data: evolucion.value.map((e) => e.autorizadas), borderColor: '#14463f', tension: 0.25 },
            { label: 'Entregadas', data: evolucion.value.map((e) => e.entregadas), borderColor: '#10b981', tension: 0.25 },
          ],
        },
        options: optsBase(),
      })
    )
  }
}

onMounted(async () => {
  await reportsStore.cargarCatalogos()
  await aplicarFiltros()
})

onBeforeUnmount(destruirGraficos)
</script>

<template>
  <div class="reports-page">
    <div class="page-header">
      <div>
        <h1>Reportes y Estadísticas</h1>
        <p>Comparativa de comidas pedidas, autorizadas y entregadas</p>
      </div>
      <div class="header-actions">
        <button class="btn-preset" :disabled="cargando" @click="seleccionarPreset('hoy')">Hoy</button>
        <button class="btn-preset" :disabled="cargando" @click="seleccionarPreset('7d')">Últimos 7 días</button>
        <button class="btn-preset" :disabled="cargando" @click="seleccionarPreset('mes')">Este mes</button>
        <button
          class="btn-secondary"
          :disabled="!filas.length || cargando"
          @click="reportsStore.exportarCSV"
        >
          Descargar CSV
        </button>
      </div>
    </div>

    <!-- Filtros -->
    <form class="filters-card" @submit.prevent="aplicarFiltros">
      <div class="field">
        <label>Desde</label>
        <input type="date" v-model="filtros.fecha_desde" required />
      </div>
      <div class="field">
        <label>Hasta</label>
        <input type="date" v-model="filtros.fecha_hasta" required />
      </div>
      <div class="field">
        <label>Sector</label>
        <select v-model="filtros.sector_id">
          <option value="">Todos</option>
          <option v-for="s in sectores" :key="s.id" :value="s.id">{{ s.nombre }}</option>
        </select>
      </div>
      <div class="field">
        <label>Comida</label>
        <select v-model="filtros.tipo_comida">
          <option value="">Todas</option>
          <option value="desayuno">Desayuno</option>
          <option value="almuerzo">Almuerzo</option>
          <option value="merienda">Merienda</option>
          <option value="cena">Cena</option>
        </select>
      </div>
      <div class="field">
        <label>Menú</label>
        <select v-model="filtros.tipo_menu_id">
          <option value="">Todos</option>
          <option v-for="m in tiposMenu" :key="m.id" :value="m.id">{{ m.nombre }}</option>
        </select>
      </div>
      <div class="field">
        <label>Condición</label>
        <select v-model="filtros.condicion">
          <option value="">Todas</option>
          <option value="regular">Regular</option>
          <option value="excepcion">Excepción</option>
        </select>
      </div>
      <div class="field">
        <label>Estado</label>
        <select v-model="filtros.estado">
          <option value="">Todos</option>
          <option value="confirmado">Pendiente / Confirmado</option>
          <option value="autorizado">Autorizado</option>
          <option value="rechazado">Rechazado</option>
        </select>
      </div>
      <div class="field">
        <label>Agrupar por</label>
        <select v-model="filtros.agrupar_por">
          <option value="dia">Día</option>
          <option value="semana">Semana</option>
          <option value="mes">Mes</option>
          <option value="sector">Sector</option>
          <option value="comida">Tipo de Comida</option>
          <option value="menu">Tipo de Menú</option>
          <option value="condicion">Condición</option>
        </select>
      </div>
      <div class="field-actions">
        <button type="submit" class="btn-primary" :disabled="cargando">
          {{ cargando ? 'Cargando...' : 'Aplicar' }}
        </button>
        <button type="button" class="btn-ghost" :disabled="cargando" @click="resetearFiltros">
          Limpiar
        </button>
      </div>
    </form>

    <!-- Error -->
    <div v-if="errorMsg" class="alert-error">{{ errorMsg }}</div>

    <!-- KPIs -->
    <div class="kpi-grid">
      <div class="kpi-card">
        <span class="kpi-label">Total Pedidas</span>
        <strong class="kpi-value">{{ kpis.pedidas }}</strong>
        <small>Reg: {{ kpis.regulares }} · Exc: {{ kpis.excepciones }} · Res: {{ kpis.residentes }}</small>
      </div>
      <div class="kpi-card">
        <span class="kpi-label">Total Autorizadas</span>
        <strong class="kpi-value">{{ kpis.autorizadas }}</strong>
        <small>Dif. vs pedidas: {{ kpis.pedidas - kpis.autorizadas }}</small>
      </div>
      <div class="kpi-card">
        <span class="kpi-label">Total Entregadas</span>
        <strong class="kpi-value">{{ kpis.entregadas }}</strong>
        <small>No retiradas: {{ kpis.autorizadas - kpis.entregadas }}</small>
      </div>
      <div class="kpi-card">
        <span class="kpi-label">Tasa de Retiro</span>
        <strong class="kpi-value">{{ tasaRetiro }}%</strong>
        <small>Entregadas / Autorizadas</small>
      </div>
    </div>

    <!-- Estados Vacío / Carga -->
    <div v-if="cargando" class="state-box">Consultando datos...</div>
    <div v-else-if="!filas.length" class="state-box">
      No se encontraron registros para los filtros seleccionados.
    </div>

    <!-- Gráficos y Tabla -->
    <template v-else>
      <div class="charts-grid">
        <div class="chart-card">
          <h3>Comparativa por {{ filtros.agrupar_por }}</h3>
          <div class="canvas-wrap"><canvas ref="barCanvas"></canvas></div>
        </div>
        <div class="chart-card">
          <h3>Distribución por sector</h3>
          <div class="canvas-wrap"><canvas ref="sectorCanvas"></canvas></div>
        </div>
        <div class="chart-card">
          <h3>Distribución por tipo de menú ({{ menuUsaAutorizadas ? 'autorizadas' : 'pedidas' }})</h3>
          <div class="canvas-wrap"><canvas ref="menuCanvas"></canvas></div>
        </div>
        <div class="chart-card">
          <h3>Evolución diaria del período</h3>
          <div class="canvas-wrap"><canvas ref="lineCanvas"></canvas></div>
        </div>
      </div>

      <div class="table-card">
        <table>
          <thead>
            <tr>
              <th>Grupo</th>
              <th>Pedidas</th>
              <th>Autorizadas</th>
              <th>No Autorizadas / Pend.</th>
              <th>Entregadas</th>
              <th>No Retiradas</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="f in filas" :key="f.etiqueta">
              <td><strong>{{ f.etiqueta }}</strong></td>
              <td>{{ f.pedidas }}</td>
              <td>{{ f.autorizadas }}</td>
              <td>{{ f.difAutorizacion }}</td>
              <td>{{ f.entregadas }}</td>
              <td>{{ f.noRetiradas }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </template>
  </div>
</template>

<style scoped>
.reports-page { display: flex; flex-direction: column; gap: 1.25rem; }
.page-header { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 1rem; }
.page-header h1 { margin: 0; color: #14463f; font-size: 1.5rem; }
.page-header p { margin: 0.25rem 0 0; color: #64748b; font-size: 0.9rem; }
.header-actions { display: flex; gap: 0.5rem; flex-wrap: wrap; align-items: center; }

.filters-card {
  background: #fff; padding: 1rem; border-radius: 10px;
  display: grid; grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)); gap: 0.75rem;
  align-items: end; box-shadow: 0 2px 6px rgba(0,0,0,0.05);
}
.field { display: flex; flex-direction: column; gap: 0.3rem; }
.field label { font-size: 0.8rem; font-weight: 600; color: #334155; }
.field input, .field select {
  padding: 0.5rem; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 0.9rem;
}
.field-actions { display: flex; gap: 0.5rem; }

.btn-primary, .btn-secondary, .btn-preset, .btn-ghost {
  padding: 0.55rem 0.9rem; border-radius: 6px; font-weight: 600; cursor: pointer; border: none; font-size: 0.88rem;
}
.btn-primary { background: #14463f; color: #fff; flex: 1; }
.btn-secondary { background: #e8efec; color: #14463f; }
.btn-preset { background: #fff; color: #14463f; border: 1px solid #cbd5e1; }
.btn-ghost { background: #f1f5f9; color: #475569; }
button:disabled { opacity: 0.5; cursor: not-allowed; }

.alert-error { background: #fef2f2; color: #b91c1c; padding: 0.75rem 1rem; border-radius: 8px; border: 1px solid #fecaca; }

.kpi-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 1rem; }
.kpi-card {
  background: #fff; padding: 1.1rem; border-radius: 10px;
  display: flex; flex-direction: column; gap: 0.25rem;
  box-shadow: 0 2px 6px rgba(0,0,0,0.05); border-left: 4px solid #14463f;
}
.kpi-label { font-size: 0.8rem; color: #64748b; font-weight: 600; text-transform: uppercase; }
.kpi-value { font-size: 1.6rem; color: #0f172a; }
.kpi-card small { color: #64748b; font-size: 0.78rem; }

.charts-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(360px, 1fr)); gap: 1rem; }
.chart-card { background: #fff; padding: 1rem; border-radius: 10px; box-shadow: 0 2px 6px rgba(0,0,0,0.05); }
.chart-card h3 { margin: 0 0 0.75rem; font-size: 1rem; color: #14463f; text-transform: capitalize; }
.canvas-wrap { position: relative; height: 260px; }

.table-card { background: #fff; border-radius: 10px; overflow-x: auto; box-shadow: 0 2px 6px rgba(0,0,0,0.05); }
table { width: 100%; border-collapse: collapse; text-align: left; font-size: 0.9rem; }
th, td { padding: 0.75rem 1rem; border-bottom: 1px solid #e2e8f0; }
th { background: #f8fafc; color: #475569; font-weight: 600; }

.state-box { background: #fff; padding: 2.5rem; text-align: center; border-radius: 10px; color: #64748b; }
</style>