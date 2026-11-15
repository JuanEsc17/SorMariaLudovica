<script setup>
import { computed } from 'vue'
import { useRoute, RouterView } from 'vue-router'
import AppLayout from './views/AppLayout.vue';

const route = useRoute()

// el layout con la barra superior y navegacion solo se muestra en rutas autenticads
const requiereLayout = computed(() => {
  return route.meta?.requiresAuth === true && !route.meta?.kiosk
})
</script>

<template>
    <AppLayout v-if="requiereLayout">
        <RouterView />
    </AppLayout>
    <RouterView v-else/>
</template>