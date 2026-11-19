import { onMounted, onUnmounted } from 'vue'

// Llama a `alExpirar` si pasan `ms` milisegundos sin que nadie toque la pantalla.
export function useInactivity(alExpirar, ms = 60000) {
  let id = null
  const EVENTOS = ['pointerdown', 'keydown']

  function reiniciarTimer() {
    clearTimeout(id)
    id = setTimeout(alExpirar, ms)
  }

  onMounted(() => {
    EVENTOS.forEach((e) => window.addEventListener(e, reiniciarTimer))
    reiniciarTimer()
  })

  onUnmounted(() => {
    EVENTOS.forEach((e) => window.removeEventListener(e, reiniciarTimer))
    clearTimeout(id)
  })
}
