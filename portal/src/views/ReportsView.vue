<script setup>
import { ref, computed, onMounted, nextTick, onBeforeUnmount } from 'vue'
import Chart from 'chart.js/auto'
import { apiClient } from '@/services/apiClient';

const hoy = new Date().toISOString().slice(0,10)
const hace7dias = new Date(Date.now() - 6 * 86400000).toISOString().slice(0,10)

const filtros = ref({
    fecha_desde: hace7dias,
    fecha_hasta: hoy,
    sector_id: '',
    tipo_comida: '',
    tipo_menu_id: '',
    agrupar_por: 'dia',
})

const sectores = ref([])
const tiposMenu = ref([])
const filas = ref([])
const kpis = ref({pedidas: 0, autorizadas: 0, entregadas: 0})
const cargando = ref(false)
const errorMsg = ref('')

const barCanvas = ref(null)
const donutCanvas = ref(null)
let barChart = null
let donutChart = null

const labelGrupo = (g) => (g && typeof g === 'object' ? g.nombre : String(g))

const tasaRetiro = computed(() =>
  kpis.value.autorizadas > 0
    ? Math.round((kpis.value.entregadas / kpis.value.autorizadas) * 100)
    : 0
)

async function cargarCatalogos(){
    try{
        const [sec, men] = await Promise.all([
            apiClient.get('/sectors/'),
            apiClient.get('/menu-types/'),
        ])
        sectores.value = Array.isArray(sec) ? sec : []
        tiposMenu.value = Array.isArray(men) ? men : [] 
    }catch{
        // shortcut, si falla un catalogo secundario no bloquea el reporte, solo queda "todos"
    }
}

async function consultar(){
    errorMsg.value = ''
    if (!filtros.value.fecha_desde || !filtros.value.fecha_hasta){
        errorMsg.value = 'Seleccioná ambas fechas para consultar.'
        return
    }
    if (filtros.value.fecha_hasta < filtros.value.fecha_desde){
        errorMsg.value = 'La fecha "Hasta" no puede ser anterior a la fecha "Desde"'
        return
    }
    cargando.value = true
    try{
        const params = new URLSearchParams()
        Object.entries(filtros.value).forEach(([k,v]) => {
            if (v !== '' && v !== null) params.append(k,v)
        })
        const qs = params.toString()

        const [authRes, delivRes] = await Promise.all([
            apiClient.get(`/summaries/authorizations?${qs}`),
            apiClient.get(`/summaries/deliveries?${qs}`),
        ])

        kpis.value = {
            pedidas: authRes.total_pedidas || 0,
            autorizadas: authRes.total_autorizadas || 0,
            entregadas: delivRes.total_entregadas || 0,
        }

        const gruposAuth = authRes.grupos || []
        const gruposDeliv = delivRes.grupos || []

        filas.value = gruposAuth.map((g, i) => {
            const d = gruposDeliv[i] || { entregadas: 0 }
            return {
                etiqueta: labelGrupo(g.grupo),
                pedidas: g.pedidas,
                autorizadas: g.autorizadas,
                difAutorizacion: g.pedidas - g.autorizadas,
                entregadas: d.entregadas,
                noRetiradas: g.autorizadas - d.entregadas
            }
        })

    } catch (err) {
        errorMsg.value = err.message || 'No se pudieron obtener los reportes.'
    } finally {
        cargando.value = false
        await nextTick()
        renderCharts()
    }
}

function renderCharts(){
    if (barChart) barChart.destroy()
    if (donutChart) donutChart.destroy()
    if (!filas.value.length) return

    const labels = filas.value.map((f) => f.etiqueta)

    if (barCanvas.value) {
        barChart = new Chart(barCanvas.value, {
            type: 'bar',
            data: {
                labels,
                datasets: [
                    { label: 'Pedidas', data: filas.value.map((f) => f.pedidas), backgroundColor: " #14463f"},
                    { label: 'Autorizadas', data: filas.value.map((f) => f.autorizadas), backgroundColor: '#14463f' },
                    { label: 'Entregadas', data: filas.value.map((f) => f.entregadas), backgroundColor: '#10b981' },
                ],
            },
            options: { responsive: true, maintainAspectRatio: false },
        })
    }

    if (donutCanvas.value) {
        donutChart = new Chart(donutCanvas.value, {
            type: 'doughnut',
            data: {
                labels,
                datasets: [
                    {
                        data: filas.value.map((f) => f.autorizadas),
                        backgroundColor: ['#14463f', '#10b981', '#0ea5e9', '#f59e0b', '#6366f1', '#ec4899'],
                    },
                ],
            },
            options: { responsive: true, maintainAspectRatio: false },
        })
    }
}

function exportarCSV(){
    if (!filas.value.length) return
    const headers = ['Grupo', 'Pedidas', 'Autorizadas', 'Dif_Autorizacion', 'Entregadas', 'No_Retiradas']
    const rows = filas.value.map((f) => [
        `"${f.etiqueta.replace(/"/g, '""')}"`,
        f.pedidas,
        f.autorizadas,
        f.difAutorizacion,
        f.entregadas,
        f.noRetiradas,
    ])
    const csv = '\uFEFF' + [headers.join(','), ...rows.map((r) => r.join(','))].join('\n')
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `reporte_${filtros.value.agrupar_por}_${filtros.value.fecha_desde}_${filtros.value.fecha_hasta}.csv`
    a.click()
    URL.revokeObjectURL(url)
}

onMounted(async () => {
    await cargarCatalogos()
    await consultar()
})

onBeforeUnmount(() => {
    if (barChart) barChart.destroy()
    if (donutChart) donutChart.destroy()
})
</script>
<template>
  <div class="reports-page">
    <div class="page-header">
      <div>
        <h1>Reportes y Estadísticas</h1>
        <p>Comparativa de comidas pedidas, autorizadas y entregadas</p>
      </div>
      <button class="btn-secondary" :disabled="!filas.length || cargando" @click="exportarCSV">
        Descargar CSV
      </button>
    </div>
    <!-- Filtros -->
    <form class="filters-card" @submit.prevent="consultar">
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
        <label>Agrupar por</label>
        <select v-model="filtros.agrupar_por">
          <option value="dia">Día</option>
          <option value="semana">Semana</option>
          <option value="mes">Mes</option>
          <option value="sector">Sector</option>
          <option value="comida">Tipo de Comida</option>
          <option value="menu">Tipo de Menú</option>
        </select>
      </div>
      <div class="field-action">
        <button type="submit" class="btn-primary" :disabled="cargando">
          {{ cargando ? 'Cargando...' : 'Aplicar' }}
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
          <h3>Distribución de Autorizadas</h3>
          <div class="canvas-wrap"><canvas ref="donutCanvas"></canvas></div>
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
.btn-primary, .btn-secondary {
  padding: 0.55rem 1rem; border-radius: 6px; font-weight: 600; cursor: pointer; border: none;
}
.btn-primary { background: #14463f; color: #fff; width: 100%; }
.btn-secondary { background: #e8efec; color: #14463f; }
.btn-primary:disabled, .btn-secondary:disabled { opacity: 0.5; cursor: not-allowed; }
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
.charts-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 1rem; }
.chart-card { background: #fff; padding: 1rem; border-radius: 10px; box-shadow: 0 2px 6px rgba(0,0,0,0.05); }
.chart-card h3 { margin: 0 0 0.75rem; font-size: 1rem; color: #14463f; text-transform: capitalize; }
.canvas-wrap { position: relative; height: 260px; }
.table-card { background: #fff; border-radius: 10px; overflow-x: auto; box-shadow: 0 2px 6px rgba(0,0,0,0.05); }
table { width: 100%; border-collapse: collapse; text-align: left; font-size: 0.9rem; }
th, td { padding: 0.75rem 1rem; border-bottom: 1px solid #e2e8f0; }
th { background: #f8fafc; color: #475569; font-weight: 600; }
.state-box { background: #fff; padding: 2.5rem; text-align: center; border-radius: 10px; color: #64748b; }
</style>