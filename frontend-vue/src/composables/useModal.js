import { ref } from 'vue'

const modalVisible = ref(false)
const modalTitle = ref('')
const modalBody = ref('')

export function useModal() {
  function openModal(title, body) {
    modalTitle.value = title
    modalBody.value = body
    modalVisible.value = true
  }

  function closeModal() {
    modalVisible.value = false
  }

  return {
    modalVisible,
    modalTitle,
    modalBody,
    openModal,
    closeModal,
  }
}
