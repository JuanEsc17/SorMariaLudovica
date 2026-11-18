<script setup>
defineProps({ resumen: { type: Object, default: null } })
</script>

<template>
  <section class="resumen-dia">
    <h2>Resumen del día</h2>
    <p v-if="!resumen">Cargando…</p>
    <template v-else>
      <p class="totales">
        Autorizadas: <strong>{{ resumen.total_autorizadas }}</strong> ·
        Entregadas: <strong>{{ resumen.total_entregadas }}</strong> ·
        Pendientes: <strong>{{ resumen.total_pendientes }}</strong>
      </p>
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
</style>
