<template>
  <section class="page-stack">
    <div class="panel page-hero compact">
      <div>
        <p class="eyebrow">Task 3 Output</p>
        <h3>历史成绩与逐帧质量记录</h3>
        <p>这里集中展示所有训练成绩、单次平均分、缺陷类型分布，以及任务 3 的逐帧评分明细。</p>
      </div>
    </div>

    <div class="history-overview">
      <div class="stat-card compact">
        <span>训练记录</span>
        <strong>{{ total }}</strong>
        <small>全部视频</small>
      </div>
      <div class="stat-card compact">
        <span>平均质量分</span>
        <strong>{{ overallAvgScore }}</strong>
        <small>当前筛选结果</small>
      </div>
      <div class="stat-card compact">
        <span>标准记录</span>
        <strong>{{ excellentCount }}</strong>
        <small>平均分 ≥ 85</small>
      </div>
    </div>

    <HistoryCharts :videos="videos" />

    <div class="panel">
      <div class="panel-title">
        <h3>成绩历史</h3>
        <span>支持按学生、项目、动作质量过滤</span>
      </div>

      <div class="toolbar wrap">
        <input v-model="keyword" placeholder="搜索学生 / 文件名 / 学号" @keyup.enter="reloadFirstPage" />
        <select v-model="sportFilter">
          <option value="">全部项目</option>
          <option v-for="[value, label] in sportOptions" :key="value" :value="value">{{ label }}</option>
        </select>
        <button class="ghost" @click="reloadFirstPage">搜索</button>
        <button class="ghost" @click="resetFilters">重置</button>
      </div>

      <div class="history-list">
        <article v-for="video in videos" :key="video.id" class="history-item rich">
          <div>
            <strong>{{ video.studentName }} · {{ video.sportLabel }}</strong>
            <p>{{ video.filename }} / {{ video.createdAt }} / {{ video.historyCount || 0 }} 帧</p>
            <p>预测 {{ video.predictedLabel || '-' }} · 来源 {{ video.sourceLabel }} · 动作置信度 {{ formatPercent(video.avgConfidence) }}</p>
          </div>
          <div class="history-item-side">
            <span class="score">{{ formatScore(video.avgScore ?? video.score) }}</span>
            <strong>{{ video.count }} 次</strong>
            <button class="tiny primary" @click="openHistoryDetail(video)">逐帧明细</button>
          </div>
        </article>

        <p v-if="videos.length === 0" style="color:var(--muted);text-align:center;padding:20px">
          当前筛选条件下暂无历史成绩
        </p>
      </div>

      <PaginationBar :page="page" :page-size="pageSize" :total="total" @update:page="changePage" />
    </div>

    <ModalDialog
      :visible="detailVisible"
      :title="detailVideo ? `逐帧质量明细 · ${detailVideo.filename}` : '逐帧质量明细'"
      size-class="wide"
      @close="closeDetail"
    >
      <VideoAnalysisDetail v-if="detailVideo" :video="detailVideo" :history-rows="detailHistory" />
    </ModalDialog>
  </section>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { requestData, requestJson } from '../composables/useApi.js'
import HistoryCharts from '../components/history/HistoryCharts.vue'
import ModalDialog from '../components/common/ModalDialog.vue'
import PaginationBar from '../components/common/PaginationBar.vue'
import VideoAnalysisDetail from '../components/video/VideoAnalysisDetail.vue'

const sportOptions = [
  ['pull-up', '引体向上'],
  ['push-up', '俯卧撑'],
  ['sit-up', '仰卧起坐'],
  ['walk', '步行'],
  ['squat', '深蹲'],
  ['jump', '开合跳'],
]

const keyword = ref('')
const sportFilter = ref('')
const page = ref(1)
const pageSize = 8
const total = ref(0)
const videos = ref([])
const detailVisible = ref(false)
const detailVideo = ref(null)
const detailHistory = ref([])

const overallAvgScore = computed(() => {
  if (!videos.value.length) return '-'
  const totalScore = videos.value.reduce((sum, row) => sum + Number(row.avgScore ?? row.score ?? 0), 0)
  return `${(totalScore / videos.value.length).toFixed(1)} 分`
})

const excellentCount = computed(() => videos.value.filter((row) => Number(row.avgScore ?? row.score ?? 0) >= 85).length)

async function loadHistoryVideos() {
  const params = new URLSearchParams({
    keyword: keyword.value.trim(),
    type: sportFilter.value,
    page: String(page.value),
    pageSize: String(pageSize),
  })
  const result = await requestData(`/api/videos?${params.toString()}`)
  videos.value = (result.list || []).filter((video) => Number(video.historyCount || 0) > 0)
  total.value = Number(result.total || 0)
}

async function openHistoryDetail(video) {
  detailVideo.value = video
  detailVisible.value = true
  const rows = await requestJson(`/api/videos/${video.id}/history`)
  detailHistory.value = Array.isArray(rows?.value) ? rows.value : Array.isArray(rows) ? rows : []
}

function closeDetail() {
  detailVisible.value = false
  detailVideo.value = null
  detailHistory.value = []
}

function resetFilters() {
  keyword.value = ''
  sportFilter.value = ''
  page.value = 1
  loadHistoryVideos()
}

function reloadFirstPage() {
  page.value = 1
  loadHistoryVideos()
}

function changePage(nextPage) {
  page.value = nextPage
}

function formatPercent(value) {
  if (value === null || value === undefined || value === '') return '-'
  return `${(Number(value) * 100).toFixed(1)}%`
}

function formatScore(value) {
  if (value === null || value === undefined || value === '') return '-'
  return `${Number(value).toFixed(1)} 分`
}

watch(page, loadHistoryVideos)

loadHistoryVideos()
</script>
