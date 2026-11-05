<script setup>
import { useAuthStore } from '@/stores/auth'

const authStore = useAuthStore()
</script>

<template>
  <div class="welcome-container">
    <div class="welcome-box">
      <span class="status-badge">SESIÓN INICIADA</span>
      <h1>¡Bienvenido/a al Portal Operativo!</h1>
      <p>Has ingresado como <strong>{{ authStore.userName }}</strong> ({{ authStore.user?.email }}).</p>
      <p class="role-desc">
        Tu rol asignado es: <strong>{{ authStore.userRole }}</strong>
      </p>
      <p v-if="authStore.userSector" class="role-desc">
        Sector asignado: <strong>{{ authStore.userSector }}</strong>
      </p>
    </div>
  </div>
</template>

<style scoped>
.welcome-container {
  display: flex;
  justify-content: center;
  align-items: flex-start;
  padding: 2rem 1rem;
}

.welcome-box {
  background-color: #ffffff;
  padding: 2.5rem;
  border-radius: 12px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08);
  max-width: 600px;
  width: 100%;
  text-align: center;
}

.status-badge {
  display: inline-block;
  background-color: #e8efec;
  color: #14463f;
  font-size: 0.8rem;
  font-weight: 700;
  padding: 0.35rem 0.75rem;
  border-radius: 9999px;
  margin-bottom: 1rem;
  letter-spacing: 0.05em;
}

h1 {
  font-size: 1.6rem;
  color: #14463f;
  margin-bottom: 1rem;
}

p {
  color: #333333;
  margin-bottom: 0.75rem;
  line-height: 1.5;
}

.role-desc {
  margin-top: 1rem;
  padding: 0.75rem;
  background-color: #f4f7f6;
  border-radius: 8px;
  color: #14463f;
}
</style>