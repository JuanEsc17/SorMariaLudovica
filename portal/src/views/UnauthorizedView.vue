<script setup>
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const authStore = useAuthStore()

async function handleLogout() {
  await authStore.logout()
  router.push('/login')
}
</script>

<template>
  <div class="unauthorized-container">
    <div class="unauthorized-card">
      <span class="badge">403 · ACCESO DENEGADO</span>
      <h1>No tenés permisos para acceder a esta sección</h1>
      <p>
        Tu rol actual <strong>({{ authStore.userRole || 'Sin rol' }})</strong> no tiene las autorizaciones necesarias para visualizar esta pantalla.
      </p>
      <div class="actions">
        <button @click="router.push('/')" class="btn btn-primary">Ir al inicio</button>
        <button @click="handleLogout" class="btn btn-secondary">Cerrar sesión</button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.unauthorized-container {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background-color: #e8efec;
  font-family: 'Figtree', system-ui, sans-serif;
  padding: 1.5rem;
}
.unauthorized-card {
  background: white;
  padding: 2.5rem;
  border-radius: 12px;
  max-width: 480px;
  text-align: center;
  box-shadow: 0 4px 6px -1px rgba(0,0,0,0.05);
  border: 1px solid #e2e8f0;
}
.badge {
  display: inline-block;
  background-color: #fee2e2;
  color: #dc2626;
  font-size: 0.75rem;
  font-weight: 700;
  padding: 0.3rem 0.6rem;
  border-radius: 9999px;
  margin-bottom: 1rem;
}
h1 {
  font-size: 1.35rem;
  color: #0f172a;
  margin: 0 0 1rem 0;
}
p {
  color: #64748b;
  font-size: 0.95rem;
  line-height: 1.5;
  margin-bottom: 2rem;
}
.actions {
  display: flex;
  gap: 1rem;
  justify-content: center;
}
.btn {
  padding: 0.65rem 1.25rem;
  border-radius: 6px;
  font-size: 0.875rem;
  font-weight: 600;
  cursor: pointer;
  border: none;
}
.btn-primary {
  background-color: #15803d;
  color: white;
}
.btn-secondary {
  background-color: #e2e8f0;
  color: #334155;
}
</style>

