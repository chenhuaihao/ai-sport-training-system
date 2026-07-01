<template>
  <section class="page-stack">
    <div class="panel page-hero compact">
      <div>
        <p class="eyebrow">Student Console</p>
        <h3>我的历史成绩</h3>
        <p>只显示当前登录学生自己的训练记录、平均分和逐帧质量明细。</p>
      </div>
    </div>

    <div class="history-overview">
      <div class="stat-card compact">
        <span>我的训练记录</span>
        <strong>{{ videos.length }}</strong>
        <small>{{ displayName }}</small>
      </div>
      <div class="stat-card compact">
        <span>个人平均分</span>
        <strong>{{ overallAvgScore }}</strong>
        <small>我的全部训练</small>
      </div>
      <div class="stat-card compact">
        <span>优秀次数</span>
        <strong>{{ excellentCount }}</strong>
        <small>平均分 ≥ 85</small>
      </div>
    </div>

    <HistoryCharts :videos="videos" />

    <div class="panel">
      <div class="panel-title">
        <h3>个人成绩列表</h3>
        <span>{{ displayName }}</span>
      </div>

      <div class="history-list">
        <article v-for="video in videos" :key="video.id" class="history-item rich">
          <div>
            <strong>{{ video.sportLabel }} · {{ video.filename }}</strong>
            <p>{{ video.createdAt }} / {{ video.historyCount || 0 }} 帧 / 预测 {{ video.predictedLabel || '-' }}</p>
          </div>
          <div class="history-item-side">
            <span class="score">{{ formatScore(video.avgScore ?? video.score) }}</span>
            <strong>{{ video.count }} 次</strong>
            <button class="tiny primary" @click="openDetail(video)">逐帧明细</button>
          </div>
        </article>
      </div>
    </div>

    <ModalDialog
      :visible="detailVisible"
      :title="detailVideo ? `我的成绩明细 · ${detailVideo.filename}` : '我的成绩明细'"
      size-class="wide"
      @close="closeDetail"
    >
      <VideoAnalysisDetail v-if="detailVideo" :video="detailVideo" :history-rows="detailHistory" />
    </ModalDialog>
  </section>
</template>

<script setup>
import { computed, ref } from 'vue'
import { requestData, requestJson } from '../composables/useApi.js'
import { useAuth } from '../composables/useAuth.js'
import HistoryCharts from '../components/history/HistoryCharts.vue'
import ModalDialog from '../components/common/ModalDialog.vue'
import VideoAnalysisDetail from '../components/video/VideoAnalysisDetail.vue'

const { displayName } = useAuth()

const videos = ref([])
const detailVisible = ref(false)
const detailVideo = ref(null)
const detailHistory = ref([])

const overallAvgScore = computed(() => {
  if (!videos.value.length) return '-'
  const totalScore = videos.value.reduce((sum, row) => sum + Number(row.avgScore ?? row.score ?? 0), 0)
  return `${(totalScore / videos.value.length).toFixed(1)} 分`
})

const excellentCount = computed(() => videos.value.filter((video) => Number(video.avgScore ?? video.score ?? 0) >= 85).length)

async function loadVideos() {
  const result = await requestData('/api/videos?page=1&pageSize=50')
  videos.value = (result.list || []).filter((video) => Number(video.historyCount || 0) > 0)
}

async function openDetail(video) {
  detailVideo.value = video
  detailVisible.value = true
  const rows = await requestJson(`/api/videos/${video.id}/history`)
  detailHistory.value = Array.isArray(rows) ? rows : Array.isArray(rows?.value) ? rows.value : []
}

function closeDetail() {
  detailVisible.value = false
  detailVideo.value = null
  detailHistory.value = []
}

function formatScore(value) {
  if (value === null || value === undefined || value === '') return '-'
  return `${Number(value).toFixed(1)} 分`
}

loadVideos()
</script>
