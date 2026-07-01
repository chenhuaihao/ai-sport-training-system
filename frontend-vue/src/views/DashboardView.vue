<template>
  <section class="page-stack">
    <div class="hero">
      <div>
        <p class="eyebrow">AI Sport Training</p>
        <h3>从视频上传到动作识别、动作计数、质量评分，再到逐帧缺陷追踪，一套页面串起全部验收流程</h3>
        <p>当前前端已直接接通任务 2 和任务 3 的后端接口，可展示真实视频、AI 标注视频、平均分、单帧分数和缺陷提示。</p>
        <div class="hero-actions">
          <button class="primary" @click="uploadVisible = true">上传训练视频</button>
          <button class="ghost" @click="openFeaturedVideo">查看 AI 标注样例</button>
        </div>
      </div>
      <div class="ai-orb">
        <span>Quality</span>
        <strong>{{ dashboard.avgScore || 0 }}</strong>
        <small>AVG SCORE</small>
      </div>
    </div>

    <div class="stats-grid">
      <StatCard label="学生人数" :value="dashboard.studentCount" subtitle="Students" />
      <StatCard label="训练视频" :value="dashboard.videoCount" subtitle="Videos" />
      <StatCard label="累计动作次数" :value="dashboard.totalCount" subtitle="Counts" />
      <StatCard label="平均质量分" :value="dashboard.avgScore" subtitle="Score" />
    </div>

    <div class="panel two-col">
      <div>
        <div class="panel-title">
          <h3>运动项目统计</h3>
          <span>Training Mix</span>
        </div>
        <SportBarChart :items="dashboard.sportSummary" />
        <div class="report-grid slim">
          <div>真实分析记录：{{ dashboard.analysisCount }}</div>
          <div>优秀率：{{ dashboard.excellentRate }}%</div>
          <div>模型状态：{{ dashboard.mlReady ? '就绪' : '未训练' }}</div>
        </div>
      </div>

      <div class="preview-card featured">
        <div class="panel-title">
          <h3>验收样例视频</h3>
          <span>{{ featuredVideo?.sportLabel || '暂无' }}</span>
        </div>
        <video v-if="featuredSrc" :src="featuredSrc" controls muted></video>
        <div v-else class="empty-video">暂无 AI 标注视频</div>
        <p v-if="featuredVideo">
          {{ featuredVideo.filename }} / {{ featuredVideo.count }} 次 / {{ formatScore(featuredVideo.avgScore ?? featuredVideo.score) }}
        </p>
      </div>
    </div>

    <UploadVideoModal
      :visible="uploadVisible"
      :sport-options="sportOptions"
      default-sport-type=""
      @close="uploadVisible = false"
      @success="handleUploadSuccess"
      @error="showToast"
    />

    <ModalDialog :visible="sampleVisible" title="AI 标注样例视频" size-class="wide" @close="sampleVisible = false">
      <VideoAnalysisDetail v-if="featuredVideo" :video="featuredVideo" :history-rows="featuredHistory" />
    </ModalDialog>
  </section>
</template>

<script setup>
import { computed, reactive, ref } from 'vue'
import { requestData, requestJson } from '../composables/useApi.js'
import { useToast } from '../composables/useToast.js'
import UploadVideoModal from '../components/common/UploadVideoModal.vue'
import ModalDialog from '../components/common/ModalDialog.vue'
import StatCard from '../components/dashboard/StatCard.vue'
import SportBarChart from '../components/dashboard/SportBarChart.vue'
import VideoAnalysisDetail from '../components/video/VideoAnalysisDetail.vue'

const { showToast } = useToast()

const dashboard = reactive({
  studentCount: 0,
  videoCount: 0,
  totalCount: 0,
  avgScore: 0,
  excellentRate: 0,
  analysisCount: 0,
  mlReady: false,
  sportSummary: [],
})

const sportOptions = [
  ['pull-up', '引体向上'],
  ['push-up', '俯卧撑'],
  ['sit-up', '仰卧起坐'],
  ['walk', '步行'],
  ['squat', '深蹲'],
  ['jump', '开合跳'],
]

const videos = ref([])
const uploadVisible = ref(false)
const sampleVisible = ref(false)
const featuredHistory = ref([])

const featuredVideo = computed(() => videos.value[0] || null)
const featuredSrc = computed(() => featuredVideo.value?.annotatedVideoUrl || featuredVideo.value?.videoUrl || '')

async function loadDashboard() {
  Object.assign(dashboard, await requestData('/api/dashboard'))
  const result = await requestData('/api/videos?page=1&pageSize=6')
  videos.value = result.list || []
}

async function handleUploadSuccess(result) {
  showToast(`${result.message}：${result.count} 次 / 平均 ${formatScore(result.avgScore ?? result.score)}`)
  uploadVisible.value = false
  await loadDashboard()
}

async function openFeaturedVideo() {
  if (!featuredVideo.value) {
    showToast('当前没有可展示的样例视频')
    return
  }
  sampleVisible.value = true
  const rows = await requestJson(`/api/videos/${featuredVideo.value.id}/history`)
  featuredHistory.value = Array.isArray(rows?.value) ? rows.value : Array.isArray(rows) ? rows : []
}

function formatScore(value) {
  if (value === null || value === undefined || value === '') return '-'
  return `${Number(value).toFixed(1)} 分`
}

loadDashboard()
</script>
