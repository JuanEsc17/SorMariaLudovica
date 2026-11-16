import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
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


    // ==========================================
    // GETTERS (PROPIEDADES COMPUTADAS)
    // ==========================================
    const validacion = computed(() =>
        modoBusqueda.value === 'dni' ? validarDni(texto.value) : validarNombre(texto.value)
    )

    // ==========================================
    // ACCIONES (ACTIONS)
    // ==========================================

    function estaSeleccionada(personaId) {
        return seleccionadas.value.some((item) => item.persona.id === personaId)
    }

    function agregarPersona(item) {
        if (!estaSeleccionada(item.persona.id)) {
            seleccionadas.value.push(item)
        }
        if(item.comidas[comida.value] !== 'pendiente')return
    }

    function quitarPersona(personaId) {
        seleccionadas.value = seleccionadas.value.filter((i) => i.persona.id !== personaId)
        // Si la persona es el responsable, se elimina
        //if (responsable.value.personaId === personaId) responsable.value.personaId = null en comentario porque todavia no lo uso
    }

    async function cargarSectores() {
        if (sectores.value.length) return               // ya cargados
        try {
            sectores.value = await apiClient.get('/sectors/')
        } catch (err) {
            errorBusqueda.value = mensajeDeError(err)
        }
    }
// Personas del sector con la comida en curso PENDIENTE.
    async function buscarPorSector(id) {
        sectorId.value = id
        buscando.value = true
        errorBusqueda.value = ''
        try {
            const items = await traerTodasLasPaginas({ sector_id: id, tipo_comida: comida.value })
            resultados.value = items.filter((i) => i.comidas[comida.value] === 'pendiente')
            busquedaHecha.value = true
        } catch (err) {
            errorBusqueda.value = mensajeDeError(err)
        } finally {
            buscando.value = false
        }
    }

    function seleccionarTodos() {
        resultados.value.forEach(agregarPersona)
    }


    function cambiarComida(nueva, manual = true) {
        if (nueva === comida.value) return
        comida.value = nueva
        comidaManual.value = manual
        seleccionadas.value = []   // lo seleccionado era para la otra comida
        resultados.value = []
        busquedaHecha.value = false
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
        //capa 3: aunque el botón esté deshabilitado, se vuelve a validar acá.}
  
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
    function mensajeDeError(error) {
        if (error instanceof ApiError) return error.message // error que devolvio la api
        return 'Error de conexión. Intenta nuevamente.'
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
    }
})