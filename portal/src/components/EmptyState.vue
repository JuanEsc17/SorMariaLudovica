<script setup>
defineProps({
  title: { type: String, default: 'No se encontraron resultados' },
  subtitle: { type: String, default: '' },
  icon: { type: String, default: '📭' },
})
</script>

<template>
  <div class="empty-state">
    <div class="empty-icon" aria-hidden="true">{{ icon }}</div>
    <h3>{{ title }}</h3>
    <p v-if="subtitle">{{ subtitle }}</p>
    <div v-if="$slots.default" class="empty-actions">
      <slot />
    </div>
  </div>
</template>

<style scoped>
.empty-state {
  background: #fff;
  border: 1px dashed #cbd5e1;
  border-radius: 10px;
  padding: 2.25rem 1.5rem;
  text-align: center;
  color: #64748b;
}
.empty-icon { font-size: 2rem; margin-bottom: 0.5rem; }
.empty-state h3 { margin: 0; color: #0f172a; font-size: 1.05rem; }
.empty-state p { margin: 0.4rem 0 0; font-size: 0.9rem; }
.empty-actions { margin-top: 1rem; }
</style>