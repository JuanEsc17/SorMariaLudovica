<script setup>
import { computed, watch, ref, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useClock } from '@/composables/useClock'

import { apiClient } from '@/services/apiClient'
import { useConfigStore } from '@/stores/config'
import { useKioskStore } from '@/stores/kiosk'

import MealSelector from '@/components/kiosk/MealSelector.vue'
import NumericKeypad from '@/components/kiosk/NumericKeypad.vue'
import PersonCard from '@/components/kiosk/PersonCard.vue'

import DeliveryPanel from '@/components/kiosk/DeliveryPanel.vue'

import RecentDeliveries from '@/components/kiosk/RecentDeliveries.vue'
import DaySummary from '@/components/kiosk/DaySummary.vue'

import { useInactivity } from '@/composables/useInactivity'


import { useHealthCheck } from '@/composables/useHealthCheck'
import ConnectionBanner from '@/components/kiosk/ConnectionBanner.vue'

import { useToast } from '@/composables/useToast'

const { conectado } = useHealthCheck()

const configStore = useConfigStore()
const kiosk = useKioskStore()
const router = useRouter()
const authStore = useAuthStore()
const { ahora } = useClock()

const vista = ref('entrega')   // 'entrega' | 'resumen'

function verResumen() {
  vista.value = 'resumen'
  kiosk.cargarResumen()
}
// Deja el kiosco listo para la próxima persona: sin datos, con la comida
// según el horario y en la pestaña de entrega.
function volverAlInicio() {
  kiosk.reiniciar()
  volverAAutomatica()
  vista.value = 'entrega'
}

// 60 s sin actividad: se descarta la operación en curso.
useInactivity(volverAlInicio, 60000)

// Después de una entrega exitosa: se deja ver la confirmación 5 s y se vuelve al inicio.
let timerExito = null
watch(() => kiosk.mensajeExito, (msg) => {
  clearTimeout(timerExito)
  if (msg) timerExito = setTimeout(volverAlInicio, 5000)
})
onUnmounted(() => clearTimeout(timerExito))

onMounted(async () => {
  kiosk.reiniciar()        // cada vez que se entra al kiosco arranca sin datos ni errores viejos
  // Valida el token contra la API (GET /api/auth/me). Si venció, apiClient dispara
  // 'auth:unauthorized' y sesionVencida() lleva al login conservando /comedor.
  try {
    // silent: si no hay conexión no muestra toast; el banner de conexión ya avisa.
    await apiClient.get('/auth/me', { silent: true })
  } catch (err) {
    // 401: token vencido → apiClient ya disparó 'auth:unauthorized' y sesionVencida() lleva al login.
    // Otro error (red, 500): la sesión sigue; se intenta cargar igual.
    if (err.status === 401) return
  }
  kiosk.cargarRecientes()
})
//si cambia la comida a mano o por horario recargar las entregas de ese turno
watch(() => kiosk.comida, () => {
  kiosk.cargarRecientes()
})

// Comida automática: cada vez que cambia la hora, si el usuario no eligió una a mano,
// se pone la que corresponde según los horarios. `immediate` la calcula al entrar.
watch(ahora, (fecha) => {
  if (!kiosk.comidaManual) kiosk.cambiarComida(configStore.comidaSegunHora(fecha), false)
}, { immediate: true })

// Lo que se escribe en el campo (teclado físico, pegar) entra acá: el store lo valida.
function alEscribir(evento) {
  kiosk.texto = evento.target.value
}


const fechaTexto = computed(() =>
  ahora.value.toLocaleDateString('es-AR', {
    weekday: 'long', day: '2-digit', month: '2-digit', year: 'numeric',
  })
)
const horaTexto = computed(() =>
  ahora.value.toLocaleTimeString('es-AR', { hour: '2-digit', minute: '2-digit' })
)


async function cerrarSesion() {
  kiosk.reiniciar()          // que el próximo usuario no vea datos de la sesión anterior
  await authStore.logout()
  router.push('/login')
}

const modoRetiro = ref('individual')  //individual | Sector

function irAModoSector() {
  modoRetiro.value = 'sector'
  kiosk.limpiarTexto()
  kiosk.vaciarRetiro()
  kiosk.cargarSectores()
}
function irAModoIndividual() {
  modoRetiro.value = 'individual'
  kiosk.limpiarTexto()
  kiosk.vaciarRetiro()
}


const toast = useToast()

function sesionVencida() {
  authStore.logoutLocal()
  toast.warning('La sesión venció. Ingresá nuevamente para continuar.', 8000)
  router.push({ path: '/login', query: { redirect: '/comedor' } })
}
onMounted(() => window.addEventListener('auth:unauthorized', sesionVencida))
onUnmounted(() => window.removeEventListener('auth:unauthorized', sesionVencida))

const nombreComida = computed(() =>
  kiosk.comida.charAt(0).toUpperCase() + kiosk.comida.slice(1)
)

// Deja de usar la comida elegida a mano y vuelve a la que corresponde por horario.
function volverAAutomatica() {
  kiosk.comidaManual = false
  kiosk.cambiarComida(configStore.comidaSegunHora(ahora.value), false)
}

</script>

<template>
  <div class="kiosco">
    <ConnectionBanner :conectado="conectado" />
    <header class="kiosco-header">
      <div>
        <h1 class="titulo">Sector Comedor</h1>
        <p class="subtitulo">Entrega de pedidos</p>
      </div>
      <div class="header-derecha">
        <span class="chip">{{ fechaTexto }}</span>
        <span class="chip">{{ horaTexto }}</span>
        <button class="btn-salir" @click="cerrarSesion">Cerrar sesión</button>
      </div>
    </header>

    <nav class="modos pestanas" aria-label="Secciones del kiosco">
      <button class="btn-modo" :class="{ activo: vista === 'entrega' }" :aria-pressed="vista === 'entrega'" @click="vista = 'entrega'">Entrega</button>
      <button class="btn-modo" :class="{ activo: vista === 'resumen' }" :aria-pressed="vista === 'resumen'" @click="verResumen">Resumen del día</button>
    </nav>
    <main class="kiosco-main">
      <template v-if="vista === 'entrega'">          <!-- abre la pestaña Entrega -->
        <div class="barra">
        <MealSelector :model-value="kiosk.comida" @update:model-value="kiosk.cambiarComida" />
        <div class="selector-retiro" role="group" aria-label="Tipo de retiro">
          <button class="btn-retiro" :aria-pressed="modoRetiro === 'individual'" :class="{ activo: modoRetiro === 'individual' }" @click="irAModoIndividual">
            👤 Persona individual
          </button>
          <button class="btn-retiro" :aria-pressed="modoRetiro === 'sector'" :class="{ activo: modoRetiro === 'sector' }" @click="irAModoSector">
            👥 Grupo por sector
          </button>
        </div>
      </div>
      <p class="comida-en-curso" aria-live="polite">
        Comida en curso: <strong>{{ nombreComida }}</strong>
        <span class="origen">{{ kiosk.comidaManual ? '(elegida a mano)' : '(según horario)' }}</span>
        <button v-if="kiosk.comidaManual" class="btn-auto" @click="volverAAutomatica">
          Volver a automática
        </button>
      </p>
      <!-- búsqueda (izq) + retiro (der) -->
      <div class="columnas">
        <section class="panel">
          <template v-if="modoRetiro === 'individual'">
            <div class="modos">
              <button class="btn-modo" :aria-pressed="kiosk.modoBusqueda === 'dni'" :class="{ activo: kiosk.modoBusqueda === 'dni' }"
                      @click="kiosk.cambiarModo('dni')">Buscar por DNI</button>
              <button class="btn-modo" :aria-pressed="kiosk.modoBusqueda === 'nombre'" :class="{ activo: kiosk.modoBusqueda === 'nombre' }"
                      @click="kiosk.cambiarModo('nombre')">Buscar por nombre</button>
              </div>
                <label for="busqueda" class="etiqueta">
                  {{ kiosk.modoBusqueda === 'dni' ? 'DNI de la persona' : 'Nombre o apellido' }}
                </label>
                <input
                  id="busqueda"
                  class="campo"
                  :value="kiosk.texto"
                  :readonly="kiosk.modoBusqueda === 'dni'"
                  :inputmode="kiosk.modoBusqueda === 'dni' ? 'none' : 'text'"
                  :placeholder="kiosk.modoBusqueda === 'dni' ? '7 u 8 dígitos' : 'Ej.: Pérez'"
                  :aria-invalid="Boolean(kiosk.validacion.error)"
                  aria-describedby="busqueda-error"
                  autocomplete="off"
                  @input="alEscribir"
                  @keyup.enter="kiosk.buscar()"
                />


                  <NumericKeypad
                    v-if="kiosk.modoBusqueda === 'dni'"
                    :puede-buscar="kiosk.validacion.valido && !kiosk.buscando"
                    @digito="kiosk.agregarDigito"
                    @borrar="kiosk.borrarDigito"
                    @limpiar="kiosk.limpiarTexto"
                    @buscar="kiosk.buscar"
                  />
                  <button v-else class="btn-buscar" :disabled="!kiosk.validacion.valido || kiosk.buscando"
                          @click="kiosk.buscar()">Buscar</button>
              </template>

                <template v-else>
                  <p class="ayuda">Elegí el sector. Se listan las personas con {{ kiosk.comida }} pendiente.</p>
                  <div class="sectores">
                    <button v-for="s in kiosk.sectores" :key="s.id" class="btn-modo"
                      :aria-pressed="kiosk.sectorId === s.id"      
                      :class="{ activo: kiosk.sectorId === s.id }" @click="kiosk.buscarPorSector(s.id)">
                      {{ s.nombre }}
                    </button>
                  </div>
                  <button v-if="kiosk.resultados.length" class="btn-buscar" @click="kiosk.seleccionarTodos()">
                    Seleccionar todos ({{ kiosk.resultados.length }})
                  </button>
                </template>
              <p v-if="kiosk.validacion.error || kiosk.errorBusqueda" id="busqueda-error" class="error" role="alert">
                  ⚠ {{ kiosk.validacion.error || kiosk.errorBusqueda }}
              </p>
              <p v-if="kiosk.buscando">Buscando…</p>
              <p v-else-if="kiosk.busquedaHecha && !kiosk.resultados.length">
                {{ modoRetiro === 'sector'
                    ? `No hay personas con ${kiosk.comida} pendiente en este sector.`
                    : 'No se encontraron personas con comidas autorizadas hoy.' }}
              </p>

                <PersonCard
                  v-for="item in kiosk.resultados"
                  :key="item.persona.id"
                  :item="item"
                  :comida="kiosk.comida"
                  :seleccionada="kiosk.estaSeleccionada(item.persona.id)"
                  @agregar="kiosk.agregarPersona"
                />
        </section>

            <div class="columna-derecha">  
                <DeliveryPanel :conectado="conectado" />
                <RecentDeliveries :entregas="kiosk.entregasRecientes" />
            </div>
          </div>
    </template>
    <DaySummary v-else :resumen="kiosk.resumenDia" :error="kiosk.errorResumen"
            @reintentar="kiosk.cargarResumen()" />   
    </main>
  </div> 
</template> 

<style scoped>
.kiosco {
  min-height: 100vh;
  background: #f2f3f2;
  padding: 1rem 1.5rem;
  font-size: 1.05rem;
  user-select: none;
  overflow-x: hidden;
}
.kiosco-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 1rem;
}
.titulo { font-size: 1.3rem; margin: 0; }
.subtitulo { margin: 0; color: #666; }
.header-derecha { 
  display: flex; 
  gap: 0.75rem; 
  align-items: center; 
  }
.chip {
  background: #fff;
  border: 1px solid #ddd;
  border-radius: 10px;
  padding: 0.7rem 1rem;
  font-weight: 600;
  text-transform: capitalize;
}
.btn-salir {
  min-height: 48px;
  padding: 0 1.25rem;
  border: 1px solid #c0392b;
  color: #c0392b;
  background: #fff;
  border-radius: 10px;
  font-size: 1rem;
  cursor: pointer;
}
.kiosco-main { 
  display: grid;
  gap: 1rem; 
  }
.panel { 
  background: #fff;
  border-radius: 14px;
  padding: 1rem;
  display: grid;
  gap: 0.8rem; 
  }
.modos { 
  display: flex; 
  gap: 0.5rem; 
}
.btn-modo { 
  min-height: 52px;
  flex: 1; 
  border: 1px solid #ccc; 
  border-radius: 10px; 
  background: #fff; 
  font-size: 1.05rem; 
}
.btn-modo.activo { 
  background: #2f6f68; 
  color: #fff;
  border-color: #2f6f68; 
}
.campo { 
  width: 100%;
  min-width: 0;
  min-height: 60px; 
  font-size: 1.6rem; 
  padding: 0 1rem; 
  border: 2px solid #ccc; 
  border-radius: 12px; 
}
.campo[aria-invalid='true'] { 
  border-color: #c0392b; 
}
.etiqueta {
  font-weight: 700;
  font-size: 1.1rem;
  margin: 0;
}
.error { 
  color: #c0392b; 
  font-weight: 600; margin: 0; 
}
.btn-buscar { 
  min-height: 56px; 
  border: none; 
  border-radius: 12px; 
  background: #2f6f68; 
  color: #fff; 
  font-size: 1.15rem; 
}
.btn-buscar:disabled { 
  background: #a9c3c0; 
}
.sectores { 
  display: grid; 
  grid-template-columns: repeat(auto-fill, minmax(160px, 1fr)); 
  gap: 0.5rem; 
}
.barra { 
  display: flex; 
  flex-wrap: wrap; 
  gap: 1rem; 
  align-items: center; 
  }
.selector-retiro {
  display: inline-flex; 
  gap: 0.5rem; 
  background: #fff; 
  padding: 0.4rem;
  border-radius: 12px; 
  border: 1px solid #ddd;
}
.btn-retiro {
  min-height: 52px; 
  min-width: 150px; 
  border: none; 
  border-radius: 10px;
  background: transparent; 
  font-size: 1.05rem; 
  font-weight: 600; 
  cursor: pointer;
  padding: 0 1rem;
}
.btn-retiro.activo { 
  background: #2f6f68; 
  color: #fff; 
  }
.columnas { 
  display: grid; 
  grid-template-columns: 3fr 2fr; 
  gap: 1rem; 
  align-items: start; 
}
.columna-derecha { 
  display: grid; 
  gap: 1rem; 
}
.kiosco-main > *,
.columnas > * {
  min-width: 0;   /* que ningún hijo de la grilla sea más ancho que la pantalla */
}
.comida-en-curso {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.75rem;
  margin: 0;
  font-size: 1.6rem;
}
.comida-en-curso strong { color: #2f6f68; }
.origen { font-size: 1rem; color: #555; }
.btn-auto {
  min-height: 48px;
  padding: 0 1rem;
  border: 1px solid #2f6f68;
  border-radius: 10px;
  background: #fff;
  color: #2f6f68;
  font-size: 1rem;
  font-weight: 600;
}
@media (min-width: 768px) and (max-width: 1024px) {   /* tablet */
  .columnas { grid-template-columns: 1fr 1fr; }
  .kiosco { padding: 0.75rem; }
}
@media (min-width: 768px) and (max-width: 1024px) and (orientation: portrait) {  /* tablet vertical */
  .columnas { grid-template-columns: 1fr; }
}
@media (max-width: 767px) {                           /* móvil */
  .columnas { grid-template-columns: 1fr; }
  .kiosco-header { flex-direction: column; align-items: stretch; gap: 0.5rem; }
  .header-derecha { flex-wrap: wrap; }
  .kiosco { padding: 0.5rem; }
  .barra { flex-direction: column; align-items: stretch; gap: 0.5rem; }
  .selector-retiro { display: grid; grid-template-columns: 1fr 1fr; background: transparent; border: none; padding: 0; }
  .btn-retiro { min-width: 0; background: #fff; border: 1px solid #ccc; }
  .btn-retiro.activo { background: #2f6f68; border-color: #2f6f68; }
  .comida-en-curso { font-size: 1.3rem; }
  .panel { padding: 0.75rem; }
  .sectores { grid-template-columns: repeat(auto-fill, minmax(130px, 1fr)); }
}
.titulo { font-size: 1.3rem; margin: 0; font-weight: 700; }
.pestanas { margin-bottom: 1rem; }   /* separa Entrega/Resumen de la barra de comidas */
</style>