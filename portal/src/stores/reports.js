import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { apiClient } from '@/services/apiClient'

const labelGrupo = (g) => (g && typeof g === 'object' ? g.nombre : String(g))

export const useReportsStore = defineStore('reports', () => {
    const hoy = new Date().toISOString().slice(0, 10)
    const hace7Dias = new Date(Date.now() - 6 * 86400000).toISOString().slice(0, 10)

    const filtros = ref({
        fecha_desde: hace7Dias,
        fecha_hasta: hoy,
        sector_id: '',
        tipo_comida: '',
        tipo_menu_id: '',
        condicion: '',
        estado: '',
        agrupar_por: 'dia',
    })

    const sectores = ref([])
    const tiposMenu = ref([])
    const filas = ref([])
    const porSector = ref([])
    const porMenu = ref([])
    const evolucion = ref([])
    const qsConsultada = ref('')
    const periodoConsultado = ref({ desde: hace7Dias, hasta: hoy })
    const kpis = ref({
        pedidas: 0,
        regulares: 0,
        excepciones: 0,
        residentes: 0,
        autorizadas: 0,
        entregadas: 0,
    })
    const cargando = ref(false)
    const errorMsg = ref('')

    const tasaRetiro = computed(() =>
        kpis.value.autorizadas > 0
            ? Math.round((kpis.value.entregadas / kpis.value.autorizadas) * 100)
            : 0
    )

    function armarQuery(extra = {}) {
        const params = new URLSearchParams()
        Object.entries({ ...filtros.value, ...extra }).forEach(([k, v]) => {
            if (v !== '' && v !== null) params.append(k, v)
        })
        return params.toString()
    }

    function mapearFilas(gruposAuth = [], gruposDeliv = []) {
        return gruposAuth.map((g, i) => {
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
    }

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
            const qsActual = armarQuery()
            const ag = filtros.value.agrupar_por

            const [authRes, delivRes, secRes, menRes, diaAuthRes, diaDelivRes] = await Promise.all([
                apiClient.get(`/summaries/authorizations?${qsActual}`),
                apiClient.get(`/summaries/deliveries?${qsActual}`),
                ag === 'sector'
                    ? null
                    : apiClient.get(`/summaries/authorizations?${armarQuery({ agrupar_por: 'sector' })}`),
                ag === 'menu'
                    ? null
                    : apiClient.get(`/summaries/authorizations?${armarQuery({ agrupar_por: 'menu' })}`),
                ag === 'dia'
                    ? null
                    : apiClient.get(`/summaries/authorizations?${armarQuery({ agrupar_por: 'dia' })}`),
                ag === 'dia'
                    ? null
                    : apiClient.get(`/summaries/deliveries?${armarQuery({ agrupar_por: 'dia' })}`),
            ])

            const cond = authRes.totales_por_condicion || {}
            qsConsultada.value = qsActual
            periodoConsultado.value = {
                desde: filtros.value.fecha_desde,
                hasta: filtros.value.fecha_hasta,
            }
            kpis.value = {
                pedidas: authRes.total_pedidas || 0,
                regulares: cond.regular?.pedidas || 0,
                excepciones: cond.excepcion?.pedidas || 0,
                residentes: cond.residentes?.pedidas || 0,
                autorizadas: authRes.total_autorizadas || 0,
                entregadas: delivRes.total_entregadas || 0,
            }

            filas.value = mapearFilas(authRes.grupos, delivRes.grupos)
            evolucion.value =
                ag === 'dia' ? filas.value : mapearFilas(diaAuthRes.grupos, diaDelivRes.grupos)

            porSector.value = ((secRes || authRes).grupos || []).map((g) => ({
                etiqueta: labelGrupo(g.grupo),
                pedidas: g.pedidas,
                autorizadas: g.autorizadas,
            }))
            porMenu.value = ((menRes || authRes).grupos || []).map((g) => ({
                etiqueta: labelGrupo(g.grupo),
                pedidas: g.pedidas,
                autorizadas: g.autorizadas,
            }))

            return true
        } catch (err) {
            errorMsg.value = err.message || 'No se pudieron obtener los reportes.'
            return false
        } finally {
            cargando.value = false
        }
    }

    async function exportarCSV() {
        errorMsg.value = ''
        if (!filas.value.length) return
        try {
            const qsBase = qsConsultada.value || armarQuery()
            const params = new URLSearchParams(qsBase)
            params.set('formato', 'csv')
            const blob = await apiClient.get(`/summaries/consolidated?${params.toString()}`)
            const url = URL.createObjectURL(blob)
            const a = document.createElement('a')
            a.href = url
            a.download = `resumen_consolidado_${periodoConsultado.value.desde}_${periodoConsultado.value.hasta}.csv`
            a.click()
            URL.revokeObjectURL(url)
        } catch (err) {
            errorMsg.value = err.message || 'No se pudo exportar el CSV.'
        }
    }

    return {
        filtros,
        sectores,
        tiposMenu,
        filas,
        porSector,
        porMenu,
        evolucion,
        kpis,
        cargando,
        errorMsg,
        tasaRetiro,
        cargarCatalogos,
        consultar,
        exportarCSV,
    }
})