<template>
  <div v-if="video" class="video-detail">
    <div class="video-stage">
      <div class="video-stage-head">
        <div>
          <p class="eyebrow">AI Analysis</p>
          <h4>{{ videoTitle }}</h4>
        </div>
        <a
          v-if="video.annotatedVideoUrl && video.videoUrl"
          class="ghost video-stage-link"
          :href="video.videoUrl"
          target="_blank"
          rel="noreferrer"
        >
          查看原始视频
        </a>
      </div>
      <video
        v-if="activeVideoSrc"
        :src="activeVideoSrc"
        controls
        preload="metadata"
        muted
        class="video-player"
      ></video>
      <div v-else class="empty-video">
        当前记录没有可播放的视频文件。
      </div>
      <p class="video-caption">
        已展示骨架关键点、动作计数、实时质量分数与姿态错误提示。老师验收时直接播放这一段即可。
      </p>
    </div>

    <div class="detail-grid detail-grid-wide">
      <div><span>学生</span><strong>{{ video.studentName }} / {{ video.uid }}</strong></div>
      <div><span>运动类型</span><strong>{{ video.sportLabel }}（{{ video.sportType }}）</strong></div>
      <div><span>AI 计数</span><strong>{{ video.count }} 次</strong></div>
      <div><span>平均分</span><strong>{{ scoreText(video.avgScore ?? video.score) }}</strong></div>
      <div><span>预测标签</span><strong>{{ video.predictedLabel || '-' }}</strong></div>
      <div><span>动作置信度</span><strong>{{ percent(video.avgConfidence) }}</strong></div>
      <div><span>模型准确率</span><strong>{{ percent(video.modelAccuracy) }}</strong></div>
      <div><span>逐帧记录</span><strong>{{ historyRows.length }} 帧</strong></div>
      <div><span>有效姿态帧</span><strong>{{ validRows.length }} 帧</strong></div>
      <div><span>主要缺陷</span><strong>{{ topDefectsText }}</strong></div>
      <div><span>数据来源</span><strong>{{ video.sourceLabel }}</strong></div>
      <div><span>文件名</span><strong>{{ video.filename }}</strong></div>
    </div>

    <div class="frame-summary-grid">
      <article class="frame-card">
        <span>最低单帧</span>
        <strong>{{ scoreText(lowestFrame?.frameScore) }}</strong>
        <small>{{ lowestFrame ? `第 ${lowestFrame.frameNo} 帧 · ${lowestFrame.defectTypes || '标准'}` : '暂无' }}</small>
      </article>
      <article class="frame-card">
        <span>最高单帧</span>
        <strong>{{ scoreText(highestFrame?.frameScore) }}</strong>
        <small>{{ highestFrame ? `第 ${highestFrame.frameNo} 帧 · ${highestFrame.defectTypes || '标准'}` : '暂无' }}</small>
      </article>
      <article class="frame-card">
        <span>低分帧数</span>
        <strong>{{ badFrameCount }}</strong>
        <small>单帧分数小于 60 的姿态片段</small>
      </article>
    </div>

    <div class="frame-toolbar">
      <div class="segment-group">
        <button :class="['segment-btn', { active: frameFilter === 'valid' }]" @click="frameFilter = 'valid'">有效姿态帧</button>
        <button :class="['segment-btn', { active: frameFilter === 'all' }]" @click="frameFilter = 'all'">全部帧</button>
        <button :class="['segment-btn', { active: frameFilter === 'bad' }]" @click="frameFilter = 'bad'">仅低分帧</button>
      </div>
      <input v-model.trim="defectKeyword" placeholder="筛选缺陷关键词，如：腰部塌陷" />
    </div>

    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>帧号</th>
            <th>单帧分数</th>
            <th>质量标签</th>
            <th>质量置信度</th>
            <th>缺陷提示</th>
            <th>膝偏移</th>
            <th>腰髋差</th>
            <th>髋部幅度</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="row in pagedRows" :key="row.frameNo">
            <td>{{ row.frameNo }}</td>
            <td><span class="score frame-score">{{ scoreText(row.frameScore) }}</span></td>
            <td>{{ row.qualityLabel || '-' }}</td>
            <td>{{ percent(row.qualityConfidence) }}</td>
            <td>{{ row.defectTypes || '标准' }}</td>
            <td>{{ metric(row.kneeOffset) }}</td>
            <td>{{ metric(row.torsoDrop) }}</td>
            <td>{{ metric(row.hipDepth) }}</td>
          </tr>
          <tr v-if="pagedRows.length === 0">
            <td colspan="8" style="text-align:center;color:var(--muted)">当前筛选条件下没有逐帧记录</td>
          </tr>
        </tbody>
      </table>
    </div>

    <PaginationBar :page="page" :page-size="pageSize" :total="filteredRows.length" @update:page="page = $event" />
  </div>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import PaginationBar from '../common/PaginationBar.vue'

const props = defineProps({
  video: { type: Object, default: null },
  historyRows: { type: Array, default: () => [] },
})

const page = ref(1)
const pageSize = 12
const frameFilter = ref('valid')
const defectKeyword = ref('')

watch(
  () => [props.video?.id, props.historyRows.length],
  () => {
    page.value = 1
    frameFilter.value = 'valid'
    defectKeyword.value = ''
  },
)

const validRows = computed(() => props.historyRows.filter((row) => row.qualityLabel !== 'none'))

const activeVideoSrc = computed(() => props.video?.annotatedVideoUrl || props.video?.videoUrl || '')
const videoTitle = computed(() => (props.video?.annotatedVideoUrl ? 'AI 标注结果视频' : '原始视频'))

const filteredRows = computed(() => {
  const sourceRows =
    frameFilter.value === 'all'
      ? props.historyRows
      : frameFilter.value === 'bad'
        ? validRows.value.filter((row) => Number(row.frameScore ?? 0) < 60)
        : validRows.value

  if (!defectKeyword.value) return sourceRows
  return sourceRows.filter((row) => String(row.defectTypes || '').includes(defectKeyword.value))
})

const pagedRows = computed(() => {
  const start = (page.value - 1) * pageSize
  return filteredRows.value.slice(start, start + pageSize)
})

const scoredRows = computed(() => validRows.value.filter((row) => row.frameScore !== null && row.frameScore !== undefined))
const lowestFrame = computed(() => [...scoredRows.value].sort((a, b) => Number(a.frameScore) - Number(b.frameScore))[0] || null)
const highestFrame = computed(() => [...scoredRows.value].sort((a, b) => Number(b.frameScore) - Number(a.frameScore))[0] || null)
const badFrameCount = computed(() => scoredRows.value.filter((row) => Number(row.frameScore) < 60).length)

const topDefectsText = computed(() => {
  const defectMap = new Map()
  for (const row of validRows.value) {
    const defects = String(row.defectTypes || '')
      .split('、')
      .map((item) => item.trim())
      .filter((item) => item && item !== '标准')
    for (const defect of defects) {
      defectMap.set(defect, (defectMap.get(defect) || 0) + 1)
    }
  }
  if (defectMap.size === 0) return '标准'
  return [...defectMap.entries()]
    .sort((a, b) => b[1] - a[1])
    .slice(0, 3)
    .map(([name, count]) => `${name}(${count})`)
    .join(' / ')
})

function percent(value) {
  if (value === null || value === undefined || value === '') return '-'
  return `${(Number(value) * 100).toFixed(1)}%`
}

function metric(value) {
  if (value === null || value === undefined || value === '') return '-'
  return Number(value).toFixed(3)
}

function scoreText(value) {
  if (value === null || value === undefined || value === '') return '-'
  return `${Number(value).toFixed(1)} 分`
}
</script>
