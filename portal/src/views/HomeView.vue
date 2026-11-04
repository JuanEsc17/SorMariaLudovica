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
  <div class="home-container">
    <header class="home-header">
      <div class="brand-left">
        <img
          src="/logo_sin_texto.png"
          alt="Logo Hospital Sor María Ludovica"
          class="header-logo"
        />
        <div class="user-info">
          <span class="user-name">{{ authStore.userName || 'Usuario' }}</span>
          <span class="user-role">{{ authStore.userRole }}</span>
          <span v-if="authStore.userSector" class="user-sector">Sector: {{ authStore.userSector }}</span>
        </div>
      </div>
      <button @click="handleLogout" class="btn-logout">Cerrar sesión</button>
    </header>

    <main class="home-content">
      <div class="welcome-box">
        <span class="status-badge">SESIÓN INICIADA CORRECTAMENTE</span>
        <h1>¡Bienvenido/a al Portal Operativo!</h1>
        <p>Has ingresado como <strong>{{ authStore.userName }}</strong> ({{ authStore.user?.email }}).</p>
        <p class="role-desc">
          Tu rol asignado es: <strong>{{ authStore.userRole }}</strong>
        </p>
      </div>
    </main>
  </div>
</template>

<style scoped>
.home-container {
  min-height: 100vh;
  background-color: #e8efec;
  font-family: 'Figtree', system-ui, sans-serif;
}
.home-header {
  background: white;
  border-bottom: 1px solid #dde7e3;
  padding: 0.85rem 2rem;
  display: flex;
  justify-content: space-between;
  align-items: center;
  box-shadow: 0 1px 3px rgba(31, 90, 73, 0.05);
}
.brand-left {
  display: flex;
  align-items: center;
  gap: 1rem;
}
.header-logo {
  width: 36px;
  height: 36px;
  object-fit: contain;
}
.user-info {
  display: flex;
  gap: 0.75rem;
  align-items: center;
}
.user-name {
  font-weight: 700;
  color: #1e2d29;
  font-size: 0.95rem;
}
.user-role {
  background-color: #e3f1ec;
  color: #1f5a49;
  font-size: 0.75rem;
  font-weight: 700;
  padding: 0.25rem 0.6rem;
  border-radius: 9999px;
}
.user-sector {
  font-size: 0.8125rem;
  color: #64766f;
}
.btn-logout {
  background-color: #ffffff;
  border: 1px solid #c8d6d1;
  color: #1e2d29;
  padding: 0.45rem 0.9rem;
  border-radius: 6px;
  cursor: pointer;
  font-weight: 600;
  font-size: 0.875rem;
  transition: all 0.15s ease;
}
.btn-logout:hover {
  background-color: #f3f9f6;
  border-color: #348269;
  color: #1f5a49;
}
.home-content {
  max-width: 650px;
  margin: 3.5rem auto;
  padding: 0 1rem;
}
.welcome-box {
  background: #ffffff;
  border: 1px solid #dde7e3;
  border-radius: 12px;
  padding: 2.5rem;
  text-align: center;
  box-shadow: 0 4px 12px rgba(31, 90, 73, 0.08);
}
.status-badge {
  display: inline-block;
  background-color: #e3f1ec;
  color: #1f5a49;
  font-size: 0.75rem;
  font-weight: 700;
  letter-spacing: 0.05em;
  padding: 0.3rem 0.75rem;
  border-radius: 9999px;
  margin-bottom: 1.25rem;
}
h1 {
  font-size: 1.5rem;
  color: #1e2d29;
  margin: 0 0 0.75rem 0;
  font-weight: 700;
}
p {
  color: #4b635c;
  margin: 0.5rem 0;
  font-size: 0.95rem;
}
.role-desc {
  margin-top: 0.75rem;
  color: #1f5a49;
}
</style>
