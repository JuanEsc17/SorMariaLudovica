import { defineStore } from 'pinia'
import { ref, computed } from 'vue'

const API_URL = import.meta.env.VITE_API_URL || '/api'

export const useConfigStore = defineStore('config', () => {
    // ==========================================
    // ESTADO (STATE)
    // ==========================================
    const modoMantenimiento = ref(false)
    const mensajeMantenimiento = ref('')
    const horarioCorte = ref('18:00')
    const itemsPorPagina = ref(25)
    const horariosComida = ref({
        desayuno: { inicio: '07:00', fin: '09:00' },
        almuerzo: { inicio: '12:00', fin: '14:30' },
        merienda: { inicio: '16:00', fin: '18:00' },
        cena: { inicio: '20:00', fin: '22:30' }
    })

    const loaded = ref(false)
    const loading = ref(false)
    const error = ref(null)

    // ==========================================
    // GETTERS (PROPIEDADES COMPUTADAS)
    // ==========================================
    const isMaintenance = computed(() => modoMantenimiento.value)

    // Calcula automáticamente qué comida está transcurriendo según la hora actual
    const comidaActual = computed(() => {
        const ahora = new Date()
        const horaActual = `${String(ahora.getHours()).padStart(2, '0')}:${String(ahora.getMinutes()).padStart(2, '0')}`

        for (const [comida, rango] of Object.entries(horariosComida.value)) {
            if (horaActual >= rango.inicio && horaActual <= rango.fin) {
                return comida // 'desayuno' | 'almuerzo' | 'merienda' | 'cena'
            }
        }
        return null // Fuera de horario de comedor
    })
    // Recibe una fecha y devuelve la comida en curso según los horarios configurados.
    // Si está fuera de horario, devuelve la próxima del día; después de la cena, la cena.
    function comidaSegunHora(fecha = new Date()) {
        const hh = String(fecha.getHours()).padStart(2, '0')
        const mm = String(fecha.getMinutes()).padStart(2, '0')
        const hora = `${hh}:${mm}`
        const entradas = Object.entries(horariosComida.value)

        const enCurso = entradas.find(([, r]) => hora >= r.inicio && hora <= r.fin)
        if (enCurso) return enCurso[0]

        const proxima = entradas.find(([, r]) => hora < r.inicio)
        return proxima ? proxima[0] : entradas[entradas.length - 1][0]
    }
    // ==========================================
    // ACCIONES (ACTIONS)
    // ==========================================
    async function fetchConfig() {
        loading.value = true
        error.value = null

        try {
            const response = await fetch(`${API_URL}/configuration/`)

            if (!response.ok) {
                throw new Error(`Error ${response.status} al obtener configuración`)
            }

            const data = await response.json()

            modoMantenimiento.value = Boolean(data.modo_mantenimiento)
            mensajeMantenimiento.value = data.mensaje_mantenimiento || ''
            horarioCorte.value = data.horario_corte || '18:00'
            itemsPorPagina.value = Number(data.items_por_pagina) || 25

            if (data.horarios_comida) {
                horariosComida.value = data.horarios_comida
            }

            loaded.value = true
            return data
        } catch (err) {
            console.error('Error cargando configuración:', err)
            error.value = err.message
            return null
        } finally {
            loading.value = false
        }
    }

    return {
        // Estado
        modoMantenimiento,
        mensajeMantenimiento,
        horarioCorte,
        itemsPorPagina,
        horariosComida,
        loaded,
        loading,
        error,
        // Getters
        isMaintenance,
        comidaActual,
        comidaSegunHora,
        // Acciones
        fetchConfig
    }
})