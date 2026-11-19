<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const authStore = useAuthStore()

// Control del menú hamburguesa en pantallas chicas
const menuAbierto = ref(false)

function toggleMenu() {
  menuAbierto.value = !menuAbierto.value
}

function cerrarMenu() {
  menuAbierto.value = false
}

async function handleLogout() {
  await authStore.logout()
  router.push('/login')
}
</script>

<template>
  <div class="layout-container">
    <!-- 1. BARRA SUPERIOR (TOPBAR) -->
    <header class="topbar">
      <div class="topbar-left">
        <!-- Botón hamburguesa (solo visible en pantallas chicas) -->
        <button 
          v-if="authStore.userRole !== 'Sector Comedor'"
          class="btn-hamburger" 
          @click="toggleMenu"
          aria-label="Abrir menú"
        >
          <span class="bar"></span>
          <span class="bar"></span>
          <span class="bar"></span>
        </button>

        <!-- Logo e Identidad del Hospital -->
        <div class="brand">
          <img 
            src="/logo_sin_texto.png" 
            alt="Logo Hospital Sor María Ludovica" 
            class="brand-logo" 
          />
          <div class="brand-text">
            <span class="brand-title">Hospital Sor María Ludovica</span>
            <span class="brand-subtitle">Servicio de Alimentación y Dietética</span>
          </div>
        </div>
      </div>

      <!-- Datos del Usuario y Logout -->
      <div class="topbar-right">
        <div class="user-badge-box">
          <span class="user-name">{{ authStore.userName || 'Usuario' }}</span>
          <span class="user-role">{{ authStore.userRole }}</span>
          <span v-if="authStore.userSector" class="user-sector">
            {{ authStore.userSector }}
          </span>
        </div>

        <button @click="handleLogout" class="btn-logout" title="Cerrar sesión">
          <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"></path>
            <polyline points="16 17 21 12 16 7"></polyline>
            <line x1="21" y1="12" x2="9" y2="12"></line>
          </svg>
          <span class="logout-text">Salir</span>
        </button>
      </div>
    </header>

    <!-- 2. NAVEGACIÓN Y CONTENIDO CENTRAL -->
    <div class="layout-body">
      <!-- Menú de Navegación por Rol (el Sector Comedor usa modo kiosco sin menú lateral) -->
      <nav 
        v-if="authStore.userRole !== 'Sector Comedor'" 
        class="navigation-bar" 
        :class="{ 'menu-open': menuAbierto }"
      >
        <div class="nav-links">
          <!-- Enlaces para Jefe de Servicio -->
          <template v-if="authStore.userRole === 'Jefe de Servicio'">
            <router-link to="/pedidos" class="nav-item" @click="cerrarMenu">
              <span class="nav-icon">➕</span>
              <span>Crear Pedido</span>
            </router-link>

            <router-link to="/mis-pedidos" class="nav-item" @click="cerrarMenu">
              <span class="nav-icon">📋</span>
              <span>Mis Pedidos</span>
            </router-link>
          </template>

          <!-- Enlaces para Servicio de Alimentación -->
          <template v-if="authStore.userRole === 'Servicio de Alimentacion' || authStore.userRole === 'Servicio de Alimentación'">
            <router-link to="/autorizaciones" class="nav-item" @click="cerrarMenu">
              <span class="nav-icon">✅</span>
              <span>Autorizaciones</span>
            </router-link>

            <router-link to="/alimentacion/cupos" class="nav-item" @click="cerrarMenu">
              <span class="nav-icon">🏷️</span>
              <span>Gestión de Cupos</span>
            </router-link>

            <router-link to="/alimentacion/residentes" class="nav-item" @click="cerrarMenu">
              <span class="nav-icon">🩺</span>
              <span>Almuerzos Residentes</span>
            </router-link>

            <router-link to="/alimentacion/reportes" class="nav-item" @click="cerrarMenu">
              <span class="nav-icon">📊</span>
              <span>Reportes y Estadísticas</span>
            </router-link>
          </template>
        </div>
      </nav>

      <!-- 3. CONTENIDO DINÁMICO DE LA VISTA -->
      <main class="main-content">
        <slot />
      </main>
    </div>
  </div>
</template>

<style scoped>
.layout-container {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  background-color: #f4f7f6;
  font-family: 'Figtree', system-ui, sans-serif;
  color: #24332e;
}

/* ==========================================
   TOPBAR
   ========================================== */
.topbar {
  background-color: #ffffff;
  border-bottom: 1px solid #dde7e3;
  padding: 0.65rem 1.5rem;
  display: flex;
  justify-content: space-between;
  align-items: center;
  position: sticky;
  top: 0;
  z-index: 40;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.03);
}

.topbar-left {
  display: flex;
  align-items: center;
  gap: 1rem;
}

.brand {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.brand-logo {
  width: 38px;
  height: 38px;
  object-fit: contain;
}

.brand-text {
  display: flex;
  flex-direction: column;
}

.brand-title {
  font-weight: 700;
  font-size: 0.95rem;
  color: #14463f;
  line-height: 1.2;
}

.brand-subtitle {
  font-size: 0.75rem;
  color: #687871;
}

.topbar-right {
  display: flex;
  align-items: center;
  gap: 1.25rem;
}

.user-badge-box {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.user-name {
  font-size: 0.875rem;
  font-weight: 700;
  color: #1e2d29;
}

.user-role {
  background-color: #e3f1ec;
  color: #14463f;
  font-size: 0.725rem;
  font-weight: 700;
  padding: 0.2rem 0.55rem;
  border-radius: 9999px;
}

.user-sector {
  font-size: 0.75rem;
  color: #4b635a;
  background-color: #f0fdf4;
  border: 1px solid #bbf7d0;
  padding: 0.15rem 0.5rem;
  border-radius: 4px;
}

.btn-logout {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  background-color: #ffffff;
  border: 1px solid #d1d5db;
  color: #4b5563;
  padding: 0.4rem 0.8rem;
  border-radius: 6px;
  font-size: 0.8125rem;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s;
}

.btn-logout:hover {
  background-color: #fef2f2;
  border-color: #fecaca;
  color: #dc2626;
}

/* ==========================================
   NAVEGACIÓN POR ROL
   ========================================== */
.layout-body {
  flex: 1;
  display: flex;
  flex-direction: column;
}

.navigation-bar {
  background-color: #ffffff;
  border-bottom: 1px solid #e5e7eb;
  padding: 0 1.5rem;
}

.nav-links {
  display: flex;
  gap: 0.5rem;
}

.nav-item {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  padding: 0.75rem 1rem;
  font-size: 0.875rem;
  font-weight: 600;
  color: #64748b;
  text-decoration: none;
  border-bottom: 3px solid transparent;
  transition: all 0.2s;
}

.nav-item:hover {
  color: #14463f;
  background-color: #f8fafc;
}

/* Sección activa resaltada automáticamente por Vue Router */
.nav-item.router-link-active {
  color: #14463f;
  border-bottom-color: #14463f;
  background-color: #f4fbf9;
}

.nav-icon {
  font-size: 1rem;
}

/* ==========================================
   CONTENIDO CENTRAL
   ========================================== */
.main-content {
  flex: 1;
  padding: 1.5rem;
  max-width: 1380px;
  width: 100%;
  margin: 0 auto;
  box-sizing: border-box;
}

/* Botón Hamburguesa */
.btn-hamburger {
  display: none;
  background: none;
  border: none;
  cursor: pointer;
  flex-direction: column;
  gap: 4px;
  padding: 6px;
}

.btn-hamburger .bar {
  width: 20px;
  height: 2px;
  background-color: #1e2d29;
  border-radius: 2px;
}

/* ==========================================
   RESPONSIVE (MÓVIL / TABLETS)
   ========================================== */
@media (max-width: 768px) {
  .btn-hamburger {
    display: flex;
  }

  .brand-subtitle {
    display: none;
  }

  .user-badge-box {
    flex-direction: column;
    align-items: flex-end;
    gap: 0.15rem;
  }

  .logout-text {
    display: none;
  }

  .navigation-bar {
    display: none;
    padding: 0.5rem 1rem;
  }

  /* Cuando se hace clic en la hamburguesa */
  .navigation-bar.menu-open {
    display: block;
    background-color: #ffffff;
    box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);
  }

  .nav-links {
    flex-direction: column;
    gap: 0.25rem;
  }

  .nav-item {
    border-bottom: none;
    border-left: 3px solid transparent;
    border-radius: 6px;
  }

  .nav-item.router-link-active {
    border-left-color: #14463f;
    border-bottom-color: transparent;
  }
}
</style>