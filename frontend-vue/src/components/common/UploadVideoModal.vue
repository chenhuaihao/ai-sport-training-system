<template>
  <ModalDialog :visible="visible" title="上传训练视频" @close="$emit('close')">
    <form class="upload-form" @submit.prevent="submitUpload">
      <label>学号 <input v-model="form.uid" name="uid" :readonly="readonlyStudent" /></label>
      <label>姓名 <input v-model="form.studentName" name="studentName" :readonly="readonlyStudent" /></label>
      <label>
        辅助标签（可选）
        <select v-model="form.sportType" name="sportType">
          <option value="">自动识别（推荐）</option>
          <option v-for="[value, label] in sportOptions" :key="value" :value="value">
            {{ value }} - {{ label }}
          </option>
        </select>
      </label>
      <label>
        视频文件
        <input
          ref="fileInput"
          name="file"
          type="file"
          accept="video/mp4,video/webm,video/avi"
          @change="handleFileChange"
        />
      </label>
      <div v-if="selectedFile" class="upload-file-card">
        <div>
          <strong>{{ selectedFile.name }}</strong>
          <p>{{ fileMetaText }}</p>
        </div>
        <button class="ghost tiny" type="button" @click="clearSelectedFile">重新选择</button>
      </div>
      <div v-if="previewUrl" class="upload-preview-card">
        <div class="panel-title">
          <h3>上传前预览</h3>
          <span>{{ sportLabel }}</span>
        </div>
        <video :src="previewUrl" controls muted preload="metadata" class="video-player"></video>
      </div>
      <div v-if="submitting || progress > 0" class="upload-progress-card">
        <div class="upload-progress-head">
          <strong>{{ submitting ? '正在上传并触发 AI 分析' : '上传完成，等待结果' }}</strong>
          <span>{{ progress }}%</span>
        </div>
        <div class="upload-progress-track">
          <span :style="{ width: `${progress}%` }"></span>
        </div>
      </div>
      <button class="primary" type="submit" :disabled="submitting">
        {{ submitting ? '上传分析中...' : '上传并 AI 分析' }}
      </button>
    </form>
  </ModalDialog>
</template>

<script setup>
import { computed, onBeforeUnmount, reactive, ref, watch } from 'vue'
import ModalDialog from './ModalDialog.vue'
import { uploadJson } from '../../composables/useApi.js'

const props = defineProps({
  visible: { type: Boolean, default: false },
  sportOptions: { type: Array, default: () => [] },
  defaultSportType: { type: String, default: 'squat' },
  defaultUid: { type: String, default: 'S24050101' },
  defaultStudentName: { type: String, default: '陈怀豪' },
  readonlyStudent: { type: Boolean, default: false },
})

const emit = defineEmits(['close', 'success', 'error'])

const fileInput = ref(null)
const selectedFile = ref(null)
const submitting = ref(false)
const previewUrl = ref('')
const progress = ref(0)
const maxUploadBytes = 500 * 1024 * 1024
const allowedVideoExtensions = ['.mp4', '.webm', '.avi', '.mov']
const form = reactive({
  uid: 'S24050101',
  studentName: '陈怀豪',
  sportType: '',
})

const sportLabel = computed(() => {
  if (!form.sportType) return 'AI 自动识别'
  return props.sportOptions.find(([value]) => value === form.sportType)?.[1] || form.sportType
})
const fileMetaText = computed(() => {
  if (!selectedFile.value) return ''
  const sizeMb = (selectedFile.value.size / 1024 / 1024).toFixed(2)
  return `${sizeMb} MB · ${selectedFile.value.type || 'video/*'}`
})

watch(
  () => props.visible,
  (visible) => {
    if (visible) {
      form.sportType = props.defaultSportType || ''
      form.uid = props.defaultUid || 'S24050101'
      form.studentName = props.defaultStudentName || '陈怀豪'
      resetLocalState()
    }
  },
)

function handleFileChange(event) {
  const nextFile = event.target.files?.[0] || null
  if (nextFile) {
    const lowerName = nextFile.name.toLowerCase()
    const hasAllowedExtension = allowedVideoExtensions.some((extension) => lowerName.endsWith(extension))
    if (!hasAllowedExtension) {
      emit('error', '仅支持上传 mp4 / webm / avi / mov 视频文件')
      clearSelectedFile()
      return
    }
    if (nextFile.size > maxUploadBytes) {
      emit('error', '上传视频不能超过 500MB')
      clearSelectedFile()
      return
    }
  }
  replacePreview(nextFile)
}

function replacePreview(nextFile) {
  if (previewUrl.value) {
    URL.revokeObjectURL(previewUrl.value)
    previewUrl.value = ''
  }
  selectedFile.value = nextFile
  if (nextFile) {
    previewUrl.value = URL.createObjectURL(nextFile)
  }
}

function clearSelectedFile() {
  replacePreview(null)
  if (fileInput.value) {
    fileInput.value.value = ''
  }
}

function resetLocalState() {
  clearSelectedFile()
  progress.value = 0
}

async function submitUpload() {
  if (!selectedFile.value) {
    emit('error', '请先选择视频文件')
    return
  }
  submitting.value = true
  progress.value = 0
  try {
    const payload = new FormData()
    payload.append('uid', form.uid)
    payload.append('studentName', form.studentName)
    if (form.sportType) {
      payload.append('sportType', form.sportType)
    }
    payload.append('file', selectedFile.value)
    const result = await uploadJson('/api/upload', payload, {
      onProgress(value) {
        progress.value = value
      },
    })
    progress.value = 100
    emit('success', result)
  } catch (error) {
    emit('error', error?.message || '上传失败，请重试')
  } finally {
    submitting.value = false
  }
}

onBeforeUnmount(() => {
  if (previewUrl.value) {
    URL.revokeObjectURL(previewUrl.value)
  }
})
</script>
