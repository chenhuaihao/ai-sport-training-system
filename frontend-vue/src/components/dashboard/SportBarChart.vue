<template>
  <div class="sport-bars">
    <div v-for="item in items" :key="item.type" class="bar-row">
      <strong>{{ item.label || item.type }}</strong>
      <div class="bar"><span :style="{ width: barWidth(item.count) }"></span></div>
      <em>{{ item.count }}</em>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  items: { type: Array, default: () => [] },
})

const maxCount = computed(() => Math.max(...props.items.map((i) => i.count), 1))

function barWidth(count) {
  return (count / maxCount.value) * 100 + '%'
}
</script>
