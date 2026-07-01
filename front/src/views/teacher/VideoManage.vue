<template>
  <div class="video-manage">
    <div class="toolbar">
      <el-input
        v-model="keyword"
        placeholder="搜索学生姓名"
        prefix-icon="el-icon-search"
        clearable
        style="width:180px"
        @keyup.enter.native="search"
        @clear="search"
      />
      <el-select v-model="sportType" placeholder="运动类型" clearable style="width:130px" @change="search">
        <el-option v-for="s in sportOptions" :key="s.value" :label="s.label" :value="s.value" />
      </el-select>
      <el-button type="primary" @click="search">搜索</el-button>
      <el-button type="success" @click="openUpload">上传视频</el-button>
    </div>

    <el-table :data="list" border stripe style="width:100%" v-loading="loading">
      <el-table-column prop="studentName" label="学生" width="80" />
      <el-table-column prop="sportTypeLabel" label="视频类型" width="80" />
      <el-table-column label="视频">
        <template slot-scope="{ row }">
          <el-button type="text" @click="viewVideo(row)">
            {{ row.filename ? row.filename.substring(0, 20) : '查看' }}
          </el-button>
        </template>
      </el-table-column>
      <el-table-column label="来源" width="80">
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
          <span :style="{ color: scoreColor(row.avgScore) }">
            {{ row.avgScore != null ? row.avgScore.toFixed(1) : '--' }}
          </span>
        </template>
      </el-table-column>
      <el-table-column prop="predictedLabel" label="预测" width="80" />
      <el-table-column prop="accuracy" label="准确率" width="80">
        <template slot-scope="{ row }">{{ row.accuracy != null ? (row.accuracy * 100).toFixed(1) + '%' : '--' }}</template>
      </el-table-column>
      <el-table-column prop="avgConfidence" label="置信度" width="80">
        <template slot-scope="{ row }">{{ row.avgConfidence != null ? (row.avgConfidence * 100).toFixed(1) + '%' : '--' }}</template>
      </el-table-column>
      <el-table-column label="状态" width="70">
        <template slot-scope="{ row }">
          <el-tag :type="row.historyCount > 0 ? 'success' : 'warning'" size="mini">
            {{ row.historyCount > 0 ? '已评分' : '待评分' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="140" fixed="right">
        <template slot-scope="{ row }">
          <el-button size="mini" type="primary" plain @click="viewVideo(row)">查看</el-button>
          <el-button size="mini" type="warning" plain :disabled="!row.canScore" @click="doScore(row)">评分</el-button>
          <el-button size="mini" type="danger" plain @click="doDelete(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 视频详情弹窗 -->
    <el-dialog title="视频详情" :visible.sync="detailVisible" width="720px" top="5vh">
      <div v-if="currentVideo" class="video-detail">
        <video :src="detailVideoSrc" controls class="detail-video" />
        <el-row :gutter="12" class="detail-grid">
          <el-col :span="8"><div class="detail-item"><label>学生</label><span>{{ currentVideo.studentName }}</span></div></el-col>
          <el-col :span="8"><div class="detail-item"><label>运动类型</label><span>{{ currentVideo.sportTypeLabel }}</span></div></el-col>
          <el-col :span="8"><div class="detail-item"><label>文件名</label><span>{{ currentVideo.filename }}</span></div></el-col>
          <el-col :span="8"><div class="detail-item"><label>动作计数</label><span>{{ currentVideo.count }} 次</span></div></el-col>
          <el-col :span="8"><div class="detail-item"><label>平均分</label><span>{{ currentVideo.avgScore != null ? currentVideo.avgScore.toFixed(1) : '--' }}</span></div></el-col>
          <el-col :span="8"><div class="detail-item"><label>来源</label><span>{{ currentVideo.source === 'real' ? '真实视频分析' : '手动记录' }}</span></div></el-col>
        </el-row>

        <!-- 逐帧质量表 -->
        <div v-if="frameHistory.length" class="frame-section">
          <h4>逐帧质量明细</h4>
          <el-table :data="frameHistory" border size="mini" max-height="300" style="width:100%">
            <el-table-column prop="frameNo" label="帧号" width="60" />
            <el-table-column prop="score" label="分数" width="70">
              <template slot-scope="{ row }">
                <span :style="{ color: scoreColor(row.score) }">{{ row.score != null ? row.score.toFixed(1) : '--' }}</span>
              </template>
            </el-table-column>
            <el-table-column prop="qualityLabel" label="质量等级" width="80" />
            <el-table-column prop="confidence" label="置信度" width="80">
              <template slot-scope="{ row }">{{ row.confidence != null ? (row.confidence * 100).toFixed(1) + '%' : '--' }}</template>
            </el-table-column>
            <el-table-column prop="defectTypes" label="缺陷类型" min-width="120" />
          </el-table>
        </div>
      </div>
    </el-dialog>

    <!-- 上传弹窗 -->
    <upload-video-modal
      :visible="uploadVisible"
      @close="uploadVisible = false"
      @success="onUploadSuccess"
    />
  </div>
</template>

<script>
import { videoListApi, videoScoreApi, videoHistoryApi, videoDelApi } from '@/request/api'
import UploadVideoModal from '@/components/UploadVideoModal'

const SPORT_LABELS = {
  'pull-up': '引体向上', 'push-up': '俯卧撑', 'sit-up': '仰卧起坐',
  'walk': '步行', 'squat': '深蹲', 'jump': '开合跳'
}

export default {
  name: 'VideoManage',
  components: { UploadVideoModal },
  data () {
    return {
      keyword: '',
      sportType: '',
      list: [],
      loading: false,
      sportOptions: Object.entries(SPORT_LABELS).map(([value, label]) => ({ value, label })),
      // 详情弹窗
      detailVisible: false,
      currentVideo: null,
      frameHistory: [],
      // 上传
      uploadVisible: false
    }
  },
  created () {
    this.load()
  },
  methods: {
    async load () {
      this.loading = true
      try {
        const params = { keyword: this.keyword }
        if (this.sportType) params.type = this.sportType
        const res = await videoListApi(params)
        if (res.data) {
          this.list = (res.data.list || res.data || []).map(v => ({
            ...v,
            sportTypeLabel: SPORT_LABELS[v.sportType] || v.sportType,
            canScore: v.historyCount === 0 || v.historyCount == null
          }))
        }
      } catch (e) { /* handled */ } finally { this.loading = false }
    },
    search () { this.load() },
    scoreColor (score) {
      if (score == null) return '#aaa'
      if (score >= 80) return '#7cf7d4'
      if (score >= 60) return '#ffc832'
      return '#ff6464'
    },
    async viewVideo (row) {
      this.currentVideo = row
      this.frameHistory = []
      this.detailVisible = true
      try {
        const res = await videoHistoryApi(row.id)
        if (res.data) {
          this.frameHistory = (res.data.history || res.data.list || res.data || []).filter(f => f.qualityLabel !== 'none').slice(0, 20)
        }
      } catch (e) { /* handled */ }
    },
    get detailVideoSrc () {
      if (!this.currentVideo) return ''
      return this.currentVideo.annotatedPath || this.currentVideo.videoPath || ''
    },
    async doScore (row) {
      this.$confirm(`确认对「${row.filename}」执行 AI 评分？`, '提示', {
        confirmButtonText: '评分',
        cancelButtonText: '取消',
        type: 'info'
      }).then(async () => {
        await videoScoreApi(row.id)
        this.$message.success('评分完成')
        this.load()
      }).catch(() => {})
    },
    async doDelete (row) {
      this.$confirm(`确认删除视频「${row.filename}」？`, '警告', {
        confirmButtonText: '删除',
        cancelButtonText: '取消',
        type: 'warning'
      }).then(async () => {
        await videoDelApi(row.id)
        this.$message.success('删除成功')
        this.load()
      }).catch(() => {})
    },
    openUpload () {
      this.uploadVisible = true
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
.toolbar { display: flex; gap: 12px; margin-bottom: 16px; align-items: center; }
.video-detail { max-height: 70vh; overflow-y: auto; }
.detail-video { width: 100%; max-height: 320px; border-radius: 8px; margin-bottom: 16px; }
.detail-grid { margin-bottom: 16px; }
.detail-item { margin-bottom: 10px; }
.detail-item label { display: block; font-size: 12px; color: rgba(255,255,255,0.45); margin-bottom: 2px; }
.detail-item span { font-size: 14px; color: #e0e0e0; }
.frame-section h4 { margin: 0 0 10px; color: #e0e0e0; font-size: 14px; }
</style>
