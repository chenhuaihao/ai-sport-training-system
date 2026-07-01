import { computed, ref } from 'vue'

const collapsed = ref(false)

export function useLayout() {
  function toggleSidebar() {
    collapsed.value = !collapsed.value
  }

  const shellClass = computed(() => (collapsed.value ? 'collapsed' : 'expanded'))

  return {
    collapsed,
    shellClass,
    toggleSidebar,
  }
}
