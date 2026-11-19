<script setup>
// v-model: el padre pasa la comida seleccionada y escucha cuando cambia.
defineProps({ modelValue: { type: String, required: true } })
const emit = defineEmits(['update:modelValue'])

const COMIDAS = [
  { valor: 'desayuno', texto: 'Desayuno' },
  { valor: 'almuerzo', texto: 'Almuerzo' },
  { valor: 'merienda', texto: 'Merienda' },
  { valor: 'cena', texto: 'Cena' },
]
</script>

<template>
  <div class="selector" role="group" aria-label="Comida en curso">
    <button
      v-for="c in COMIDAS"
      :key="c.valor"
      class="btn-comida"
      :class="{ activa: modelValue === c.valor }"
      :aria-pressed="modelValue === c.valor"
      @click="emit('update:modelValue', c.valor)"
    >
      {{ c.texto }}
    </button>
  </div>
</template>

<style scoped>
.selector {
  display: inline-flex;
  gap: 0.5rem;
  background: #fff;
  padding: 0.4rem;
  border-radius: 12px;
  border: 1px solid #ddd;
}
.btn-comida {
  min-height: 52px;
  min-width: 110px;
  border: none;
  border-radius: 10px;
  background: transparent;
  font-size: 1.05rem;
  font-weight: 600;
  cursor: pointer;
}
.btn-comida.activa { background: #2f6f68; color: #fff; }
@media (max-width: 767px) {   /* móvil: 2 x 2, cada comida es un botón con borde */
  .selector {
    display: grid;
    grid-template-columns: 1fr 1fr;
    width: 100%;
    background: transparent;   /* saca la caja blanca de afuera */
    border: none;
    padding: 0;
  }
  .btn-comida {
    min-width: 0;
    background: #fff;
    border: 1px solid #ccc;
  }
  .btn-comida.activa { border-color: #2f6f68; }
}
</style>