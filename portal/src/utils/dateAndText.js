/**
 * @file dateAndText.js
 * @module utils/dateAndText
 * @description Utilidades de cálculo de fechas, rangos temporales y normalización
 * de cadenas de texto empleadas en la gestión y carga de pedidos de comidas (rol Jefe de Servicio).
 */

/**
 * Calcula la fecha mínima seleccionable (en formato ISO 'YYYY-MM-DD') para la carga
 * de un nuevo pedido según la hora límite (horario de corte) configurada en el sistema.
 * 
 * Regla de negocio:
 * - Si la hora actual es anterior al horario de corte de hoy, se puede solicitar a partir de mañana (+1 día).
 * - Si ya se superó el horario de corte de hoy, solo se puede solicitar a partir de pasado mañana (+2 días).
 *
 * @param {string} cutoffTimeString - Horario de corte en formato "HH:mm" (por defecto "18:00").
 * @returns {string} Fecha mínima permitida en formato ISO 'YYYY-MM-DD'.
 * @example
 * calculateMinDate("18:00") // -> "2026-11-20"
 */
export function calculateMinDate(cutoffTimeString) {
    const now = new Date()
    const [cHours, cMinutes] = (cutoffTimeString || '18:00').split(':').map(Number)

    const cutoffToday = new Date()
    cutoffToday.setHours(cHours || 18, cMinutes || 0, 0, 0)

    const targetDate = new Date()
    if (now < cutoffToday) {
        targetDate.setDate(targetDate.getDate() + 1)
    } else {
        targetDate.setDate(targetDate.getDate() + 2)
    }

    return targetDate.toISOString().split('T')[0]
}

/**
 * Calcula el rango de fechas (`fecha_desde`, `fecha_hasta`) y la cantidad de días según la periodicidad.
 * Cumple con las restricciones de negocio del validador de la API:
 * - **diaria:** `fecha_desde` == `fecha_hasta` (1 día).
 * - **semanal:** `fecha_hasta` = `fecha_desde` + 6 días (7 días exactos inclusive).
 * - **mensual:** `fecha_hasta` = último día del mes en curso o máx. 31 días inclusive.
 *
 * @param {('diaria'|'semanal'|'mensual')} period - Periodicidad seleccionada.
 * @param {string} startDateStr - Fecha inicial en formato ISO 'YYYY-MM-DD'.
 * @returns {{ fecha_desde: string, fecha_hasta: string, dias: number }} Objeto con el rango calculado.
 */
export function calculateDateRange(period, startDateStr) {
    if (!startDateStr) return { fecha_desde: '', fecha_hasta: '', dias: 1 }

    const [year, month, day] = startDateStr.split('-').map(Number)
    const start = new Date(year, month - 1, day)

    if (period === 'diaria') {
        return {
            fecha_desde: startDateStr,
            fecha_hasta: startDateStr,
            dias: 1,
        }
    }

    if (period === 'semanal') {
        const end = new Date(start)
        end.setDate(end.getDate() + 6)
        const y = end.getFullYear()
        const m = String(end.getMonth() + 1).padStart(2, '0')
        const d = String(end.getDate()).padStart(2, '0')
        return {
            fecha_desde: startDateStr,
            fecha_hasta: `${y}-${m}-${d}`,
            dias: 7,
        }
    }

    if (period === 'mensual') {
        const lastDayOfMonth = new Date(year, month, 0)
        const diffDays = Math.round((lastDayOfMonth - start) / (1000 * 60 * 60 * 24)) + 1
        let end = lastDayOfMonth
        let totalDays = diffDays
        if (diffDays > 31) {
            end = new Date(start)
            end.setDate(end.getDate() + 30)
            totalDays = 31
        }
        const y = end.getFullYear()
        const m = String(end.getMonth() + 1).padStart(2, '0')
        const d = String(end.getDate()).padStart(2, '0')
        return {
            fecha_desde: startDateStr,
            fecha_hasta: `${y}-${m}-${d}`,
            dias: totalDays,
        }
    }

    return { fecha_desde: startDateStr, fecha_hasta: startDateStr, dias: 1 }
}

/**
 * Nombres cortos abreviados de los días de la semana en español.
 * @type {string[]}
 */
const SHORT_DAYS = ['Dom', 'Lun', 'Mar', 'Mié', 'Jue', 'Vie', 'Sáb']

/**
 * Expande un rango temporal [`startDateStr`, `endDateStr`] en una lista detallada de días individuales
 * con metadatos útiles para renderizar chips seleccionables en la interfaz gráfica (exclusión de días).
 *
 * @param {string} startDateStr - Fecha inicial en formato ISO 'YYYY-MM-DD'.
 * @param {string} endDateStr - Fecha final en formato ISO 'YYYY-MM-DD'.
 * @returns {Array<{ date: string, dayName: string, shortDate: string, isWeekend: boolean }>} Lista de días con metadatos.
 */
export function expandDateRange(startDateStr, endDateStr) {
    if (!startDateStr || !endDateStr) return []

    const [sy, sm, sd] = startDateStr.split('-').map(Number)
    const [ey, em, ed] = endDateStr.split('-').map(Number)
    const current = new Date(sy, sm - 1, sd)
    const end = new Date(ey, em - 1, ed)

    const result = []
    while (current <= end) {
        const y = current.getFullYear()
        const m = String(current.getMonth() + 1).padStart(2, '0')
        const d = String(current.getDate()).padStart(2, '0')
        const dayOfWeek = current.getDay()

        result.push({
            date: `${y}-${m}-${d}`,
            dayName: SHORT_DAYS[dayOfWeek],
            shortDate: `${d}/${m}`,
            isWeekend: dayOfWeek === 0 || dayOfWeek === 6,
        })

        current.setDate(current.getDate() + 1)
    }

    return result
}

/**
 * Agrupa una lista ordenada de fechas ISO ('YYYY-MM-DD') en bloques contiguos de días consecutivos.
 * Esencial cuando el usuario excluye días puntuales (ej. francos o fines de semana) para enviar
 * pedidos continuos respetando el contrato de la API.
 *
 * @param {string[]} sortedIsoDates - Arreglo ordenado ascendentemente de fechas en formato ISO.
 * @returns {Array<{ fecha_desde: string, fecha_hasta: string, dias: number }>} Bloques de fechas contiguas.
 * @example
 * groupConsecutiveDates(['2026-11-23', '2026-11-24', '2026-11-26'])
 * // -> [
 * //      { fecha_desde: '2026-11-23', fecha_hasta: '2026-11-24', dias: 2 },
 * //      { fecha_desde: '2026-11-26', fecha_hasta: '2026-11-26', dias: 1 }
 * //    ]
 */
export function groupConsecutiveDates(sortedIsoDates) {
    if (!Array.isArray(sortedIsoDates) || sortedIsoDates.length === 0) return []

    const blocks = []
    let blockStart = sortedIsoDates[0]
    let prevDateStr = sortedIsoDates[0]
    let count = 1

    for (let i = 1; i < sortedIsoDates.length; i++) {
        const currStr = sortedIsoDates[i]
        const [py, pm, pd] = prevDateStr.split('-').map(Number)
        const nextExpected = new Date(py, pm - 1, pd + 1)
        const expStr = `${nextExpected.getFullYear()}-${String(nextExpected.getMonth() + 1).padStart(2, '0')}-${String(nextExpected.getDate()).padStart(2, '0')}`

        if (currStr === expStr) {
            count++
        } else {
            blocks.push({ fecha_desde: blockStart, fecha_hasta: prevDateStr, dias: count })
            blockStart = currStr
            count = 1
        }
        prevDateStr = currStr
    }

    blocks.push({ fecha_desde: blockStart, fecha_hasta: prevDateStr, dias: count })
    return blocks
}

/**
 * Formatea una fecha en formato ISO ('YYYY-MM-DD') o instancia de Date a 'DD/MM/AAAA'
 * conforme a los requerimientos de accesibilidad y presentación en español.
 *
 * @param {string|Date|null|undefined} dateVal - Fecha en formato ISO ('YYYY-MM-DD') o instancia Date.
 * @returns {string} Fecha formateada como 'DD/MM/AAAA' o cadena vacía si es nula/inválida.
 * @example
 * formatDate('2026-11-20') // -> '20/11/2026'
 */
export function formatDate(dateVal) {
    if (!dateVal) return ''
    if (typeof dateVal === 'string') {
        const parts = dateVal.split('T')[0].split('-')
        if (parts.length === 3) {
            const [y, m, d] = parts
            return `${d.padStart(2, '0')}/${m.padStart(2, '0')}/${y}`
        }
    }
    const d = new Date(dateVal)
    if (isNaN(d.getTime())) return String(dateVal)
    const day = String(d.getDate()).padStart(2, '0')
    const month = String(d.getMonth() + 1).padStart(2, '0')
    const year = d.getFullYear()
    return `${day}/${month}/${year}`
}

/**
 * Normaliza una cadena de texto eliminando diacríticos/acentos/tildes, comillas
 * tipográficas/simples/dobles, espacios superfluos y convirtiendo a minúsculas.
 * Permite realizar búsquedas dinámicas e insensibles (ej: "Sofía" == "sofia", "Gómez" == "gomez").
 *
 * @param {string|number|null|undefined} str - Cadena de texto o valor a normalizar.
 * @returns {string} Cadena normalizada sin tildes ni caracteres especiales.
 * @example
 * normalizeText('  "Sofía Martínez"  ') // -> "sofia martinez"
 */
export function normalizeText(str) {
    if (!str) return ''
    return String(str)
        .normalize('NFD')
        .replace(/[\u0300-\u036f]/g, '')
        .toLowerCase()
        .replace(/['"“”‘’`´]/g, '')
        .trim()
}
