/**
 * Composable para obtener un "ahora" reactivo que se actualiza 
 * automáticamente cada cierto intervalo de tiempo.    
 * @param {number} intervaloMs - Intervalo de tiempo en milisegundos.
 * @returns {Object} - Objeto con la propiedad "ahora" que contiene 
 * el valor reactivo.
 */
import { ref, onMounted, onUnmounted } from 'vue'

// Devuelve un "ahora" reactivo que se actualiza solo.
export function useClock(intervaloMs = 1000) {
  const ahora = ref(new Date())
  let id = null

  onMounted(() => {
    id = setInterval(() => {
      ahora.value = new Date()
    }, intervaloMs)
  })

  onUnmounted(() => clearInterval(id))

  return { ahora }
}