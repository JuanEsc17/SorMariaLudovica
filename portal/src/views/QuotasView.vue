<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { storeToRefs } from 'pinia'
import { useQuotasStore } from '@/stores/quotas'

const quotasStore = useQuotasStore()
const { cupos, sectores, sectoresActivos, cargando, guardando, eliminando, errorMsg, exitoMsg, filtros } =
  storeToRefs(quotasStore)

// ==========================================
// ESTADO LOCAL DE LA VISTA
// ==========================================
// Ordenamiento
const ordenColumna = ref('sector_nombre') // 'sector_nombre' | 'tipo_comida' | 'cantidad' | 'fecha_modificacion'
const ordenAscendente = ref(true)

// Paginación del cliente (máx 25 según pauta)
const paginaActual = ref(1)
const porPagina = ref(10)

// Modales
const modalAbierto = ref(false)
const modoEdicion = ref(false)
const cupoEnEdicionId = ref(null)

const modalEliminarAbierto = ref(false)
const cupoAEliminar = ref(null)

// Formulario reactivo
const form = reactive({
  sector_id: '',
  tipo_comida: 'almuerzo',
  cantidad: 1,
})

// Errores de validación inline por campo
const erroresForm = reactive({
  sector_id: '',
  tipo_comida: '',
  cantidad: '',
  general: '',
})

// ==========================================
// HELPERS
// ==========================================
function formatearFecha(isoString) {
  if (!isoString) return '-'
  try {
    const fecha = new Date(isoString)
    if (isNaN(fecha.getTime())) return isoString
    const d = String(fecha.getDate()).padStart(2, '0')
    const m = String(fecha.getMonth() + 1).padStart(2, '0')
    const a = fecha.getFullYear()
    const hh = String(fecha.getHours()).padStart(2, '0')
    const mm = String(fecha.getMinutes()).padStart(2, '0')
    return `${d}/${m}/${a} ${hh}:${mm}`
  } catch {
    return isoString
  }
}

function capitalizar(texto) {
  if (!texto) return ''
  return texto.charAt(0).toUpperCase() + texto.slice(1).toLowerCase()
}

function getComidaBadgeClass(tipo) {
  switch (tipo?.toLowerCase()) {
    case 'desayuno':
      return 'badge-desayuno'
    case 'almuerzo':
      return 'badge-almuerzo'
    case 'merienda':
      return 'badge-merienda'
    case 'cena':
      return 'badge-cena'
    default:
      return 'badge-default'
  }
}

// ==========================================
// COMPUTEDS (FILTRADO, ORDEN Y PAGINACIÓN)
// ==========================================
const cuposFiltradosYOrdenados = computed(() => {
  let resultado = [...cupos.value]

  // Ordenamiento
  resultado.sort((a, b) => {
    let valA = a[ordenColumna.value] ?? ''
    let valB = b[ordenColumna.value] ?? ''

    if (typeof valA === 'string') {
      valA = valA.toLowerCase()
      valB = String(valB).toLowerCase()
      const comp = valA.localeCompare(valB)
      return ordenAscendente.value ? comp : -comp
    }

    if (valA < valB) return ordenAscendente.value ? -1 : 1
    if (valA > valB) return ordenAscendente.value ? 1 : -1
    return 0
  })

  return resultado
})

const totalPaginas = computed(() => {
  const total = Math.ceil(cuposFiltradosYOrdenados.value.length / porPagina.value)
  return total > 0 ? total : 1
})

const cuposPaginados = computed(() => {
  const inicio = (paginaActual.value - 1) * porPagina.value
  const fin = inicio + porPagina.value
  return cuposFiltradosYOrdenados.value.slice(inicio, fin)
})

const rangoMostrado = computed(() => {
  const total = cuposFiltradosYOrdenados.value.length
  if (total === 0) return '0 de 0'
  const inicio = (paginaActual.value - 1) * porPagina.value + 1
  const fin = Math.min(inicio + porPagina.value - 1, total)
  return `${inicio} - ${fin} de ${total}`
})

// ==========================================
// ACCIONES DE ORDEN Y PAGINACIÓN
// ==========================================
function cambiarOrden(columna) {
  if (ordenColumna.value === columna) {
    ordenAscendente.value = !ordenAscendente.value
  } else {
    ordenColumna.value = columna
    ordenAscendente.value = true
  }
}

function irAPagina(pag) {
  if (pag >= 1 && pag <= totalPaginas.value) {
    paginaActual.value = pag
  }
}

async function aplicarFiltros() {
  paginaActual.value = 1
  await quotasStore.cargarCupos()
}

async function limpiarFiltros() {
  paginaActual.value = 1
  await quotasStore.resetFiltros()
}

// ==========================================
// GESTIÓN DE MODALES Y FORMULARIO
// ==========================================
function limpiarErroresForm() {
  erroresForm.sector_id = ''
  erroresForm.tipo_comida = ''
  erroresForm.cantidad = ''
  erroresForm.general = ''
}

function abrirModalCrear() {
  limpiarErroresForm()
  modoEdicion.value = false
  cupoEnEdicionId.value = null

  // Preseleccionar el primer sector activo si existe
  const primerSector = sectoresActivos.value[0]?.id || ''
  form.sector_id = primerSector
  form.tipo_comida = 'almuerzo'
  form.cantidad = 10

  modalAbierto.value = true
}

function abrirModalEditar(cupo) {
  limpiarErroresForm()
  modoEdicion.value = true
  cupoEnEdicionId.value = cupo.id

  form.sector_id = cupo.sector_id
  form.tipo_comida = cupo.tipo_comida
  form.cantidad = cupo.cantidad

  modalAbierto.value = true
}

function cerrarModal() {
  modalAbierto.value = false
  limpiarErroresForm()
}

function validarFormulario() {
  limpiarErroresForm()
  let valido = true

  if (!form.sector_id) {
    erroresForm.sector_id = 'El sector es obligatorio.'
    valido = false
  }

  const tiposValidos = ['desayuno', 'almuerzo', 'merienda', 'cena']
  if (!form.tipo_comida || !tiposValidos.includes(form.tipo_comida.toLowerCase())) {
    erroresForm.tipo_comida = 'Seleccioná un tipo de comida válido.'
    valido = false
  }

  const cant = Number(form.cantidad)
  if (!cant || !Number.isInteger(cant) || cant <= 0) {
    erroresForm.cantidad = 'La cantidad debe ser un número entero mayor a 0.'
    valido = false
  }

  return valido
}

async function guardarCupo() {
  if (!validarFormulario()) return

  let res
  if (modoEdicion.value) {
    res = await quotasStore.actualizarCupo(cupoEnEdicionId.value, {
      sector_id: form.sector_id,
      tipo_comida: form.tipo_comida,
      cantidad: form.cantidad,
    })
  } else {
    res = await quotasStore.crearCupo({
      sector_id: form.sector_id,
      tipo_comida: form.tipo_comida,
      cantidad: form.cantidad,
    })
  }

  if (res.success) {
    cerrarModal()
    window.scrollTo({ top: 0, behavior: 'smooth' })
  } else {
    // Si la API devuelve un conflicto (409) o error de validación (400)
    if (res.status === 409) {
      erroresForm.general =
        res.error || 'Ya existe un cupo configurado para este sector y tipo de comida.'
    } else {
      erroresForm.general = res.error || 'Ocurrió un error al procesar el cupo.'
    }
  }
}

// Modal de eliminación
function abrirModalEliminar(cupo) {
  cupoAEliminar.value = cupo
  modalEliminarAbierto.value = true
}

function cerrarModalEliminar() {
  cupoAEliminar.value = null
  modalEliminarAbierto.value = false
}

async function confirmarEliminacion() {
  if (!cupoAEliminar.value) return

  const res = await quotasStore.eliminarCupo(cupoAEliminar.value.id)
  if (res.success) {
    cerrarModalEliminar()
  }
}

// ==========================================
// CICLO DE VIDA
// ==========================================
onMounted(async () => {
  await Promise.all([quotasStore.cargarSectores(), quotasStore.cargarCupos()])
})
</script>

<template>
  <div class="quotas-page">
    <!-- ENCABEZADO DE PÁGINA -->
    <div class="page-header">
      <div class="header-titles">
        <h1>Gestión de Cupos por Sector</h1>
        <p>Configuración de límites diarios de viandas regulares por sector y tipo de comida</p>
      </div>
      <button class="btn-primary-action" @click="abrirModalCrear">
        <span class="icon">+</span>
        <span>Nuevo Cupo</span>
      </button>
    </div>

    <!-- MENSAJES DE ALERTA GLOBALES -->
    <div v-if="exitoMsg" class="alert-success">
      <div class="alert-content">
        <span class="alert-icon">✓</span>
        <span>{{ exitoMsg }}</span>
      </div>
      <button class="btn-close-alert" @click="quotasStore.limpiarMensajes" aria-label="Cerrar">×</button>
    </div>

    <div v-if="errorMsg" class="alert-error">
      <div class="alert-content">
        <span class="alert-icon">⚠️</span>
        <span>{{ errorMsg }}</span>
      </div>
      <button class="btn-close-alert" @click="quotasStore.limpiarMensajes" aria-label="Cerrar">×</button>
    </div>

    <!-- TARJETA DE FILTROS -->
    <form class="filters-card" @submit.prevent="aplicarFiltros">
      <div class="field">
        <label for="filtro-sector">Sector o Servicio</label>
        <select id="filtro-sector" v-model="filtros.sector_id">
          <option value="">Todos los sectores</option>
          <option v-for="s in sectores" :key="s.id" :value="s.id">
            {{ s.nombre }}{{ !s.activo ? ' (Inactivo)' : '' }}
          </option>
        </select>
      </div>

      <div class="field">
        <label for="filtro-comida">Tipo de Comida</label>
        <select id="filtro-comida" v-model="filtros.tipo_comida">
          <option value="">Todas las comidas</option>
          <option value="desayuno">Desayuno</option>
          <option value="almuerzo">Almuerzo</option>
          <option value="merienda">Merienda</option>
          <option value="cena">Cena</option>
        </select>
      </div>

      <div class="filter-actions">
        <button type="submit" class="btn-filter" :disabled="cargando">
          {{ cargando ? 'Buscando...' : 'Filtrar' }}
        </button>
        <button
          type="button"
          class="btn-reset"
          :disabled="cargando || (!filtros.sector_id && !filtros.tipo_comida)"
          @click="limpiarFiltros"
        >
          Limpiar
        </button>
      </div>
    </form>

    <!-- ESTADO DE CARGA -->
    <div v-if="cargando" class="state-box">
      <div class="spinner"></div>
      <p>Cargando información de cupos...</p>
    </div>

    <!-- ESTADO VACÍO -->
    <div v-else-if="cuposFiltradosYOrdenados.length === 0" class="state-box empty-state">
      <div class="empty-icon">🏷️</div>
      <h3>No se encontraron cupos configurados</h3>
      <p>
        {{
          filtros.sector_id || filtros.tipo_comida
            ? 'No hay registros que coincidan con los filtros aplicados.'
            : 'Comenzá agregando los cupos correspondientes a cada sector del hospital.'
        }}
      </p>
      <button class="btn-primary-outline" @click="abrirModalCrear">
        Configurar Primer Cupo
      </button>
    </div>

    <!-- TABLA DE CUPOS -->
    <div v-else class="table-card">
      <div class="table-container">
        <table>
          <thead>
            <tr>
              <th @click="cambiarOrden('sector_nombre')" class="th-sortable" title="Ordenar por Sector">
                <span>Sector</span>
                <span class="sort-icon" v-if="ordenColumna === 'sector_nombre'">
                  {{ ordenAscendente ? '▲' : '▼' }}
                </span>
              </th>
              <th @click="cambiarOrden('tipo_comida')" class="th-sortable" title="Ordenar por Comida">
                <span>Tipo de Comida</span>
                <span class="sort-icon" v-if="ordenColumna === 'tipo_comida'">
                  {{ ordenAscendente ? '▲' : '▼' }}
                </span>
              </th>
              <th @click="cambiarOrden('cantidad')" class="th-sortable" title="Ordenar por Cantidad">
                <span>Cupo Máximo Regular</span>
                <span class="sort-icon" v-if="ordenColumna === 'cantidad'">
                  {{ ordenAscendente ? '▲' : '▼' }}
                </span>
              </th>
              <th>Última Modificación</th>
              <th class="th-actions">Acciones</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="c in cuposPaginados" :key="c.id">
              <td>
                <strong class="sector-name">{{ c.sector_nombre || 'Sector #' + c.sector_id }}</strong>
              </td>
              <td>
                <span class="comida-badge" :class="getComidaBadgeClass(c.tipo_comida)">
                  {{ capitalizar(c.tipo_comida) }}
                </span>
              </td>
              <td>
                <span class="cantidad-badge">
                  <strong>{{ c.cantidad }}</strong> viandas
                </span>
              </td>
              <td class="text-muted">
                {{ formatearFecha(c.fecha_modificacion || c.fecha_creacion) }}
              </td>
              <td class="td-actions">
                <button
                  class="btn-action btn-edit"
                  title="Modificar cupo"
                  @click="abrirModalEditar(c)"
                >
                  <svg xmlns="http://www.w3.org/2000/svg" width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                    <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"></path>
                    <path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"></path>
                  </svg>
                  <span>Editar</span>
                </button>
                <button
                  class="btn-action btn-delete"
                  title="Eliminar cupo"
                  @click="abrirModalEliminar(c)"
                >
                  <svg xmlns="http://www.w3.org/2000/svg" width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                    <polyline points="3 6 5 6 21 6"></polyline>
                    <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path>
                  </svg>
                  <span>Eliminar</span>
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <!-- BARRA DE PAGINACIÓN -->
      <div class="pagination-bar">
        <div class="pagination-info">
          Mostrando {{ rangoMostrado }}
        </div>
        <div class="pagination-controls">
          <button
            class="btn-page"
            :disabled="paginaActual <= 1"
            @click="irAPagina(paginaActual - 1)"
          >
            ← Anterior
          </button>
          <span class="page-indicator">
            Página {{ paginaActual }} de {{ totalPaginas }}
          </span>
          <button
            class="btn-page"
            :disabled="paginaActual >= totalPaginas"
            @click="irAPagina(paginaActual + 1)"
          >
            Siguiente →
          </button>
        </div>
      </div>
    </div>

    <!-- ========================================== -->
    <!-- MODAL DE CREAR / EDITAR CUPO               -->
    <!-- ========================================== -->
    <div v-if="modalAbierto" class="modal-overlay" @click.self="cerrarModal">
      <div class="modal-card">
        <div class="modal-header">
          <h2>{{ modoEdicion ? 'Modificar Cupo' : 'Nuevo Cupo por Sector' }}</h2>
          <button class="btn-modal-close" @click="cerrarModal" aria-label="Cerrar modal">×</button>
        </div>

        <form @submit.prevent="guardarCupo">
          <div class="modal-body">
            <!-- ALERTA DE ERROR GENERAL DEL FORMULARIO -->
            <div v-if="erroresForm.general" class="alert-error-modal">
              {{ erroresForm.general }}
            </div>

            <!-- CAMPO SECTOR -->
            <div class="form-group">
              <label for="form-sector">Sector o Servicio <span class="required">*</span></label>
              <select
                id="form-sector"
                v-model="form.sector_id"
                :class="{ 'input-invalid': erroresForm.sector_id }"
                :disabled="guardando"
              >
                <option value="" disabled>Seleccione un sector activo...</option>
                <option
                  v-for="s in sectoresActivos"
                  :key="s.id"
                  :value="s.id"
                >
                  {{ s.nombre }}
                </option>
              </select>
              <span v-if="erroresForm.sector_id" class="error-msg">
                {{ erroresForm.sector_id }}
              </span>
              <small class="field-hint">Solo se pueden asignar cupos a sectores activos del hospital.</small>
            </div>

            <!-- CAMPO TIPO DE COMIDA -->
            <div class="form-group">
              <label for="form-tipo-comida">Tipo de Comida <span class="required">*</span></label>
              <select
                id="form-tipo-comida"
                v-model="form.tipo_comida"
                :class="{ 'input-invalid': erroresForm.tipo_comida }"
                :disabled="guardando"
              >
                <option value="desayuno">Desayuno</option>
                <option value="almuerzo">Almuerzo</option>
                <option value="merienda">Merienda</option>
                <option value="cena">Cena</option>
              </select>
              <span v-if="erroresForm.tipo_comida" class="error-msg">
                {{ erroresForm.tipo_comida }}
              </span>
            </div>

            <!-- CAMPO CANTIDAD -->
            <div class="form-group">
              <label for="form-cantidad">Cantidad Máxima de Viandas Regulares <span class="required">*</span></label>
              <input
                id="form-cantidad"
                type="number"
                min="1"
                step="1"
                v-model="form.cantidad"
                :class="{ 'input-invalid': erroresForm.cantidad }"
                :disabled="guardando"
                placeholder="Ej. 15"
              />
              <span v-if="erroresForm.cantidad" class="error-msg">
                {{ erroresForm.cantidad }}
              </span>
              <small class="field-hint">
                Las solicitudes que superen este cupo quedarán catalogadas como "Excepción".
              </small>
            </div>
          </div>

          <div class="modal-footer">
            <button
              type="button"
              class="btn-cancel"
              :disabled="guardando"
              @click="cerrarModal"
            >
              Cancelar
            </button>
            <button
              type="submit"
              class="btn-save"
              :disabled="guardando"
            >
              {{ guardando ? 'Guardando...' : (modoEdicion ? 'Actualizar Cupo' : 'Crear Cupo') }}
            </button>
          </div>
        </form>
      </div>
    </div>

    <!-- ========================================== -->
    <!-- MODAL DE CONFIRMACIÓN DE ELIMINACIÓN       -->
    <!-- ========================================== -->
    <div v-if="modalEliminarAbierto" class="modal-overlay" @click.self="cerrarModalEliminar">
      <div class="modal-card modal-confirm">
        <div class="modal-header">
          <h2>Confirmar Eliminación</h2>
          <button class="btn-modal-close" @click="cerrarModalEliminar" aria-label="Cerrar modal">×</button>
        </div>

        <div class="modal-body">
          <p class="confirm-text">
            ¿Estás seguro de que deseás eliminar el cupo de
            <strong>{{ capitalizar(cupoAEliminar?.tipo_comida) }}</strong>
            para el sector
            <strong>{{ cupoAEliminar?.sector_nombre || 'Sector #' + cupoAEliminar?.sector_id }}</strong>?
          </p>
          <p class="confirm-warning">
            ⚠️ Esta acción es irreversible. Los pedidos posteriores a este cambio no tendrán límite configurado hasta que se defina un nuevo cupo.
          </p>
        </div>

        <div class="modal-footer">
          <button
            type="button"
            class="btn-cancel"
            :disabled="eliminando"
            @click="cerrarModalEliminar"
          >
            Cancelar
          </button>
          <button
            type="button"
            class="btn-danger"
            :disabled="eliminando"
            @click="confirmarEliminacion"
          >
            {{ eliminando ? 'Eliminando...' : 'Sí, Eliminar Cupo' }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.quotas-page {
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

.btn-primary-action {
  background: #14463f;
  color: #ffffff;
  padding: 0.65rem 1.2rem;
  border-radius: 8px;
  font-weight: 600;
  font-size: 0.92rem;
  border: none;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  transition: all 0.2s ease;
  box-shadow: 0 2px 4px rgba(20, 70, 63, 0.2);
}

.btn-primary-action:hover {
  background: #0f3530;
  transform: translateY(-1px);
}

.btn-primary-action .icon {
  font-size: 1.2rem;
  line-height: 1;
}

/* ==========================================
   ALERTAS
   ========================================== */
.alert-success,
.alert-error {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0.75rem 1.1rem;
  border-radius: 8px;
  font-size: 0.92rem;
  font-weight: 500;
  animation: fadeIn 0.2s ease-out;
}

.alert-content {
  display: flex;
  align-items: center;
  gap: 0.6rem;
}

.alert-icon {
  font-weight: 700;
  font-size: 1.05rem;
}

.alert-success {
  background-color: #f0fdf4;
  color: #166534;
  border: 1px solid #bbf7d0;
}

.alert-error {
  background-color: #fef2f2;
  color: #b91c1c;
  border: 1px solid #fecaca;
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
   TARJETA DE FILTROS
   ========================================== */
.filters-card {
  background: #ffffff;
  padding: 1.15rem 1.3rem;
  border-radius: 10px;
  display: grid;
  grid-template-columns: 2fr 1.5fr auto;
  gap: 1rem;
  align-items: end;
  box-shadow: 0 2px 6px rgba(0, 0, 0, 0.05);
  border: 1px solid #e2e8f0;
}

.field {
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
}

.field label {
  font-size: 0.82rem;
  font-weight: 600;
  color: #334155;
}

.field select {
  padding: 0.55rem 0.75rem;
  border: 1px solid #cbd5e1;
  border-radius: 6px;
  font-size: 0.9rem;
  color: #1e293b;
  background-color: #ffffff;
  outline: none;
  transition: border-color 0.2s;
}

.field select:focus {
  border-color: #14463f;
}

.filter-actions {
  display: flex;
  gap: 0.5rem;
}

.btn-filter,
.btn-reset {
  padding: 0.55rem 1.1rem;
  border-radius: 6px;
  font-weight: 600;
  font-size: 0.88rem;
  cursor: pointer;
  transition: all 0.2s;
}

.btn-filter {
  background: #14463f;
  color: #ffffff;
  border: none;
}

.btn-filter:hover:not(:disabled) {
  background: #0f3530;
}

.btn-reset {
  background: #f1f5f9;
  color: #475569;
  border: 1px solid #cbd5e1;
}

.btn-reset:hover:not(:disabled) {
  background: #e2e8f0;
}

.btn-filter:disabled,
.btn-reset:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

/* ==========================================
   ESTADOS (CARGA / VACÍO)
   ========================================== */
.state-box {
  background: #ffffff;
  padding: 3rem 1.5rem;
  text-align: center;
  border-radius: 10px;
  color: #64748b;
  border: 1px solid #e2e8f0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 0.8rem;
}

.spinner {
  width: 32px;
  height: 32px;
  border: 3px solid #e2e8f0;
  border-top-color: #14463f;
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

.empty-state .empty-icon {
  font-size: 2.5rem;
}

.empty-state h3 {
  margin: 0;
  color: #1e293b;
  font-size: 1.15rem;
}

.empty-state p {
  margin: 0;
  font-size: 0.92rem;
  max-width: 420px;
}

.btn-primary-outline {
  margin-top: 0.5rem;
  background: transparent;
  color: #14463f;
  border: 1.5px solid #14463f;
  padding: 0.5rem 1.2rem;
  border-radius: 6px;
  font-weight: 600;
  font-size: 0.88rem;
  cursor: pointer;
  transition: all 0.2s;
}

.btn-primary-outline:hover {
  background: #14463f;
  color: #ffffff;
}

/* ==========================================
   TABLA
   ========================================== */
.table-card {
  background: #ffffff;
  border-radius: 10px;
  border: 1px solid #e2e8f0;
  box-shadow: 0 2px 6px rgba(0, 0, 0, 0.05);
  overflow: hidden;
}

.table-container {
  overflow-x: auto;
  width: 100%;
}

table {
  width: 100%;
  border-collapse: collapse;
  text-align: left;
  font-size: 0.92rem;
}

th, td {
  padding: 0.85rem 1.2rem;
  border-bottom: 1px solid #f1f5f9;
  vertical-align: middle;
}

th {
  background: #f8fafc;
  color: #475569;
  font-weight: 600;
  user-select: none;
  font-size: 0.84rem;
  text-transform: uppercase;
  letter-spacing: 0.03em;
}

.th-sortable {
  cursor: pointer;
  transition: color 0.15s;
}

.th-sortable:hover {
  color: #14463f;
}

.sort-icon {
  font-size: 0.75rem;
  margin-left: 0.35rem;
  color: #14463f;
}

.th-actions {
  text-align: right;
}

.sector-name {
  color: #0f172a;
  font-weight: 600;
}

/* Badges de comida */
.comida-badge {
  display: inline-block;
  padding: 0.25rem 0.65rem;
  border-radius: 9999px;
  font-size: 0.8rem;
  font-weight: 600;
  text-transform: capitalize;
}

.badge-desayuno {
  background-color: #fef3c7;
  color: #92400e;
}

.badge-almuerzo {
  background-color: #e0f2fe;
  color: #0369a1;
}

.badge-merienda {
  background-color: #f3e8ff;
  color: #6b21a8;
}

.badge-cena {
  background-color: #e2e8f0;
  color: #334155;
}

.badge-default {
  background-color: #f1f5f9;
  color: #475569;
}

.cantidad-badge {
  font-size: 0.95rem;
  color: #1e293b;
}

.cantidad-badge strong {
  color: #14463f;
  font-size: 1.05rem;
}

.text-muted {
  color: #64748b;
  font-size: 0.85rem;
}

/* Botones de acción */
.td-actions {
  text-align: right;
  white-space: nowrap;
}

.btn-action {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  padding: 0.4rem 0.65rem;
  border-radius: 6px;
  font-size: 0.82rem;
  font-weight: 600;
  cursor: pointer;
  border: 1px solid transparent;
  transition: all 0.15s ease;
  margin-left: 0.4rem;
}

.btn-edit {
  background-color: #e8efec;
  color: #14463f;
  border-color: #c7ded5;
}

.btn-edit:hover {
  background-color: #14463f;
  color: #ffffff;
}

.btn-delete {
  background-color: #fef2f2;
  color: #dc2626;
  border-color: #fecaca;
}

.btn-delete:hover {
  background-color: #dc2626;
  color: #ffffff;
}

/* ==========================================
   PAGINACIÓN
   ========================================== */
.pagination-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0.85rem 1.2rem;
  background: #f8fafc;
  border-top: 1px solid #e2e8f0;
  font-size: 0.88rem;
  color: #64748b;
  flex-wrap: wrap;
  gap: 0.75rem;
}

.pagination-controls {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.btn-page {
  padding: 0.4rem 0.8rem;
  background: #ffffff;
  border: 1px solid #cbd5e1;
  border-radius: 6px;
  font-size: 0.85rem;
  font-weight: 600;
  color: #334155;
  cursor: pointer;
  transition: all 0.15s;
}

.btn-page:hover:not(:disabled) {
  background: #14463f;
  color: #ffffff;
  border-color: #14463f;
}

.btn-page:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.page-indicator {
  font-weight: 600;
  color: #1e293b;
}

/* ==========================================
   MODALES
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

.btn-modal-close:hover {
  color: #334155;
}

.modal-body {
  padding: 1.25rem 1.4rem;
  display: flex;
  flex-direction: column;
  gap: 1.1rem;
}

.alert-error-modal {
  background: #fef2f2;
  border: 1px solid #fecaca;
  color: #b91c1c;
  padding: 0.65rem 0.9rem;
  border-radius: 6px;
  font-size: 0.88rem;
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
}

.form-group label {
  font-size: 0.85rem;
  font-weight: 600;
  color: #334155;
}

.required {
  color: #dc2626;
}

.form-group input,
.form-group select {
  padding: 0.6rem 0.8rem;
  border: 1px solid #cbd5e1;
  border-radius: 6px;
  font-size: 0.92rem;
  outline: none;
  transition: border-color 0.2s;
  background-color: #ffffff;
}

.form-group input:focus,
.form-group select:focus {
  border-color: #14463f;
}

.input-invalid {
  border-color: #ef4444 !important;
}

.error-msg {
  color: #dc2626;
  font-size: 0.8rem;
  font-weight: 500;
}

.field-hint {
  color: #64748b;
  font-size: 0.78rem;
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
  transition: background 0.15s;
}

.btn-cancel:hover:not(:disabled) {
  background: #f1f5f9;
}

.btn-save {
  padding: 0.55rem 1.25rem;
  background: #14463f;
  border: none;
  color: #ffffff;
  border-radius: 6px;
  font-weight: 600;
  font-size: 0.88rem;
  cursor: pointer;
  transition: background 0.15s;
}

.btn-save:hover:not(:disabled) {
  background: #0f3530;
}

.btn-danger {
  padding: 0.55rem 1.25rem;
  background: #dc2626;
  border: none;
  color: #ffffff;
  border-radius: 6px;
  font-weight: 600;
  font-size: 0.88rem;
  cursor: pointer;
  transition: background 0.15s;
}

.btn-danger:hover:not(:disabled) {
  background: #b91c1c;
}

.btn-cancel:disabled,
.btn-save:disabled,
.btn-danger:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

/* Modal confirmación */
.modal-confirm {
  max-width: 440px;
}

.confirm-text {
  margin: 0;
  color: #1e293b;
  font-size: 0.95rem;
  line-height: 1.5;
}

.confirm-warning {
  margin: 0;
  color: #b45309;
  font-size: 0.85rem;
  background: #fef3c7;
  padding: 0.55rem 0.8rem;
  border-radius: 6px;
  border: 1px solid #fde68a;
  line-height: 1.4;
}

/* ==========================================
   RESPONSIVE DESIGN (< 767px, 768px-1024px)
   ========================================== */
@media (max-width: 767px) {
  .page-header {
    flex-direction: column;
    align-items: stretch;
  }

  .btn-primary-action {
    justify-content: center;
  }

  .filters-card {
    grid-template-columns: 1fr;
    gap: 0.75rem;
  }

  .filter-actions {
    display: grid;
    grid-template-columns: 1fr 1fr;
    width: 100%;
  }

  .btn-filter,
  .btn-reset {
    width: 100%;
    text-align: center;
  }

  th, td {
    padding: 0.75rem 0.85rem;
    font-size: 0.86rem;
  }

  .td-actions {
    display: flex;
    flex-direction: column;
    gap: 0.35rem;
    align-items: flex-end;
  }

  .btn-action {
    margin-left: 0;
    width: 100%;
    justify-content: center;
  }

  .pagination-bar {
    flex-direction: column;
    align-items: stretch;
    text-align: center;
  }

  .pagination-controls {
    justify-content: center;
  }
}

@media (min-width: 768px) and (max-width: 1024px) {
  .filters-card {
    grid-template-columns: 1fr 1fr auto;
  }
}
</style>

