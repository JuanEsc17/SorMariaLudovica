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
  position: sticky;      /* queda pegado arriba aunque se haga scroll */
  top: 0;
  z-index: 20;           /* por encima del resto del contenido */
  background: #c0392b;
  color: #fff;
  font-weight: 700;
  font-size: 1.15rem;
  padding: 0.9rem 1rem;
  border-radius: 0 0 12px 12px;
  margin: -1rem -1.5rem 1rem;   /* compensa el padding de .kiosco: ocupa todo el ancho */
  text-align: center;
}

@media (min-width: 768px) and (max-width: 1024px) {
  .banner { margin: -0.75rem -0.75rem 0.75rem; }
}
@media (max-width: 767px) {
  .banner { margin: -0.5rem -0.5rem 0.5rem; font-size: 1rem; }
}
</style>