<script setup>
import { computed, onMounted, onBeforeUnmount } from 'vue'
import { useRoute, useRouter, RouterView } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useConfigStore } from '@/stores/config'
import AppLayout from './views/AppLayout.vue'
import ToastContainer from './components/ToastContainer.vue'

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()
const configStore = useConfigStore()

// El layout con la barra superior y navegación solo se muestra en rutas autenticadas
const requiereLayout = computed(() => {
  return route.meta?.requiresAuth === true && !route.meta?.kiosk
})

function onUnauthorized() {
  authStore.logoutLocal()
  if (route.path !== '/login') {
    router.push({ path: '/login', query: { redirect: route.fullPath } })
  }
}

function onMaintenance(e) {
  configStore.modoMantenimiento = true
  if (e.detail) configStore.mensajeMantenimiento = e.detail
  configStore.loaded = true
  if (route.path !== '/mantenimiento') {
    router.push('/mantenimiento')
  }
}

onMounted(() => {
  window.addEventListener('auth:unauthorized', onUnauthorized)
  window.addEventListener('app:maintenance', onMaintenance)
})

onBeforeUnmount(() => {
  window.removeEventListener('auth:unauthorized', onUnauthorized)
  window.removeEventListener('app:maintenance', onMaintenance)
})
</script>

<template>
  <ToastContainer />
  <AppLayout v-if="requiereLayout">
    <RouterView />
  </AppLayout>
  <RouterView v-else />
</template>