import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useConfigStore } from '@/stores/config'
import HomeView from '../views/HomeView.vue'
import LoginView from '../views/LoginView.vue'
import UnauthorizedView from '../views/UnauthorizedView.vue'
import MaintenanceView from '../views/MaintenanceView.vue'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/login',
      name: 'login',
      component: LoginView,
      meta: { guestOnly: true },
    },
    {
      path: '/mantenimiento',
      name: 'mantenimiento',
      component: MaintenanceView,
    },
    {
      path: '/unauthorized',
      name: 'unauthorized',
      component: UnauthorizedView,
    },
    {
      path: '/',
      name: 'home',
      component: HomeView,
      meta: { requiresAuth: true },
    },
    // Rutas operativas por rol
    {
      path: '/pedidos',
      name: 'pedidos',
      component: () => import('../views/RequestCreateView.vue'),
      meta: { requiresAuth: true, roles: ['Jefe de Servicio'] },
    },
    {
      path: '/mis-pedidos',
      name: 'mis-pedidos',
      component: () => import('../views/RequestHistoryView.vue'),
      meta: { requiresAuth: true, roles: ['Jefe de Servicio'] },
    },
    {
      path: '/autorizaciones',
      name: 'autorizaciones',
      component: () => import('../views/AuthorizationsView.vue'),
      meta: { requiresAuth: true, roles: ['Servicio de Alimentacion', 'Servicio de Alimentación'] },
    },
    {
      path: '/alimentacion/reportes',
      name: 'reportes',
      component: () => import('../views/ReportsView.vue'),
      meta: { requiresAuth: true, roles: ['Servicio de Alimentacion', 'Servicio de Alimentación'] },
    },
    {
      path: '/alimentacion/cupos',
      name: 'cupos',
      component: () => import('../views/QuotasView.vue'),
      meta: { requiresAuth: true, roles: ['Servicio de Alimentacion', 'Servicio de Alimentación'] },
    },
    {
      path: '/alimentacion/residentes',
      name: 'almuerzos-residentes',
      component: () => import('../views/ResidentLunchesView.vue'),
      meta: { requiresAuth: true, roles: ['Servicio de Alimentacion', 'Servicio de Alimentación'] },
    },
    {
      path: '/comedor',
      name: 'comedor',
      component: () => import('../views/KioskView.vue'),
      meta: { requiresAuth: true, roles: ['Sector Comedor'], kiosk: true },
    },
    // LA RUTA COMODÍN SIEMPRE VA AL FINAL DE TODO
    {
      path: '/:pathMatch(.*)*',
      redirect: '/',
    },
  ],
})

// Navigation Guard global con carga previa de configuración
router.beforeEach(async (to, from, next) => {
  const configStore = useConfigStore()
  const authStore = useAuthStore()

  // 1. Asegurar que la configuración esté cargada desde la API
  if (!configStore.loaded) {
    await configStore.fetchConfig()
  }

  // 2. Control de Modo Mantenimiento
  if (configStore.isMaintenance) {
    if (to.path !== '/mantenimiento') {
      return next({ path: '/mantenimiento' })
    }
    return next()
  } else {
    // Si el mantenimiento finalizó y estaba en esa pantalla, lo devuelve
    if (to.path === '/mantenimiento') {
      return next({ path: authStore.isAuthenticated ? authStore.getRutaInicialPorRol() : '/login' })
    }
  }

  // 3. Si requiere estar autenticado y no hay sesión iniciada
  if (to.meta.requiresAuth && !authStore.isAuthenticated) {
    return next({ path: '/login', query: { redirect: to.fullPath } })
  }

  // 4. Si es solo para invitados (login) y ya está autenticado
  if (to.meta.guestOnly && authStore.isAuthenticated) {
    // Si apretó la flecha 'Atrás' del navegador estando dentro de la app, cancelamos el retroceso limpiamente
    if (from.name && from.path !== '/login') {
      return next(false)
    }
    const target = to.query.redirect || authStore.getRutaInicialPorRol()
    return next({ path: target, replace: true })
  }
  // 5. Verificación de permisos por rol
  if (authStore.isAuthenticated) {
    if (authStore.userRole === 'Administrador') {
      return next({ path: '/unauthorized' })
    }
    // La raíz ('/' o rutas inexistentes que caen en el comodín) lleva a la pantalla inicial del rol
    if (to.path === '/') {
      const inicial = authStore.getRutaInicialPorRol()
      if (inicial !== '/') {
        return next({ path: inicial, replace: true })
      }
    }
    if (to.meta.roles && to.meta.roles.length > 0) {
      if (!to.meta.roles.includes(authStore.userRole)) {
        return next({ path: '/unauthorized' })
      }
    }
  }

  next()
})

export default router