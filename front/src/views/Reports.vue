<template>
  <div class="reports">
    <h3 style="margin:0 0 16px;color:#e0e0e0;font-size:16px">模型中心</h3>

    <el-row :gutter="20">
      <el-col :span="12">
        <div class="panel">
          <div class="panel-title">数据集概览</div>
          <div v-if="dataSummary" class="metric-grid">
            <div class="metric-card" v-for="(v, k) in dataSummary" :key="k">
              <div class="metric-value">{{ v }}</div>
              <div class="metric-label">{{ k }}</div>
            </div>
          </div>
          <div v-else style="color:rgba(255,255,255,0.3);padding:20px;text-align:center">加载中...</div>
        </div>
      </el-col>
      <el-col :span="12">
        <div class="panel">
          <div class="panel-title">任务2 - 动作分类</div>
          <template v-if="task2">
            <p style="color:rgba(255,255,255,0.6);font-size:13px">
              最佳模型：<span style="color:#7cf7d4">{{ task2.bestModel }}</span>
              &ensp;准确率：<span style="color:#32d6ff">{{ task2.accuracy }}</span>
            </p>
            <p style="color:rgba(255,255,255,0.4);font-size:12px">
              训练样本：{{ task2.trainSamples }} / 测试样本：{{ task2.testSamples }}
            </p>
          </template>
          <div v-else style="color:rgba(255,255,255,0.3);padding:20px;text-align:center">暂无数据</div>
        </div>
      </el-col>
    </el-row>

    <el-row :gutter="20" style="margin-top:16px">
      <el-col :span="12">
        <div class="panel">
          <div class="panel-title">任务3 - 质量评估</div>
          <template v-if="task3">
            <p style="color:rgba(255,255,255,0.6);font-size:13px">
              最佳模型：<span style="color:#7cf7d4">{{ task3.bestModel }}</span>
              &ensp;准确率：<span style="color:#32d6ff">{{ task3.accuracy }}</span>
            </p>
            <p style="color:rgba(255,255,255,0.4);font-size:12px">
              训练样本：{{ task3.trainSamples }} / 测试样本：{{ task3.testSamples }}
            </p>
          </template>
          <div v-else style="color:rgba(255,255,255,0.3);padding:20px;text-align:center">暂无数据</div>
        </div>
      </el-col>
      <el-col :span="12">
        <div class="panel">
          <div class="panel-title">技术栈</div>
          <div class="tech-grid">
            <div class="tech-item" v-for="t in techStack" :key="t">{{ t }}</div>
          </div>
        </div>
      </el-col>
    </el-row>
  </div>
</template>

<script>
import { mlSummaryApi, dataSummaryApi } from '@/request/api'

export default {
  name: 'Reports',
  data () {
    return {
      dataSummary: null,
      task2: null,
      task3: null,
      techStack: [
        'MediaPipe Pose', '33 点归一化特征', '髋/膝/躯干角度',
        'RandomForest / SVC', '6 帧滑动窗口', 'Flask REST API',
        'SQLite 存储', 'OpenCV 视频渲染'
      ]
    }
  },
  created () {
    this.load()
  },
  methods: {
    async load () {
      try {
        const [mlRes, dataRes] = await Promise.all([
          mlSummaryApi().catch(() => ({ data: null })),
          dataSummaryApi().catch(() => ({ data: null }))
        ])
        if (mlRes && mlRes.data) {
          if (mlRes.data.task2) this.task2 = mlRes.data.task2
          if (mlRes.data.task3) this.task3 = mlRes.data.task3
        }
        if (dataRes && dataRes.data) {
          this.dataSummary = dataRes.data
        }
      } catch (e) { /* handled */ }
    }
  }
}
</script>

<style scoped>
.panel {
  background: rgba(12,30,25,0.8);
  border: 1px solid rgba(124,247,212,0.08);
  border-radius: 12px;
  padding: 20px;
  min-height: 120px;
}
.panel-title {
  font-size: 15px;
  font-weight: 600;
  color: #e0e0e0;
  margin-bottom: 16px;
  padding-bottom: 12px;
  border-bottom: 1px solid rgba(124,247,212,0.08);
}
.metric-grid { display: flex; flex-wrap: wrap; gap: 12px; }
.metric-card {
  background: rgba(124,247,212,0.06);
  border: 1px solid rgba(124,247,212,0.1);
  border-radius: 8px;
  padding: 12px 16px;
  text-align: center;
  min-width: 80px;
  flex: 1;
}
.metric-value { font-size: 22px; font-weight: 700; color: #7cf7d4; }
.metric-label { font-size: 12px; color: rgba(255,255,255,0.45); margin-top: 4px; }
.tech-grid { display: flex; flex-wrap: wrap; gap: 8px; }
.tech-item {
  background: rgba(50,214,255,0.08);
  border: 1px solid rgba(50,214,255,0.15);
  border-radius: 6px;
  padding: 6px 12px;
  font-size: 12px;
  color: rgba(255,255,255,0.65);
}
</style>
