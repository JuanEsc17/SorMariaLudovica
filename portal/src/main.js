import './assets/main.css'

import { createApp } from 'vue'
import { createPinia } from 'pinia'

import App from './App.vue'
import router from './router'
import { useAuthStore } from '@/stores/auth'

const app = createApp(App)

app.use(createPinia())
app.use(router)

// Escuchar el evento global de sesión caducada / no autorizada.
// Sincroniza el store de Pinia y redirige al login sin rebotes.
window.addEventListener('auth:unauthorized', () => {
  const authStore = useAuthStore()
  authStore.logoutLocal()
  if (!window.location.pathname.includes('/login')) {
    router.push('/login')
  }
})

app.mount('#app')
