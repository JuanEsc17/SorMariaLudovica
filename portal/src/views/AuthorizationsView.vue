<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { storeToRefs } from 'pinia'
import { useAuthorizationsStore } from '@/stores/authorizations'
import { useAuthStore } from '@/stores/auth'

const authStore = useAuthStore()
const authzStore = useAuthorizationsStore()

const {
  pedidos,
  total,
  page,
  pages,
  fechasConPedidos,
  pedidoSeleccionado,
  decisiones,
  sectoresActivos,
  tiposMenu,
  cargandoPedidos,
  cargandoDetalle,
  guardando,
  rechazando,
  exportandoCsv,
  errorMsg,
  exitoMsg,
  vistaModo,
  fechaSeleccionada,
  filtros,
  rangoActual,
  kpisDetalle,
} = storeToRefs(authzStore)

// Estado local de la vista
const modalDetalleAbierto = ref(false)
const modalRechazoAbierto = ref(false)
const pedidoParaRechazar = ref(null)
const motivoRechazoTexto = ref('')
const errorRechazo = ref('')
const busquedaComensal = ref('')
const filtroCondicionModal = ref('')

function getHoyISO() {
  const hoy = new Date()
  const anio = hoy.getFullYear()
  const mes = String(hoy.getMonth() + 1).padStart(2, '0')
  const dia = String(hoy.getDate()).padStart(2, '0')
  return `${anio}-${mes}-${dia}`
}

const hoyISO = getHoyISO()

function esPeriodoAnterior(ped) {
  if (!ped?.fecha_hasta) return false
  return ped.fecha_hasta < hoyISO
}

function esPedidoSoloLectura(ped) {
  if (!ped) return false
  return esPeriodoAnterior(ped) || ped.estado === 'rechazado'
}

// ==========================================
// FORMATEADORES DE FECHA
// ==========================================
function formatearFechaVisual(isoStr) {
  if (!isoStr) return ''
  const partes = isoStr.split('-')
  if (partes.length === 3) {
    return `${partes[2]}/${partes[1]}/${partes[0]}`
  }
  return isoStr
}

function formatearFechaTextoLargo(isoStr) {
  if (!isoStr) return ''
  const partes = isoStr.split('-').map(Number)
  const d = new Date(partes[0], partes[1] - 1, partes[2])
  return d.toLocaleDateString('es-AR', {
    weekday: 'long',
    year: 'numeric',
    month: 'long',
    day: 'numeric',
  })
}

function formatearRangoSemana(desdeIso, hastaIso) {
  return `Semana del ${formatearFechaVisual(desdeIso)} al ${formatearFechaVisual(hastaIso)}`
}

// Helpers de serialización y compatibilidad
function getSectorNombre(ped) {
  if (!ped) return 'Sector'
  if (typeof ped.sector === 'string' && ped.sector.trim()) return ped.sector
  if (ped.sector?.nombre) return ped.sector.nombre
  if (ped.sector_nombre) return ped.sector_nombre
  return 'Residentes'
}

function getCreadoPor(ped) {
  if (!ped) return '—'
  if (typeof ped.creado_por === 'string' && ped.creado_por.trim()) return ped.creado_por
  if (ped.creador?.nombre) return `${ped.creador.apellido || ''}, ${ped.creador.nombre}`.trim()
  if (ped.creador_nombre) return ped.creador_nombre
  return 'Jefe de Servicio'
}

function getTotalesList(ped) {
  if (!ped) return []
  if (Array.isArray(ped.totales_pedidos) && ped.totales_pedidos.length > 0) {
    return ped.totales_pedidos
  }
  if (Array.isArray(ped.totales) && ped.totales.length > 0) {
    return ped.totales
  }
  if (Array.isArray(ped.pedidos) && ped.pedidos.length > 0) {
    return ped.pedidos
  }
  return []
}

function getCantidadAutorizadaItem(ped, item) {
  if (!ped || !Array.isArray(ped.totales_autorizados)) return 0
  const encontrado = ped.totales_autorizados.find(
    (a) => a.tipo_comida === item.tipo_comida && a.tipo_menu_id === item.tipo_menu_id
  )
  return encontrado ? encontrado.cantidad : 0
}

function formatNombreComensal(det) {
  if (!det) return 'Comensal'
  if (det.apellido && det.nombre) return `${det.apellido}, ${det.nombre}`
  if (det.personal_nombre) return det.personal_nombre
  if (det.apellido) return det.apellido
  if (det.nombre) return det.nombre
  if (det.persona?.nombre) return `${det.persona.apellido || ''}, ${det.persona.nombre}`.trim()
  return `Comensal #${det.personal_id || det.id || ''}`
}

function getMenuBadgeClass(menu) {
  switch (menu?.toLowerCase()) {
    case 'vegetariano':
      return 'badge-menu-veg'
    case 'celiaco':
    case 'celíaco':
      return 'badge-menu-cel'
    default:
      return 'badge-menu-gen'
  }
}

function getEstadoBadgeClass(estado) {
  switch (estado?.toLowerCase()) {
    case 'autorizado':
      return 'badge-est-autorizado'
    case 'rechazado':
      return 'badge-est-rechazado'
    default:
      return 'badge-est-pendiente'
  }
}

function getEstadoLabel(estado) {
  switch (estado?.toLowerCase()) {
    case 'autorizado':
      return 'Autorizado'
    case 'rechazado':
      return 'Rechazado'
    default:
      return 'Pendiente'
  }
}

// ==========================================
// DÍAS DE LA SEMANA PARA LA TIRA / CALENDARIO
// ==========================================
const diasTiraSemanal = computed(() => {
  const partes = fechaSeleccionada.value.split('-').map(Number)
  const base = new Date(partes[0], partes[1] - 1, partes[2])
  const dayOfWeek = base.getDay() // 0=Dom, 1=Lun
  const diffToMonday = dayOfWeek === 0 ? -6 : 1 - dayOfWeek

  const lunes = new Date(base)
  lunes.setDate(base.getDate() + diffToMonday)

  const dias = []
  const hoyStr = new Date().toISOString().slice(0, 10)

  for (let i = 0; i < 7; i++) {
    const d = new Date(lunes)
    d.setDate(lunes.getDate() + i)
    const anio = d.getFullYear()
    const mes = String(d.getMonth() + 1).padStart(2, '0')
    const dia = String(d.getDate()).padStart(2, '0')
    const iso = `${anio}-${mes}-${dia}`

    const nombresDias = ['Dom', 'Lun', 'Mar', 'Mié', 'Jue', 'Vie', 'Sáb']
    const infoFecha = fechasConPedidos.value[iso] || null

    dias.push({
      iso,
      numero: d.getDate(),
      nombreDia: nombresDias[d.getDay()],
      esHoy: iso === hoyStr,
      esSeleccionada: iso === fechaSeleccionada.value,
      info: infoFecha,
      tienePendientes: infoFecha && infoFecha.pendientes > 0,
      tieneAutorizados: infoFecha && infoFecha.autorizados > 0,
      tieneRechazados: infoFecha && infoFecha.rechazados > 0,
      totalPedidos: infoFecha ? infoFecha.total : 0,
    })
  }

  return dias
})

// ==========================================
// NAVEGACIÓN TEMPORAL (ANTERIOR / SIGUIENTE / HOY)
// ==========================================
function seleccionarFecha(iso) {
  fechaSeleccionada.value = iso
}

function irAHoy() {
  const hoy = new Date()
  const anio = hoy.getFullYear()
  const mes = String(hoy.getMonth() + 1).padStart(2, '0')
  const dia = String(hoy.getDate()).padStart(2, '0')
  fechaSeleccionada.value = `${anio}-${mes}-${dia}`
}

function moverPeriodo(delta) {
  const partes = fechaSeleccionada.value.split('-').map(Number)
  const d = new Date(partes[0], partes[1] - 1, partes[2])
  const paso = vistaModo.value === 'dia' ? 1 : 7
  d.setDate(d.getDate() + delta * paso)

  const anio = d.getFullYear()
  const mes = String(d.getMonth() + 1).padStart(2, '0')
  const dia = String(d.getDate()).padStart(2, '0')
  fechaSeleccionada.value = `${anio}-${mes}-${dia}`
}

// ==========================================
// FILTRADO DE COMENSALES EN EL MODAL DE DETALLE
// ==========================================
const comensalesFiltrados = computed(() => {
  if (!pedidoSeleccionado.value?.detalles) return []

  const term = busquedaComensal.value.toLowerCase().trim()
  const cond = filtroCondicionModal.value

  return pedidoSeleccionado.value.detalles.filter((d) => {
    if (cond && d.condicion !== cond) return false
    if (!term) return true

    const nombreCompleto = `${d.apellido || ''} ${d.nombre || ''}`.toLowerCase()
    const dni = (d.dni || '').toLowerCase()
    return nombreCompleto.includes(term) || dni.includes(term)
  })
})

// ==========================================
// MANEJO DE MODALES
// ==========================================
async function abrirModalAutorizacion(pedido) {
  try {
    busquedaComensal.value = ''
    filtroCondicionModal.value = ''
    pedidoSeleccionado.value = { ...pedido }
    modalDetalleAbierto.value = true
    await authzStore.cargarDetallePedido(pedido.id)
  } catch {
    modalDetalleAbierto.value = false
  }
}

function cerrarModalDetalle() {
  modalDetalleAbierto.value = false
  pedidoSeleccionado.value = null
}

async function confirmarGuardarAutorizacion() {
  try {
    await authzStore.guardarAutorizacion()
    modalDetalleAbierto.value = false
  } catch {
    // El error queda en errorMsg del store
  }
}

function abrirModalRechazo(pedido) {
  pedidoParaRechazar.value = pedido
  motivoRechazoTexto.value = ''
  errorRechazo.value = ''
  modalRechazoAbierto.value = true
}

function cerrarModalRechazo() {
  modalRechazoAbierto.value = false
  pedidoParaRechazar.value = null
  motivoRechazoTexto.value = ''
  errorRechazo.value = ''
}

async function ejecutarRechazo() {
  if (!motivoRechazoTexto.value.trim()) {
    errorRechazo.value = 'Debe indicar obligatoriamente el motivo del rechazo.'
    return
  }

  try {
    await authzStore.rechazarPedido(pedidoParaRechazar.value.id, motivoRechazoTexto.value)
    cerrarModalRechazo()
  } catch (err) {
    errorRechazo.value = err.message || 'Error al procesar el rechazo.'
  }
}

function limpiarFiltros() {
  filtros.value.sector_id = ''
  filtros.value.estado = ''
  filtros.value.tipo_comida = ''
  filtros.value.tipo_menu_id = ''
  authzStore.cargarPedidos(1)
}

// Reactividad ante cambios de fecha o modo
watch([fechaSeleccionada, vistaModo], () => {
  authzStore.cargarPedidos(1)
  authzStore.recargarCalendarioMes()
})

onMounted(async () => {
  await authzStore.cargarCatalogos()
  await authzStore.recargarCalendarioMes()
  await authzStore.cargarPedidos(1)
})
</script>

<template>
  <div class="authz-container">
    <!-- ENCABEZADO DE LA VISTA -->
    <header class="view-header">
      <div class="header-titles">
        <div class="header-badge">Servicio de Alimentación</div>
        <h1>Módulo de Autorizaciones</h1>
        <p class="header-subtitle">
          Revisión nominada, balance de cupos y autorización de pedidos de comidas
        </p>
      </div>

      <div class="header-user-badge" v-if="authStore.user">
        <span class="user-avatar">🩺</span>
        <div class="user-info">
          <span class="user-name">{{ authStore.user.nombre }} {{ authStore.user.apellido }}</span>
          <span class="user-role">{{ authStore.user.rol?.nombre || 'Alimentación' }}</span>
        </div>
      </div>
    </header>

    <!-- ALERTAS DE FEEDBACK -->
    <transition name="fade">
      <div v-if="exitoMsg" class="alert-banner alert-success">
        <span class="alert-icon">✓</span>
        <div class="alert-body">
          <strong>Operación Exitosa</strong>
          <p>{{ exitoMsg }}</p>
        </div>
        <button type="button" class="btn-close-alert" @click="authzStore.limpiarMensajes">✕</button>
      </div>
    </transition>

    <transition name="fade">
      <div v-if="errorMsg" class="alert-banner alert-error">
        <span class="alert-icon">⚠️</span>
        <div class="alert-body">
          <strong>Atención</strong>
          <p>{{ errorMsg }}</p>
        </div>
        <button type="button" class="btn-close-alert" @click="authzStore.limpiarMensajes">✕</button>
      </div>
    </transition>

    <!-- TARJETA 1: CALENDARIO INTERACTIVO Y NAVEGADOR DE PERÍODO -->
    <section class="card calendar-card">
      <div class="calendar-top-bar">
        <!-- Selector de Modo Diaria / Semanal -->
        <div class="view-mode-toggle">
          <button
            type="button"
            class="mode-btn"
            :class="{ active: vistaModo === 'dia' }"
            @click="vistaModo = 'dia'"
          >
            📅 Vista Diaria
          </button>
          <button
            type="button"
            class="mode-btn"
            :class="{ active: vistaModo === 'semana' }"
            @click="vistaModo = 'semana'"
          >
            🗓️ Vista Semanal
          </button>
        </div>

        <!-- Navegación Temporal -->
        <div class="nav-controls">
          <button type="button" class="btn-nav" @click="moverPeriodo(-1)" title="Período anterior">
            ◀
          </button>
          <button type="button" class="btn-today" @click="irAHoy">
            Hoy
          </button>
          <button type="button" class="btn-nav" @click="moverPeriodo(1)" title="Período siguiente">
            ▶
          </button>
        </div>

        <!-- Título del Período Actual -->
        <div class="period-title-box">
          <span class="period-label">Período Seleccionado:</span>
          <h2 class="period-text" v-if="vistaModo === 'dia'">
            {{ formatearFechaTextoLargo(fechaSeleccionada) }}
          </h2>
          <h2 class="period-text" v-else>
            {{ formatearRangoSemana(rangoActual.desde, rangoActual.hasta) }}
          </h2>
        </div>
      </div>

      <!-- Tira de Días de la Semana con Indicadores -->
      <div class="week-strip">
        <div
          v-for="dia in diasTiraSemanal"
          :key="dia.iso"
          class="day-slot"
          :class="{
            'is-selected': dia.esSeleccionada,
            'is-today': dia.esHoy,
            'has-pending': dia.tienePendientes,
            'has-authorized': dia.tieneAutorizados && !dia.tienePendientes,
          }"
          @click="seleccionarFecha(dia.iso)"
        >
          <span class="day-name">{{ dia.nombreDia }}</span>
          <span class="day-number">{{ dia.numero }}</span>

          <!-- Indicador de Pedidos -->
          <div class="day-indicators">
            <span
              v-if="dia.tienePendientes"
              class="badge-dot dot-pending"
              title="Pedidos pendientes"
            >
              {{ dia.info.pendientes }} pend.
            </span>
            <span
              v-else-if="dia.tieneAutorizados"
              class="badge-dot dot-authorized"
              title="Todos autorizados"
            >
              ✓ {{ dia.info.autorizados }} aut.
            </span>
            <span
              v-else-if="dia.tieneRechazados"
              class="badge-dot dot-rejected"
              title="Rechazados"
            >
              ✕ rech.
            </span>
            <span v-else class="badge-dot dot-empty">—</span>
          </div>
        </div>
      </div>
    </section>

    <!-- TARJETA 2: FILTROS DE BÚSQUEDA -->
    <section class="card filters-card">
      <div class="filters-grid">
        <!-- Filtro Sector -->
        <div class="filter-field">
          <label for="filtro-sector">Sector:</label>
          <select
            id="filtro-sector"
            v-model="filtros.sector_id"
            @change="authzStore.cargarPedidos(1)"
          >
            <option value="">Todos los sectores</option>
            <option v-for="sec in sectoresActivos" :key="sec.id" :value="sec.id">
              {{ sec.nombre }}
            </option>
          </select>
        </div>

        <!-- Filtro Estado -->
        <div class="filter-field">
          <label for="filtro-estado">Estado del Pedido:</label>
          <select
            id="filtro-estado"
            v-model="filtros.estado"
            @change="authzStore.cargarPedidos(1)"
          >
            <option value="">Todos los estados</option>
            <option value="confirmado">Pendientes / Confirmados</option>
            <option value="autorizado">Autorizados</option>
            <option value="rechazado">Rechazados</option>
          </select>
        </div>

        <!-- Filtro Comida -->
        <div class="filter-field">
          <label for="filtro-comida">Tipo de Comida:</label>
          <select
            id="filtro-comida"
            v-model="filtros.tipo_comida"
            @change="authzStore.cargarPedidos(1)"
          >
            <option value="">Todas las comidas</option>
            <option value="desayuno">Desayuno</option>
            <option value="almuerzo">Almuerzo</option>
            <option value="merienda">Merienda</option>
            <option value="cena">Cena</option>
          </select>
        </div>

        <!-- Filtro Tipo Menú -->
        <div class="filter-field">
          <label for="filtro-menu">Tipo de Menú:</label>
          <select
            id="filtro-menu"
            v-model="filtros.tipo_menu_id"
            @change="authzStore.cargarPedidos(1)"
          >
            <option value="">Todos los menús</option>
            <option v-for="m in tiposMenu" :key="m.id" :value="m.id">
              {{ m.nombre }}
            </option>
          </select>
        </div>

        <!-- Botón Limpiar -->
        <div class="filter-field-actions">
          <button type="button" class="btn-clear-filters" @click="limpiarFiltros">
            Limpiar Filtros
          </button>
        </div>
      </div>
    </section>

    <!-- LISTADO DE PEDIDOS -->
    <section class="card orders-card">
      <div class="orders-header">
        <div>
          <h2>Pedidos de Comida Registrados</h2>
          <p class="orders-count-text">
            Mostrando {{ pedidos.length }} de {{ total }} pedidos para el período
          </p>
        </div>

        <div class="orders-header-actions">
          <button
            type="button"
            class="btn-export-csv"
            :disabled="exportandoCsv || cargandoPedidos"
            @click="authzStore.exportarPersonasCSV"
            title="Descargar CSV con detalle nominado de personas autorizadas del período"
          >
            ⬇ CSV Personas
          </button>
          <button
            type="button"
            class="btn-export-csv"
            :disabled="exportandoCsv || cargandoPedidos"
            @click="authzStore.exportarTotalesCSV"
            title="Descargar CSV con totales pedidos y autorizados por sector"
          >
            ⬇ CSV Totales
          </button>
          <button
            type="button"
            class="btn-refresh"
            @click="authzStore.cargarPedidos(page)"
            title="Recargar pedidos"
          >
            🔄 Actualizar
          </button>
        </div>
      </div>

      <!-- ESTADO: CARGANDO -->
      <div v-if="cargandoPedidos" class="state-box">
        <div class="spinner"></div>
        <p>Cargando pedidos de comida...</p>
      </div>

      <!-- ESTADO: VACÍO -->
      <div v-else-if="pedidos.length === 0" class="state-box">
        <span class="empty-icon">🍽️</span>
        <h3>No se encontraron pedidos de comida</h3>
        <p>
          No hay solicitudes registradas para el período
          <strong>
            {{ vistaModo === 'dia' ? formatearFechaVisual(fechaSeleccionada) : `${formatearFechaVisual(rangoActual.desde)} al ${formatearFechaVisual(rangoActual.hasta)}` }}
          </strong>
          o con los filtros aplicados.
        </p>
      </div>

      <!-- TABLA DE PEDIDOS -->
      <div v-else class="orders-table-wrapper">
        <table class="orders-table">
          <thead>
            <tr>
              <th>ID</th>
              <th>Sector</th>
              <th>Cargado Por</th>
              <th>Período</th>
              <th>Periodicidad</th>
              <th>Estado</th>
              <th>Totales (Ped. / Aut.)</th>
              <th class="th-actions">Acciones</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="ped in pedidos" :key="ped.id">
              <td class="cell-id">#{{ ped.id }}</td>
              <td class="cell-sector">
                <strong>{{ getSectorNombre(ped) }}</strong>
              </td>
              <td>
                {{ getCreadoPor(ped) }}
              </td>
              <td class="cell-dates">
                <span v-if="ped.fecha_desde === ped.fecha_hasta">
                  {{ formatearFechaVisual(ped.fecha_desde) }}
                </span>
                <span v-else>
                  {{ formatearFechaVisual(ped.fecha_desde) }} a {{ formatearFechaVisual(ped.fecha_hasta) }}
                </span>
              </td>
              <td>
                <span class="badge-periodicidad">{{ ped.periodicidad }}</span>
              </td>
              <td>
                <span class="badge-status" :class="getEstadoBadgeClass(ped.estado)">
                  {{ getEstadoLabel(ped.estado) }}
                </span>
              </td>
              <td class="cell-totales">
                <div v-if="getTotalesList(ped).length > 0" class="totales-list">
                  <span
                    v-for="(item, idx) in getTotalesList(ped)"
                    :key="idx"
                    class="totales-chip"
                  >
                    <strong>{{ item.tipo_comida }}</strong>
                    <span v-if="item.tipo_menu"> ({{ item.tipo_menu }})</span>:
                    {{ item.cantidad || item.total }} ped.
                    <template v-if="ped.estado === 'autorizado'">
                      / <strong>{{ getCantidadAutorizadaItem(ped, item) }} aut.</strong>
                    </template>
                  </span>
                </div>
                <span v-else class="empty-text">—</span>
              </td>
              <td class="cell-actions">
                <!-- Botón de Revisión / Autorización / Solo Lectura -->
                <button
                  type="button"
                  class="btn-action-primary"
                  :class="{ 'btn-action-correct': ped.estado === 'autorizado' && !esPeriodoAnterior(ped) }"
                  @click="abrirModalAutorizacion(ped)"
                >
                  <span v-if="esPedidoSoloLectura(ped)">👁️ Ver Detalle</span>
                  <span v-else-if="ped.estado === 'confirmado'">✓ Revisar y Autorizar</span>
                  <span v-else-if="ped.estado === 'autorizado'">✎ Corregir</span>
                  <span v-else>👁️ Ver Detalle</span>
                </button>

                <!-- Botón de Rechazo (solo si está confirmado/pendiente y no es período anterior) -->
                <button
                  v-if="ped.estado === 'confirmado' && !esPeriodoAnterior(ped)"
                  type="button"
                  class="btn-action-danger"
                  @click="abrirModalRechazo(ped)"
                  title="Rechazar pedido completo"
                >
                  ✕ Rechazar
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <!-- PAGINACIÓN -->
      <div v-if="pages > 1" class="pagination-bar">
        <button
          type="button"
          class="page-nav-btn"
          :disabled="page <= 1"
          @click="authzStore.cargarPedidos(page - 1)"
        >
          Anterior
        </button>

        <span class="page-info">
          Página <strong>{{ page }}</strong> de <strong>{{ pages }}</strong>
        </span>

        <button
          type="button"
          class="page-nav-btn"
          :disabled="page >= pages"
          @click="authzStore.cargarPedidos(page + 1)"
        >
          Siguiente
        </button>
      </div>
    </section>

    <!-- ============================================================== -->
    <!-- MODAL 1: AUTORIZACIÓN NOMINADA DE PEDIDO (DETALLE COMENSAL POR COMENSAL) -->
    <!-- ============================================================== -->
    <div v-if="modalDetalleAbierto" class="modal-backdrop">
      <div class="modal-dialog modal-dialog-lg">
        <div class="modal-header">
          <div class="modal-title-box">
            <span class="modal-badge-id">#{{ pedidoSeleccionado?.id }}</span>
            <div>
              <h3>Autorización de Pedido: {{ getSectorNombre(pedidoSeleccionado) }}</h3>
              <p class="modal-subtitle">
                Cargado por: {{ getCreadoPor(pedidoSeleccionado) }}
                • Período: {{ formatearFechaVisual(pedidoSeleccionado?.fecha_desde) }}
                al {{ formatearFechaVisual(pedidoSeleccionado?.fecha_hasta) }}
              </p>
            </div>
          </div>
          <button type="button" class="btn-modal-close" @click="cerrarModalDetalle">✕</button>
        </div>

        <div class="modal-body">
          <!-- ALERTA DE ERROR DENTRO DEL MODAL -->
          <div v-if="errorMsg" class="alert-banner alert-error" style="margin-bottom: 1rem;">
            <span class="alert-icon">⚠️</span>
            <div class="alert-body">
              <strong>No se pudo guardar</strong>
              <p>{{ errorMsg }}</p>
            </div>
            <button type="button" class="btn-close-alert" @click="authzStore.limpiarMensajes">✕</button>
          </div>

          <!-- ESTADO DE CARGA DETALLE -->
          <div v-if="cargandoDetalle" class="state-box">
            <div class="spinner"></div>
            <p>Cargando detalle nominado de viandas...</p>
          </div>

          <template v-else-if="pedidoSeleccionado">
            <!-- BANNER DE MODO SOLO LECTURA / RECHAZADO -->
            <div v-if="esPeriodoAnterior(pedidoSeleccionado)" class="alert-banner alert-readonly" style="margin-bottom: 1rem;">
              <span class="alert-icon">🔒</span>
              <div class="alert-body">
                <strong>Período anterior — Solo lectura</strong>
                <p>No se pueden autorizar, corregir ni rechazar pedidos de días previos a la fecha actual.</p>
              </div>
            </div>
            <div v-else-if="pedidoSeleccionado.estado === 'rechazado'" class="alert-banner alert-error" style="margin-bottom: 1rem;">
              <span class="alert-icon">✕</span>
              <div class="alert-body">
                <strong>Pedido Rechazado</strong>
                <p>Motivo: {{ pedidoSeleccionado.motivo_rechazo || 'Sin motivo registrado.' }}</p>
              </div>
            </div>
            <div
              v-else-if="pedidoSeleccionado.estado === 'autorizado' && getSectorNombre(pedidoSeleccionado).toLowerCase() === 'residentes'"
              class="alert-banner alert-info-residentes"
              style="margin-bottom: 1rem;"
            >
              <span class="alert-icon">🩺</span>
              <div class="alert-body">
                <strong>Pedido de Almuerzos de Residentes (Preautorizado)</strong>
                <p>Este pedido se generó automáticamente autorizado. Podés desautorizar o rehabilitar comensales individuales mientras no se hayan entregado sus comidas.</p>
              </div>
            </div>

            <!-- KPIS DE AUTORIZACIÓN -->
            <div class="auth-kpis-bar">
              <div class="kpi-card">
                <span class="kpi-label">Total Viandas</span>
                <span class="kpi-value">{{ kpisDetalle.total }}</span>
              </div>
              <div class="kpi-card kpi-card-regular">
                <span class="kpi-label">Regulares (En Cupo)</span>
                <span class="kpi-value">{{ kpisDetalle.regulares }}</span>
              </div>
              <div class="kpi-card kpi-card-exception">
                <span class="kpi-label">Excepciones (+Cupo)</span>
                <span class="kpi-value">{{ kpisDetalle.excepciones }}</span>
              </div>
              <div class="kpi-card kpi-card-approved">
                <span class="kpi-label">A Autorizar</span>
                <span class="kpi-value">✓ {{ kpisDetalle.autorizados }}</span>
              </div>
              <div class="kpi-card kpi-card-denied">
                <span class="kpi-label">No Autorizadas</span>
                <span class="kpi-value">✕ {{ kpisDetalle.desautorizados }}</span>
              </div>
            </div>

            <!-- BARRA DE ACCIONES MASIVAS Y BÚSQUEDA -->
            <div class="modal-actions-bar">
              <div class="modal-filters-left">
                <div class="search-mini">
                  <input
                    type="text"
                    v-model="busquedaComensal"
                    placeholder="Buscar comensal por nombre o DNI..."
                  />
                </div>
                <select v-model="filtroCondicionModal" class="select-condicion-modal" aria-label="Filtrar por condición">
                  <option value="">Todas las condiciones</option>
                  <option value="regular">Solo Regulares</option>
                  <option value="excepcion">Solo Excepciones</option>
                </select>
              </div>

              <div v-if="!esPedidoSoloLectura(pedidoSeleccionado)" class="bulk-buttons">
                <button
                  type="button"
                  class="btn-bulk btn-bulk-all"
                  @click="authzStore.autorizarTodos"
                  title="Autorizar todas las comidas del pedido"
                >
                  ✓ Todos
                </button>
                <button
                  type="button"
                  class="btn-bulk btn-bulk-regulars"
                  @click="authzStore.autorizarSoloRegulares"
                  title="Autorizar solo comensales regulares (dentro de cupo)"
                >
                  ⚡ Solo Regulares
                </button>
                <button
                  type="button"
                  class="btn-bulk btn-bulk-none"
                  @click="authzStore.desmarcarTodos"
                  title="Desmarcar todas"
                >
                  ✕ Desmarcar todos
                </button>
              </div>
            </div>

            <!-- TABLA NOMINADA DE VIANDAS -->
            <div class="detail-table-wrapper">
              <table class="detail-table">
                <thead>
                  <tr>
                    <th class="th-auth">Autorizar</th>
                    <th>Comensal (Personal)</th>
                    <th>Fecha</th>
                    <th>Comida</th>
                    <th>Tipo de Menú</th>
                    <th>Condición</th>
                    <th>Estado</th>
                  </tr>
                </thead>
                <tbody>
                  <tr
                    v-for="det in comensalesFiltrados"
                    :key="det.id"
                    :class="{ 'row-denied': !decisiones[det.id], 'row-delivered': det.entregada }"
                  >
                    <!-- Switch / Botón Toggle de Autorización -->
                    <td class="cell-switch">
                      <button
                        type="button"
                        role="switch"
                        :aria-checked="!!decisiones[det.id]"
                        class="switch-btn"
                        :class="{ 'is-active': !!decisiones[det.id] }"
                        :disabled="det.entregada || esPedidoSoloLectura(pedidoSeleccionado)"
                        @click="authzStore.toggleDecision(det.id)"
                        :title="det.entregada ? 'No se puede modificar: vianda ya entregada' : (esPedidoSoloLectura(pedidoSeleccionado) ? 'Modo solo lectura' : (decisiones[det.id] ? 'Clic para desmarcar' : 'Clic para autorizar'))"
                      >
                        <span class="switch-handle"></span>
                      </button>
                    </td>

                    <!-- Nombre del Personal -->
                    <td class="cell-name">
                      <strong>{{ formatNombreComensal(det) }}</strong>
                      <span v-if="det.dni" class="dni-text"> (DNI: {{ det.dni }})</span>
                      <span v-if="det.tipo_personal" class="tipo-personal-tag">[{{ det.tipo_personal }}]</span>
                      <span v-if="det.entregada" class="badge-delivered-tag">🍽️ Ya entregada</span>
                    </td>

                    <!-- Fecha -->
                    <td>{{ formatearFechaVisual(det.fecha) }}</td>

                    <!-- Tipo Comida -->
                    <td class="capitalize">{{ det.tipo_comida }}</td>

                    <!-- Tipo Menú -->
                    <td>
                      <span class="badge-menu" :class="getMenuBadgeClass(det.tipo_menu)">
                        {{ det.tipo_menu || 'General' }}
                      </span>
                    </td>

                    <!-- Condición (Regular vs Excepción) -->
                    <td>
                      <span
                        v-if="det.condicion === 'regular'"
                        class="badge-condicion badge-cond-regular"
                        title="Dentro del cupo asignado al sector"
                      >
                        ✓ Regular
                      </span>
                      <span
                        v-else
                        class="badge-condicion badge-cond-excepcion"
                        title="Excepción: Supera el cupo o solicitado fuera de término"
                      >
                        ⚠️ Excepción
                      </span>
                    </td>

                    <!-- Estado actual -->
                    <td>
                      <span
                        v-if="decisiones[det.id]"
                        class="badge-sub-status badge-sub-aut"
                      >
                        Autorizada
                      </span>
                      <span
                        v-else
                        class="badge-sub-status badge-sub-no"
                      >
                        No autorizada
                      </span>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </template>
        </div>

        <!-- FOOTER MODAL -->
        <div class="modal-footer">
          <button type="button" class="btn-modal-cancel" @click="cerrarModalDetalle">
            {{ esPedidoSoloLectura(pedidoSeleccionado) ? 'Cerrar' : 'Cancelar' }}
          </button>

          <button
            v-if="!esPedidoSoloLectura(pedidoSeleccionado)"
            type="button"
            class="btn-modal-save"
            :disabled="guardando || cargandoDetalle"
            @click="confirmarGuardarAutorizacion"
          >
            <span v-if="guardando" class="spinner-sm"></span>
            <span v-else>{{ pedidoSeleccionado?.estado === 'autorizado' ? 'Guardar Cambios' : 'Guardar Autorización' }}</span>
          </button>
        </div>
      </div>
    </div>

    <!-- ============================================================== -->
    <!-- MODAL 2: RECHAZO DE PEDIDO CON MOTIVO OBLIGATORIO -->
    <!-- ============================================================== -->
    <div v-if="modalRechazoAbierto" class="modal-backdrop">
      <div class="modal-dialog modal-dialog-md">
        <div class="modal-header modal-header-danger">
          <div class="modal-title-box">
            <h3>Rechazar Pedido #{{ pedidoParaRechazar?.id }}</h3>
            <p class="modal-subtitle">
              Sector: {{ getSectorNombre(pedidoParaRechazar) }}
            </p>
          </div>
          <button type="button" class="btn-modal-close" @click="cerrarModalRechazo">✕</button>
        </div>

        <div class="modal-body">
          <div class="warning-callout">
            ⚠️ <strong>Atención:</strong> Esta acción rechazará el pedido completo.
            Todas las solicitudes de comidas no autorizadas quedarán sin efecto y el comedor no podrá entregarlas.
          </div>

          <div class="form-group-reject">
            <label for="motivo-rechazo">
              Motivo del Rechazo <span class="required-star">* (Obligatorio)</span>:
            </label>
            <textarea
              id="motivo-rechazo"
              v-model="motivoRechazoTexto"
              rows="4"
              placeholder="Describí claramente el motivo del rechazo para que el Jefe de Servicio pueda revisarlo..."
              required
            ></textarea>

            <span v-if="errorRechazo" class="error-feedback">
              {{ errorRechazo }}
            </span>
          </div>
        </div>

        <div class="modal-footer">
          <button type="button" class="btn-modal-cancel" @click="cerrarModalRechazo">
            Cancelar
          </button>

          <button
            type="button"
            class="btn-modal-reject-confirm"
            :disabled="rechazando"
            @click="ejecutarRechazo"
          >
            <span v-if="rechazando" class="spinner-sm"></span>
            <span v-else>Confirmar Rechazo</span>
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
/* ==============================================================
   ESTILOS GENERALES Y LAYOUT
   ============================================================== */
.authz-container {
  max-width: 1300px;
  margin: 0 auto;
  padding: 1.5rem;
  color: #1f2937;
  font-family: inherit;
}

/* ENCABEZADO */
.view-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 1.5rem;
  gap: 1rem;
}

.header-badge {
  display: inline-block;
  background-color: #e6f4f1;
  color: #14463f;
  font-size: 0.75rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  padding: 0.25rem 0.6rem;
  border-radius: 9999px;
  margin-bottom: 0.4rem;
}

.header-titles h1 {
  font-size: 1.875rem;
  font-weight: 800;
  color: #14463f;
  margin: 0 0 0.25rem 0;
}

.header-subtitle {
  color: #4b5563;
  margin: 0;
  font-size: 0.95rem;
}

.header-user-badge {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  background-color: #ffffff;
  border: 1px solid #e5e7eb;
  padding: 0.5rem 0.85rem;
  border-radius: 0.5rem;
}

.user-avatar {
  font-size: 1.35rem;
}

.user-info {
  display: flex;
  flex-direction: column;
}

.user-name {
  font-size: 0.875rem;
  font-weight: 700;
  color: #111827;
}

.user-role {
  font-size: 0.75rem;
  color: #14463f;
  font-weight: 600;
}

/* ALERTAS */
.alert-banner {
  display: flex;
  align-items: flex-start;
  gap: 0.75rem;
  padding: 1rem 1.25rem;
  border-radius: 0.5rem;
  margin-bottom: 1.25rem;
}

.alert-success {
  background-color: #ecfdf5;
  border-left: 4px solid #10b981;
  color: #065f46;
}

.alert-error {
  background-color: #fef2f2;
  border-left: 4px solid #ef4444;
  color: #991b1b;
}

.alert-info-residentes {
  background-color: #f0f9ff;
  border-left: 4px solid #0284c7;
  color: #0c4a6e;
}

.alert-icon {
  font-size: 1.25rem;
  font-weight: bold;
}

.alert-body {
  flex: 1;
}

.alert-body strong {
  display: block;
  font-size: 0.9rem;
  margin-bottom: 0.2rem;
}

.alert-body p {
  margin: 0;
  font-size: 0.85rem;
}

.btn-close-alert {
  background: none;
  border: none;
  font-size: 1.1rem;
  color: inherit;
  opacity: 0.6;
  cursor: pointer;
}

.btn-close-alert:hover {
  opacity: 1;
}

/* TARJETAS */
.card {
  background-color: #ffffff;
  border: 1px solid #e5e7eb;
  border-radius: 0.75rem;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05);
  margin-bottom: 1.25rem;
}

/* ==============================================================
   TARJETA 1: CALENDARIO Y NAVEGACIÓN TEMPORAL
   ============================================================== */
.calendar-card {
  padding: 1.25rem;
}

.calendar-top-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 1rem;
  margin-bottom: 1rem;
  padding-bottom: 1rem;
  border-bottom: 1px solid #f3f4f6;
}

.view-mode-toggle {
  display: flex;
  background-color: #f3f4f6;
  padding: 0.25rem;
  border-radius: 0.5rem;
}

.mode-btn {
  background: none;
  border: none;
  padding: 0.4rem 0.9rem;
  font-size: 0.85rem;
  font-weight: 600;
  color: #4b5563;
  border-radius: 0.375rem;
  cursor: pointer;
  transition: all 0.15s ease;
}

.mode-btn.active {
  background-color: #14463f;
  color: #ffffff;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.05);
}

.nav-controls {
  display: flex;
  align-items: center;
  gap: 0.4rem;
}

.btn-nav {
  background-color: #ffffff;
  border: 1px solid #d1d5db;
  color: #374151;
  padding: 0.35rem 0.65rem;
  border-radius: 0.375rem;
  cursor: pointer;
  font-size: 0.85rem;
}

.btn-nav:hover {
  background-color: #f9fafb;
  border-color: #9ca3af;
}

.btn-today {
  background-color: #ffffff;
  border: 1px solid #d1d5db;
  color: #14463f;
  font-weight: 600;
  padding: 0.35rem 0.75rem;
  border-radius: 0.375rem;
  cursor: pointer;
  font-size: 0.85rem;
}

.btn-today:hover {
  background-color: #e6f4f1;
  border-color: #14463f;
}

.period-title-box {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
}

.period-label {
  font-size: 0.75rem;
  color: #6b7280;
  text-transform: uppercase;
  font-weight: 600;
}

.period-text {
  margin: 0;
  font-size: 1.15rem;
  font-weight: 700;
  color: #14463f;
  text-transform: capitalize;
}

/* TIRA DE DÍAS */
.week-strip {
  display: grid;
  grid-template-columns: repeat(7, 1fr);
  gap: 0.5rem;
}

.day-slot {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 0.65rem 0.4rem;
  border: 1px solid #e5e7eb;
  border-radius: 0.5rem;
  background-color: #fafafa;
  cursor: pointer;
  transition: all 0.15s ease;
  user-select: none;
}

.day-slot:hover {
  border-color: #14463f;
  background-color: #f0fdf4;
}

.day-slot.is-selected {
  background-color: #e6f4f1;
  border-color: #14463f;
  border-width: 2px;
  box-shadow: 0 2px 4px rgba(20, 70, 63, 0.1);
}

.day-slot.is-today .day-number {
  color: #14463f;
  font-weight: 800;
}

.day-name {
  font-size: 0.75rem;
  color: #6b7280;
  font-weight: 600;
  text-transform: uppercase;
}

.day-number {
  font-size: 1.25rem;
  font-weight: 700;
  color: #111827;
  margin: 0.1rem 0 0.35rem 0;
}

.day-indicators {
  width: 100%;
  display: flex;
  justify-content: center;
}

.badge-dot {
  font-size: 0.68rem;
  font-weight: 700;
  padding: 0.15rem 0.4rem;
  border-radius: 9999px;
  text-align: center;
  white-space: nowrap;
}

.dot-pending {
  background-color: #fef3c7;
  color: #b45309;
}

.dot-authorized {
  background-color: #d1fae5;
  color: #065f46;
}

.dot-rejected {
  background-color: #fee2e2;
  color: #b91c1c;
}

.dot-empty {
  color: #9ca3af;
  font-weight: normal;
}

/* ==============================================================
   TARJETA 2: FILTROS
   ============================================================== */
.filters-card {
  padding: 1rem 1.25rem;
}

.filters-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 1rem;
  align-items: flex-end;
}

.filter-field {
  display: flex;
  flex-direction: column;
  gap: 0.3rem;
}

.filter-field label {
  font-size: 0.8rem;
  font-weight: 600;
  color: #374151;
}

.filter-field select {
  padding: 0.5rem 0.75rem;
  border: 1px solid #d1d5db;
  border-radius: 0.375rem;
  font-size: 0.875rem;
  color: #1f2937;
  background-color: #ffffff;
}

.filter-field select:focus {
  outline: none;
  border-color: #14463f;
  box-shadow: 0 0 0 2px rgba(20, 70, 63, 0.15);
}

.filter-field-actions {
  display: flex;
  align-items: flex-end;
}

.btn-clear-filters {
  background: none;
  border: 1px solid #d1d5db;
  color: #4b5563;
  padding: 0.5rem 0.9rem;
  border-radius: 0.375rem;
  font-size: 0.85rem;
  cursor: pointer;
  font-weight: 600;
  width: 100%;
}

.btn-clear-filters:hover {
  background-color: #f3f4f6;
  color: #111827;
}

/* ==============================================================
   TARJETA 3: LISTADO DE PEDIDOS
   ============================================================== */
.orders-card {
  padding: 1.25rem;
}

.orders-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 1rem;
}

.orders-header h2 {
  font-size: 1.25rem;
  font-weight: 700;
  color: #14463f;
  margin: 0;
}

.orders-count-text {
  font-size: 0.85rem;
  color: #6b7280;
  margin: 0.2rem 0 0 0;
}

.btn-refresh {
  background-color: #f3f4f6;
  border: 1px solid #d1d5db;
  padding: 0.4rem 0.75rem;
  border-radius: 0.375rem;
  font-size: 0.85rem;
  font-weight: 600;
  color: #374151;
  cursor: pointer;
}

.btn-refresh:hover {
  background-color: #e5e7eb;
}

/* ESTADOS */
.state-box {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 3rem 1rem;
  color: #6b7280;
  text-align: center;
}

.spinner {
  width: 36px;
  height: 36px;
  border: 3px solid #e5e7eb;
  border-top-color: #14463f;
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
  margin-bottom: 0.75rem;
}

.empty-icon {
  font-size: 2.5rem;
  margin-bottom: 0.5rem;
}

/* TABLA DE PEDIDOS */
.orders-table-wrapper {
  overflow-x: auto;
}

.orders-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.875rem;
}

.orders-table th {
  background-color: #f9fafb;
  color: #4b5563;
  font-weight: 600;
  text-align: left;
  padding: 0.75rem;
  border-bottom: 2px solid #e5e7eb;
}

.orders-table td {
  padding: 0.85rem 0.75rem;
  border-bottom: 1px solid #f3f4f6;
  vertical-align: middle;
}

.cell-id {
  font-weight: 700;
  color: #6b7280;
}

.cell-sector strong {
  color: #111827;
}

.badge-periodicidad {
  background-color: #f3f4f6;
  color: #374151;
  font-size: 0.75rem;
  padding: 0.2rem 0.5rem;
  border-radius: 0.25rem;
  text-transform: capitalize;
}

.badge-status {
  font-size: 0.75rem;
  font-weight: 700;
  padding: 0.25rem 0.6rem;
  border-radius: 9999px;
  display: inline-block;
}

.badge-est-pendiente {
  background-color: #fef3c7;
  color: #b45309;
}

.badge-est-autorizado {
  background-color: #d1fae5;
  color: #065f46;
}

.badge-est-rechazado {
  background-color: #fee2e2;
  color: #991b1b;
}

.cell-totales {
  max-width: 250px;
}

.totales-list {
  display: flex;
  flex-wrap: wrap;
  gap: 0.3rem;
}

.totales-chip {
  background-color: #f3f4f6;
  border: 1px solid #e5e7eb;
  padding: 0.15rem 0.45rem;
  border-radius: 0.25rem;
  font-size: 0.75rem;
  text-transform: capitalize;
}

.cell-actions {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.btn-action-primary {
  background-color: #14463f;
  color: #ffffff;
  border: none;
  padding: 0.45rem 0.8rem;
  border-radius: 0.375rem;
  font-size: 0.8rem;
  font-weight: 600;
  cursor: pointer;
  white-space: nowrap;
  transition: background-color 0.15s ease;
}

.btn-action-primary:hover {
  background-color: #0e302b;
}

.btn-action-correct {
  background-color: #ffffff;
  color: #14463f;
  border: 1px solid #14463f;
}

.btn-action-correct:hover {
  background-color: #e6f4f1;
}

.btn-action-danger {
  background-color: #ffffff;
  color: #b91c1c;
  border: 1px solid #fca5a5;
  padding: 0.45rem 0.7rem;
  border-radius: 0.375rem;
  font-size: 0.8rem;
  font-weight: 600;
  cursor: pointer;
  white-space: nowrap;
}

.btn-action-danger:hover {
  background-color: #fee2e2;
}

/* PAGINACIÓN */
.pagination-bar {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 1rem;
  margin-top: 1.25rem;
  padding-top: 1rem;
  border-top: 1px solid #f3f4f6;
}

.page-nav-btn {
  background-color: #ffffff;
  border: 1px solid #d1d5db;
  padding: 0.4rem 0.85rem;
  border-radius: 0.375rem;
  font-size: 0.85rem;
  cursor: pointer;
}

.page-nav-btn:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

/* ==============================================================
   MODALES
   ============================================================== */
.modal-backdrop {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background-color: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 50;
  padding: 1rem;
}

.modal-dialog {
  background-color: #ffffff;
  border-radius: 0.75rem;
  width: 100%;
  max-height: 90vh;
  display: flex;
  flex-direction: column;
  box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.1);
  overflow: hidden;
}

.modal-dialog-md {
  max-width: 550px;
}

.modal-dialog-lg {
  max-width: 950px;
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 1.25rem 1.5rem;
  border-bottom: 1px solid #e5e7eb;
}

.modal-header-danger {
  background-color: #fef2f2;
  border-bottom-color: #fee2e2;
}

.modal-title-box {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.modal-badge-id {
  background-color: #14463f;
  color: #ffffff;
  font-weight: 700;
  font-size: 0.85rem;
  padding: 0.25rem 0.5rem;
  border-radius: 0.375rem;
}

.modal-header h3 {
  margin: 0;
  font-size: 1.25rem;
  font-weight: 700;
  color: #111827;
}

.modal-subtitle {
  margin: 0.2rem 0 0 0;
  font-size: 0.8rem;
  color: #6b7280;
}

.btn-modal-close {
  background: none;
  border: none;
  font-size: 1.25rem;
  color: #9ca3af;
  cursor: pointer;
}

.btn-modal-close:hover {
  color: #111827;
}

.modal-body {
  padding: 1.25rem 1.5rem;
  overflow-y: auto;
  flex: 1;
}

.modal-footer {
  display: flex;
  justify-content: flex-end;
  gap: 0.75rem;
  padding: 1rem 1.5rem;
  border-top: 1px solid #e5e7eb;
  background-color: #f9fafb;
}

/* KPIS DEL MODAL */
.auth-kpis-bar {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(130px, 1fr));
  gap: 0.5rem;
  margin-bottom: 1rem;
}

.kpi-card {
  background-color: #f9fafb;
  border: 1px solid #e5e7eb;
  padding: 0.5rem 0.75rem;
  border-radius: 0.5rem;
  display: flex;
  flex-direction: column;
}

.kpi-card-regular {
  background-color: #f0fdf4;
  border-color: #bbf7d0;
}

.kpi-card-exception {
  background-color: #fffbeb;
  border-color: #fde68a;
}

.kpi-card-approved {
  background-color: #ecfdf5;
  border-color: #a7f3d0;
}

.kpi-card-denied {
  background-color: #fef2f2;
  border-color: #fecaca;
}

.kpi-label {
  font-size: 0.7rem;
  font-weight: 600;
  color: #6b7280;
  text-transform: uppercase;
}

.kpi-value {
  font-size: 1.15rem;
  font-weight: 800;
  color: #111827;
}

/* BARRA ACCIONES EN MODAL */
.modal-actions-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.75rem;
  margin-bottom: 1rem;
}

.search-mini input {
  padding: 0.4rem 0.75rem;
  border: 1px solid #d1d5db;
  border-radius: 0.375rem;
  font-size: 0.85rem;
  width: 250px;
}

.bulk-buttons {
  display: flex;
  gap: 0.4rem;
}

.btn-bulk {
  background-color: #ffffff;
  border: 1px solid #d1d5db;
  padding: 0.35rem 0.65rem;
  border-radius: 0.375rem;
  font-size: 0.8rem;
  font-weight: 600;
  cursor: pointer;
}

.btn-bulk-all:hover {
  background-color: #ecfdf5;
  color: #065f46;
  border-color: #10b981;
}

.btn-bulk-regulars:hover {
  background-color: #f0fdf4;
  color: #14463f;
  border-color: #14463f;
}

.btn-bulk-none:hover {
  background-color: #fef2f2;
  color: #b91c1c;
  border-color: #ef4444;
}

/* TABLA NOMINADA DETALLE */
.detail-table-wrapper {
  border: 1px solid #e5e7eb;
  border-radius: 0.5rem;
  overflow: hidden;
  max-height: 400px;
  overflow-y: auto;
}

.detail-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.85rem;
}

.detail-table th {
  background-color: #f9fafb;
  color: #374151;
  padding: 0.65rem 0.75rem;
  border-bottom: 1px solid #e5e7eb;
  position: sticky;
  top: 0;
  z-index: 5;
}

.detail-table td {
  padding: 0.65rem 0.75rem;
  border-bottom: 1px solid #f3f4f6;
  vertical-align: middle;
}

.row-denied {
  background-color: #fafafa;
  opacity: 0.75;
}

.row-delivered {
  background-color: #f3f4f6;
}

.th-auth, .cell-switch {
  width: 70px;
  text-align: center;
}

/* SWITCH TOGGLE MODERNO Y ROBUSTO */
.switch-btn {
  position: relative;
  width: 44px;
  height: 24px;
  background-color: #d1d5db;
  border-radius: 9999px;
  border: none;
  cursor: pointer;
  outline: none;
  transition: background-color 0.2s ease, box-shadow 0.2s ease;
  padding: 2px;
  display: inline-flex;
  align-items: center;
}

.switch-btn:hover:not(:disabled) {
  opacity: 0.9;
}

.switch-btn:focus-visible {
  box-shadow: 0 0 0 3px rgba(16, 185, 129, 0.35);
}

.switch-btn.is-active {
  background-color: #10b981;
}

.switch-handle {
  width: 20px;
  height: 20px;
  background-color: #ffffff;
  border-radius: 50%;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.25);
  transition: transform 0.2s ease;
  transform: translateX(0);
}

.switch-btn.is-active .switch-handle {
  transform: translateX(20px);
}

.switch-btn:disabled {
  opacity: 0.45;
  cursor: not-allowed;
}

.tipo-personal-tag {
  font-size: 0.72rem;
  color: #6b7280;
  margin-left: 0.35rem;
}

.switch-toggle {
  position: relative;
  display: inline-block;
  width: 42px;
  height: 22px;
}

.switch-toggle input {
  opacity: 0;
  width: 0;
  height: 0;
}

.slider {
  position: absolute;
  cursor: pointer;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background-color: #d1d5db;
  transition: 0.2s;
  border-radius: 22px;
}

.slider:before {
  position: absolute;
  content: "";
  height: 16px;
  width: 16px;
  left: 3px;
  bottom: 3px;
  background-color: white;
  transition: 0.2s;
  border-radius: 50%;
}

input:checked + .slider {
  background-color: #10b981;
}

input:checked + .slider:before {
  transform: translateX(20px);
}

input:disabled + .slider {
  opacity: 0.5;
  cursor: not-allowed;
}

/* BADGES DE DETALLE */
.badge-menu {
  font-size: 0.75rem;
  padding: 0.15rem 0.45rem;
  border-radius: 0.25rem;
  font-weight: 600;
}

.badge-menu-gen {
  background-color: #e5e7eb;
  color: #374151;
}

.badge-menu-veg {
  background-color: #d1fae5;
  color: #065f46;
}

.badge-menu-cel {
  background-color: #fef3c7;
  color: #92400e;
}

.badge-condicion {
  font-size: 0.75rem;
  padding: 0.15rem 0.5rem;
  border-radius: 0.25rem;
  font-weight: 700;
}

.badge-cond-regular {
  background-color: #e6f4f1;
  color: #14463f;
}

.badge-cond-excepcion {
  background-color: #fef3c7;
  color: #b45309;
}

.badge-sub-status {
  font-size: 0.75rem;
  font-weight: 700;
}

.badge-sub-aut {
  color: #059669;
}

.badge-sub-no {
  color: #dc2626;
}

.dni-text {
  font-size: 0.75rem;
  color: #6b7280;
  font-weight: 500;
}

.badge-delivered-tag {
  display: block;
  font-size: 0.7rem;
  color: #6b7280;
  font-weight: 600;
  margin-top: 0.15rem;
}

/* BOTONES MODAL */
.btn-modal-cancel {
  background-color: #ffffff;
  border: 1px solid #d1d5db;
  color: #4b5563;
  padding: 0.5rem 1rem;
  border-radius: 0.375rem;
  font-size: 0.875rem;
  font-weight: 600;
  cursor: pointer;
}

.btn-modal-save {
  background-color: #14463f;
  color: #ffffff;
  border: none;
  padding: 0.5rem 1.25rem;
  border-radius: 0.375rem;
  font-size: 0.875rem;
  font-weight: 600;
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.btn-modal-save:hover {
  background-color: #0e302b;
}

.btn-modal-reject-confirm {
  background-color: #dc2626;
  color: #ffffff;
  border: none;
  padding: 0.5rem 1.25rem;
  border-radius: 0.375rem;
  font-size: 0.875rem;
  font-weight: 600;
  cursor: pointer;
}

.btn-modal-reject-confirm:hover {
  background-color: #b91c1c;
}

/* MODAL DE RECHAZO */
.warning-callout {
  background-color: #fef2f2;
  border-left: 4px solid #ef4444;
  padding: 0.75rem 1rem;
  border-radius: 0.375rem;
  font-size: 0.85rem;
  color: #991b1b;
  margin-bottom: 1.25rem;
}

.form-group-reject {
  display: flex;
  flex-direction: column;
  gap: 0.4rem;
}

.form-group-reject label {
  font-size: 0.85rem;
  font-weight: 600;
  color: #374151;
}

.required-star {
  color: #dc2626;
  font-size: 0.8rem;
}

.form-group-reject textarea {
  padding: 0.75rem;
  border: 1px solid #d1d5db;
  border-radius: 0.375rem;
  font-size: 0.875rem;
  font-family: inherit;
  resize: vertical;
}

.form-group-reject textarea:focus {
  outline: none;
  border-color: #dc2626;
  box-shadow: 0 0 0 2px rgba(220, 38, 38, 0.15);
}

.error-feedback {
  color: #dc2626;
  font-size: 0.8rem;
  font-weight: 600;
}

.spinner-sm {
  width: 16px;
  height: 16px;
  border: 2px solid #ffffff;
  border-top-color: transparent;
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
  display: inline-block;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

.capitalize {
  text-transform: capitalize;
}

.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.2s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}

.alert-readonly {
  background-color: #f3f4f6;
  border: 1px solid #d1d5db;
  color: #374151;
}

.modal-filters-left {
  display: flex;
  flex-wrap: wrap;
  gap: 0.65rem;
  align-items: center;
  flex: 1;
}

.select-condicion-modal {
  padding: 0.45rem 0.65rem;
  border: 1px solid #d1d5db;
  border-radius: 0.375rem;
  font-size: 0.85rem;
  color: #374151;
  background-color: #ffffff;
}

.orders-header-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  align-items: center;
}

.btn-export-csv {
  background-color: #f0fdf4;
  border: 1px solid #14463f;
  color: #14463f;
  padding: 0.45rem 0.85rem;
  border-radius: 0.375rem;
  font-size: 0.85rem;
  font-weight: 600;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  transition: all 0.15s ease;
}

.btn-export-csv:hover:not(:disabled) {
  background-color: #14463f;
  color: #ffffff;
}

.btn-export-csv:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

/* ==========================================
   RESPONSIVE DESIGN (< 767px, 768px-1024px)
   ========================================== */
@media (min-width: 768px) and (max-width: 1024px) {
  .authz-container {
    padding: 1.25rem;
  }

  .filters-grid {
    grid-template-columns: repeat(2, 1fr);
  }

  .week-strip {
    gap: 0.45rem;
    overflow-x: auto;
  }

  .auth-kpis-bar {
    grid-template-columns: repeat(3, 1fr);
  }

  .orders-table-wrapper,
  .detail-table-wrapper {
    overflow-x: auto;
  }

  .modal-dialog-lg {
    width: 95%;
    max-width: 95%;
  }
}

@media (max-width: 767px) {
  .authz-container {
    padding: 0.9rem;
  }

  .view-header {
    flex-direction: column;
    align-items: stretch;
    gap: 0.85rem;
  }

  .calendar-top-bar {
    flex-direction: column;
    align-items: stretch;
    gap: 0.75rem;
  }

  .view-mode-toggle {
    width: 100%;
  }

  .mode-btn {
    flex: 1;
    min-height: 44px;
  }

  .nav-controls {
    justify-content: center;
  }

  .btn-nav,
  .btn-today {
    min-height: 44px;
    padding: 0.45rem 0.9rem;
  }

  .period-title-box {
    text-align: center;
  }

  .week-strip {
    display: grid;
    grid-template-columns: repeat(7, minmax(74px, 1fr));
    gap: 0.4rem;
    overflow-x: auto;
    padding-bottom: 0.25rem;
  }

  .filters-grid {
    grid-template-columns: 1fr;
  }

  .orders-header {
    flex-direction: column;
    align-items: stretch;
    gap: 0.75rem;
  }

  .orders-header-actions {
    flex-direction: column;
    align-items: stretch;
  }

  .btn-export-csv,
  .btn-refresh {
    width: 100%;
    min-height: 44px;
    justify-content: center;
  }

  .orders-table-wrapper,
  .detail-table-wrapper {
    overflow-x: auto;
  }

  .cell-actions {
    flex-direction: column;
    align-items: stretch;
  }

  .modal-backdrop {
    padding: 0.5rem;
  }

  .modal-dialog,
  .modal-dialog-lg,
  .modal-dialog-md {
    width: 100%;
    max-width: 100%;
    max-height: 94vh;
  }

  .modal-header,
  .modal-body,
  .modal-footer {
    padding: 0.9rem 1rem;
  }

  .auth-kpis-bar {
    grid-template-columns: repeat(2, 1fr);
    gap: 0.5rem;
  }

  .modal-actions-bar {
    flex-direction: column;
    align-items: stretch;
    gap: 0.75rem;
  }

  .modal-filters-left {
    flex-direction: column;
    align-items: stretch;
  }

  .search-mini,
  .search-mini input,
  .select-condicion-modal {
    width: 100%;
  }

  .bulk-buttons {
    flex-wrap: wrap;
    justify-content: stretch;
  }

  .btn-bulk {
    flex: 1 1 auto;
    min-height: 42px;
  }

  .modal-footer {
    flex-direction: column-reverse;
    gap: 0.5rem;
  }

  .btn-modal-cancel,
  .btn-modal-save {
    width: 100%;
    min-height: 44px;
    justify-content: center;
  }
}
</style>
