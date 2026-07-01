<template>
  <div class="history-chart-grid">
    <div class="panel">
      <div class="panel-title">
        <h3>近 7 天平均分</h3>
        <span>Score Trend</span>
      </div>
      <div ref="lineRef" class="chart-canvas"></div>
    </div>
    <div class="panel">
      <div class="panel-title">
        <h3>运动次数分布</h3>
        <span>Sport Mix</span>
      </div>
      <div ref="pieRef" class="chart-canvas"></div>
    </div>
  </div>
</template>

<script setup>
import * as echarts from 'echarts'
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'

const props = defineProps({
  videos: { type: Array, default: () => [] },
})

const lineRef = ref(null)
const pieRef = ref(null)

let lineChart = null
let pieChart = null

const recentScoreRows = computed(() => {
  const today = new Date()
  const labels = []
  const buckets = new Map()

  for (let offset = 6; offset >= 0; offset -= 1) {
    const current = new Date(today)
    current.setDate(today.getDate() - offset)
    const key = `${current.getFullYear()}-${String(current.getMonth() + 1).padStart(2, '0')}-${String(current.getDate()).padStart(2, '0')}`
    labels.push(key.slice(5))
    buckets.set(key, [])
  }

  for (const video of props.videos) {
    const rawDate = String(video.createdAt || '')
    const key = rawDate.slice(0, 10)
    if (!buckets.has(key)) continue
    buckets.get(key).push(Number(video.avgScore ?? video.score ?? 0))
  }

  return {
    labels,
    values: [...buckets.values()].map((items) => {
      if (!items.length) return 0
      return Number((items.reduce((sum, value) => sum + value, 0) / items.length).toFixed(1))
    }),
  }
})

const sportSummary = computed(() => {
  const sportMap = new Map()
  for (const video of props.videos) {
    const label = video.sportLabel || video.sportType || '未分类'
    sportMap.set(label, (sportMap.get(label) || 0) + 1)
  }
  const data = [...sportMap.entries()].map(([name, value]) => ({ name, value }))
  return data.length ? data : [{ name: '暂无数据', value: 1 }]
})

function ensureCharts() {
  if (lineRef.value && !lineChart) {
    lineChart = echarts.init(lineRef.value)
  }
  if (pieRef.value && !pieChart) {
    pieChart = echarts.init(pieRef.value)
  }
}

function renderCharts() {
  ensureCharts()
  if (!lineChart || !pieChart) return

  lineChart.setOption({
    tooltip: { trigger: 'axis' },
    grid: { left: 36, right: 18, top: 32, bottom: 28 },
    xAxis: {
      type: 'category',
      data: recentScoreRows.value.labels,
      axisLine: { lineStyle: { color: '#5ecfba' } },
      axisLabel: { color: '#c4efe7' },
    },
    yAxis: {
      type: 'value',
      min: 0,
      max: 100,
      axisLine: { lineStyle: { color: '#5ecfba' } },
      splitLine: { lineStyle: { color: 'rgba(124, 247, 212, 0.12)' } },
      axisLabel: { color: '#c4efe7' },
    },
    series: [
      {
        type: 'line',
        smooth: true,
        symbolSize: 8,
        data: recentScoreRows.value.values,
        lineStyle: { width: 4, color: '#7cf7d4' },
        itemStyle: { color: '#32d6ff' },
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(124, 247, 212, 0.38)' },
            { offset: 1, color: 'rgba(50, 214, 255, 0.04)' },
          ]),
        },
      },
    ],
  })

  pieChart.setOption({
    tooltip: { trigger: 'item' },
    legend: {
      bottom: 0,
      textStyle: { color: '#c4efe7' },
    },
    series: [
      {
        type: 'pie',
        radius: ['42%', '70%'],
        center: ['50%', '44%'],
        label: { color: '#ecfffa' },
        data: sportSummary.value,
      },
    ],
  })
}

function handleResize() {
  lineChart?.resize()
  pieChart?.resize()
}

watch(
  () => props.videos,
  async () => {
    await nextTick()
    renderCharts()
  },
  { deep: true },
)

onMounted(async () => {
  await nextTick()
  renderCharts()
  window.addEventListener('resize', handleResize)
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize)
  lineChart?.dispose()
  pieChart?.dispose()
})
</script>
