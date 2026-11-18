import {ref, onMounted,onUnmounted} from 'vue'

const BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api'

//consulta /api/health cadad intervaloms, si no responde a tiempo o da error, conectado = false
export function useHealthCheck(intervaloMs = 15000, tmeoutMs = 5000) {
    const conectado = ref(true)
    let id = null
    async function verificar(){
        const controller = new AbortController()
        const corte = setTimeout(() => controller.abort(), tmeoutMs)
        try {
            const resp = await fetch(`${BASE_URL}/health`, {signal: controller.signal})
            conectado.value = resp.ok
        } catch (error) {
            conectado.value = false
        } finally {
            clearTimeout(corte)
        }
    }

    onMounted(() => {
        verificar()
        id = setInterval(verificar, intervaloMs)
    })
    onUnmounted(() => {
        clearInterval(id)
    })
    return { conectado, verificar }
}