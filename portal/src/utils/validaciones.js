// Reglas iguales a las del backend (validators/authorized_meals.py),
// para que el front no acepte algo que después el back rechace.
export const DNI_MIN = 7
export const DNI_MAX = 8
const SOLO_DIGITOS = /^\d*$/
const PATRON_NOMBRE = /^[A-Za-zÁÉÍÓÚÜÑáéíóúüñ' ]+$/
const NOMBRE_MAX = 100

/**
 * Valida un DNI.
 * Devuelve { valido, error }:
 *  - error: texto para mostrar si hay algo mal (letras, demasiado largo).
 *  - valido=false sin error: está incompleto (todavía no llegó a 7 dígitos).
 */
export function validarDni(texto){
    const valor = String(texto ?? '').trim()
    if (!SOLO_DIGITOS.test(valor)) 
        return { valido: false,
                error: 'El DNI solo puede contener dígitos' }

    if (valor.length < DNI_MIN)
        return { valido: false, error: null }
    if (valor.length > DNI_MAX)
        return { valido: false,
                error: `El DNI no puede tener más de ${DNI_MAX} dígitos` }
    return { valido: true, error: null }
            
}
/** Valida un nombre o apellido:
 *  solo letras (con tildes y ñ), apóstrofo y espacios. */
export function validarNombre(texto, minimo = 2){
    const valor = String(texto ?? '').trim()
    if (valor === '') return { valido: false, error:null}
    if (valor.length > NOMBRE_MAX)
        return { valido: false,
                error: `El nombre no puede tener más de ${NOMBRE_MAX} caracteres` }
    if (!PATRON_NOMBRE.test(valor))
        return { valido: false,
                error: 'El nombre solo puede contener letras, espacios y apóstrofos' }
    if (valor.length < minimo)
        return { valido: false,
                error: `El nombre debe tener al menos ${minimo} caracteres` }
    return { valido: true, error: null }
}