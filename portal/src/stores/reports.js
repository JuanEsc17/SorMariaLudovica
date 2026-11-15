import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { apiClient } from '@/services/apiClient'

const labelGrupo = (g) => (g && typeof g === 'object' ? g.nombre : String(g))
const fmtFecha = (d) => d.toLocaleDateString('en-CA') // YYYY-MM-DD en hora local

const filtrosBase = () => {
    const ahora = Date.now()
    return {
        fecha_desde: fmtFecha(new Date(ahora - 6 * 86400000)),
        fecha_hasta: fmtFecha(new Date(ahora)),
        sector_id: '',
        tipo_comida: '',
        tipo_menu_id: '',
        condicion: '',
        estado: '',
        agrupar_por: 'dia',
    }
}

export const useReportsStore = defineStore('reports', () => {
    const filtros = ref(filtrosBase())
    const sectores = ref([])
    const tiposMenu = ref([])
    const filas = ref([])
    const porSector = ref([])
    const porMenu = ref([])
    const evolucion = ref([])
    const qsConsultada = ref('')
    const periodoConsultado = ref({
        desde: filtros.value.fecha_desde,
        hasta: filtros.value.fecha_hasta,
    })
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

    function mapearFilas(grupos = []) {
        return grupos.map((g) => ({
            etiqueta: labelGrupo(g.grupo),
            pedidas: g.pedidas,
            autorizadas: g.autorizadas,
            difAutorizacion: g.no_autorizadas,
            entregadas: g.entregadas,
            noRetiradas: g.no_retiradas,
        }))
    }

    function aplicarPreset(tipo) {
        const hoy = fmtFecha(new Date())
        if (tipo === 'hoy') {
            filtros.value.fecha_desde = hoy
            filtros.value.fecha_hasta = hoy
        } else if (tipo === 'mes') {
            filtros.value.fecha_desde = `${hoy.slice(0, 8)}01`
            filtros.value.fecha_hasta = hoy
        } else {
            filtros.value.fecha_desde = fmtFecha(new Date(Date.now() - 6 * 86400000))
            filtros.value.fecha_hasta = hoy
        }
    }

    function limpiarFiltros() {
        filtros.value = filtrosBase()
    }

    async function cargarCatalogos() {
        try {
            const [sec, men] = await Promise.all([
                apiClient.get('/sectors/?status=todos'),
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
        const { fecha_desde, fecha_hasta, agrupar_por } = filtros.value
        if (!fecha_desde || !fecha_hasta) {
            errorMsg.value = 'Seleccioná ambas fechas para consultar.'
            return false
        }
        if (fecha_hasta < fecha_desde) {
            errorMsg.value = 'La fecha "Hasta" no puede ser anterior a la fecha "Desde".'
            return false
        }
        if ((new Date(fecha_hasta) - new Date(fecha_desde)) / 86400000 > 366) {
            errorMsg.value = 'El rango de fechas no puede superar los 366 días.'
            return false
        }

        cargando.value = true
        try {
            const qsActual = armarQuery()
            const [mainRes, secRes, menRes, diaRes] = await Promise.all([
                apiClient.get(`/summaries/consolidated?${qsActual}`),
                agrupar_por === 'sector'
                    ? null
                    : apiClient.get(`/summaries/consolidated?${armarQuery({ agrupar_por: 'sector' })}`),
                agrupar_por === 'menu'
                    ? null
                    : apiClient.get(`/summaries/consolidated?${armarQuery({ agrupar_por: 'menu' })}`),
                agrupar_por === 'dia'
                    ? null
                    : apiClient.get(`/summaries/consolidated?${armarQuery({ agrupar_por: 'dia' })}`),
            ])

            const cond = mainRes.totales_por_condicion || {}
            qsConsultada.value = qsActual
            periodoConsultado.value = { desde: fecha_desde, hasta: fecha_hasta }
            kpis.value = {
                pedidas: mainRes.total_pedidas || 0,
                regulares: cond.regular?.pedidas || 0,
                excepciones: cond.excepcion?.pedidas || 0,
                residentes: cond.residentes?.pedidas || 0,
                autorizadas: mainRes.total_autorizadas || 0,
                entregadas: mainRes.total_entregadas || 0,
            }

            filas.value = mapearFilas(mainRes.grupos)
            evolucion.value = agrupar_por === 'dia' ? filas.value : mapearFilas(diaRes.grupos)
            porSector.value = agrupar_por === 'sector' ? filas.value : mapearFilas(secRes.grupos)
            porMenu.value = agrupar_por === 'menu' ? filas.value : mapearFilas(menRes.grupos)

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
            const params = new URLSearchParams(qsConsultada.value || armarQuery())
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
        aplicarPreset,
        limpiarFiltros,
        exportarCSV,
    }
})