import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { apiClient } from '@/services/apiClient'

const labelGrupo = (g) => (g && typeof g === 'object' ? g.nombre : String(g))

export const useReportsStore = defineStore('reports', () => {
    const hoy = new Date().toISOString().slice(0, 10)
    const hace7Dias = new Date(Date.now() - 6 * 86400000).toISOString().slice(0, 10)

    // ==========================================
    // ESTADO (STATE)
    // ==========================================
    const filtros = ref({
        fecha_desde: hace7Dias,
        fecha_hasta: hoy,
        sector_id: '',
        tipo_comida: '',
        tipo_menu_id: '',
        agrupar_por: 'dia',
    })

    const sectores = ref([])
    const tiposMenu = ref([])
    const filas = ref([])
    const kpis = ref({ pedidas: 0, autorizadas: 0, entregadas: 0 })
    const cargando = ref(false)
    const errorMsg = ref('')

    // ==========================================
    // GETTERS (COMPUTED)
    // ==========================================
    const tasaRetiro = computed(() =>
        kpis.value.autorizadas > 0
            ? Math.round((kpis.value.entregadas / kpis.value.autorizadas) * 100)
            : 0
    )

    // ==========================================
    // ACCIONES (ACTIONS)
    // ==========================================
    async function cargarCatalogos() {
        try {
            const [sec, men] = await Promise.all([
                apiClient.get('/sectors/'),
                apiClient.get('/menu-types/'),
            ])
            sectores.value = Array.isArray(sec) ? sec : []
            tiposMenu.value = Array.isArray(men) ? men : []
        } catch {
            // Si falla un catálogo secundario no bloqueamos el reporte
        }
    }

    async function consultar() {
        errorMsg.value = ''
        if (!filtros.value.fecha_desde || !filtros.value.fecha_hasta) {
            errorMsg.value = 'Seleccioná ambas fechas para consultar.'
            return false
        }
        if (filtros.value.fecha_hasta < filtros.value.fecha_desde) {
            errorMsg.value = 'La fecha "Hasta" no puede ser anterior a la fecha "Desde".'
            return false
        }

        cargando.value = true
        try {
            const params = new URLSearchParams()
            Object.entries(filtros.value).forEach(([k, v]) => {
                if (v !== '' && v !== null) params.append(k, v)
            })
            const qs = params.toString()

            const [authRes, delivRes] = await Promise.all([
                apiClient.get(`/summaries/authorizations?${qs}`),
                apiClient.get(`/summaries/deliveries?${qs}`),
            ])

            kpis.value = {
                pedidas: authRes.total_pedidas || 0,
                autorizadas: authRes.total_autorizadas || 0,
                entregadas: delivRes.total_entregadas || 0,
            }

            const gruposAuth = authRes.grupos || []
            const gruposDeliv = delivRes.grupos || []

            filas.value = gruposAuth.map((g, i) => {
                const d = gruposDeliv[i] || { entregadas: 0 }
                return {
                    etiqueta: labelGrupo(g.grupo),
                    pedidas: g.pedidas,
                    autorizadas: g.autorizadas,
                    difAutorizacion: g.pedidas - g.autorizadas,
                    entregadas: d.entregadas,
                    noRetiradas: g.autorizadas - d.entregadas,
                }
            })
            return true
        } catch (err) {
            errorMsg.value = err.message || 'No se pudieron obtener los reportes.'
            return false
        } finally {
            cargando.value = false
        }
    }

    function exportarCSV() {
        if (!filas.value.length) return
        const headers = ['Grupo', 'Pedidas', 'Autorizadas', 'Dif_Autorizacion', 'Entregadas', 'No_Retiradas']
        const rows = filas.value.map((f) => [
            `"${f.etiqueta.replace(/"/g, '""')}"`,
            f.pedidas,
            f.autorizadas,
            f.difAutorizacion,
            f.entregadas,
            f.noRetiradas,
        ])
        const csv = '\uFEFF' + [headers.join(','), ...rows.map((r) => r.join(','))].join('\n')
        const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' })
        const url = URL.createObjectURL(blob)
        const a = document.createElement('a')
        a.href = url
        a.download = `reporte_${filtros.value.agrupar_por}_${filtros.value.fecha_desde}_${filtros.value.fecha_hasta}.csv`
        a.click()
        URL.revokeObjectURL(url)
    }

    return {
        filtros,
        sectores,
        tiposMenu,
        filas,
        kpis,
        cargando,
        errorMsg,
        tasaRetiro,
        cargarCatalogos,
        consultar,
        exportarCSV,
    }
})