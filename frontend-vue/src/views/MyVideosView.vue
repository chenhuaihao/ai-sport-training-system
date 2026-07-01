<template>
  <section class="page-stack">
    <div class="panel page-hero compact">
      <div>
        <p class="eyebrow">Student Console</p>
        <h3>我的训练视频</h3>
        <p>仅展示当前登录学生自己的训练视频，并支持上传本地视频后自动触发 AI 分析。</p>
      </div>
      <button class="primary" @click="uploadVisible = true">上传我的视频</button>
    </div>

    <div class="panel">
      <div class="panel-title">
        <h3>个人视频列表</h3>
        <span>{{ displayName }}</span>
      </div>

      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>运动</th>
              <th>文件名</th>
              <th>计数</th>
              <th>平均分</th>
              <th>帧数</th>
              <th>状态</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="video in videos" :key="video.id">
              <td>{{ video.sportLabel }}</td>
              <td><button class="link-button" @click="openDetail(video)">{{ video.filename }}</button></td>
              <td>{{ video.count }} 次</td>
              <td><span class="score">{{ formatScore(video.avgScore ?? video.score) }}</span></td>
              <td>{{ video.historyCount || 0 }}</td>
              <td>{{ video.status }}</td>
              <td>
                <button class="tiny primary" @click="openDetail(video)">查看</button>
              </td>
            </tr>
            <tr v-if="videos.length === 0">
              <td colspan="7" style="text-align:center;color:var(--muted)">你还没有上传训练视频</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <UploadVideoModal
      :visible="uploadVisible"
      :sport-options="sportOptions"
      :default-uid="currentUser?.uid || 'S24050101'"
      :default-student-name="currentUser?.name || '学生'"
      :readonly-student="true"
      default-sport-type=""
      @close="uploadVisible = false"
      @success="handleUploadSuccess"
      @error="showToast"
    />

    <ModalDialog
      :visible="detailVisible"
      :title="detailVideo ? `我的视频 · ${detailVideo.filename}` : '我的视频详情'"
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
import { useToast } from '../composables/useToast.js'
import UploadVideoModal from '../components/common/UploadVideoModal.vue'
import ModalDialog from '../components/common/ModalDialog.vue'
import VideoAnalysisDetail from '../components/video/VideoAnalysisDetail.vue'

const { user: currentUser, displayName } = useAuth()
const { showToast } = useToast()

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
const detailVisible = ref(false)
const detailVideo = ref(null)
const detailHistory = ref([])

async function loadVideos() {
  const result = await requestData('/api/videos?page=1&pageSize=50')
  videos.value = result.list || []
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

async function handleUploadSuccess(result) {
  showToast(`${result.message}：${result.count} 次 / 平均 ${formatScore(result.avgScore ?? result.score)}`)
  uploadVisible.value = false
  await loadVideos()
}

function formatScore(value) {
  if (value === null || value === undefined || value === '') return '-'
  return `${Number(value).toFixed(1)} 分`
}

loadVideos()
</script>
