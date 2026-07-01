<template>
  <div class="my-video">
    <div class="toolbar">
      <span style="color:rgba(255,255,255,0.5);font-size:13px">
        当前学生：{{ studentName }}
      </span>
      <el-button type="success" @click="openUpload">上传训练视频</el-button>
    </div>

    <el-table :data="list" border stripe style="width:100%" v-loading="loading">
      <el-table-column prop="sportTypeLabel" label="运动类型" width="90" />
      <el-table-column label="视频" min-width="160">
        <template slot-scope="{ row }">
          <el-button type="text" @click="viewVideo(row)">
            {{ row.filename || '查看' }}
          </el-button>
        </template>
      </el-table-column>
      <el-table-column label="来源" width="70">
        <template slot-scope="{ row }">
          <el-tag :type="row.source === 'real' ? 'success' : 'info'" size="mini">
            {{ row.source === 'real' ? '真实' : '手动' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="historyCount" label="帧数" width="60" />
      <el-table-column prop="count" label="计数" width="60" />
      <el-table-column label="平均分" width="70">
        <template slot-scope="{ row }">
          <span :style="{ color: row.avgScore >= 80 ? '#7cf7d4' : row.avgScore >= 60 ? '#ffc832' : '#ff6464' }">
            {{ row.avgScore != null ? row.avgScore.toFixed(1) : '--' }}
          </span>
        </template>
      </el-table-column>
      <el-table-column label="状态" width="70">
        <template slot-scope="{ row }">
          <el-tag :type="row.historyCount > 0 ? 'success' : 'warning'" size="mini">
            {{ row.historyCount > 0 ? '已评分' : '待评分' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="createdAt" label="上传时间" width="160" />
      <el-table-column label="操作" width="80" fixed="right">
        <template slot-scope="{ row }">
          <el-button size="mini" type="primary" plain @click="viewVideo(row)">查看</el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 视频预览弹窗 -->
    <el-dialog title="视频预览" :visible.sync="previewVisible" width="640px">
      <video v-if="previewSrc" :src="previewSrc" controls style="width:100%;border-radius:8px" />
      <el-divider />
      <el-row :gutter="12">
        <el-col :span="8"><div class="detail-item"><label>运动类型</label><span>{{ previewItem ? previewItem.sportTypeLabel : '' }}</span></div></el-col>
        <el-col :span="8"><div class="detail-item"><label>动作计数</label><span>{{ (previewItem ? previewItem.count : 0) || 0 }} 次</span></div></el-col>
        <el-col :span="8"><div class="detail-item"><label>平均分</label><span>{{ previewItem && previewItem.avgScore != null ? previewItem.avgScore.toFixed(1) : '--' }}</span></div></el-col>
      </el-row>
    </el-dialog>

    <!-- 上传弹窗 -->
    <upload-video-modal
      :visible="uploadVisible"
      :student-uid="studentUid"
      :student-name="studentName"
      @close="uploadVisible = false"
      @success="onUploadSuccess"
    />
  </div>
</template>

<script>
import { videoListApi } from '@/request/api'
import { mapGetters } from 'vuex'
import UploadVideoModal from '@/components/UploadVideoModal'

const SPORT_LABELS = {
  'pull-up': '引体向上', 'push-up': '俯卧撑', 'sit-up': '仰卧起坐',
  'walk': '步行', 'squat': '深蹲', 'jump': '开合跳'
}

export default {
  name: 'MyVideo',
  components: { UploadVideoModal },
  data () {
    return {
      list: [],
      loading: false,
      uploadVisible: false,
      previewVisible: false,
      previewItem: null,
      previewSrc: ''
    }
  },
  computed: {
    ...mapGetters(['userInfo']),
    studentName () {
      return this.userInfo.name || this.userInfo.username || '学生'
    },
    studentUid () {
      return this.userInfo.uid || ''
    }
  },
  created () {
    this.load()
  },
  methods: {
    async load () {
      this.loading = true
      try {
        const params = { keyword: this.studentName }
        const res = await videoListApi(params)
        if (res.data) {
          const raw = res.data.list || res.data.rows || res.data || []
          this.list = raw.map(v => ({ ...v, sportTypeLabel: SPORT_LABELS[v.sportType] || v.sportType }))
        }
      } catch (e) { /* handled */ } finally { this.loading = false }
    },
    openUpload () {
      this.uploadVisible = true
    },
    viewVideo (row) {
      this.previewItem = row
      this.previewSrc = row.annotatedPath || row.videoPath || ''
      this.previewVisible = true
    },
    onUploadSuccess () {
      this.uploadVisible = false
      this.$message.success('上传成功')
      this.load()
    }
  }
}
</script>

<style scoped>
.toolbar { display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; }
.detail-item { margin-bottom: 8px; }
.detail-item label { display: block; font-size: 12px; color: rgba(255,255,255,0.45); }
.detail-item span { font-size: 14px; color: #e0e0e0; }
</style>
