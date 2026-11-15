import { ref } from 'vue'

const toasts = ref([])
let nextId = 1

export function useToast() {
    function removeToast(id) {
        toasts.value = toasts.value.filter((t) => t.id != id)
    }

    function addToast(message, type = 'info', duration = 4500) {
        const id = nextId++
        toasts.value.push({ id, message, type })
        if (duration > 0) {
            setTimeout(() => removeToast(id), duration)
        }
        return id
    }

    return {
        toasts,
        addToast,
        removeToast,
        success: (msg, ms) => addToast(msg, 'success', ms),
        warning: (msg, ms) => addToast(msg, 'warning', ms),
        error: (msg, ms) => addToast(msg, 'error', ms),
        info: (msg, ms) => addToast(msg, 'info', ms)
    }
}

