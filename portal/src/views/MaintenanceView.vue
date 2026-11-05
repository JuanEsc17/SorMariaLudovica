<script setup>
import { ref, onMounted, onBeforeUnmount } from 'vue'
import { useRouter } from 'vue-router'
import { useConfigStore } from '@/stores/config'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const configStore = useConfigStore()
const authStore = useAuthStore()

const checking = ref(false)
let pollingInterval = null

// Verifica el estado del sistema contra la API
async function verificarEstado() {
  checking.value = true
  try {
    const data = await configStore.fetchConfig()

    // Si el modo mantenimiento ya se desactivó, reanuda la operación
    if (data && !data.modo_mantenimiento) {
      if (authStore.isAuthenticated) {
        router.push(authStore.getRutaInicialPorRol())
      } else {
        router.push('/login')
      }
    }
  } catch (err) {
    console.warn('Aún no responde el servidor:', err)
  } finally {
    checking.value = false
  }
}

async function handleLogout() {
  await authStore.logout()
  router.push('/login')
}

// Inicia polling cada 15 segundos para auto-restaurar cuando termine el mantenimiento
onMounted(() => {
  verificarEstado()
  pollingInterval = setInterval(verificarEstado, 15000)
})

onBeforeUnmount(() => {
  if (pollingInterval) {
    clearInterval(pollingInterval)
  }
})
</script>

<template>
  <div class="maintenance-container">
    <div class="maintenance-card">
      <!-- Badge de Estado -->
      <span class="badge">503 · MODO MANTENIMIENTO</span>
      
      <!-- Icono ilustrativo -->
      <div class="icon-wrapper">
        <svg xmlns="http://www.w3.org/2000/svg" width="38" height="38" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"></path>
        </svg>
      </div>

      <h1>Sistema en Mantenimiento</h1>
      
      <!-- Mensaje configurado por el Administrador -->
      <p class="maintenance-message">
        {{ configStore.mensajeMantenimiento || 'El sistema se encuentra en mantenimiento programado. Por favor, aguarde unos momentos.' }}
      </p>

      <p class="subtext">
        La pantalla se actualizará automáticamente cuando el servicio esté disponible.
      </p>

      <!-- Botones de Acción -->
      <div class="actions">
        <button 
          @click="verificarEstado" 
          class="btn btn-primary" 
          :disabled="checking"
        >
          <span v-if="checking" class="spinner"></span>
          <span>{{ checking ? 'Verificando...' : 'Reintentar ahora' }}</span>
        </button>

        <button 
          v-if="authStore.isAuthenticated" 
          @click="handleLogout" 
          class="btn btn-secondary"
        >
          Cerrar sesión
        </button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.maintenance-container {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background-color: #e8efec;
  font-family: 'Figtree', system-ui, sans-serif;
  padding: 1.5rem;
}

.maintenance-card {
  background: white;
  padding: 2.5rem;
  border-radius: 12px;
  max-width: 480px;
  width: 100%;
  text-align: center;
  box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);
  border: 1px solid #e2e8f0;
}

.badge {
  display: inline-block;
  background-color: #fef3c7;
  color: #b45309;
  font-size: 0.75rem;
  font-weight: 700;
  padding: 0.35rem 0.75rem;
  border-radius: 9999px;
  margin-bottom: 1.25rem;
  letter-spacing: 0.05em;
}

.icon-wrapper {
  color: #d97706;
  margin-bottom: 1rem;
  display: flex;
  justify-content: center;
}

h1 {
  font-size: 1.35rem;
  font-weight: 700;
  color: #0f172a;
  margin: 0 0 1rem 0;
}

.maintenance-message {
  color: #334155;
  font-size: 1rem;
  font-weight: 500;
  line-height: 1.6;
  margin-bottom: 0.75rem;
  background-color: #f8fafc;
  padding: 1rem;
  border-radius: 8px;
  border-left: 3px solid #d97706;
  text-align: left;
}

.subtext {
  color: #94a3b8;
  font-size: 0.8125rem;
  margin-bottom: 2rem;
}

.actions {
  display: flex;
  gap: 1rem;
  justify-content: center;
}

.btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  padding: 0.65rem 1.25rem;
  border-radius: 6px;
  font-size: 0.875rem;
  font-weight: 600;
  cursor: pointer;
  border: none;
  transition: opacity 0.2s,
}
</style>