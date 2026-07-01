<template>
  <Teleport to="body">
    <div v-if="visible" class="toast">{{ message }}</div>
  </Teleport>
</template>

<script setup>
defineProps({
  visible: { type: Boolean, default: false },
  message: { type: String, default: '' },
})
</script>
