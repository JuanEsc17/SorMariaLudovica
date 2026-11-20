import { defineStore } from 'pinia'
import { ref, computed, watch } from 'vue'
import { apiClient, ApiError } from '@/services/apiClient'
import { validarDni, validarNombre, DNI_MAX } from '@/utils/validaciones'
export const useKioskStore = defineStore('kiosk', () => {
    // ==========================================
    // ESTADO (STATE)
    // ==========================================
    const comida = ref('desayuno') // comida en curso: desayuno, almuerzo, merienda, cena
    const comidaManual = ref(false) // true si el usuario lo eligi'o

    const modoBusqueda = ref('dni') // 'dni' | 'nombre'
    const texto = ref('') // texto ingresado en el input de búsqueda
    const resultados = ref([]) //items de autorized_meals que coinciden con la búsqueda
    const buscando = ref(false) // true mientras se hace la búsqueda
    const busquedaHecha = ref(false) // para mostrar no se encontraron despues de buscar)
    const errorBusqueda = ref('')

    const seleccionadas = ref([])       // items agregados al retiro
    const sectores = ref([])
    const sectorId = ref(null)

    const responsable = ref({ tipo: null, personaId: null, tercero: { dni: '', nombre: '', apellido: '' } })
    const enviando = ref(false)
    const mensajeExito = ref('')
    const mensajeError = ref('')
    const puedeReintentar = ref(false)   // true si falló por red o 500 (vale la pena reintentar)

    //para mostrar las ultimas entregas 
    const entregasRecientes = ref([])
    const resumenDia = ref(null)
    const errorResumen = ref('')

    // ==========================================
    // GETTERS (PROPIEDADES COMPUTADAS)
    // ==========================================
    const requiereResponsable = computed(() => seleccionadas.value.length > 1)

    const validacion = computed(() =>
        modoBusqueda.value === 'dni' ? validarDni(texto.value) : validarNombre(texto.value)
    )
    // Errores del tercero, campo por campo (se muestran debajo de cada input).
    const erroresTercero = computed(() => {
        const t = responsable.value.tercero
        return {
            dni: validarDni(t.dni).error,
            nombre: validarNombre(t.nombre).error,
            apellido: validarNombre(t.apellido).error,
        }
    })

    const responsableValido = computed(() => {
        const r = responsable.value
        // Si eligió tercero, se valida siempre (sea 1 persona o varias)
        if (r.tipo === 'tercero') {
            return validarDni(r.tercero.dni).valido
                && validarNombre(r.tercero.nombre).valido
                && validarNombre(r.tercero.apellido).valido
        }
        // Con una sola persona, si no eligió tercero, retira ella misma
        if (!requiereResponsable.value) return true
        if (r.tipo === 'persona') return estaSeleccionada(r.personaId)
    return false
    })

    const puedeConfirmar = computed(() =>
        seleccionadas.value.length > 0 && responsableValido.value && !enviando.value
    )

    // Si se modifica lo que se busca (⌫, dígitos, teclado, pegar), el resultado
    // anterior ya no corresponde a lo escrito: se borran las tarjetas,
    // el "no se encontraron" y el error. Hay que volver a tocar Buscar.
    watch(texto, () => {
        resultados.value = []
        busquedaHecha.value = false
        errorBusqueda.value = ''
    })

    // ==========================================
    // ACCIONES (ACTIONS)
    // ==========================================

    function limpiarMensajes() {
    mensajeExito.value = ''
    mensajeError.value = ''
    puedeReintentar.value = false
    }

    function vaciarRetiro() {
    seleccionadas.value = []
    sectorId.value = null
    responsable.value = { tipo: null, personaId: null, tercero: { dni: '', nombre: '', apellido: '' } }
    mensajeError.value = ''
    puedeReintentar.value = false
    }

    function estaSeleccionada(personaId) {
        return seleccionadas.value.some((item) => item.persona.id === personaId)
    }

    function agregarPersona(item) {
        if (item.comidas[comida.value] !== 'pendiente') return
        limpiarMensajes()
        if (!estaSeleccionada(item.persona.id)) seleccionadas.value.push(item)
    
    }

    function quitarPersona(personaId) {
        seleccionadas.value = seleccionadas.value.filter((i) => i.persona.id !== personaId)
        // Si la quitada era la responsable, hay que volver a elegir
        const r = responsable.value
        if (r.tipo === 'persona' && r.personaId === personaId) {
            r.tipo = null
            r.personaId = null
        }
    }

    async function cargarSectores() {
        if (sectores.value.length) return               // ya cargados
        try {
            sectores.value = await apiClient.get('/sectors/')
        } catch (err) {
            errorBusqueda.value = mensajeDeError(err)
        }
    }
    // Número de la última búsqueda por sector: sirve para descartar respuestas viejas
    // (si se cambia de comida rápido, una respuesta anterior puede llegar después).
    let ultimaBusquedaSector = 0

    // Personas del sector con la comida en curso PENDIENTE.
    async function buscarPorSector(id) {
        const numero = ++ultimaBusquedaSector
        limpiarMensajes()
        sectorId.value = id
        buscando.value = true
        errorBusqueda.value = ''
        try {
            // Sin tipo_comida: se trae el día completo de cada persona, así la tarjeta
            // muestra bien las 4 comidas. El filtro de "pendiente" se hace acá abajo.
            const items = await traerTodasLasPaginas({ sector_id: id })
            if (numero !== ultimaBusquedaSector) return      // llegó tarde: se ignora
            resultados.value = items.filter((i) => i.comidas[comida.value] === 'pendiente')
            busquedaHecha.value = true
        } catch (err) {
            if (numero !== ultimaBusquedaSector) return
            errorBusqueda.value = mensajeDeError(err)
        } finally {
            if (numero === ultimaBusquedaSector) buscando.value = false
        }
    }

    function seleccionarTodos() {
        resultados.value.forEach(agregarPersona)
    }

    function cambiarComida(nueva, manual = true) {
        if (nueva === comida.value) return
        limpiarMensajes()
        comida.value = nueva
        comidaManual.value = manual
        seleccionadas.value = []   // lo seleccionado era para la otra comida
        resultados.value = []
        busquedaHecha.value = false

        // En la búsqueda por sector no hay botón "Buscar": si había un sector
        // elegido, se vuelve a cargar con la comida nueva.
        if (sectorId.value) buscarPorSector(sectorId.value)
    }
    function cambiarModo(modo){
        modoBusqueda.value = modo
        texto.value = ''
        resultados.value = []
        busquedaHecha.value = false
        errorBusqueda.value = ''
    }
    //Teclado en pantalla: solo agrega si no se pasa del maximo (capa 1)
    function agregarDigito(d){
        if (texto.value.length < DNI_MAX) texto.value += d
    }
    function limpiarTexto() {
        texto.value = ''
        resultados.value = []
        busquedaHecha.value = false
        errorBusqueda.value = ''
    }
    function borrarDigito(){
        texto.value = texto.value.slice(0, -1)
    }
    async function buscar(){
        //aunque el botón esté deshabilitado, se vuelve a validar acá.
        limpiarMensajes()
        if (!validacion.value.valido){
            errorBusqueda.value = validacion.value.error || 'Completa la búsqueda antes de continuar'
            return
        }
        const valor = texto.value.trim()
        const params = modoBusqueda.value === 'dni' ? { dni: valor } : { nombre: valor }

        buscando.value = true
        errorBusqueda.value = ''
        try {

            resultados.value = await traerTodasLasPaginas(params)
            busquedaHecha.value = true
        } catch (error) {
            resultados.value = []                        // no dejar la tarjeta de la búsqueda anterior
            busquedaHecha.value = false                  // para que no diga "no se encontraron"
            errorBusqueda.value = mensajeDeError(error)
        }
         finally {
            buscando.value = false
        }
    }
    // /authorized_meals/ devuelve paginado, así que traemos todas las páginas.
    async function traerTodasLasPaginas(params) {
        let page = 1
        let pages = 1
        let items = []
        do {
            const query = new URLSearchParams({ ...params, page })
            const data = await apiClient.get(`/authorized-meals/?${query}`)
            items = items.concat(data.items)
            pages = data.pages
            page++
        } while (page <= pages)
        return items
    }

    // Después de un 409: vuelve a pedir el estado de las personas del retiro y de la lista,
    // y saca del retiro a quienes ya no tienen la comida pendiente.
    async function recargarEstados(){
        const todos = [...seleccionadas.value, ...resultados.value]
        const dnis = [...new Set(todos.map((i) => i.persona.dni))] // sin duplicados

        const frescos = {}
        for (const dni of dnis){
            const items = await traerTodasLasPaginas({ dni})
        
            items.forEach((i) => {
                frescos[i.persona.id] = i
            })
        }
        const actualizar = (i)=> frescos[i.persona.id] || i
        resultados.value = resultados.value.map(actualizar)
        seleccionadas.value = seleccionadas.value
            .map(actualizar)
            .filter((i) => i.comidas[comida.value] === 'pendiente')


    }

    function elegirResponsablePersona(personaId) {
        responsable.value.tipo = 'persona'
        responsable.value.personaId = personaId
    }
    function elegirResponsableTercero() {
    responsable.value.tipo = 'tercero'
    responsable.value.personaId = null
    }

    // Arma el cuerpo del POST. NO se manda tipo_menu: el back lo toma de la autorización.
    function armarCuerpo() {
    const cuerpo = {
        tipo_comida: comida.value,
        personas: seleccionadas.value.map((i) => i.persona.id),
    }
    const r = responsable.value
    if (r.tipo === 'tercero') {
        const t = r.tercero
        cuerpo.responsable_tercero = { dni: t.dni.trim(), nombre: t.nombre.trim(), apellido: t.apellido.trim() }
    } else if (requiereResponsable.value) {
        cuerpo.responsable_id = r.personaId
    }
    // con 1 persona y sin tercero no se manda nada: el back toma a esa persona
    return cuerpo
    }

    async function confirmarEntrega() {
    if (!puedeConfirmar.value) return          // capa 3 de nuevo
    enviando.value = true
    mensajeError.value = ''
    puedeReintentar.value = false
    try {
        await apiClient.post('/deliveries', armarCuerpo())
        const n = seleccionadas.value.length
        mensajeExito.value = `Entrega registrada: ${comida.value} para ${n} persona${n > 1 ? 's' : ''}.`
        vaciarRetiro()
        resultados.value = []
        cargarRecientes()                        
    } catch (err) {
        mensajeError.value = mensajeDeError(err)
        // status 0 = sin conexión (lo arma apiClient); >= 500 = error del servidor.
        // 400 y 409 no se reintentan: hay que corregir los datos.
        puedeReintentar.value = !(err instanceof ApiError) || err.status === 0 || err.status >= 500
        if (err instanceof ApiError && err.status === 409) {
            try {
                await recargarEstados()                     // las tarjetas pasan a "Entregada"
            } catch {
                // si falla la recarga, queda lo anterior; el mensaje del 409 se sigue viendo
            }
            cargarRecientes()
        }
    } finally {
        enviando.value = false
    }
    }

    // Entregas de hoy de la comida en curso (el Comedor ve las del día por defecto).
    async function cargarRecientes() {
        try {
            const data = await apiClient.get(`/deliveries?${new URLSearchParams({ tipo_comida: comida.value })}`)
            entregasRecientes.value = data.items
        } catch {
            // si falla, se mantiene la lista anterior; el banner de conexión avisa
        }
    }

    // Totales autorizados vs. entregados del día, por comida y tipo de menú.
    async function cargarResumen() {
        errorResumen.value = ''
        try {
            resumenDia.value = await apiClient.get('/deliveries/summary')
        } catch (err) {
            errorResumen.value = mensajeDeError(err)
        }
    }

    function mensajeDeError(error) {
        if (error instanceof ApiError) return error.message // error que devolvio la api
        return 'Error de conexión. Intenta nuevamente.'
    }

    // Deja el kiosco como recién abierto: sin datos de la persona anterior.
    function reiniciar() {
    texto.value = ''
    resultados.value = []
    busquedaHecha.value = false
    errorBusqueda.value = ''
    seleccionadas.value = []
    responsable.value = { tipo: null, personaId: null, tercero: { dni: '', nombre: '', apellido: '' } }
    mensajeExito.value = ''
    mensajeError.value = ''
    errorResumen.value = ''
    sectorId.value = null
    comidaManual.value = false   // vuelve a la comida según el horario
    puedeReintentar.value = false
    }

    return {
        comida,
        comidaManual,
        modoBusqueda,
        texto,
        resultados,
        buscando,
        busquedaHecha,
        errorBusqueda,
        validacion,
        cambiarComida,
        cambiarModo,
        agregarDigito,
        borrarDigito,
        limpiarTexto,
        buscar,
        traerTodasLasPaginas,
        limpiarMensajes,
        mensajeDeError,
        estaSeleccionada,
        agregarPersona,
        quitarPersona,
        cargarSectores,
        buscarPorSector,
        seleccionarTodos,
        seleccionadas,
        sectores,
        sectorId,
        responsable,
        elegirResponsablePersona,
        elegirResponsableTercero,
        requiereResponsable,
        erroresTercero,
        responsableValido,
        puedeConfirmar,
        confirmarEntrega,
        enviando,
        mensajeExito,
        mensajeError,
        vaciarRetiro,
        cargarRecientes,
        entregasRecientes,
        cargarResumen,
        resumenDia,
        reiniciar,
        errorResumen,
        puedeReintentar,
        recargarEstados,
   
    }
})