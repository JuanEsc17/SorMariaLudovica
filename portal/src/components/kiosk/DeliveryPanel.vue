<script setup>
import { ref, watch } from 'vue'
import { useKioskStore } from '@/stores/kiosk'
import { DNI_MIN, DNI_MAX } from '@/utils/validaciones'

defineProps({ conectado: { type: Boolean, default: true } })
const kiosk = useKioskStore()
const revisando = ref(false)   // false = armando el retiro, true = pantalla de resumen

// Si el retiro queda vacío (inactividad, entrega exitosa, quitar a todos),
// se vuelve al paso de armado para que la próxima persona no caiga en el resumen.
watch(() => kiosk.seleccionadas.length, (n) => {
  if (!n) revisando.value = false
})

function nombreResponsable() {
  const r = kiosk.responsable
  if (r.tipo === 'tercero') return `${r.tercero.apellido}, ${r.tercero.nombre} (tercero, DNI ${r.tercero.dni})`
  if (!kiosk.requiereResponsable) {
    const p = kiosk.seleccionadas[0]?.persona
    return p ? `${p.apellido}, ${p.nombre}` : ''
  }
  const item = kiosk.seleccionadas.find((i) => i.persona.id === r.personaId)
  return item ? `${item.persona.apellido}, ${item.persona.nombre}` : ''
}

function esResponsable(personaId) {
  const r = kiosk.responsable
  if (r.tipo === 'persona') return r.personaId === personaId
  return !kiosk.requiereResponsable && r.tipo !== 'tercero'
}
// Campos del tercero que el usuario ya dejó (blur): recién ahí se avisa si están incompletos.
const tocado = ref({ dni: false, nombre: false, apellido: false })

// Cada vez que se elige otro responsable, se empieza de cero.
watch(() => kiosk.responsable.tipo, () => {
  tocado.value = { dni: false, nombre: false, apellido: false }
})

// Mensaje de error de un campo del tercero:
// - formato inválido (letras, demasiado largo): al instante, viene del store
// - incompleto o vacío: solo después de salir del campo
function errorTercero(campo) {
  const valor = kiosk.responsable.tercero[campo].trim()
  if (kiosk.erroresTercero[campo]) return kiosk.erroresTercero[campo]
  if (!tocado.value[campo]) return ''
  if (campo === 'dni' && valor.length < DNI_MIN) return `El DNI debe tener ${DNI_MIN} u ${DNI_MAX} dígitos.`
  if (campo !== 'dni' && !valor) return `Ingresá el ${campo} de quien retira.`
  return ''
}

async function confirmar() {
  await kiosk.confirmarEntrega()
  revisando.value = false
}
</script>

<template>
  <section class="panel-retiro">
    <h2>Retiro: {{ kiosk.comida }}</h2>

    <p v-if="!kiosk.seleccionadas.length" class="vacio">Agregá personas para armar el retiro.</p>

    <!-- 1. Armado -->
    <template v-else-if="!revisando">
      <ul class="lista">
        <li v-for="i in kiosk.seleccionadas" :key="i.persona.id" class="fila">
          <span>{{ i.persona.apellido }}, {{ i.persona.nombre }} · {{ i.tipo_menu }}</span>
          <button class="btn-quitar" :aria-label="`Quitar a ${i.persona.nombre}`"
                  @click="kiosk.quitarPersona(i.persona.id)">✕</button>
        </li>
      </ul>

      <div class="responsable">
        <h3>¿Quién retira?</h3>
        <div class="opciones">
          <button v-for="i in kiosk.seleccionadas" :key="i.persona.id" class="btn-opcion"
                  :class="{ activo: esResponsable(i.persona.id) }"
                  :aria-pressed="esResponsable(i.persona.id)"
                  @click="kiosk.elegirResponsablePersona(i.persona.id)">
            {{ i.persona.apellido }}, {{ i.persona.nombre }}
          </button>
          <button class="btn-opcion" :aria-pressed="kiosk.responsable.tipo === 'tercero'" :class="{ activo: kiosk.responsable.tipo === 'tercero' }"
                  @click="kiosk.elegirResponsableTercero()">Un tercero</button>
        </div>

        <div v-if="kiosk.responsable.tipo === 'tercero'" class="tercero">
          <label>DNI
            <input v-model="kiosk.responsable.tercero.dni" inputmode="numeric" maxlength="8" autocomplete="off"
                  :aria-invalid="Boolean(errorTercero('dni'))" aria-describedby="err-ter-dni"
                  @blur="tocado.dni = true" />
          </label>
          <p v-if="errorTercero('dni')" id="err-ter-dni" class="error" role="alert">⚠ {{ errorTercero('dni') }}</p>

          <label>Nombre
            <input v-model="kiosk.responsable.tercero.nombre" autocomplete="off"
                  :aria-invalid="Boolean(errorTercero('nombre'))" aria-describedby="err-ter-nombre"
                  @blur="tocado.nombre = true" />
          </label>
          <p v-if="errorTercero('nombre')" id="err-ter-nombre" class="error" role="alert">⚠ {{ errorTercero('nombre') }}</p>

          <label>Apellido
            <input v-model="kiosk.responsable.tercero.apellido" autocomplete="off"
                  :aria-invalid="Boolean(errorTercero('apellido'))" aria-describedby="err-ter-apellido"
                  @blur="tocado.apellido = true" />
          </label>
          <p v-if="errorTercero('apellido')" id="err-ter-apellido" class="error" role="alert">⚠ {{ errorTercero('apellido') }}</p>
        </div>
      </div>
      <p v-if="!kiosk.responsableValido" class="ayuda">
        {{ kiosk.responsable.tipo === 'tercero'
            ? 'Completá DNI, nombre y apellido de quien retira para continuar.'
            : 'Elegí quién retira para continuar.' }}
      </p>
      <button class="btn-principal" :disabled="!kiosk.puedeConfirmar || !conectado" @click="revisando = true">
        Revisar entrega
      </button>
    </template>

    <!-- 2. Resumen antes de confirmar -->
    <template v-else>
      <h3>Confirmá la entrega</h3>
      <p><strong>Comida:</strong> {{ kiosk.comida }}</p>
      <p><strong>Responsable del retiro:</strong> {{ nombreResponsable() }}</p>
      <table class="resumen">
        <thead><tr><th>Persona</th><th>DNI</th><th>Menú</th></tr></thead>
        <tbody>
          <tr v-for="i in kiosk.seleccionadas" :key="i.persona.id">
            <td>{{ i.persona.apellido }}, {{ i.persona.nombre }}</td>
            <td>{{ i.persona.dni }}</td>
            <td>{{ i.tipo_menu }}</td>
          </tr>
        </tbody>
      </table>
      <div class="acciones">
        <button class="btn-secundario" :disabled="kiosk.enviando" @click="revisando = false">Volver</button>
        <button class="btn-principal" :disabled="!kiosk.puedeConfirmar || !conectado" @click="confirmar">
          {{ kiosk.enviando ? 'Registrando…' : 'Confirmar entrega' }}
        </button>
      </div>
    </template>

    <p v-if="kiosk.mensajeExito" class="exito" role="status">✓ {{ kiosk.mensajeExito }}</p>
    <div v-if="kiosk.mensajeError" class="error grande" role="alert">
      <p>✕ {{ kiosk.mensajeError }}</p>
      <button
        v-if="kiosk.puedeReintentar"
        class="btn-principal"
        :disabled="kiosk.enviando || !conectado"
        @click="kiosk.confirmarEntrega()"
      >
        {{ kiosk.enviando ? 'Reintentando…' : 'Reintentar' }}
      </button>
    </div>
  </section>
</template>

<style scoped>
.panel-retiro { 
    background: #fff; 
    border-radius: 14px; 
    padding: 1rem; 
    display: grid; gap: 0.8rem; 
    }
.vacio { 
    color: #666; 
    }
.lista { 
    list-style: none; 
    padding: 0; margin: 0; 
    display: grid; 
    gap: 0.4rem; 
    }
.fila { 
    display: flex; 
    justify-content: space-between; 
    align-items: center; 
    font-size: 1.1rem; 
    }
.btn-quitar { 
    min-width: 48px; 
    min-height: 48px; 
    border: 1px solid #ccc; 
    border-radius: 10px; 
    background: #fff; 
    font-size: 1.2rem; 
    }
.opciones { 
    display: flex; 
    flex-wrap: wrap; 
    gap: 0.5rem; 
    }
.btn-opcion { 
    min-height: 52px; 
    padding: 0 1rem; 
    border: 1px solid #ccc; 
    border-radius: 10px; 
    background: #fff; 
    font-size: 1.05rem; 
    }
.btn-opcion.activo { 
    background: #2f6f68; 
    color: #fff; 
    }
.tercero { 
    display: grid; 
    gap: 0.4rem; 
    }
.tercero input { 
    min-height: 52px; 
    font-size: 1.2rem; 
    padding: 0 0.8rem; 
    border: 1px solid #ccc; 
    border-radius: 10px; 
    width: 100%; 
    }
.resumen { 
    width: 100%; 
    border-collapse: collapse; 
    font-size: 1.1rem; 
    }
.resumen th, .resumen td { 
    text-align: left; 
    padding: 0.5rem; 
    border-bottom: 1px solid #eee; 
    }
.acciones { 
    display: flex; 
    gap: 0.6rem; 
    }
.btn-principal { 
    flex: 1; 
    min-height: 60px; 
    border: none; 
    border-radius: 12px; 
    background: #2f6f68; 
    color: #fff; font-size: 1.2rem; 
    font-weight: 600; 
    }
.btn-principal:disabled { 
    background: #a9c3c0; 
    }
.btn-secundario { 
    min-height: 60px; 
    padding: 0 1.5rem; 
    border: 1px solid #ccc; 
    border-radius: 12px; 
    background: #fff; 
    font-size: 1.1rem; 
    }
.exito { 
    background: #e3f4e8; 
    color: #1e6b36; 
    padding: 1rem; 
    border-radius: 12px; 
    font-size: 1.3rem; 
    font-weight: 700; 
    margin: 0; 
    }
.error { 
    color: #c0392b; 
    font-weight: 600; 
    margin: 0; 
    }
.error.grande { 
    background: #fbe4e2; 
    padding: 1rem; 
    border-radius: 12px; 
    font-size: 1.15rem; 
    }
.btn-secundario:disabled {
    color: #999;
    border-color: #e0e0e0;
}
.ayuda { color: #555; margin: 0; font-size: 1rem; }
@media (max-width: 767px) {
  .panel-retiro { padding: 0.75rem; }
  .fila { gap: 0.5rem; }
  .resumen { font-size: 0.95rem; }
  .resumen th, .resumen td { padding: 0.4rem 0.3rem; overflow-wrap: anywhere; }
  .opciones .btn-opcion { flex: 1 1 100%; }
}
h2 {
    font-size: 1.5rem;
    font-weight: 700;
    text-transform: capitalize;   /* "Retiro: Desayuno" */
}
h3 {
    font-size: 1.2rem;
    font-weight: 700;
    margin-bottom: 0.5rem;
}
.resumen th { font-weight: 700; }
</style>