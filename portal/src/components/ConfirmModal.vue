<script setup>
import { onMounted, onBeforeUnmount } from 'vue'

const props = defineProps({
  open: { type: Boolean, default: false },
  title: { type: String, default: 'Confirmar acción' },
  message: { type: String, required: true },
  confirmText: { type: String, default: 'Confirmar' },
  cancelText: { type: String, default: 'Cancelar' },
  danger: { type: Boolean, default: false },
  loading: { type: Boolean, default: false },
})

const emit = defineEmits(['confirm', 'cancel'])

function handleCancel() {
  if (!props.loading) emit('cancel')
}

function onKeydown(e) {
  if (e.key === 'Escape' && props.open) handleCancel()
}

onMounted(() => window.addEventListener('keydown', onKeydown))
onBeforeUnmount(() => window.removeEventListener('keydown', onKeydown))
</script>

<template>
  <div v-if="open" class="modal-backdrop" @click.self="handleCancel">
    <div class="modal-card" role="dialog" aria-modal="true" :aria-label="title">
      <h3>{{ title }}</h3>
      <p>{{ message }}</p>
      <div class="modal-actions">
        <button type="button" class="btn-cancel" :disabled="loading" @click="handleCancel">
          {{ cancelText }}
        </button>
        <button
          type="button"
          :class="['btn-confirm', { 'btn-danger': danger }]"
          :disabled="loading"
          @click="emit('confirm')"
        >
          {{ loading ? 'Procesando...' : confirmText }}
        </button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.modal-backdrop {
  position: fixed;
  inset: 0;
  z-index: 9500;
  background: rgba(15, 23, 42, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 1rem;
}
.modal-card {
  background: #fff;
  border-radius: 12px;
  padding: 1.5rem;
  max-width: 420px;
  width: 100%;
  box-shadow: 0 10px 25px rgba(0, 0, 0, 0.15);
}
.modal-card h3 { margin: 0 0 0.5rem; color: #0f172a; font-size: 1.15rem; }
.modal-card p { margin: 0 0 1.25rem; color: #475569; font-size: 0.95rem; line-height: 1.5; }
.modal-actions { display: flex; justify-content: flex-end; gap: 0.6rem; }
.btn-cancel, .btn-confirm {
  padding: 0.55rem 1rem;
  border-radius: 6px;
  font-weight: 600;
  font-size: 0.9rem;
  border: none;
  cursor: pointer;
}
.btn-cancel { background: #e2e8f0; color: #334155; }
.btn-confirm { background: #14463f; color: #fff; }
.btn-danger { background: #dc2626; }
button:disabled { opacity: 0.6; cursor: not-allowed; }
</style>