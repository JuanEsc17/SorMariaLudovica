import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import HomeView from '../views/HomeView.vue'
import LoginView from '../views/LoginView.vue'
import UnauthorizedView from '../views/UnauthorizedView.vue'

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
    // Rutas iniciales por rol (según Pág. 38-39 del PDF)
    {
      path: '/pedidos',
      name: 'pedidos',
      component: HomeView, // Placeholder hasta implementar la vista del módulo
      meta: { requiresAuth: true, roles: ['Jefe de Servicio'] },
    },
    {
      path: '/autorizaciones',
      name: 'autorizaciones',
      component: HomeView, // Placeholder hasta implementar la vista del módulo
      meta: { requiresAuth: true, roles: ['Servicio de Alimentacion', 'Servicio de Alimentación'] },
    },
    {
      path: '/comedor',
      name: 'comedor',
      component: HomeView, // Placeholder para el modo kiosco
      meta: { requiresAuth: true, roles: ['Sector Comedor'] },
    },
    {
      path: '/:pathMatch(.*)*',
      redirect: '/',
    },
  ],
})

// Navigation Guard global para proteger las rutas
router.beforeEach((to, from, next) => {
  const authStore = useAuthStore()

  // 1. Si la ruta requiere estar autenticado y no hay sesión iniciada
  if (to.meta.requiresAuth && !authStore.isAuthenticated) {
    return next({ path: '/login', query: { redirect: to.fullPath } })
  }

  // 2. Si la ruta es solo para invitados (login) y el usuario ya está autenticado
  if (to.meta.guestOnly && authStore.isAuthenticated) {
    return next(authStore.getRutaInicialPorRol())
  }

  // 3. Verificación de permisos por rol
  if (to.meta.roles && to.meta.roles.length > 0) {
    if (!to.meta.roles.includes(authStore.userRole)) {
      return next({ path: '/unauthorized' })
    }
  }

  next()
})

export default router
