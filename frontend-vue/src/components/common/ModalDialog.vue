<template>
  <Teleport to="body">
    <div v-if="visible" class="modal" @click.self="$emit('close')">
      <div class="modal-card" :class="sizeClass">
        <button class="modal-close" @click="$emit('close')">×</button>
        <h3>{{ title }}</h3>
        <div v-if="bodyHtml" v-html="bodyHtml"></div>
        <slot v-else />
      </div>
    </div>
  </Teleport>
</template>

<script setup>
defineProps({
  visible: { type: Boolean, default: false },
  title: { type: String, default: '详情' },
  bodyHtml: { type: String, default: '' },
  sizeClass: { type: String, default: '' },
})

defineEmits(['close'])
</script>
