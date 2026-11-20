<script setup>
defineProps({ entregas: { type: Array, default: () => [] } })

function hora(iso) {
  return iso ? new Date(iso).toLocaleTimeString('es-AR', { hour: '2-digit', minute: '2-digit' }) : ''
}
</script>

<template>
  <section class="recientes">
    <h2>Entregas del turno</h2>
    <p v-if="!entregas.length" class="vacio">Todavía no hay entregas registradas.</p>
    <ul v-else>
      <li v-for="e in entregas" :key="e.id">
        <strong>{{ hora(e.fecha_hora) }}</strong> ·
        {{ e.cantidad_personas }} persona(s) ·
        retiró {{ e.responsable?.apellido }}, {{ e.responsable?.nombre }}
        <span v-if="e.responsable?.tercero">(tercero)</span>
      </li>
    </ul>
  </section>
</template>

<style scoped>
.recientes { 
    background: #fff; 
    border-radius: 14px; 
    padding: 1rem; 
}
ul { 
    list-style: none; 
    padding: 0; margin: 0; 
    display: grid; gap: 0.5rem; 
    font-size: 1.05rem; 
}
.vacio { 
    color: #666; 
}
h2 {
    font-size: 1.5rem;
    font-weight: 700;
    margin-bottom: 0.75rem;
}
</style>