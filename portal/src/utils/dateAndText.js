/**
 * Calcula la fecha mínima seleccionable según el horario de corte del sistema.
 * Si la hora actual es anterior al corte de hoy -> mañana (+1 día).
 * Si ya pasó el corte de hoy -> pasado mañana (+2 días).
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
 * Calcula el rango de fechas (fecha_desde, fecha_hasta) según la periodicidad.
 * - diaria: fecha_desde == fecha_hasta (1 día)
 * - semanal: fecha_hasta = fecha_desde + 6 días (7 días exactos)
 * - mensual: fecha_hasta = último día del mes corriente o máx 31 días.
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
 * Normaliza texto eliminando acentos/tildes, comillas y convirtiendo a minúsculas.
 */
export function normalizeText(str) {
    if (!str) return ''
    return String(str)
        .normalize('NFD')
        .replace(/[\u0300-\u036f]/g, '')
        .toLowerCase()
        .replace(/['"""''`´]/g, '')
        .trim()
}