<script setup>
import { computed, watch, ref, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useClock } from '@/composables/useClock'
//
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
// 60 s sin actividad: se descarta la operación en curso.
useInactivity(() => kiosk.reiniciar(), 60000)

// Después de una entrega exitosa: se deja ver la confirmación 5 s y se vuelve al inicio.
let timerExito = null
watch(() => kiosk.mensajeExito, (msg) => {
  clearTimeout(timerExito)
  if (msg) timerExito = setTimeout(() => kiosk.reiniciar(), 5000)
})
onUnmounted(() => clearTimeout(timerExito))

onMounted(() => {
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

// Bloquea letras y símbolos al tipear en modo DNI.
// No reemplaza la validación: si algo se cuela (pegar, DevTools), el store lo detecta igual.
function soloDigitos(evento) {
  if (kiosk.modoBusqueda !== 'dni') return            // en modo nombre se permiten letras
  if (evento.data && /\D/.test(evento.data)) {
    evento.preventDefault()                            // cancela: el carácter no entra
  }
}

async function cerrarSesion() {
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


</script>

<template>
  <div class="kiosco">
    <header class="kiosco-header">
    <ConnectionBanner :conectado="conectado" />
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
    <div class="modos">
      <button class="btn-modo" :class="{ activo: vista === 'entrega' }" @click="vista = 'entrega'">Entrega</button>
      <button class="btn-modo" :class="{ activo: vista === 'resumen' }" @click="verResumen">Resumen del día</button>
    </div>
    <main class="kiosco-main">
      <template v-if="vista === 'entrega'">          <!-- abre la pestaña Entrega -->
        <div class="barra">
        <MealSelector :model-value="kiosk.comida" @update:model-value="kiosk.cambiarComida" />
        <div class="selector-retiro" role="group" aria-label="Tipo de retiro">
          <button class="btn-retiro" :class="{ activo: modoRetiro === 'individual' }" @click="irAModoIndividual">
            👤 Persona individual
          </button>
          <button class="btn-retiro" :class="{ activo: modoRetiro === 'sector' }" @click="irAModoSector">
            👥 Grupo por sector
          </button>
        </div>
      </div>

      <!-- búsqueda (izq) + retiro (der) -->
      <div class="columnas">
        <section class="panel">
          <template v-if="modoRetiro === 'individual'">
            <div class="modos">
              <button class="btn-modo" :class="{ activo: kiosk.modoBusqueda === 'dni' }"
                      @click="kiosk.cambiarModo('dni')">Buscar por DNI</button>
              <button class="btn-modo" :class="{ activo: kiosk.modoBusqueda === 'nombre' }"
                      @click="kiosk.cambiarModo('nombre')">Buscar por nombre</button>
              </div>
                  <input
                    class="campo"
                    :value="kiosk.texto"
                    :readonly="kiosk.modoBusqueda === 'dni'"
                    :inputmode="kiosk.modoBusqueda === 'dni' ? 'none' : 'text'"
                    :placeholder="kiosk.modoBusqueda === 'dni' ? 'DNI (7 u 8 dígitos)' : 'Nombre o apellido'"
                    :aria-invalid="Boolean(kiosk.validacion.error)"
                    autocomplete="off"
                    @input="alEscribir"
                    @keyup.enter="kiosk.buscar()"
                  />
                  <p v-if="kiosk.validacion.error || kiosk.errorBusqueda" class="error" role="alert">
                    ⚠ {{ kiosk.validacion.error || kiosk.errorBusqueda }}
                  </p>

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
                            :class="{ activo: kiosk.sectorId === s.id }" @click="kiosk.buscarPorSector(s.id)">
                      {{ s.nombre }}
                    </button>
                  </div>
                  <button v-if="kiosk.resultados.length" class="btn-buscar" @click="kiosk.seleccionarTodos()">
                    Seleccionar todos ({{ kiosk.resultados.length }})
                  </button>
                </template>

              <p v-if="kiosk.buscando">Buscando…</p>
              <p v-else-if="kiosk.busquedaHecha && !kiosk.resultados.length">
                No se encontraron personas con comidas autorizadas hoy.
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
      <DaySummary v-else :resumen="kiosk.resumenDia" />   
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
  min-height: 60px; 
  font-size: 1.6rem; 
  padding: 0 1rem; 
  border: 2px solid #ccc; 
  border-radius: 12px; 
}
.campo[aria-invalid='true'] { 
  border-color: #c0392b; 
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


@media (min-width: 768px) and (max-width: 1024px) {   /* tablet */
  .columnas { grid-template-columns: 1fr 1fr; }
  .kiosco { padding: 0.75rem; }
}
@media (max-width: 767px) {                           /* móvil */
  .columnas { grid-template-columns: 1fr; }
  .kiosco-header { flex-direction: column; align-items: stretch; gap: 0.5rem; }
  .header-derecha { flex-wrap: wrap; }
  .kiosco { padding: 0.5rem; }
}
</style>