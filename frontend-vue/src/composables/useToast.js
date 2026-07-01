import { ref } from 'vue'

const toastMessage = ref('')
const toastVisible = ref(false)
let toastTimer = null

export function useToast() {
  function showToast(message) {
    toastMessage.value = message
    toastVisible.value = true
    if (toastTimer) clearTimeout(toastTimer)
    toastTimer = setTimeout(() => {
      toastVisible.value = false
    }, 2200)
  }

  return {
    toastMessage,
    toastVisible,
    showToast,
  }
}
