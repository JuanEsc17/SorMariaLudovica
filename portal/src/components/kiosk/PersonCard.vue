<script setup>
import { computed } from 'vue'

const props = defineProps({
  item: { type: Object, required: true },        // un item de /authorized-meals
  comida: { type: String, required: true },      // comida en curso
  seleccionada: { type: Boolean, default: false },
})
const emit = defineEmits(['agregar'])

const COMIDAS = [
  { valor: 'desayuno', texto: 'Desayuno' },
  { valor: 'almuerzo', texto: 'Almuerzo' },
  { valor: 'merienda', texto: 'Merienda' },
  { valor: 'cena', texto: 'Cena' },
]
// Cada estado tiene color (clase), ícono y texto: se entiende aunque no se vean los colores.
const ESTADOS = {
  pendiente: { texto: 'Autorizada', icono: '✓', clase: 'estado-pendiente' },
  entregada: { texto: 'Entregada', icono: '●', clase: 'estado-entregada' },
  no_autorizada: { texto: 'No autorizada', icono: '✕', clase: 'estado-no' },
}

const persona = computed(() => props.item.persona)
const iniciales = computed(() => `${persona.value.nombre[0]}${persona.value.apellido[0]}`.toUpperCase())
const estadoActual = computed(() => props.item.comidas[props.comida])
const puedeAgregar = computed(() => estadoActual.value === 'pendiente' && !props.seleccionada)

// Artículo y terminación de cada comida, para que los mensajes concuerden en género.
const GENERO = {
  desayuno: { articulo: 'el', terminacion: 'o' },
  almuerzo: { articulo: 'el', terminacion: 'o' },
  merienda: { articulo: 'la', terminacion: 'a' },
  cena: { articulo: 'la', terminacion: 'a' },
}

// Explica por qué no se puede agregar (no alcanza con deshabilitar el botón).
const motivo = computed(() => {
  const { articulo, terminacion } = GENERO[props.comida]
  if (props.seleccionada) return 'Ya está incluida en el retiro.'
  if (estadoActual.value === 'entregada') return `Ya retiró ${articulo} ${props.comida} de hoy.`
  if (estadoActual.value === 'no_autorizada') {
    return `No tiene ${articulo} ${props.comida} autorizad${terminacion} hoy.`
  }
  return ''
})


</script>

<template>
  <article class="tarjeta">
    <div class="cabecera">
      <span class="avatar" aria-hidden="true">{{ iniciales }}</span>
      <div>
        <p class="nombre">{{ persona.apellido }}, {{ persona.nombre }}</p>
        <p class="dni">DNI {{ persona.dni }}</p>
        <p class="detalle">{{ item.sector }} · Menú: <strong>{{ item.tipo_menu }}</strong></p>
      </div>
    </div>

    <ul class="comidas">
      <li
        v-for="c in COMIDAS"
        :key="c.valor"
        class="comida"
        :class="[ESTADOS[item.comidas[c.valor]].clase, { actual: c.valor === comida }]"
      >
        <span class="icono" aria-hidden="true">{{ ESTADOS[item.comidas[c.valor]].icono }}</span>
        <span class="nombre-comida">{{ c.texto }}</span>
        <span class="texto-estado">{{ ESTADOS[item.comidas[c.valor]].texto }}</span>
      </li>
    </ul>

    <button class="btn-agregar" :disabled="!puedeAgregar" @click="emit('agregar', item)">
      {{ seleccionada ? 'Incluida' : 'Agregar al retiro' }}
    </button>
    <p v-if="motivo" class="motivo">{{ motivo }}</p>
  </article>
</template>

<style scoped>
.tarjeta { background: #fff; border: 1px solid #ddd; border-radius: 14px; padding: 1rem; }
.cabecera { display: flex; gap: 1rem; align-items: center; }
.avatar {
  width: 56px; height: 56px; border-radius: 50%;
  display: grid; place-items: center;
  background: #e8e6f7; font-weight: 700;
}
.nombre { font-size: 1.5rem; font-weight: 700; margin: 0; }
.dni { font-size: 1.3rem; font-weight: 600; margin: 0; }
.detalle { margin: 0.2rem 0 0; color: #555; }
.comidas {
  list-style: none; padding: 0; margin: 1rem 0;
  display: grid; grid-template-columns: repeat(4, 1fr); gap: 0.5rem;
}
.comida {
  border-radius: 10px; padding: 0.6rem; text-align: center;
  border: 2px solid transparent; display: flex; flex-direction: column; gap: 0.2rem;
}
.comida.actual { border-color: #222; }
.icono { font-size: 1.4rem; }
.nombre-comida { font-weight: 700; }
.estado-pendiente { background: #e3f4e8; color: #1e6b36; }
.estado-entregada { background: #ececec; color: #444; }
.estado-no { background: #fbe4e2; color: #9b2c22; }
.btn-agregar {
  width: 100%; min-height: 56px; border: none; border-radius: 12px;
  background: #2f6f68; color: #fff; font-size: 1.15rem; font-weight: 600; cursor: pointer;
}
.btn-agregar:disabled { background: #b9c9c7; cursor: not-allowed; }
.motivo { margin: 0.5rem 0 0; color: #9b2c22; font-weight: 600; }
@media (max-width: 767px) {
  .tarjeta { padding: 0.75rem; }
  .comidas { grid-template-columns: 1fr 1fr; }
  .nombre { font-size: 1.3rem; overflow-wrap: anywhere; }
  .avatar { flex-shrink: 0; }
}
</style>
