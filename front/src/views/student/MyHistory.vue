<template>
  <div class="my-history">
    <h3 style="margin:0 0 4px;color:#e0e0e0;font-size:16px">我的历史成绩</h3>
    <p style="margin:0 0 16px;color:rgba(255,255,255,0.35);font-size:13px">展示当前登录学生的训练记录与动作质量评分</p>

    <!-- ECharts 图表区域 -->
    <el-row :gutter="20" class="chart-row" v-if="hasChartData">
      <el-col :span="14">
        <div class="panel">
          <div class="panel-title">近 7 天平均分趋势</div>
          <div ref="lineChart" style="height:260px" />
        </div>
      </el-col>
      <el-col :span="10">
        <div class="panel">
          <div class="panel-title">运动类型分布</div>
          <div ref="pieChart" style="height:260px" />
        </div>
      </el-col>
    </el-row>

    <!-- 训练记录表格 -->
    <el-table :data="list" border stripe style="width:100%" v-loading="loading">
      <el-table-column prop="sportTypeLabel" label="运动" width="80" />
      <el-table-column prop="filename" label="文件名" min-width="140" />
      <el-table-column prop="createdAt" label="日期" width="160" />
      <el-table-column prop="count" label="计数" width="60" />
      <el-table-column label="平均分" width="80">
        <template slot-scope="{ row }">
          <el-tag :type="row.avgScore >= 80 ? 'success' : row.avgScore >= 60 ? 'warning' : 'danger'" size="mini">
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
import { mapGetters } from 'vuex'
import * as echarts from 'echarts'

const SPORT_LABELS = {
  'pull-up': '引体向上', 'push-up': '俯卧撑', 'sit-up': '仰卧起坐',
  'walk': '步行', 'squat': '深蹲', 'jump': '开合跳'
}

export default {
  name: 'MyHistory',
  data () {
    return {
      list: [],
      loading: false,
      detailVisible: false,
      currentItem: null,
      frameHistory: [],
      hasChartData: false
    }
  },
  computed: {
    ...mapGetters(['userInfo']),
    studentName () {
      return this.userInfo.name || this.userInfo.username || ''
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
          this.list = raw
            .filter(v => v.historyCount > 0)
            .map(v => ({ ...v, sportTypeLabel: SPORT_LABELS[v.sportType] || v.sportType }))
        }
        this.$nextTick(() => this.initCharts())
      } catch (e) { /* handled */ } finally { this.loading = false }
    },
    initCharts () {
      if (!this.list.length) { this.hasChartData = false; return }
      // 近 7 天数据
      const now = Date.now()
      const dayMap = {}
      for (let i = 6; i >= 0; i--) {
        const d = new Date(now - i * 86400000)
        const key = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
        dayMap[key] = []
      }
      this.list.forEach(v => {
        const d = (v.createdAt || '').substring(0, 10)
        if (dayMap[d] && v.avgScore != null) dayMap[d].push(v.avgScore)
      })
      const days = Object.keys(dayMap)
      const lineData = days.map(d => {
        const scores = dayMap[d]
        return scores.length ? (scores.reduce((a, b) => a + b, 0) / scores.length) : null
      })
      const hasLine = lineData.some(v => v != null)

      // 运动类型分布
      const typeMap = {}
      this.list.forEach(v => {
        const label = v.sportTypeLabel || v.sportType
        if (label) typeMap[label] = (typeMap[label] || 0) + 1
      })
      const pieData = Object.entries(typeMap).map(([name, value]) => ({ name, value }))

      if (!hasLine && !pieData.length) { this.hasChartData = false; return }
      this.hasChartData = true

      this.$nextTick(() => {
        // 折线图
        if (this.$refs.lineChart && hasLine) {
          const chart = echarts.init(this.$refs.lineChart)
          chart.setOption({
            grid: { left: 50, right: 20, top: 20, bottom: 30 },
            xAxis: { type: 'category', data: days, axisLabel: { color: '#888' } },
            yAxis: { type: 'value', min: 0, max: 100, axisLabel: { color: '#888' } },
            series: [{
              data: lineData,
              type: 'line',
              smooth: true,
              lineStyle: { color: '#7cf7d4', width: 2 },
              areaStyle: { color: 'rgba(124,247,212,0.1)' },
              itemStyle: { color: '#7cf7d4' }
            }],
            tooltip: { trigger: 'axis' },
            backgroundColor: 'transparent'
          })
        }
        // 饼图
        if (this.$refs.pieChart && pieData.length) {
          const chart = echarts.init(this.$refs.pieChart)
          chart.setOption({
            tooltip: { trigger: 'item' },
            series: [{
              type: 'pie',
              radius: ['40%', '70%'],
              center: ['50%', '50%'],
              data: pieData,
              label: { color: 'rgba(255,255,255,0.6)', fontSize: 12 },
              itemStyle: {
                borderRadius: 6,
                borderColor: '#0a1a17',
                borderWidth: 2
              }
            }],
            backgroundColor: 'transparent'
          })
        }
      })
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
.chart-row { margin-bottom: 20px !important; }
.panel {
  background: rgba(12,30,25,0.8);
  border: 1px solid rgba(124,247,212,0.08);
  border-radius: 12px;
  padding: 16px;
}
.panel-title {
  font-size: 14px;
  font-weight: 600;
  color: #e0e0e0;
  margin-bottom: 12px;
}
.detail-item { margin-bottom: 8px; }
.detail-item label { display: block; font-size: 12px; color: rgba(255,255,255,0.45); }
.detail-item span { font-size: 14px; color: #e0e0e0; }
</style>
