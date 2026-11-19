<script setup>
defineProps({puedeBuscar: { type: Boolean, default: false } })
const emit = defineEmits(['digito', 'borrar', 'limpiar', 'buscar'])


const DIGITOS = ['1', '2', '3', '4', '5', '6', '7', '8', '9']
</script>
    <template>
    <div class="teclado">
        <button v-for="d in DIGITOS" :key="d" class="tecla" @click="emit('digito', d)">
      {{ d }}
        </button>
    <button class="tecla secundaria" aria-label="Borrar último dígito" @click="emit('borrar')">⌫</button>
    <button class="tecla" @click="emit('digito', '0')">0</button>
    <button class="tecla secundaria" @click="emit('limpiar')">Limpiar</button>
    <button class="tecla buscar" :disabled="!puedeBuscar" @click="emit('buscar')">
      Buscar
    </button>
  </div>
</template>
<style scoped>
.teclado {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 0.6rem;
}
.tecla {
  min-height: 64px;
  font-size: 1.5rem;
  font-weight: 600;
  background: #fff;
  border: 1px solid #ccc;
  border-radius: 12px;
  cursor: pointer;
}
.tecla:active { background: #e6efee; }
.secundaria { font-size: 1.1rem; background: #f4f4f4; }
.buscar {
  grid-column: 1 / -1;
  background: #2f6f68;
  color: #fff;
  font-size: 1.2rem;
}
.buscar:disabled { background: #a9c3c0; cursor: not-allowed; }
@media (max-height: 850px) and (min-width: 768px) {   /* tablet/notebook horizontal */
  .tecla { min-height: 52px; }
  .teclado { gap: 0.5rem; }
}
</style>