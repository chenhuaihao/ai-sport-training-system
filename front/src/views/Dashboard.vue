<template>
  <div class="dashboard">
    <!-- Hero 区域 -->
    <div class="hero-section">
      <div class="hero-text">
        <h1>AI 智能运动教练</h1>
        <p>基于 MediaPipe 姿态估计与机器学习，实时分析运动姿态、统计动作数量、评估动作质量</p>
        <div class="hero-actions">
          <el-button type="primary" size="medium" @click="openUpload">上传视频分析</el-button>
          <el-button plain size="medium" @click="openSample">查看示例视频</el-button>
        </div>
      </div>
      <div class="hero-orb">
        <div class="orb-glow" />
        <div class="orb-inner">
          <span class="orb-label">AI</span>
        </div>
      </div>
    </div>

    <!-- 统计卡片 -->
    <el-row :gutter="20" class="stat-row">
      <el-col :span="6">
        <div class="stat-card">
          <div class="stat-icon" style="background:rgba(124,247,212,0.15)">
            <i class="el-icon-user" style="color:#7cf7d4" />
          </div>
          <div class="stat-body">
            <div class="stat-value">{{ stats.studentCount }}</div>
            <div class="stat-label">学生总数</div>
          </div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="stat-card">
          <div class="stat-icon" style="background:rgba(50,214,255,0.15)">
            <i class="el-icon-video-camera" style="color:#32d6ff" />
          </div>
          <div class="stat-body">
            <div class="stat-value">{{ stats.videoCount }}</div>
            <div class="stat-label">视频总数</div>
          </div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="stat-card">
          <div class="stat-icon" style="background:rgba(255,200,50,0.15)">
            <i class="el-icon-s-order" style="color:#ffc832" />
          </div>
          <div class="stat-body">
            <div class="stat-value">{{ stats.totalCount }}</div>
            <div class="stat-label">总动作数</div>
          </div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="stat-card">
          <div class="stat-icon" style="background:rgba(255,100,100,0.15)">
            <i class="el-icon-star-on" style="color:#ff6464" />
          </div>
          <div class="stat-body">
            <div class="stat-value">{{ stats.avgScore }}</div>
            <div class="stat-label">平均质量分</div>
          </div>
        </div>
      </el-col>
    </el-row>

    <!-- 运动分布 + 示例视频 -->
    <el-row :gutter="20" class="chart-row">
      <el-col :span="12">
        <div class="panel">
          <div class="panel-title">运动类型分布</div>
          <div class="bar-chart">
            <div
              v-for="item in sportSummary"
              :key="item.type"
              class="bar-item"
            >
              <span class="bar-label">{{ item.label }}</span>
              <div class="bar-track">
                <div
                  class="bar-fill"
                  :style="{ width: barPercent(item.count) + '%' }"
                />
              </div>
              <span class="bar-count">{{ item.count }}</span>
            </div>
          </div>
        </div>
      </el-col>
      <el-col :span="12">
        <div class="panel">
          <div class="panel-title">示例视频</div>
          <video
            v-if="demoVideo"
            :src="demoVideo"
            controls
            class="demo-video"
          />
          <div v-else class="video-placeholder">暂无示例视频</div>
        </div>
      </el-col>
    </el-row>

    <!-- 上传弹窗 -->
    <upload-video-modal
      :visible="uploadVisible"
      @close="uploadVisible = false"
      @success="onUploadSuccess"
    />
  </div>
</template>

<script>
import { dashboardApi } from '@/request/api'
import UploadVideoModal from '@/components/UploadVideoModal'

const SPORT_LABELS = {
  'pull-up': '引体向上', 'push-up': '俯卧撑', 'sit-up': '仰卧起坐',
  'walk': '步行', 'squat': '深蹲', 'jump': '开合跳'
}

export default {
  name: 'Dashboard',
  components: { UploadVideoModal },
  data () {
    return {
      stats: { studentCount: 0, videoCount: 0, totalCount: 0, avgScore: '--' },
      sportSummary: [],
      demoVideo: '',
      uploadVisible: false
    }
  },
  created () {
    this.loadDashboard()
  },
  methods: {
    async loadDashboard () {
      try {
        const res = await dashboardApi()
        if (res.data) {
          this.stats = {
            studentCount: res.data.studentCount || 0,
            videoCount: res.data.videoCount || 0,
            totalCount: res.data.totalCount || 0,
            avgScore: res.data.avgScore != null ? res.data.avgScore.toFixed(1) : '--'
          }
          this.sportSummary = (res.data.sportSummary || []).map(s => ({
            ...s,
            label: SPORT_LABELS[s.type] || s.type
          }))
        }
      } catch (e) { /* handled */ }
    },
    barPercent (count) {
      const max = Math.max(...this.sportSummary.map(s => s.count), 1)
      return max ? (count / max) * 100 : 0
    },
    openUpload () {
      this.uploadVisible = true
    },
    openSample () {
      this.demoVideo = '/media/real_videos/commons_squat.webm'
    },
    onUploadSuccess () {
      this.uploadVisible = false
      this.$message.success('上传成功，正在刷新数据...')
      this.loadDashboard()
    }
  }
}
</script>

<style scoped>
.hero-section {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 32px;
  background: linear-gradient(135deg, rgba(12,30,25,0.8), rgba(20,50,40,0.6));
  border: 1px solid rgba(124,247,212,0.12);
  border-radius: 16px;
  margin-bottom: 20px;
}
.hero-text h1 {
  margin: 0 0 8px;
  font-size: 26px;
  color: #7cf7d4;
}
.hero-text p {
  margin: 0 0 20px;
  color: rgba(255,255,255,0.55);
  font-size: 14px;
  max-width: 460px;
  line-height: 1.6;
}
.hero-actions { display: flex; gap: 12px; }
.hero-orb {
  position: relative;
  width: 100px;
  height: 100px;
}
.orb-glow {
  position: absolute;
  inset: 0;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(124,247,212,0.3), transparent 70%);
  animation: orbPulse 2.5s ease-in-out infinite;
}
@keyframes orbPulse {
  0%, 100% { transform: scale(1); opacity: 0.4; }
  50% { transform: scale(1.3); opacity: 0.8; }
}
.orb-inner {
  position: absolute;
  inset: 10px;
  border-radius: 50%;
  background: radial-gradient(circle at 30% 30%, #7cf7d4, #12806a);
  display: flex;
  align-items: center;
  justify-content: center;
  color: #0a1a17;
  font-weight: 700;
  font-size: 24px;
}
.stat-row { margin-bottom: 20px !important; }
.stat-card {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 20px;
  background: rgba(12,30,25,0.8);
  border: 1px solid rgba(124,247,212,0.08);
  border-radius: 12px;
}
.stat-icon {
  width: 48px;
  height: 48px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 22px;
  flex-shrink: 0;
}
.stat-value {
  font-size: 28px;
  font-weight: 700;
  color: #e0e0e0;
  line-height: 1.2;
}
.stat-label {
  font-size: 13px;
  color: rgba(255,255,255,0.45);
}
.chart-row { margin-bottom: 0 !important; }
.panel {
  background: rgba(12,30,25,0.8);
  border: 1px solid rgba(124,247,212,0.08);
  border-radius: 12px;
  padding: 20px;
  min-height: 240px;
}
.panel-title {
  font-size: 15px;
  font-weight: 600;
  color: #e0e0e0;
  margin-bottom: 16px;
  padding-bottom: 12px;
  border-bottom: 1px solid rgba(124,247,212,0.08);
}
.bar-item {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 10px;
}
.bar-label {
  width: 72px;
  font-size: 13px;
  color: rgba(255,255,255,0.65);
  text-align: right;
  flex-shrink: 0;
}
.bar-track {
  flex: 1;
  height: 20px;
  background: rgba(255,255,255,0.06);
  border-radius: 10px;
  overflow: hidden;
}
.bar-fill {
  height: 100%;
  background: linear-gradient(90deg, #7cf7d4, #32d6ff);
  border-radius: 10px;
  transition: width 0.6s;
}
.bar-count {
  width: 32px;
  font-size: 13px;
  color: #7cf7d4;
  font-weight: 600;
  text-align: right;
}
.demo-video {
  width: 100%;
  max-height: 200px;
  border-radius: 8px;
}
.video-placeholder {
  padding: 60px 0;
  text-align: center;
  color: rgba(255,255,255,0.3);
}
</style>
