<script setup>
defineProps({
  resumen: { type: Object, default: null },
  error: { type: String, default: '' },
})
const emit = defineEmits(['reintentar'])
</script>

<template>
  <section class="resumen-dia">
    <h2>Resumen del día</h2>
    <div v-if="error" class="error" role="alert">
      <p>✕ {{ error }}</p>
      <button class="btn-reintentar" @click="emit('reintentar')">Reintentar</button>
    </div>
    <p v-else-if="!resumen">Cargando…</p>
    <p v-else-if="!resumen.por_comida?.length" class="vacio">No hay comidas autorizadas para hoy.</p>
    <template v-else>
      <p class="totales">
        Autorizadas: <strong>{{ resumen.total_autorizadas }}</strong> ·
        Entregadas: <strong>{{ resumen.total_entregadas }}</strong> ·
        Pendientes: <strong>{{ resumen.total_pendientes }}</strong>
      </p>
      <div class="tabla-scroll">
      <table>
        <thead><tr><th>Comida</th><th>Menú</th><th>Autorizadas</th><th>Entregadas</th><th>Pendientes</th></tr></thead>
        <tbody>
          <template v-for="c in resumen.por_comida" :key="c.tipo_comida">
            <tr class="fila-comida">
              <td>{{ c.tipo_comida }}</td><td>Total</td>
              <td>{{ c.autorizadas }}</td><td>{{ c.entregadas }}</td><td>{{ c.pendientes }}</td>
            </tr>
            <tr v-for="m in c.por_menu" :key="`${c.tipo_comida}-${m.tipo_menu.id}`">
              <td></td><td>{{ m.tipo_menu.nombre }}</td>
              <td>{{ m.autorizadas }}</td><td>{{ m.entregadas }}</td><td>{{ m.pendientes }}</td>
            </tr>
          </template>
        </tbody>
      </table>
      </div>
    </template>
  </section>
</template>

<style scoped>
.resumen-dia { 
    background: #fff; 
    border-radius: 14px; 
    padding: 1rem; 
}
.totales { 
    font-size: 1.2rem; 
}
table { 
    width: 100%; 
    border-collapse: collapse; 
    font-size: 1.05rem; 
}
th, td { 
    text-align: left; 
    padding: 0.5rem; 
    border-bottom: 1px solid #eee; 
    text-transform: capitalize; 
}
.fila-comida { 
    background: #f4f6f5; 
    font-weight: 700; 
    }

.error {
    background: #fbe4e2;
    color: #9b2c22;
    font-weight: 600;
    padding: 1rem;
    border-radius: 12px;
}
.btn-reintentar {
    min-height: 52px;
    padding: 0 1.25rem;
    border: none;
    border-radius: 10px;
    background: #2f6f68;
    color: #fff;
    font-size: 1.05rem;
}
.tabla-scroll { overflow-x: auto; }   /* scrollea la tabla, no la página */

@media (max-width: 767px) {
  .resumen-dia { padding: 0.75rem; }
  .totales { font-size: 1.05rem; }
  table { font-size: 0.95rem; }
  th, td { padding: 0.4rem 0.3rem; }
}
h2 {
    font-size: 1.5rem;
    font-weight: 700;
    margin-bottom: 0.75rem;
}
.totales { margin-bottom: 1rem; }
th { font-weight: 700; }
.vacio { color: #666; }
</style>
