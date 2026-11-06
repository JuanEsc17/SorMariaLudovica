<script setup>
import { ref, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const route = useRoute()
const authStore = useAuthStore()

const email = ref('')
const password = ref('')
const localError = ref(null)
const googleBtnRef = ref(null)

function redirigirDespuesDeLogin() {
  const rutaDestino = route.query.redirect || authStore.getRutaInicialPorRol()
  router.push(rutaDestino)
}

async function handleSubmit() {
  localError.value = null
  if (!email.value || !password.value) {
    localError.value = 'Por favor, completá todos los campos.'
    return
  }

  try {
    await authStore.login(email.value, password.value)
    redirigirDespuesDeLogin()
  } catch (err) {
    localError.value = typeof err.message === 'string' ? err.message : 'Credenciales inválidas.'
  }
}

async function handleGoogleResponse(response) {
  localError.value = null
  try {
    if (!response || !response.credential) {
      throw new Error('No se recibió el token de identidad de Google.')
    }
    await authStore.loginWithGoogle(response.credential)
    redirigirDespuesDeLogin()
  } catch (err) {
    localError.value = typeof err.message === 'string' ? err.message : 'Error al autenticar con Google.'
  }
}

function inicializarBotonGoogle() {
  const clientId = import.meta.env.VITE_GOOGLE_CLIENT_ID

  if (!clientId || clientId.includes('tu_client_id')) {
    console.warn('VITE_GOOGLE_CLIENT_ID no está configurado en .env')
    return
  }

  if (window.google?.accounts?.id && googleBtnRef.value) {
    window.google.accounts.id.initialize({
      client_id: clientId,
      callback: handleGoogleResponse,
    })

    window.google.accounts.id.renderButton(googleBtnRef.value, {
      theme: 'outline',
      size: 'large',
      text: 'signin_with',
      shape: 'rectangular',
      width: 360,
      logo_alignment: 'left',
    })
  }
}

onMounted(() => {
  if (window.google?.accounts?.id) {
    inicializarBotonGoogle()
  } else {
    const intervalo = setInterval(() => {
      if (window.google?.accounts?.id) {
        clearInterval(intervalo)
        inicializarBotonGoogle()
      }
    }, 100)
    setTimeout(() => clearInterval(intervalo), 5000)
  }
})
</script>

<template>
  <div class="auth-body">
    <main class="auth-container">
      <!-- Encabezado Institucional -->
      <header class="auth-brand">
        <img
          class="auth-brand__logo"
          src="/logo_sin_texto.png"
          alt="Logo del Servicio de Alimentación"
        />
        <div class="auth-brand__text">
          <span class="auth-brand__title">Hospital Sor María Ludovica</span>
          <span class="auth-brand__subtitle">Servicio de Alimentación</span>
        </div>
      </header>

      <!-- Tarjeta principal -->
      <section class="auth-content">
        <div class="login-card">
          <div class="login-heading">
            <span class="login-heading__eyebrow">ACCESO AL SISTEMA</span>
            <h1>Bienvenido/a</h1>
            <p>Ingresá tus credenciales para acceder al portal operativo.</p>
          </div>

          <!-- Mensajes de Error -->
          <div v-if="localError || authStore.errorMessage" class="login-messages">
            <div class="login-alert login-alert--danger" role="alert">
              {{ localError || authStore.errorMessage }}
            </div>
          </div>

          <!-- Botón de Google Identity Services -->
          <div class="google-section">
            <div ref="googleBtnRef" class="google-btn-container"></div>
          </div>

          <div class="divider">
            <span>o ingresá con tu cuenta</span>
          </div>

          <!-- Formulario tradicional -->
          <form @submit.prevent="handleSubmit" class="login-form">
            <div class="form-group">
              <label for="email">Correo electrónico</label>
              <input
                id="email"
                v-model="email"
                type="email"
                required
                placeholder="nombre@hospital.com"
                autocomplete="username"
                :disabled="authStore.loading"
              />
            </div>

            <div class="form-group">
              <label for="password">Contraseña</label>
              <input
                id="password"
                v-model="password"
                type="password"
                required
                placeholder="Ingresá tu contraseña"
                autocomplete="current-password"
                :disabled="authStore.loading"
              />
            </div>

            <button
              type="submit"
              class="login-button"
              :disabled="authStore.loading"
            >
              <span v-if="authStore.loading">Iniciando sesión...</span>
              <template v-else>
                <span>Ingresar</span>
                <span class="login-button__arrow">→</span>
              </template>
            </button>
          </form>
        </div>
      </section>

      <!-- Pie de página -->
      <footer class="auth-footer">
        Sistema de gestión · Hospital Sor María Ludovica
      </footer>
    </main>
  </div>
</template>

<style scoped>
/* =========================================
   ESTILOS IDÉNTICOS AL PANEL DE ADMINISTRACIÓN
   ========================================= */

.auth-body {
  margin: 0;
  min-height: 100vh;
  width: 100%;
  font-family: 'Figtree', sans-serif;
  color: #1e2d29;
  background-color: #e8efec;
  display: flex;
  justify-content: center;
  align-items: center;
}

.auth-container {
  min-height: 100vh;
  width: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 36px 20px 24px;
  box-sizing: border-box;
}

/* Identidad institucional */
.auth-brand {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 13px;
  margin-bottom: 30px;
}

.auth-brand__logo {
  display: block;
  flex-shrink: 0;
  width: 64px;
  height: 64px;
  object-fit: contain;
  border-radius: 16px;
  box-shadow: 0 6px 16px rgba(31, 90, 73, 0.18);
  background: #ffffff;
  padding: 4px;
}

.auth-brand__text {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.auth-brand__title {
  color: #1f5a49;
  font-size: 16px;
  font-weight: 700;
}

.auth-brand__subtitle {
  color: #64766f;
  font-size: 13px;
}

/* Tarjeta principal */
.auth-content {
  width: 100%;
  max-width: 440px;
}

.login-card {
  width: 100%;
  padding: 38px;
  background: #ffffff;
  border: 1px solid #dde7e3;
  border-radius: 18px;
  box-shadow: 0 15px 45px rgba(31, 90, 73, 0.08);
  box-sizing: border-box;
}

.login-heading {
  margin-bottom: 26px;
}

.login-heading__eyebrow {
  display: inline-block;
  margin-bottom: 13px;
  color: #2a6f5b;
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 1.5px;
}

.login-heading h1 {
  margin: 0 0 10px;
  color: #1f5a49;
  font-size: 30px;
  font-weight: 700;
  letter-spacing: -0.7px;
}

.login-heading p {
  margin: 0;
  color: #64766f;
  font-size: 14px;
  line-height: 1.7;
}

/* Google Identity Services */
.google-section {
  display: flex;
  justify-content: center;
  margin-bottom: 15px;
}

.google-btn-container {
  display: flex;
  justify-content: center;
  width: 100%;
  min-height: 44px;
}

.divider {
  display: flex;
  align-items: center;
  text-align: center;
  margin: 20px 0;
  color: #8b9a93;
  font-size: 12px;
  text-transform: uppercase;
  letter-spacing: 0.8px;
}

.divider::before,
.divider::after {
  content: '';
  flex: 1;
  border-bottom: 1px solid #dde7e3;
}

.divider span {
  padding: 0 10px;
}

/* Formulario */
.login-form {
  display: flex;
  flex-direction: column;
  gap: 21px;
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: 8px;
  text-align: left;
}

.form-group label {
  color: #1e2d29;
  font-size: 13px;
  font-weight: 600;
}

.form-group input {
  width: 100%;
  min-height: 48px;
  padding: 12px 14px;
  border: 1px solid #dde7e3;
  border-radius: 9px;
  outline: none;
  background: #ffffff;
  color: #1e2d29;
  font-family: inherit;
  font-size: 14px;
  box-sizing: border-box;
  transition: border-color 0.2s, box-shadow 0.2s;
}

.form-group input::placeholder {
  color: #8b9a93;
}

.form-group input:hover {
  border-color: #348269;
}

.form-group input:focus {
  border-color: #348269;
  box-shadow: 0 0 0 3px rgba(52, 130, 105, 0.18);
}

/* Botón de ingreso */
.login-button {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  width: 100%;
  min-height: 49px;
  margin-top: 3px;
  padding: 12px 18px;
  border: 1px solid #2a6f5b;
  border-radius: 9px;
  background: #2a6f5b;
  color: #ffffff;
  font-family: inherit;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.2s, border-color 0.2s, transform 0.2s;
}

.login-button:hover:not(:disabled) {
  background: #1f5a49;
  border-color: #1f5a49;
}

.login-button:active:not(:disabled) {
  transform: scale(0.99);
}

.login-button:disabled {
  opacity: 0.7;
  cursor: not-allowed;
}

.login-button__arrow {
  font-size: 19px;
  line-height: 1;
}

/* Mensajes de alerta */
.login-messages {
  display: flex;
  flex-direction: column;
  gap: 10px;
  margin-bottom: 20px;
}

.login-alert {
  padding: 12px 14px;
  border: 1px solid transparent;
  border-radius: 8px;
  font-size: 13px;
  line-height: 1.5;
  text-align: left;
}

.login-alert--danger {
  border-color: #f0caca;
  background: #fff1f1;
  color: #a52e37;
}

/* Pie de página */
.auth-footer {
  margin-top: 26px;
  color: #829189;
  font-size: 12px;
  text-align: center;
}

/* Responsive */
@media (max-width: 480px) {
  .auth-container {
    padding: 24px 16px;
  }
  .auth-brand {
    gap: 10px;
    margin-bottom: 24px;
  }
  .auth-brand__logo {
    width: 52px;
    height: 52px;
  }
  .auth-brand__title {
    font-size: 14px;
  }
  .auth-brand__subtitle {
    font-size: 12px;
  }
  .login-card {
    padding: 27px 22px;
    border-radius: 14px;
  }
  .login-heading h1 {
    font-size: 26px;
  }
}
</style>
