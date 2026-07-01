<template>
  <section class="page-stack">
    <div class="panel page-hero compact">
      <div>
        <p class="eyebrow">Teacher Console</p>
        <h3>视频管理与 AI 分析结果</h3>
        <p>统一查看原始视频、AI 标注结果视频、动作计数、平均分和任务 3 的逐帧质量明细。</p>
      </div>
      <button class="primary" @click="openUploadModal">上传并 AI 分析</button>
    </div>

    <div class="panel">
      <div class="panel-title">
        <h3>视频管理</h3>
        <span>分页、筛选、预览、逐帧质量追踪</span>
      </div>

      <div class="toolbar wrap">
        <input v-model="keyword" placeholder="搜索学生 / 视频名 / 学号" @keyup.enter="reloadFirstPage" />
        <select v-model="sportFilter">
          <option value="">全部类型</option>
          <option v-for="[value, label] in sportOptions" :key="value" :value="value">
            {{ label }}
          </option>
        </select>
        <button class="ghost" @click="reloadFirstPage">搜索</button>
        <button class="ghost" @click="resetFilters">重置</button>
      </div>

      <div class="stats-inline">
        <div class="mini-stat">
          <span>当前页视频</span>
          <strong>{{ videos.length }}</strong>
        </div>
        <div class="mini-stat">
          <span>记录总数</span>
          <strong>{{ total }}</strong>
        </div>
        <div class="mini-stat">
          <span>真实分析</span>
          <strong>{{ analysisCount }}</strong>
        </div>
      </div>

      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>学生</th>
              <th>视频信息</th>
              <th>来源</th>
              <th>计数 / 评分</th>
              <th>模型信息</th>
              <th>逐帧</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="video in videos" :key="video.id">
              <td>
                <strong>{{ video.studentName }}</strong>
                <br />
                <small>{{ video.uid }}</small>
              </td>
              <td>
                <button class="link-button" @click="openVideoDetail(video)">{{ video.filename }}</button>
                <br />
                <small>{{ video.sportLabel }} / {{ video.duration }}</small>
                <br />
                <small>{{ video.hasAnnotatedVideo ? 'AI标注视频已生成' : video.hasVideo ? '仅原始视频' : '无视频文件' }}</small>
              </td>
              <td>
                <span class="source-tag" :class="{ real: video.sourceType === 'analysis' }">{{ video.sourceLabel }}</span>
                <br />
                <small>{{ video.status }}</small>
              </td>
              <td>
                <strong>{{ video.count }} 次</strong>
                <br />
                <span class="score">{{ formatScore(video.avgScore ?? video.score) }}</span>
              </td>
              <td>
                <strong>{{ video.predictedLabel || '-' }}</strong>
                <br />
                <small>准确率 {{ formatPercent(video.modelAccuracy) }}</small>
                <br />
                <small>置信度 {{ formatPercent(video.avgConfidence) }}</small>
              </td>
              <td>
                <strong>{{ video.historyCount || 0 }} 帧</strong>
                <br />
                <small>{{ video.hasAnnotatedVideo ? '可查看单帧评分' : '暂无AI标注视频' }}</small>
              </td>
              <td>
                <div class="actions">
                  <button class="tiny primary" @click="openVideoDetail(video)">查看</button>
                  <button class="tiny success" @click="doScore(video.id)">打分</button>
                  <button class="tiny danger" @click="doDelete(video.id)">删除</button>
                </div>
              </td>
            </tr>
            <tr v-if="videos.length === 0">
              <td colspan="7" style="text-align:center;color:var(--muted)">暂无视频数据</td>
            </tr>
          </tbody>
        </table>
      </div>

      <PaginationBar :page="page" :page-size="pageSize" :total="total" @update:page="changePage" />
    </div>

    <UploadVideoModal
      :visible="uploadVisible"
      :sport-options="sportOptions"
      default-sport-type=""
      @close="uploadVisible = false"
      @success="handleUploadSuccess"
      @error="handleUploadError"
    />

    <ModalDialog
      :visible="detailVisible"
      :title="detailVideo ? `视频详情 · ${detailVideo.filename}` : '视频详情'"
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
import { useToast } from '../composables/useToast.js'
import UploadVideoModal from '../components/common/UploadVideoModal.vue'
import PaginationBar from '../components/common/PaginationBar.vue'
import ModalDialog from '../components/common/ModalDialog.vue'
import VideoAnalysisDetail from '../components/video/VideoAnalysisDetail.vue'

const { showToast } = useToast()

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
const uploadVisible = ref(false)
const detailVisible = ref(false)
const detailVideo = ref(null)
const detailHistory = ref([])

const analysisCount = computed(() => videos.value.filter((video) => video.sourceType === 'analysis').length)

async function loadVideos() {
  const params = new URLSearchParams({
    keyword: keyword.value.trim(),
    type: sportFilter.value,
    page: String(page.value),
    pageSize: String(pageSize),
  })
  const result = await requestData(`/api/videos?${params.toString()}`)
  videos.value = result.list || []
  total.value = Number(result.total || 0)
}

async function openVideoDetail(video) {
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

async function doScore(id) {
  const result = await requestJson(`/api/videos/${id}/score`, { method: 'POST' })
  showToast(`${result.message}：${formatScore(result.score)}`)
  await loadVideos()
}

async function doDelete(id) {
  if (!confirm('确定删除这条训练记录吗？')) return
  const result = await requestJson(`/api/videos/${id}`, { method: 'DELETE' })
  showToast(result.message || result.msg || '删除成功')
  if (videos.value.length === 1 && page.value > 1) {
    page.value -= 1
  }
  await loadVideos()
}

function resetFilters() {
  keyword.value = ''
  sportFilter.value = ''
  page.value = 1
  loadVideos()
}

function reloadFirstPage() {
  page.value = 1
  loadVideos()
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

async function handleUploadSuccess(result) {
  showToast(`${result.message}：${result.count} 次 / 平均 ${formatScore(result.avgScore ?? result.score)}`)
  uploadVisible.value = false
  page.value = 1
  await loadVideos()
}

function handleUploadError(message) {
  showToast(message)
}

function openUploadModal() {
  uploadVisible.value = true
}

watch(page, loadVideos)

loadVideos()
</script>
