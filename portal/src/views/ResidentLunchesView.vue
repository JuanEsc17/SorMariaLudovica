<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { useRouter } from 'vue-router'
import { storeToRefs } from 'pinia'
import { useResidentLunchesStore } from '@/stores/residentLunches'
import { useConfigStore } from '@/stores/config'
import { useToast } from '@/composables/useToast'
import EmptyState from '@/components/EmptyState.vue'
import LoadingSpinner from '@/components/LoadingSpinner.vue'

const router = useRouter()
const configStore = useConfigStore()
const residentStore = useResidentLunchesStore()
const toast = useToast()

const {
  residentes,
  excluidosIds,
  cargandoResidentes,
  generando,
  errorCarga,
  errorMsg,
  warningMsg,
  exitoMsg,
  resultadoUltimo,
  totalResidentes,
  cantidadIncluidos,
  cantidadExcluidos,
} = storeToRefs(residentStore)

const ultimoErrorAccion = ref(null) // 'cargar' | 'generar' | null
const ultimoPayload = ref(null)

// ==========================================
// CONFIGURACIÓN DE FECHAS
// ==========================================
function aFechaISO(d) {
  const anio = d.getFullYear()
  const mes = String(d.getMonth() + 1).padStart(2, '0')
  const dia = String(d.getDate()).padStart(2, '0')
  return `${anio}-${mes}-${dia}`
}

function diaSiguienteDe(isoDateStr) {
  if (!isoDateStr) return ''
  const [y, m, d] = isoDateStr.split('-').map(Number)
  const dt = new Date(y, m - 1, d)
  dt.setDate(dt.getDate() + 1)
  return aFechaISO(dt)
}

const hoyDate = new Date()
const hoy = aFechaISO(hoyDate)

// Mañana
const mananaDate = new Date(hoyDate)
mananaDate.setDate(hoyDate.getDate() + 1)
const manana = aFechaISO(mananaDate)

// Pasado mañana
const pasadoMananaDate = new Date(hoyDate)
pasadoMananaDate.setDate(hoyDate.getDate() + 2)
const pasadoManana = aFechaISO(pasadoMananaDate)

const modoRango = ref(false) // false = día único, true = rango
const fechaUnica = ref(manana)
const fechaDesde = ref(manana)
const fechaHasta = ref(pasadoManana)

// Buscador de residentes en la tabla
const terminoBusqueda = ref('')

// Modal de confirmación
const modalConfirmarAbierto = ref(false)

// ==========================================
// REGLAS DE CORTE Y VALIDACIONES DE FECHA
// ==========================================
/**
 * Verifica si una fecha dada ya superó su horario de corte del día anterior.
 * Corte: día anterior a las horarioCorte (por defecto 18:00 hs).
 */
function fechaSuperoCorte(isoDateStr) {
  if (!isoDateStr) return false
  const [y, m, d] = isoDateStr.split('-').map(Number)
  const targetDate = new Date(y, m - 1, d)

  const [corteH, corteM] = (configStore.horarioCorte || '18:00').split(':').map(Number)
  const limiteCorte = new Date(targetDate)
  limiteCorte.setDate(limiteCorte.getDate() - 1)
  limiteCorte.setHours(corteH, corteM, 0, 0)

  return new Date() > limiteCorte
}

/**
 * Calcula la fecha mínima válida en base a la hora actual y al horario de corte.
 */
function calcularFechaMinimaHabilitada() {
  const ahora = new Date()
  const [corteH, corteM] = (configStore.horarioCorte || '18:00').split(':').map(Number)
  const limiteHoy = new Date(ahora)
  limiteHoy.setHours(corteH, corteM, 0, 0)

  // Si ya venció el corte de hoy, la fecha mínima para ordenar es pasado mañana
  const dias = ahora >= limiteHoy ? 2 : 1
  const minDate = new Date(ahora)
  minDate.setDate(minDate.getDate() + dias)
  return aFechaISO(minDate)
}

const fechaMinimaPermitida = computed(() => calcularFechaMinimaHabilitada())

const fechaMinimaHasta = computed(() => {
  if (fechaDesde.value) {
    return diaSiguienteDe(fechaDesde.value)
  }
  return fechaMinimaPermitida.value
})

// Errores inline por campo de fecha
const errorFechaUnica = computed(() => {
  if (modoRango.value) return ''
  if (!fechaUnica.value) return 'La fecha es obligatoria.'
  if (fechaUnica.value < hoy) return 'No se pueden seleccionar fechas pasadas.'
  if (fechaSuperoCorte(fechaUnica.value)) {
    return `El horario de corte para el ${formatearFechaVisual(fechaUnica.value)} ya expiró (día anterior a las ${configStore.horarioCorte || '18:00'} hs).`
  }
  return ''
})

const errorFechaDesde = computed(() => {
  if (!modoRango.value) return ''
  if (!fechaDesde.value) return 'La fecha Desde es obligatoria.'
  if (fechaDesde.value < hoy) return 'No se pueden seleccionar fechas pasadas.'
  if (fechaSuperoCorte(fechaDesde.value)) {
    return `El horario de corte para el ${formatearFechaVisual(fechaDesde.value)} ya expiró (día anterior a las ${configStore.horarioCorte || '18:00'} hs).`
  }
  return ''
})

const errorFechaHasta = computed(() => {
  if (!modoRango.value) return ''
  if (!fechaHasta.value) return 'La fecha Hasta es obligatoria.'
  if (fechaHasta.value < hoy) return 'No se pueden seleccionar fechas pasadas.'
  if (fechaSuperoCorte(fechaHasta.value)) {
    return `El horario de corte para el ${formatearFechaVisual(fechaHasta.value)} ya expiró (día anterior a las ${configStore.horarioCorte || '18:00'} hs).`
  }
  if (fechaHasta.value < fechaDesde.value) {
    return 'La fecha Hasta no puede ser anterior a la fecha Desde.'
  }
  if (fechaHasta.value === fechaDesde.value) {
    return 'En modo rango, la fecha Desde debe ser menor a la fecha Hasta (para un solo día utilizá la opción "Día Único").'
  }
  return ''
})

const errorGlobalFechas = computed(() => {
  if (!modoRango.value) return errorFechaUnica.value
  return errorFechaDesde.value || errorFechaHasta.value
})

// Control de cambio de modo de fechas
function setModoRango(activar) {
  modoRango.value = activar
  if (activar && fechaHasta.value <= fechaDesde.value) {
    fechaHasta.value = diaSiguienteDe(fechaDesde.value)
  }
}

watch(fechaDesde, (nuevaDesde) => {
  if (modoRango.value && nuevaDesde && fechaHasta.value <= nuevaDesde) {
    fechaHasta.value = diaSiguienteDe(nuevaDesde)
  }
})

// ==========================================
// HELPERS
// ==========================================
function formatearFechaVisual(isoStr) {
  if (!isoStr) return ''
  const partes = isoStr.split('-')
  if (partes.length === 3) {
    return `${partes[2]}/${partes[1]}/${partes[0]}`
  }
  return isoStr
}

function getMenuBadgeClass(menu) {
  switch (menu?.toLowerCase()) {
    case 'vegetariano':
      return 'badge-vegetariano'
    case 'celiaco':
    case 'celíaco':
      return 'badge-celiaco'
    default:
      return 'badge-general'
  }
}

// ==========================================
// ATAJOS RÁPIDOS DE FECHA
// ==========================================
function setFechaHoy() {
  modoRango.value = false
  fechaUnica.value = hoy
}

function setFechaManana() {
  modoRango.value = false
  fechaUnica.value = manana
}

function setEstaSemana() {
  modoRango.value = true
  const minHabilitada = calcularFechaMinimaHabilitada()
  const actual = new Date()
  const dayOfWeek = actual.getDay() // 0 = Domingo
  const diasHastaDomingo = dayOfWeek === 0 ? 0 : 7 - dayOfWeek

  const finSemana = new Date(actual)
  finSemana.setDate(actual.getDate() + diasHastaDomingo)
  const finSemanaISO = aFechaISO(finSemana)

  fechaDesde.value = minHabilitada
  fechaHasta.value = finSemanaISO > minHabilitada ? finSemanaISO : diaSiguienteDe(minHabilitada)
}

function setProximaSemana() {
  modoRango.value = true
  const actual = new Date()
  const dayOfWeek = actual.getDay()
  // Próximo lunes
  const diasHastaProxLunes = dayOfWeek === 0 ? 1 : 8 - dayOfWeek
  const proxLunes = new Date(actual)
  proxLunes.setDate(actual.getDate() + diasHastaProxLunes)

  const proxDomingo = new Date(proxLunes)
  proxDomingo.setDate(proxLunes.getDate() + 6)

  fechaDesde.value = aFechaISO(proxLunes)
  fechaHasta.value = aFechaISO(proxDomingo)
}

// ==========================================
// RESIDENTES FILTRADOS POR BÚSQUEDA
// ==========================================
const residentesFiltrados = computed(() => {
  if (!terminoBusqueda.value.trim()) {
    return residentes.value
  }
  const term = terminoBusqueda.value.toLowerCase().trim()
  return residentes.value.filter((r) => {
    const nombreCompleto = `${r.apellido || ''} ${r.nombre || ''}`.toLowerCase()
    const dni = String(r.dni || '')
    return nombreCompleto.includes(term) || dni.includes(term)
  })
})

const descripcionFechas = computed(() => {
  if (!modoRango.value) {
    return formatearFechaVisual(fechaUnica.value)
  }
  return `${formatearFechaVisual(fechaDesde.value)} al ${formatearFechaVisual(fechaHasta.value)}`
})

// ==========================================
// ACCIONES DE GENERACIÓN
// ==========================================
function abrirConfirmacion() {
  residentStore.limpiarMensajes()

  if (errorGlobalFechas.value) {
    residentStore.errorMsg = errorGlobalFechas.value
    return
  }

  if (cantidadIncluidos.value === 0) {
    residentStore.errorMsg = 'Debés incluir al menos a un residente para generar los almuerzos.'
    return
  }

  modalConfirmarAbierto.value = true
}

function cerrarConfirmacion() {
  modalConfirmarAbierto.value = false
}

async function cargarListadoResidentes() {
  ultimoErrorAccion.value = null
  const ok = await residentStore.cargarResidentes()
  if (!ok) {
    ultimoErrorAccion.value = 'cargar'
  }
}

async function ejecutarGeneracion() {
  cerrarConfirmacion()

  const payload = modoRango.value
    ? { fecha_desde: fechaDesde.value, fecha_hasta: fechaHasta.value }
    : { fecha: fechaUnica.value }

  ultimoPayload.value = payload
  ultimoErrorAccion.value = null

  const res = await residentStore.generarAlmuerzos(payload)
  if (res.success) {
    if (res.zeroGenerated) {
      toast.warning(warningMsg.value)
    } else {
      toast.success(exitoMsg.value)
    }
  } else {
    ultimoErrorAccion.value = 'generar'
  }
}

async function reintentarUltimaOperacion() {
  if (ultimoErrorAccion.value === 'cargar') {
    await cargarListadoResidentes()
  } else if (ultimoErrorAccion.value === 'generar' && ultimoPayload.value) {
    ultimoErrorAccion.value = null
    const res = await residentStore.generarAlmuerzos(ultimoPayload.value)
    if (res.success) {
      if (res.zeroGenerated) {
        toast.warning(warningMsg.value)
      } else {
        toast.success(exitoMsg.value)
      }
    } else {
      ultimoErrorAccion.value = 'generar'
    }
  }
}

function reiniciarProceso() {
  residentStore.limpiarResultado()
  ultimoErrorAccion.value = null
  ultimoPayload.value = null
  terminoBusqueda.value = ''
}

function irAAutorizaciones() {
  router.push('/autorizaciones')
}

// ==========================================
// CICLO DE VIDA
// ==========================================
onMounted(async () => {
  await cargarListadoResidentes()
})
</script>

<template>
  <div class="resident-lunches-page">
    <!-- ENCABEZADO -->
    <div class="page-header">
      <div class="header-titles">
        <h1>Generación de Almuerzos de Residentes</h1>
        <p>Generación masiva y automática de almuerzos autorizados para el personal residente</p>
      </div>
      <button
        v-if="resultadoUltimo"
        class="btn-secondary"
        @click="reiniciarProceso"
      >
        + Generar para otra fecha
      </button>
    </div>

    <!-- ALERTAS GLOBALES -->
    <div v-if="exitoMsg" class="alert-success" role="status" aria-live="polite">
      <span>{{ exitoMsg }}</span>
      <button class="btn-close-alert" @click="residentStore.limpiarMensajes" aria-label="Cerrar">×</button>
    </div>

    <div v-if="warningMsg" class="alert-warning" role="alert">
      <span>⚠️ {{ warningMsg }}</span>
      <button class="btn-close-alert" @click="residentStore.limpiarMensajes" aria-label="Cerrar">×</button>
    </div>

    <div v-if="errorMsg" class="alert-error" role="alert">
      <span>{{ errorMsg }}</span>
      <div class="alert-actions">
        <button
          v-if="ultimoErrorAccion"
          type="button"
          class="btn-retry-alert"
          :disabled="cargandoResidentes || generando"
          @click="reintentarUltimaOperacion"
        >
          ↻ Reintentar
        </button>
        <button class="btn-close-alert" @click="residentStore.limpiarMensajes" aria-label="Cerrar">×</button>
      </div>
    </div>

    <!-- ========================================== -->
    <!-- RESULTADO DE GENERACIÓN (RESUMEN)          -->
    <!-- ========================================== -->
    <div
      v-if="resultadoUltimo"
      class="result-card"
      :class="{ 'result-card--warning': (resultadoUltimo.generados ?? 0) === 0 }"
    >
      <div class="result-header">
        <div
          class="result-icon-box"
          :class="{ 'result-icon-box--warning': (resultadoUltimo.generados ?? 0) === 0 }"
        >
          {{ (resultadoUltimo.generados ?? 0) === 0 ? '!' : '✓' }}
        </div>
        <div>
          <h2>
            {{
              (resultadoUltimo.generados ?? 0) === 0
                ? 'Sin nuevos almuerzos generados'
                : 'Operación Completada'
            }}
          </h2>
          <p v-if="(resultadoUltimo.generados ?? 0) === 0">
            No se generaron almuerzos nuevos para <strong>{{ descripcionFechas }}</strong> (todos los residentes seleccionados fueron omitidos).
          </p>
          <p v-else>
            Almuerzos autorizados procesados para <strong>{{ descripcionFechas }}</strong>
          </p>
        </div>
      </div>

      <div class="kpi-grid">
        <div class="kpi-card kpi-success">
          <span class="kpi-label">Almuerzos Generados</span>
          <strong class="kpi-value">{{ resultadoUltimo.generados }}</strong>
          <small>Autorizados en el sector Residentes</small>
        </div>
        <div class="kpi-card kpi-warning">
          <span class="kpi-label">Residentes Omitidos</span>
          <strong class="kpi-value">{{ resultadoUltimo.omitidos?.length || 0 }}</strong>
          <small>Excluidos o ya asignados</small>
        </div>
      </div>

      <!-- DETALLE DE OMITIDOS (SI EXISTEN) -->
      <div v-if="resultadoUltimo.omitidos && resultadoUltimo.omitidos.length > 0" class="omitidos-section">
        <h3>Detalle de residentes omitidos en el período:</h3>
        <div class="table-container">
          <table class="omitidos-table">
            <thead>
              <tr>
                <th>Residente</th>
                <th>Fecha</th>
                <th>Motivo de Omisión</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="(om, idx) in resultadoUltimo.omitidos" :key="idx">
                <td><strong>{{ om.nombre }}</strong></td>
                <td>{{ formatearFechaVisual(om.fecha) }}</td>
                <td>
                  <span class="omision-motivo" :class="{ 'motivo-excluido': om.motivo?.includes('Excluido') }">
                    {{ om.motivo }}
                  </span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <div class="result-actions">
        <button class="btn-primary" @click="irAAutorizaciones">
          Ver Pedidos en Autorizaciones →
        </button>
        <button class="btn-secondary" @click="reiniciarProceso">
          Generar Nueva Carga
        </button>
      </div>
    </div>

    <!-- ========================================== -->
    <!-- FORMULARIO DE GENERACIÓN (VISTA PRINCIPAL) -->
    <!-- ========================================== -->
    <template v-else>
      <!-- BANNER INFORMATIVO REGLAS DE NEGOCIO -->
      <div class="info-banner">
        <div class="banner-item">
          <span class="banner-icon">🩺</span>
          <div>
            <strong>Automático</strong>
            <p>Genera la vianda de almuerzo autorizada para los residentes activos.</p>
          </div>
        </div>
        <div class="banner-item">
          <span class="banner-icon">🛡️</span>
          <div>
            <strong>Sin consumo de cupo</strong>
            <p>Se imputan al sector "Residentes" y no descuentan del cupo de ningún sector.</p>
          </div>
        </div>
        <div class="banner-item">
          <span class="banner-icon">🔄</span>
          <div>
            <strong>Sin duplicación</strong>
            <p>Si un residente ya tiene almuerzo en otro sector o guardia, se omite automáticamente.</p>
          </div>
        </div>
      </div>

      <!-- TARJETA 1: CONFIGURACIÓN DE FECHAS -->
      <div class="config-card">
        <div class="card-title-box">
          <span class="step-num">1</span>
          <div>
            <h2>Seleccionar Período de Almuerzos</h2>
            <p>Elegí la fecha o el rango de días en el que querés autorizar los almuerzos</p>
          </div>
        </div>

        <div class="date-mode-toggle">
          <button
            type="button"
            class="toggle-btn"
            :class="{ active: !modoRango }"
            @click="setModoRango(false)"
          >
            Día Único
          </button>
          <button
            type="button"
            class="toggle-btn"
            :class="{ active: modoRango }"
            @click="setModoRango(true)"
          >
            Rango de Fechas
          </button>
        </div>

        <div class="date-controls-grid">
          <!-- Campo Día Único -->
          <div v-if="!modoRango" class="field">
            <label for="fecha-unica">Fecha del Almuerzo</label>
            <input
              id="fecha-unica"
              type="date"
              v-model="fechaUnica"
              :min="fechaMinimaPermitida"
              :class="{ 'input-error': Boolean(errorFechaUnica) }"
              required
            />
            <span v-if="errorFechaUnica" class="field-error-msg">
              ⚠️ {{ errorFechaUnica }}
            </span>
          </div>

          <!-- Campos Rango -->
          <template v-else>
            <div class="field">
              <label for="fecha-desde">Fecha Desde</label>
              <input
                id="fecha-desde"
                type="date"
                v-model="fechaDesde"
                :min="fechaMinimaPermitida"
                :class="{ 'input-error': Boolean(errorFechaDesde) }"
                required
              />
              <span v-if="errorFechaDesde" class="field-error-msg">
                ⚠️ {{ errorFechaDesde }}
              </span>
            </div>
            <div class="field">
              <label for="fecha-hasta">Fecha Hasta</label>
              <input
                id="fecha-hasta"
                type="date"
                v-model="fechaHasta"
                :min="fechaMinimaHasta"
                :class="{ 'input-error': Boolean(errorFechaHasta) }"
                required
              />
              <span v-if="errorFechaHasta" class="field-error-msg">
                ⚠️ {{ errorFechaHasta }}
              </span>
            </div>
          </template>

          <!-- Atajos Rápidos -->
          <div class="shortcuts-box">
            <label>Atajos Rápidos:</label>
            <div class="shortcuts-buttons">
              <button type="button" class="btn-chip" @click="setFechaHoy">Hoy</button>
              <button type="button" class="btn-chip" @click="setFechaManana">Mañana</button>
              <button type="button" class="btn-chip" @click="setEstaSemana">Esta semana</button>
              <button type="button" class="btn-chip" @click="setProximaSemana">Próx. semana</button>
            </div>
          </div>
        </div>

        <div v-if="configStore.horarioCorte" class="cutoff-notice">
          ℹ️ Recordatorio: El horario de corte del sistema está fijado a las
          <strong>{{ configStore.horarioCorte }} hs</strong> del día anterior.
        </div>
      </div>

      <!-- TARJETA 2: LISTA DE RESIDENTES CON CHECKBOXES DE EXCLUSIÓN -->
      <div class="config-card">
        <div class="card-title-box">
          <span class="step-num">2</span>
          <div class="residents-header-flex">
            <div>
              <h2>Personal Residente Activo</h2>
              <p>Por defecto se incluyen todos los residentes. Podés desmarcar a quienes no requieran almuerzo.</p>
            </div>
            <div class="selection-kpis">
              <span class="badge-kpi kpi-total">
                Total: {{ totalResidentes }}
              </span>
              <span class="badge-kpi kpi-included">
                ✓ {{ cantidadIncluidos }} seleccionados
              </span>
              <span v-if="cantidadExcluidos > 0" class="badge-kpi kpi-excluded">
                ✕ {{ cantidadExcluidos }} excluidos
              </span>
            </div>
          </div>
        </div>

        <!-- BARRA DE BÚSQUEDA Y ACCIONES MASIVAS -->
        <div class="residents-toolbar">
          <div class="search-wrapper">
            <div class="search-box">
              <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <circle cx="11" cy="11" r="8"></circle>
                <line x1="21" y1="21" x2="16.65" y2="16.65"></line>
              </svg>
              <input
                type="text"
                v-model="terminoBusqueda"
                placeholder="Buscar por apellido, nombre o DNI..."
              />
              <button
                v-if="terminoBusqueda"
                type="button"
                class="btn-clear-search"
                aria-label="Limpiar búsqueda"
                @click="terminoBusqueda = ''"
              >
                ×
              </button>
            </div>
            <span v-if="terminoBusqueda.trim() && residentes.length > 0" class="search-count">
              Mostrando {{ residentesFiltrados.length }} de {{ totalResidentes }}
            </span>
          </div>

          <div class="bulk-actions">
            <button
              type="button"
              class="btn-text-action"
              @click="residentStore.incluirTodos"
              title="Incluir a todos los residentes"
            >
              Marcar todos
            </button>
            <span class="separator">|</span>
            <button
              type="button"
              class="btn-text-action"
              @click="residentStore.excluirTodos"
              title="Excluir a todos los residentes"
            >
              Desmarcar todos
            </button>
          </div>
        </div>

        <!-- ESTADO DE CARGA RESIDENTES -->
        <div v-if="cargandoResidentes" class="state-box">
          <LoadingSpinner text="Cargando personal de residencia médica..." />
        </div>

        <!-- ESTADO ERROR DE CARGA -->
        <EmptyState
          v-else-if="errorCarga"
          icon="⚠️"
          title="No se pudo cargar el personal residente"
          :subtitle="errorMsg || 'Ocurrió un problema de conexión con el servidor.'"
        >
          <button type="button" class="btn-secondary" @click="cargarListadoResidentes">
            ↻ Reintentar carga
          </button>
        </EmptyState>

        <!-- ESTADO VACÍO RESIDENTES -->
        <EmptyState
          v-else-if="residentes.length === 0"
          icon="🩺"
          title="No hay residentes activos registrados"
          subtitle="Para generar almuerzos, primero deben existir personas registradas con el tipo de personal 'Residente'."
        />

        <!-- ESTADO VACÍO POR BÚSQUEDA SIN COINCIDENCIAS -->
        <EmptyState
          v-else-if="residentesFiltrados.length === 0"
          icon="🔍"
          title="Sin coincidencias"
          :subtitle="`No se encontraron residentes para la búsqueda '${terminoBusqueda.trim()}'.`"
        >
          <button type="button" class="btn-secondary" @click="terminoBusqueda = ''">
            Limpiar búsqueda
          </button>
        </EmptyState>

        <!-- TABLA DE RESIDENTES -->
        <div v-else class="table-container">
          <table class="residents-table">
            <thead>
              <tr>
                <th class="th-checkbox">Incluir</th>
                <th>Apellido y Nombre</th>
                <th>DNI</th>
                <th>Menú Asignado</th>
                <th class="th-status">Estado para el pedido</th>
              </tr>
            </thead>
            <tbody>
              <tr
                v-for="r in residentesFiltrados"
                :key="r.id"
                :class="{ 'row-excluded': excluidosIds.has(r.id) }"
                @click="residentStore.toggleExclusion(r.id)"
              >
                <td class="td-checkbox" @click.stop>
                  <input
                    type="checkbox"
                    :checked="!excluidosIds.has(r.id)"
                    @change="residentStore.toggleExclusion(r.id)"
                    aria-label="Incluir residente"
                  />
                </td>
                <td>
                  <strong class="res-name">{{ r.apellido }}, {{ r.nombre }}</strong>
                </td>
                <td class="text-muted">{{ r.dni }}</td>
                <td>
                  <span class="menu-badge" :class="getMenuBadgeClass(r.tipo_menu)">
                    {{ r.tipo_menu || 'General' }}
                  </span>
                </td>
                <td class="th-status">
                  <span
                    class="status-pill"
                    :class="!excluidosIds.has(r.id) ? 'pill-included' : 'pill-excluded'"
                  >
                    {{ !excluidosIds.has(r.id) ? '✓ Incluido' : '✕ Excluido' }}
                  </span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <!-- BOTÓN PRINCIPAL DE GENERACIÓN -->
        <div class="generation-footer">
          <div class="summary-text">
            Se generará el almuerzo para <strong>{{ cantidadIncluidos }} residente(s)</strong> para
            <strong>{{ descripcionFechas }}</strong>.
          </div>
          <button
            class="btn-generate"
            :disabled="generando || Boolean(errorGlobalFechas) || cantidadIncluidos === 0"
            @click="abrirConfirmacion"
          >
            <span class="icon">🍱</span>
            <span>{{ generando ? 'Procesando almuerzos...' : `Generar ${cantidadIncluidos} Almuerzo(s)` }}</span>
          </button>
        </div>
      </div>
    </template>

    <!-- ========================================== -->
    <!-- MODAL DE CONFIRMACIÓN DE GENERACIÓN        -->
    <!-- ========================================== -->
    <div v-if="modalConfirmarAbierto" class="modal-overlay" @click.self="cerrarConfirmacion">
      <div class="modal-card">
        <div class="modal-header">
          <h2>Confirmar Generación Masiva</h2>
          <button class="btn-modal-close" @click="cerrarConfirmacion" aria-label="Cerrar modal">×</button>
        </div>

        <div class="modal-body">
          <p class="confirm-lead">
            ¿Confirmás la generación de los almuerzos de residentes con los siguientes parámetros?
          </p>

          <div class="confirm-summary-box">
            <div class="summary-row">
              <span class="label">Período:</span>
              <strong>{{ descripcionFechas }}</strong>
            </div>
            <div class="summary-row">
              <span class="label">Residentes a generar:</span>
              <strong class="text-success">{{ cantidadIncluidos }} personas</strong>
            </div>
            <div v-if="cantidadExcluidos > 0" class="summary-row">
              <span class="label">Excluidos voluntariamente:</span>
              <strong class="text-warning">{{ cantidadExcluidos }} personas</strong>
            </div>
            <div class="summary-row">
              <span class="label">Sector destino:</span>
              <strong>Sector Residentes (Autorizado)</strong>
            </div>
          </div>

          <p class="confirm-notice">
            ℹ️ Los almuerzos quedarán automáticamente autorizados. El sistema omitirá a quienes ya posean una vianda asignada en esa fecha.
          </p>
        </div>

        <div class="modal-footer">
          <button
            type="button"
            class="btn-cancel"
            :disabled="generando"
            @click="cerrarConfirmacion"
          >
            Cancelar
          </button>
          <button
            type="button"
            class="btn-confirm-action"
            :disabled="generando"
            @click="ejecutarGeneracion"
          >
            {{ generando ? 'Generando...' : 'Confirmar y Generar' }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.resident-lunches-page {
  display: flex;
  flex-direction: column;
  gap: 1.25rem;
  width: 100%;
}

/* ==========================================
   ENCABEZADO
   ========================================== */
.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 1rem;
}

.header-titles h1 {
  margin: 0;
  color: #14463f;
  font-size: 1.55rem;
  font-weight: 700;
}

.header-titles p {
  margin: 0.25rem 0 0;
  color: #64748b;
  font-size: 0.92rem;
}

/* ==========================================
   ALERTAS
   ========================================== */
.alert-success,
.alert-warning,
.alert-error {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 0.75rem;
  padding: 0.85rem 1.15rem;
  border-radius: 8px;
  font-size: 0.92rem;
  font-weight: 500;
}

.alert-success {
  background-color: #f0fdf4;
  color: #166534;
  border: 1px solid #bbf7d0;
}

.alert-warning {
  background-color: #fffbeb;
  color: #92400e;
  border: 1px solid #fde68a;
}

.alert-error {
  background-color: #fef2f2;
  color: #b91c1c;
  border: 1px solid #fecaca;
}

.alert-actions {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  flex-shrink: 0;
}

.btn-retry-alert {
  background: #ffffff;
  border: 1px solid #fca5a5;
  color: #b91c1c;
  border-radius: 6px;
  padding: 0.35rem 0.75rem;
  font-size: 0.82rem;
  font-weight: 600;
  cursor: pointer;
  transition: background-color 0.15s;
}

.btn-retry-alert:hover:not(:disabled) {
  background-color: #fee2e2;
}

.btn-retry-alert:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.btn-close-alert {
  background: transparent;
  border: none;
  font-size: 1.3rem;
  line-height: 1;
  color: inherit;
  cursor: pointer;
  padding: 0 0.3rem;
}

/* ==========================================
   BANNER INFORMATIVO
   ========================================== */
.info-banner {
  background: #ffffff;
  border: 1px solid #c7ded5;
  border-left: 5px solid #14463f;
  border-radius: 10px;
  padding: 1.1rem 1.3rem;
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
  gap: 1.25rem;
  box-shadow: 0 2px 6px rgba(0, 0, 0, 0.04);
}

.banner-item {
  display: flex;
  gap: 0.8rem;
  align-items: flex-start;
}

.banner-icon {
  font-size: 1.5rem;
  line-height: 1;
}

.banner-item strong {
  display: block;
  font-size: 0.9rem;
  color: #14463f;
  margin-bottom: 0.2rem;
}

.banner-item p {
  margin: 0;
  font-size: 0.82rem;
  color: #475569;
  line-height: 1.4;
}

/* ==========================================
   TARJETAS DE CONFIGURACIÓN
   ========================================== */
.config-card {
  background: #ffffff;
  border-radius: 10px;
  border: 1px solid #e2e8f0;
  box-shadow: 0 2px 6px rgba(0, 0, 0, 0.05);
  padding: 1.4rem;
  display: flex;
  flex-direction: column;
  gap: 1.2rem;
}

.card-title-box {
  display: flex;
  align-items: flex-start;
  gap: 0.85rem;
}

.step-num {
  background: #14463f;
  color: #ffffff;
  width: 30px;
  height: 30px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 700;
  font-size: 0.95rem;
  flex-shrink: 0;
}

.card-title-box h2 {
  margin: 0;
  font-size: 1.2rem;
  color: #0f172a;
}

.card-title-box p {
  margin: 0.2rem 0 0;
  font-size: 0.86rem;
  color: #64748b;
}

.residents-header-flex {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
  flex-wrap: wrap;
  gap: 0.75rem;
}

.selection-kpis {
  display: flex;
  gap: 0.5rem;
}

.badge-kpi {
  padding: 0.35rem 0.75rem;
  border-radius: 9999px;
  font-size: 0.82rem;
  font-weight: 600;
}

.kpi-total {
  background: #f1f5f9;
  color: #475569;
}

.kpi-included {
  background: #e8efec;
  color: #14463f;
}

.kpi-excluded {
  background: #fef3c7;
  color: #92400e;
}

/* ==========================================
   CONTROLES DE FECHA
   ========================================== */
.date-mode-toggle {
  display: inline-flex;
  background: #f1f5f9;
  padding: 0.25rem;
  border-radius: 8px;
  width: fit-content;
}

.toggle-btn {
  padding: 0.45rem 1.1rem;
  border-radius: 6px;
  border: none;
  background: transparent;
  font-size: 0.88rem;
  font-weight: 600;
  color: #64748b;
  cursor: pointer;
  transition: all 0.15s;
}

.toggle-btn.active {
  background: #ffffff;
  color: #14463f;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
}

.date-controls-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 1.1rem;
  align-items: end;
}

.field {
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
}

.field label {
  font-size: 0.84rem;
  font-weight: 600;
  color: #334155;
}

.field input[type="date"] {
  padding: 0.55rem 0.75rem;
  border: 1px solid #cbd5e1;
  border-radius: 6px;
  font-size: 0.92rem;
  color: #1e293b;
  background: #ffffff;
  outline: none;
  transition: border-color 0.2s;
}

.field input[type="date"]:focus {
  border-color: #14463f;
}

.field input[type="date"].input-error {
  border-color: #dc2626 !important;
  background-color: #fef2f2 !important;
}

.field-error-msg {
  font-size: 0.8rem;
  color: #dc2626;
  font-weight: 600;
  line-height: 1.35;
  margin-top: 0.2rem;
}

.shortcuts-box {
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
}

.shortcuts-box label {
  font-size: 0.8rem;
  font-weight: 600;
  color: #64748b;
}

.shortcuts-buttons {
  display: flex;
  flex-wrap: wrap;
  gap: 0.4rem;
}

.btn-chip {
  padding: 0.4rem 0.75rem;
  background: #e8efec;
  border: 1px solid #c7ded5;
  color: #14463f;
  border-radius: 6px;
  font-size: 0.8rem;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.15s;
}

.btn-chip:hover {
  background: #14463f;
  color: #ffffff;
}

.cutoff-notice {
  font-size: 0.82rem;
  color: #475569;
  background: #f8fafc;
  padding: 0.55rem 0.85rem;
  border-radius: 6px;
  border: 1px dashed #cbd5e1;
}

/* ==========================================
   TOOLBAR Y TABLA DE RESIDENTES
   ========================================== */
.residents-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.75rem;
  padding: 0.25rem 0;
}

.search-wrapper {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.65rem;
  flex: 1;
}

.search-box {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  background: #f8fafc;
  border: 1px solid #cbd5e1;
  border-radius: 6px;
  padding: 0.5rem 0.75rem;
  min-width: 280px;
  max-width: 360px;
  width: 100%;
}

.btn-clear-search {
  background: transparent;
  border: none;
  color: #64748b;
  font-size: 1.15rem;
  line-height: 1;
  cursor: pointer;
  padding: 0 0.2rem;
}

.btn-clear-search:hover {
  color: #0f172a;
}

.search-count {
  font-size: 0.82rem;
  color: #64748b;
  font-weight: 500;
}

.search-box svg {
  color: #64748b;
  flex-shrink: 0;
}

.search-box input {
  border: none;
  background: transparent;
  outline: none;
  font-size: 0.9rem;
  width: 100%;
  color: #1e293b;
}

.bulk-actions {
  display: flex;
  align-items: center;
  gap: 0.6rem;
}

.btn-text-action {
  background: transparent;
  border: none;
  color: #14463f;
  font-size: 0.85rem;
  font-weight: 600;
  cursor: pointer;
  text-decoration: underline;
  padding: 0.2rem;
}

.btn-text-action:hover {
  color: #0f3530;
}

.separator {
  color: #cbd5e1;
}

.table-container {
  overflow-x: auto;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  max-height: 420px;
}

.residents-table {
  width: 100%;
  border-collapse: collapse;
  text-align: left;
  font-size: 0.9rem;
}

.residents-table th,
.residents-table td {
  padding: 0.75rem 1rem;
  border-bottom: 1px solid #f1f5f9;
  vertical-align: middle;
}

.residents-table th {
  background: #f8fafc;
  color: #475569;
  font-weight: 600;
  font-size: 0.82rem;
  text-transform: uppercase;
  letter-spacing: 0.03em;
  position: sticky;
  top: 0;
  z-index: 1;
}

.th-checkbox,
.td-checkbox {
  width: 48px;
  text-align: center;
}

.residents-table tbody tr {
  cursor: pointer;
  transition: background-color 0.15s;
}

.residents-table tbody tr:hover {
  background-color: #f8fafc;
}

.row-excluded {
  background-color: #fefce8;
  opacity: 0.75;
}

.res-name {
  color: #0f172a;
}

.menu-badge {
  display: inline-block;
  padding: 0.2rem 0.6rem;
  border-radius: 9999px;
  font-size: 0.78rem;
  font-weight: 600;
}

.badge-general {
  background: #f1f5f9;
  color: #475569;
}

.badge-vegetariano {
  background: #dcfce7;
  color: #15803d;
}

.badge-celiaco {
  background: #ffedd5;
  color: #c2410c;
}

.status-pill {
  display: inline-block;
  padding: 0.2rem 0.6rem;
  border-radius: 6px;
  font-size: 0.78rem;
  font-weight: 600;
}

.pill-included {
  background: #e8efec;
  color: #14463f;
}

.pill-excluded {
  background: #fee2e2;
  color: #b91c1c;
}

.generation-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-top: 1rem;
  border-top: 1px solid #e2e8f0;
  flex-wrap: wrap;
  gap: 1rem;
}

.summary-text {
  font-size: 0.92rem;
  color: #475569;
}

.summary-text strong {
  color: #0f172a;
}

.btn-generate {
  background: #14463f;
  color: #ffffff;
  padding: 0.75rem 1.6rem;
  border-radius: 8px;
  font-weight: 700;
  font-size: 0.95rem;
  border: none;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  gap: 0.6rem;
  transition: all 0.2s ease;
  box-shadow: 0 3px 6px rgba(20, 70, 63, 0.2);
}

.btn-generate:hover:not(:disabled) {
  background: #0f3530;
  transform: translateY(-1px);
}

.btn-generate:disabled {
  opacity: 0.5;
  cursor: not-allowed;
  transform: none;
}

/* ==========================================
   TARJETA DE RESULTADO DE ÉXITO
   ========================================== */
.result-card {
  background: #ffffff;
  border-radius: 12px;
  border: 1px solid #bbf7d0;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.06);
  padding: 1.8rem;
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
}

.result-card--warning {
  border-color: #fde68a;
}

.result-header {
  display: flex;
  align-items: center;
  gap: 1rem;
}

.result-icon-box {
  width: 48px;
  height: 48px;
  border-radius: 50%;
  background: #dcfce7;
  color: #166534;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.6rem;
  font-weight: 700;
  flex-shrink: 0;
}

.result-icon-box--warning {
  background: #fef3c7;
  color: #b45309;
}

.result-header h2 {
  margin: 0;
  color: #14463f;
  font-size: 1.4rem;
}

.result-header p {
  margin: 0.2rem 0 0;
  color: #64748b;
  font-size: 0.92rem;
}

.kpi-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 1rem;
}

.kpi-card {
  background: #f8fafc;
  padding: 1.1rem;
  border-radius: 10px;
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
  border-left: 4px solid #cbd5e1;
}

.kpi-success {
  border-left-color: #10b981;
}

.kpi-warning {
  border-left-color: #f59e0b;
}

.kpi-label {
  font-size: 0.8rem;
  color: #64748b;
  font-weight: 600;
  text-transform: uppercase;
}

.kpi-value {
  font-size: 1.8rem;
  color: #0f172a;
}

.omitidos-section {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

.omitidos-section h3 {
  margin: 0;
  font-size: 1rem;
  color: #334155;
}

.omitidos-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.88rem;
}

.omitidos-table th,
.omitidos-table td {
  padding: 0.65rem 0.9rem;
  border-bottom: 1px solid #e2e8f0;
}

.omitidos-table th {
  background: #f8fafc;
  color: #475569;
  font-size: 0.8rem;
  font-weight: 600;
  text-transform: uppercase;
}

.omision-motivo {
  font-size: 0.82rem;
  color: #b45309;
}

.motivo-excluido {
  color: #64748b;
  font-style: italic;
}

.result-actions {
  display: flex;
  gap: 0.75rem;
  flex-wrap: wrap;
  padding-top: 0.5rem;
}

.btn-primary,
.btn-secondary {
  padding: 0.65rem 1.3rem;
  border-radius: 8px;
  font-weight: 600;
  font-size: 0.92rem;
  cursor: pointer;
  border: none;
  transition: all 0.15s;
}

.btn-primary {
  background: #14463f;
  color: #ffffff;
}

.btn-primary:hover {
  background: #0f3530;
}

.btn-secondary {
  background: #e8efec;
  color: #14463f;
}

.btn-secondary:hover {
  background: #d4e5e0;
}

/* ==========================================
   ESTADOS VACÍO / CARGA
   ========================================== */
.state-box {
  background: #ffffff;
  padding: 2.5rem 1.5rem;
  text-align: center;
  border-radius: 8px;
  color: #64748b;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 0.7rem;
}

.spinner {
  width: 30px;
  height: 30px;
  border: 3px solid #e2e8f0;
  border-top-color: #14463f;
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

.empty-icon {
  font-size: 2.4rem;
}

/* ==========================================
   MODAL DE CONFIRMACIÓN
   ========================================== */
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(15, 23, 42, 0.5);
  backdrop-filter: blur(2px);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 1rem;
  z-index: 1000;
  animation: fadeIn 0.2s ease-out;
}

@keyframes fadeIn {
  from { opacity: 0; }
  to { opacity: 1; }
}

.modal-card {
  background: #ffffff;
  border-radius: 12px;
  width: 100%;
  max-width: 480px;
  box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.15);
  overflow: hidden;
  animation: slideUp 0.2s ease-out;
}

@keyframes slideUp {
  from { transform: translateY(15px); opacity: 0; }
  to { transform: translateY(0); opacity: 1; }
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 1.15rem 1.4rem;
  border-bottom: 1px solid #e2e8f0;
}

.modal-header h2 {
  margin: 0;
  color: #14463f;
  font-size: 1.25rem;
  font-weight: 700;
}

.btn-modal-close {
  background: transparent;
  border: none;
  font-size: 1.4rem;
  color: #94a3b8;
  cursor: pointer;
  line-height: 1;
}

.modal-body {
  padding: 1.25rem 1.4rem;
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.confirm-lead {
  margin: 0;
  font-size: 0.94rem;
  color: #1e293b;
}

.confirm-summary-box {
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  padding: 0.85rem 1rem;
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.summary-row {
  display: flex;
  justify-content: space-between;
  font-size: 0.88rem;
}

.summary-row .label {
  color: #64748b;
}

.text-success {
  color: #166534;
}

.text-warning {
  color: #b45309;
}

.confirm-notice {
  margin: 0;
  font-size: 0.82rem;
  color: #475569;
  background: #e8efec;
  padding: 0.55rem 0.8rem;
  border-radius: 6px;
  line-height: 1.4;
}

.modal-footer {
  display: flex;
  justify-content: flex-end;
  gap: 0.75rem;
  padding: 1rem 1.4rem;
  background: #f8fafc;
  border-top: 1px solid #e2e8f0;
}

.btn-cancel {
  padding: 0.55rem 1rem;
  background: #ffffff;
  border: 1px solid #cbd5e1;
  color: #475569;
  border-radius: 6px;
  font-weight: 600;
  font-size: 0.88rem;
  cursor: pointer;
}

.btn-confirm-action {
  padding: 0.55rem 1.3rem;
  background: #14463f;
  border: none;
  color: #ffffff;
  border-radius: 6px;
  font-weight: 600;
  font-size: 0.88rem;
  cursor: pointer;
}

.btn-confirm-action:hover:not(:disabled) {
  background: #0f3530;
}

.btn-cancel:disabled,
.btn-confirm-action:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

/* ==========================================
   RESPONSIVE DESIGN (< 767px, 768px-1024px)
   ========================================== */
@media (min-width: 768px) and (max-width: 1024px) {
  .info-banner {
    grid-template-columns: repeat(2, 1fr);
  }

  .date-controls-grid {
    grid-template-columns: 1fr;
  }

  .residents-table-wrapper,
  .omitted-table-wrapper {
    overflow-x: auto;
  }
}

@media (max-width: 767px) {
  .page-header {
    flex-direction: column;
    align-items: stretch;
  }

  .info-banner {
    grid-template-columns: 1fr;
  }

  .date-controls-grid {
    grid-template-columns: 1fr;
  }

  .residents-header-flex {
    flex-direction: column;
    align-items: flex-start;
  }

  .residents-toolbar {
    flex-direction: column;
    align-items: stretch;
  }

  .search-box {
    max-width: none;
  }

  .generation-footer {
    flex-direction: column;
    align-items: stretch;
    text-align: center;
  }

  .btn-generate {
    justify-content: center;
    width: 100%;
  }

  .result-actions {
    flex-direction: column;
  }

  .result-actions button {
    width: 100%;
  }
}
</style>
