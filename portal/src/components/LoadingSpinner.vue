<script setup>
defineProps({
  overlay: { type: Boolean, default: false },
  text: { type: String, default: 'Cargando...' },
  skeleton: { type: Boolean, default: false },
  rows: { type: Number, default: 3 },
})
</script>

<template>
  <div v-if="skeleton" class="skeleton-group" role="status" aria-label="Cargando contenido">
    <div v-for="n in rows" :key="n" class="skeleton-line" />
  </div>
  <div v-else :class="['spinner-wrap', { 'spinner-overlay': overlay }]" role="status" aria-live="polite">
    <span class="spinner" aria-hidden="true" />
    <span v-if="text" class="spinner-text">{{ text }}</span>
  </div>
</template>

<style scoped>
.spinner-wrap { display: inline-flex; align-items: center; gap: 0.6rem; color: #14463f; }
.spinner-overlay {
  position: fixed;
  inset: 0;
  z-index: 9000;
  background: rgba(232, 239, 236, 0.75);
  justify-content: center;
  flex-direction: column;
}
.spinner {
  width: 24px;
  height: 24px;
  border: 3px solid #cbd5e1;
  border-top-color: #14463f;
  border-radius: 50%;
  animation: spin 0.7s linear infinite;
}
.spinner-text { font-size: 0.9rem; font-weight: 600; }
.skeleton-group { display: flex; flex-direction: column; gap: 0.6rem; }
.skeleton-line {
  height: 18px;
  border-radius: 6px;
  background: linear-gradient(90deg, #e2e8f0 25%, #f1f5f9 50%, #e2e8f0 75%);
  background-size: 200% 100%;
  animation: pulse 1.2s ease-in-out infinite;
}
@keyframes spin { to { transform: rotate(360deg); } }
@keyframes pulse { 0% { background-position: 200% 0; } 100% { background-position: -200% 0; } }
</style>