<script setup>
import { useToast } from '@/composables/useToast'

const { toasts, removeToast } = useToast()
</script>

<template>
  <div class="toast-stack" aria-live="polite">
    <div
      v-for="t in toasts"
      :key="t.id"
      :class="['toast', `toast--${t.type}`]"
      role="status"
    >
      <span>{{ t.message }}</span>
      <button
        type="button"
        class="toast-close"
        aria-label="Cerrar notificación"
        @click="removeToast(t.id)"
      >
        ×
      </button>
    </div>
  </div>
</template>

<style scoped>
.toast-stack {
  position: fixed;
  top: 1rem;
  right: 1rem;
  z-index: 9999;
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  max-width: 360px;
}
.toast {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  padding: 0.75rem 1rem;
  border-radius: 8px;
  font-size: 0.9rem;
  font-weight: 500;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.12);
  border-left: 4px solid;
}
.toast--success { background: #ecfdf5; color: #065f46; border-color: #10b981; }
.toast--warning { background: #fffbeb; color: #92400e; border-color: #f59e0b; }
.toast--error { background: #fef2f2; color: #991b1b; border-color: #ef4444; }
.toast--info { background: #eff6ff; color: #1e40af; border-color: #3b82f6; }
.toast-close {
  background: none;
  border: none;
  color: inherit;
  font-size: 1.2rem;
  line-height: 1;
  cursor: pointer;
}
</style>