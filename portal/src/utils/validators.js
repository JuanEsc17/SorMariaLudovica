const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

export function validarRequerido(valor, campoNombre = 'Este campo') {
    const texto = String(valor ?? '').trim()
    return texto ? null : `${campoNombre} es obligatorio.`
}

export function validarDNI(dni) {
    const limpio = String(dni ?? '').trim()
    return /^\d{7,8}$/.test(limpio) ? null : 'El DNI debe contener entre 7 y 8 dígitos numéricos.'
}

export function validarEmail(email) {
    const limpio = String(email ?? '').trim()
    return EMAIL_RE.test(limpio) ? null : 'Ingresá un correo electrónico válido.'
}

export function validarFecha(fecha) {
    if (!fecha) return 'La fecha es obligatoria.'
    const d = new Date(`${fecha}T00:00:00`)
    return Number.isNaN(d.getTime()) ? 'Ingresá una fecha válida.' : null
}

export function validarRangoFechas(desde, hasta) {
    const errDesde = validarFecha(desde)
    if (errDesde) return errDesde
    const errHasta = validarFecha(hasta)
    if (errHasta) return errHasta
    return desde <= hasta ? null : 'La fecha "Desde" no puede ser posterior a la fecha "Hasta".'
}