<script setup>
defineProps({ conectado: { type: Boolean, required: true } })
</script>

<template>
  <div v-if="!conectado" class="banner" role="alert">
    ⚠ Sin conexión con el servidor. Las entregas no se pueden registrar hasta que vuelva la conexión.
  </div>
</template>

<style scoped>
.banner {
  background: #c0392b; color: #fff; font-weight: 700; font-size: 1.15rem;
  padding: 0.9rem 1rem; border-radius: 12px; margin-bottom: 1rem;
}
</style>