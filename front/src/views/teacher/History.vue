<template>
  <div class="teacher-history">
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
      <el-date-picker
        v-model="dateRange"
        type="daterange"
        range-separator="至"
        start-placeholder="开始日期"
        end-placeholder="结束日期"
        value-format="yyyy-MM-dd"
        style="width:240px"
        @change="search"
      />
      <el-button type="primary" @click="search">搜索</el-button>
    </div>

    <el-table :data="list" border stripe style="width:100%" v-loading="loading">
      <el-table-column prop="studentName" label="学生" width="80" />
      <el-table-column prop="sportTypeLabel" label="运动" width="70" />
      <el-table-column prop="filename" label="文件名" min-width="140">
        <template slot-scope="{ row }">
          <el-button type="text" @click="viewDetail(row)">{{ row.filename }}</el-button>
        </template>
      </el-table-column>
      <el-table-column prop="createdAt" label="日期" width="160" />
      <el-table-column prop="historyCount" label="帧数" width="60" />
      <el-table-column prop="count" label="计数" width="60" />
      <el-table-column label="平均分" width="70">
        <template slot-scope="{ row }">
          <el-tag :type="scoreTag(row.avgScore)" size="mini">
            {{ row.avgScore != null ? row.avgScore.toFixed(1) : '--' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="80" fixed="right">
        <template slot-scope="{ row }">
          <el-button size="mini" type="primary" plain @click="viewDetail(row)">明细</el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 明细弹窗 -->
    <el-dialog title="训练明细" :visible.sync="detailVisible" width="700px" top="5vh">
      <div v-if="currentItem" class="detail-body">
        <el-row :gutter="12">
          <el-col :span="8"><div class="detail-item"><label>学生</label><span>{{ currentItem.studentName }}</span></div></el-col>
          <el-col :span="8"><div class="detail-item"><label>运动</label><span>{{ currentItem.sportTypeLabel }}</span></div></el-col>
          <el-col :span="8"><div class="detail-item"><label>计数</label><span>{{ currentItem.count }} 次</span></div></el-col>
          <el-col :span="8"><div class="detail-item"><label>平均分</label><span>{{ currentItem.avgScore != null ? currentItem.avgScore.toFixed(1) : '--' }}</span></div></el-col>
          <el-col :span="8"><div class="detail-item"><label>日期</label><span>{{ currentItem.createdAt }}</span></div></el-col>
        </el-row>
        <el-divider />
        <h4 style="margin:0 0 10px;color:#e0e0e0">逐帧评分</h4>
        <el-table :data="frameHistory" border size="mini" max-height="300" style="width:100%">
          <el-table-column prop="frameNo" label="帧号" width="60" />
          <el-table-column prop="score" label="分数" width="70">
            <template slot-scope="{ row }">
              <span :style="{ color: row.score >= 80 ? '#7cf7d4' : row.score >= 60 ? '#ffc832' : '#ff6464' }">
                {{ row.score != null ? row.score.toFixed(1) : '--' }}
              </span>
            </template>
          </el-table-column>
          <el-table-column prop="qualityLabel" label="质量等级" width="80" />
          <el-table-column prop="defectTypes" label="缺陷类型" min-width="160" />
        </el-table>
      </div>
    </el-dialog>
  </div>
</template>

<script>
import { videoListApi, videoHistoryApi } from '@/request/api'

const SPORT_LABELS = {
  'pull-up': '引体向上', 'push-up': '俯卧撑', 'sit-up': '仰卧起坐',
  'walk': '步行', 'squat': '深蹲', 'jump': '开合跳'
}

export default {
  name: 'TeacherHistory',
  data () {
    return {
      keyword: '',
      sportType: '',
      dateRange: null,
      list: [],
      loading: false,
      sportOptions: Object.entries(SPORT_LABELS).map(([value, label]) => ({ value, label })),
      detailVisible: false,
      currentItem: null,
      frameHistory: []
    }
  },
  created () {
    this.load()
  },
  methods: {
    async load () {
      this.loading = true
      try {
        const params = {}
        if (this.keyword) params.keyword = this.keyword
        if (this.sportType) params.type = this.sportType
        const res = await videoListApi(params)
        if (res.data) {
          const raw = res.data.list || res.data.rows || res.data || []
          this.list = raw
            .filter(v => v.historyCount > 0)
            .map(v => ({ ...v, sportTypeLabel: SPORT_LABELS[v.sportType] || v.sportType }))
        }
      } catch (e) { /* handled */ } finally { this.loading = false }
    },
    search () { this.load() },
    scoreTag (score) {
      if (score == null) return 'info'
      if (score >= 80) return 'success'
      if (score >= 60) return 'warning'
      return 'danger'
    },
    async viewDetail (row) {
      this.currentItem = row
      this.frameHistory = []
      this.detailVisible = true
      try {
        const res = await videoHistoryApi(row.id)
        if (res.data) {
          this.frameHistory = (res.data.history || res.data.list || res.data || [])
            .filter(f => f.qualityLabel !== 'none')
            .slice(0, 30)
        }
      } catch (e) { /* handled */ }
    }
  }
}
</script>

<style scoped>
.toolbar { display: flex; gap: 12px; margin-bottom: 16px; align-items: center; flex-wrap: wrap; }
.detail-item { margin-bottom: 10px; }
.detail-item label { display: block; font-size: 12px; color: rgba(255,255,255,0.45); }
.detail-item span { font-size: 14px; color: #e0e0e0; }
</style>
