<template>
  <modal-dialog :visible="visible" title="上传训练视频" @close="$emit('close')">
    <el-form ref="form" :model="form" label-width="80px" class="upload-form">
      <el-form-item label="学号">
        <el-input v-model="form.uid" :disabled="!!studentUid" />
      </el-form-item>
      <el-form-item label="姓名">
        <el-input v-model="form.studentName" :disabled="!!studentName" />
      </el-form-item>
      <el-form-item label="运动类型">
        <el-select v-model="form.sportType" style="width:100%">
          <el-option
            v-for="opt in sportOptionsComputed"
            :key="opt.value"
            :label="opt.label"
            :value="opt.value"
          />
        </el-select>
      </el-form-item>
      <el-form-item label="视频文件">
        <el-upload
          ref="uploader"
          :auto-upload="false"
          :show-file-list="true"
          :limit="1"
          :on-change="onFileChange"
          :file-list="fileList"
          accept="video/mp4,video/webm,video/avi,.mp4,.webm,.avi"
        >
          <el-button size="small" type="primary">选择文件</el-button>
          <span slot="tip" class="el-upload__tip" style="color:rgba(255,255,255,0.35);margin-left:8px">
            支持 mp4 / webm / avi
          </span>
        </el-upload>
      </el-form-item>
    </el-form>

    <!-- 进度条 -->
    <div v-if="uploadProgress >= 0" style="margin-bottom:12px">
      <el-progress :percentage="uploadProgress" :stroke-width="14" />
    </div>

    <span slot="footer">
      <el-button @click="$emit('close')">取消</el-button>
      <el-button type="primary" :loading="uploading" @click="submitUpload">
        {{ uploading ? '上传中...' : '开始上传' }}
      </el-button>
    </span>
  </modal-dialog>
</template>

<script>
import { videoUploadApi } from '@/request/api'
import ModalDialog from './ModalDialog'

const DEFAULT_SPORT_OPTIONS = [
  { value: 'pull-up', label: '引体向上' },
  { value: 'push-up', label: '俯卧撑' },
  { value: 'sit-up', label: '仰卧起坐' },
  { value: 'walk', label: '步行' },
  { value: 'squat', label: '深蹲' },
  { value: 'jump', label: '开合跳' }
]

export default {
  name: 'UploadVideoModal',
  components: { ModalDialog },
  props: {
    visible: { type: Boolean, default: false },
    studentUid: { type: String, default: '' },
    studentName: { type: String, default: '' },
    sportOptions: { type: Array, default: () => DEFAULT_SPORT_OPTIONS },
    defaultSportType: { type: String, default: 'squat' }
  },
  data () {
    return {
      form: {
        uid: this.studentUid || 'S24050101',
        studentName: this.studentName || '陈怀豪',
        sportType: this.defaultSportType
      },
      file: null,
      fileList: [],
      uploading: false,
      uploadProgress: -1
    }
  },
  computed: {
    sportOptionsComputed () {
      return this.sportOptions.length ? this.sportOptions : DEFAULT_SPORT_OPTIONS
    }
  },
  watch: {
    visible (v) {
      if (v) {
        if (this.studentUid) this.form.uid = this.studentUid
        if (this.studentName) this.form.studentName = this.studentName
        this.file = null
        this.fileList = []
        this.uploadProgress = -1
      }
    }
  },
  methods: {
    onFileChange (fileObj) {
      this.file = fileObj.raw || fileObj
      this.fileList = [fileObj]
    },
    async submitUpload () {
      if (!this.file) {
        this.$message.warning('请选择视频文件')
        return
      }
      this.uploading = true
      this.uploadProgress = 0
      try {
        const fd = new FormData()
        fd.append('uid', this.form.uid)
        fd.append('studentName', this.form.studentName)
        fd.append('sportType', this.form.sportType)
        fd.append('video', this.file)
        const res = await videoUploadApi(fd, p => {
          if (p.total > 0) {
            this.uploadProgress = Math.round((p.loaded / p.total) * 100)
          }
        })
        this.$message.success('上传并分析完成')
        this.$emit('success', res)
      } catch (e) {
        this.$message.error('上传失败')
        this.$emit('error', e.message || '上传失败')
      } finally {
        this.uploading = false
        this.uploadProgress = -1
      }
    }
  }
}
</script>
