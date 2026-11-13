<script setup>
import { ref, computed } from 'vue'

// --- ESTADOS DE LA VISTA ---
const periodicity = ref('daily')
const selectedDate = ref(new Date().toISOString().split('T')[0])
const cutoffTime = ref('18:00')

// Cupos asignados al sector
const sectorQuotas = ref({
  desayuno: 10,
  almuerzo: 15,
  merienda: 10,
  cena: 8
})

// Listado de personal del sector y residentes agregados
const personnelList = ref([
  { id: 1, dni: '35123456', nombre: 'Gonzalo', apellido: 'Pérez', tipo: 'Fijo', menu: 'General', meals: { desayuno: true, almuerzo: true, merienda: false, cena: false } },
  { id: 2, dni: '38987654', nombre: 'Mariana', apellido: 'Gómez', tipo: 'Celíaco', menu: 'Celíaco', meals: { desayuno: true, almuerzo: true, merienda: true, cena: false } },
  { id: 3, dni: '40111222', nombre: 'Lucas', apellido: 'Fernández', tipo: 'Fijo', menu: 'Vegetariano', meals: { desayuno: true, almuerzo: true, merienda: false, cena: true } },
  { id: 4, dni: '41555666', nombre: 'Sofía', apellido: 'Martínez', tipo: 'Residente', menu: 'General', meals: { desayuno: false, almuerzo: true, merienda: true, cena: false } },
  { id: 5, dni: '43888999', nombre: 'Martín', apellido: 'Díaz', tipo: 'Residente', menu: 'Celíaco', meals: { desayuno: false, almuerzo: false, merienda: false, cena: true } }
])

const residentSearchQuery = ref('')

// --- CÁLCULOS EN TIEMPO REAL ---
const totalsByMeal = computed(() => {
  const totals = { desayuno: 0, almuerzo: 0, merienda: 0, cena: 0 }
  personnelList.value.forEach(person => {
    Object.keys(person.meals).forEach(meal => {
      if (person.meals[meal]) totals[meal]++
    })
  })
  return totals
})

function getItemStatus(personIndex, mealKey) {
  if (!personnelList.value[personIndex].meals[mealKey]) return null

  let countBefore = 0
  for (let i = 0; i < personIndex; i++) {
    if (personnelList.value[i].meals[mealKey]) {
      countBefore++
    }
  }

  const quotaLimit = sectorQuotas.value[mealKey] || 0
  return countBefore < quotaLimit ? 'REGULAR' : 'EXCEPCIÓN'
}

function toggleAllMeal(mealKey, value) {
  personnelList.value.forEach(p => { p.meals[mealKey] = value })
}

function submitRequest() {
  console.log('Enviando pedido a la API...', {
    periodicity: periodicity.value,
    date: selectedDate.value,
    personnel: personnelList.value
  })
  alert('¡Estructura de pedido lista para conectar con la API!')
}
</script>

<template>
  <div class="w-full min-h-screen pb-16 px-4 sm:px-8 lg:px-12 pt-6 space-y-8 text-gray-100">
    
    <!-- ENCABEZADO PRINCIPAL -->
    <div class="flex flex-col lg:flex-row lg:items-center lg:justify-between bg-zinc-900/90 p-6 sm:p-8 rounded-3xl shadow-xl border border-zinc-800/80 gap-6 backdrop-blur-md">
      <div class="space-y-1">
        <h1 class="text-3xl font-extrabold tracking-tight text-white">Carga de Pedido de Comidas</h1>
        <p class="text-sm text-zinc-400">Gestión y control operativo del sector: <span class="font-semibold text-emerald-400">Sector Asignado (Jefe de Servicio)</span></p>
      </div>
      <div class="bg-amber-950/50 border border-amber-700/50 text-amber-300 text-xs px-4 py-3 rounded-2xl flex items-center gap-3 shadow-inner">
        <svg class="w-5 h-5 text-amber-400 shrink-0" fill="currentColor" viewBox="0 0 20 20">
          <path fill-rule="evenodd" d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z" clip-rule="evenodd" />
        </svg>
        <span>Horario límite de carga (Corte): <strong class="font-bold text-amber-200 text-sm">{{ cutoffTime }} hs</strong></span>
      </div>
    </div>

    <!-- SELECCIÓN DE PERIODICIDAD Y FECHA -->
    <div class="bg-zinc-900/90 p-6 sm:p-8 rounded-3xl shadow-xl border border-zinc-800/80 grid grid-cols-1 md:grid-cols-3 gap-6 items-end">
      <div class="space-y-2">
        <label class="block text-xs font-bold text-zinc-400 uppercase tracking-wider">Periodicidad del Pedido</label>
        <select v-model="periodicity" class="w-full bg-zinc-800/90 border border-zinc-700 rounded-2xl text-sm text-white focus:ring-2 focus:ring-emerald-500 focus:border-emerald-500 py-3 px-4 transition-all shadow-inner">
          <option value="daily">Diaria (1 día)</option>
          <option value="weekly">Semanal (7 días)</option>
          <option value="monthly">Mensual (Mes completo)</option>
        </select>
      </div>
      <div class="space-y-2">
        <label class="block text-xs font-bold text-zinc-400 uppercase tracking-wider">Fecha de Inicio</label>
        <input type="date" v-model="selectedDate" class="w-full bg-zinc-800/90 border border-zinc-700 rounded-2xl text-sm text-white focus:ring-2 focus:ring-emerald-500 focus:border-emerald-500 py-3 px-4 transition-all shadow-inner" />
      </div>
      <div>
        <button class="w-full bg-emerald-600 hover:bg-emerald-500 text-white text-sm font-semibold py-3 px-6 rounded-2xl transition-all shadow-lg shadow-emerald-900/30">
          Cargar plantilla previa
        </button>
      </div>
    </div>

    <!-- TARJETAS DE INDICADORES DE CUPOS -->
    <div class="grid grid-cols-2 lg:grid-cols-4 gap-6">
      <div v-for="(limit, meal) in sectorQuotas" :key="meal" class="bg-zinc-900/90 p-6 rounded-3xl border border-zinc-800/80 shadow-xl flex flex-col justify-between space-y-4">
        <div>
          <span class="text-xs font-bold uppercase tracking-widest text-zinc-400 block">{{ meal }}</span>
          <div class="flex items-baseline justify-between mt-2">
            <span class="text-3xl font-black text-white">{{ totalsByMeal[meal] }}</span>
            <span class="text-xs text-zinc-400 font-medium">Cupo máx: <strong class="text-zinc-200">{{ limit }}</strong></span>
          </div>
        </div>
        <div class="w-full bg-zinc-800 rounded-full h-2.5 overflow-hidden p-0.5">
          <div 
            class="h-full rounded-full transition-all duration-500"
            :class="totalsByMeal[meal] > limit ? 'bg-amber-500 shadow-amber-500/50' : 'bg-emerald-500 shadow-emerald-500/50'"
            :style="{ width: Math.min((totalsByMeal[meal] / limit) * 100, 100) + '%' }"
          ></div>
        </div>
      </div>
    </div>

    <!-- TABLA PRINCIPAL DE SELECCIÓN DE COMIDAS -->
    <div class="bg-zinc-900/90 rounded-3xl shadow-xl border border-zinc-800/80 overflow-hidden">
      
      <!-- Barra superior de búsqueda y acciones -->
      <div class="p-6 border-b border-zinc-800 bg-zinc-900/50 flex flex-col sm:flex-row gap-4 justify-between items-center">
        <h2 class="text-lg font-bold text-white tracking-wide">Personal Incluido en el Pedido</h2>
        <div class="flex gap-3 w-full sm:w-auto">
          <input 
            type="text" 
            v-model="residentSearchQuery" 
            placeholder="Buscar por DNI o Nombre..."
            class="text-xs bg-zinc-800 border border-zinc-700 text-white placeholder-zinc-400 rounded-2xl px-4 py-3 w-full sm:w-80 focus:ring-2 focus:ring-emerald-500 focus:border-emerald-500 transition-all shadow-inner"
          />
          <button class="bg-zinc-800 hover:bg-zinc-700 border border-zinc-700 text-white text-xs px-5 py-3 rounded-2xl font-semibold whitespace-nowrap transition-all shadow-md">
            + Agregar Residente
          </button>
        </div>
      </div>

      <!-- Tabla Estilizada y Espaciosa -->
      <div class="overflow-x-auto">
        <table class="w-full text-left border-collapse">
          <thead>
            <tr class="bg-zinc-800/50 text-zinc-400 text-xs font-bold uppercase tracking-wider border-b border-zinc-800">
              <th class="py-5 px-6">Persona / DNI</th>
              <th class="py-5 px-4">Tipo</th>
              <th class="py-5 px-4">Menú</th>
              <th class="py-5 px-6 text-center" v-for="meal in ['desayuno', 'almuerzo', 'merienda', 'cena']" :key="meal">
                <div class="flex flex-col items-center justify-center gap-1.5">
                  <span class="text-zinc-200 tracking-wider font-extrabold">{{ meal.toUpperCase() }}</span>
                  <button @click="toggleAllMeal(meal, true)" class="text-[11px] text-emerald-400 hover:text-emerald-300 font-semibold transition-colors bg-emerald-950/60 px-2.5 py-0.5 rounded-lg border border-emerald-800/60">
                    Marcar todos
                  </button>
                </div>
              </th>
            </tr>
          </thead>
          <tbody class="divide-y divide-zinc-800/60 text-sm">
            <tr v-for="(person, idx) in personnelList" :key="person.id" class="hover:bg-zinc-800/30 transition-colors">
              <td class="py-5 px-6">
                <div class="font-bold text-white text-base">{{ person.apellido }}, {{ person.nombre }}</div>
                <div class="text-xs text-zinc-400 mt-0.5">DNI: {{ person.dni }}</div>
              </td>
              <td class="py-5 px-4">
                <span :class="person.tipo === 'Residente' ? 'bg-purple-950/70 text-purple-300 border-purple-800/80' : 'bg-zinc-800 text-zinc-300 border-zinc-700'" class="text-xs font-semibold px-3 py-1 rounded-xl border inline-block shadow-xs">
                  {{ person.tipo }}
                </span>
              </td>
              <td class="py-5 px-4">
                <span class="text-xs bg-zinc-800/80 text-zinc-200 px-3 py-1 rounded-xl border border-zinc-700 font-medium inline-block shadow-xs">
                  {{ person.menu }}
                </span>
              </td>

              <!-- Checkbox moderno y centrado -->
              <td v-for="meal in ['desayuno', 'almuerzo', 'merienda', 'cena']" :key="meal" class="py-5 px-6 text-center">
                <div class="flex flex-col items-center justify-center gap-2">
                  <label class="relative flex items-center justify-center cursor-pointer p-2">
                    <input 
                      type="checkbox" 
                      v-model="person.meals[meal]"
                      class="w-5 h-5 accent-emerald-500 rounded-lg cursor-pointer bg-zinc-800 border-zinc-700"
                    />
                  </label>
                  <span 
                    v-if="person.meals[meal]" 
                    :class="getItemStatus(idx, meal) === 'EXCEPCIÓN' ? 'bg-amber-950/80 text-amber-300 border-amber-700/80' : 'bg-emerald-950/80 text-emerald-300 border-emerald-700/80'"
                    class="text-[10px] font-black px-2 py-0.5 rounded-lg border tracking-wider shadow-sm"
                  >
                    {{ getItemStatus(idx, meal) }}
                  </span>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <!-- FOOTER DE CONFIRMACIÓN ESPACIADO -->
      <div class="p-6 sm:p-8 bg-zinc-900/80 border-t border-zinc-800 flex flex-col sm:flex-row justify-end gap-4 items-center">
        <button class="w-full sm:w-auto px-6 py-3 border border-zinc-700 rounded-2xl text-sm font-semibold text-zinc-300 hover:bg-zinc-800 transition-colors bg-zinc-800/60 shadow-md">
          Cancelar
        </button>
        <button @click="submitRequest" class="w-full sm:w-auto px-8 py-3 bg-emerald-600 hover:bg-emerald-500 text-white text-sm font-bold rounded-2xl shadow-xl shadow-emerald-900/40 transition-all">
          Confirmar y Guardar Pedido
        </button>
      </div>

    </div>
  </div>
</template>