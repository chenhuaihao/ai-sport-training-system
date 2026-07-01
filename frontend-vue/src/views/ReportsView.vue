<template>
  <section>
    <div class="panel report">
      <h3>ML 模型报告</h3>
      <p>本页同时展示任务 2 的动作识别模型，以及任务 3 的动作质量评估模型，便于老师现场验收训练效果。</p>

      <template v-if="summary.ready">
        <div class="panel-title" style="margin-top: 20px">
          <h3>数据来源与产物</h3>
          <span>Dataset & Features</span>
        </div>
        <div class="metric-grid">
          <div class="metric-card">
            <span>动作标签样本</span>
            <strong>{{ dataSummary.datasetLabelRows }}</strong>
          </div>
          <div class="metric-card">
            <span>质量标签样本</span>
            <strong>{{ dataSummary.datasetQualityRows }}</strong>
          </div>
          <div class="metric-card">
            <span>动作特征行</span>
            <strong>{{ dataSummary.trainFeatureRows + dataSummary.testFeatureRows }}</strong>
          </div>
          <div class="metric-card">
            <span>质量特征行</span>
            <strong>{{ dataSummary.trainQualityFeatureRows + dataSummary.testQualityFeatureRows }}</strong>
          </div>
        </div>

        <div class="panel-title" style="margin-top: 20px">
          <h3>任务 2：动作识别模型</h3>
          <span>Action Classification</span>
        </div>
        <div v-if="summary.action" class="metric-grid">
          <div class="metric-card">
            <span>最佳模型</span>
            <strong>{{ summary.action.best_model }}</strong>
          </div>
          <div class="metric-card">
            <span>整体准确率</span>
            <strong>{{ percent(summary.action.best_accuracy) }}</strong>
          </div>
          <div class="metric-card">
            <span>训练样本</span>
            <strong>{{ summary.action.train_rows }}</strong>
          </div>
          <div class="metric-card">
            <span>测试样本</span>
            <strong>{{ summary.action.test_rows }}</strong>
          </div>
        </div>
        <div v-if="summary.action" class="report-grid">
          <div>
            <span class="pill" :class="{ ok: summary.action.threshold_passed?.overall }">
              总体阈值 {{ summary.action.threshold_passed?.overall ? '达标' : '未达标' }}
            </span>
          </div>
          <div>
            <span class="pill" :class="{ ok: summary.action.threshold_passed?.per_class }">
              单类阈值 {{ summary.action.threshold_passed?.per_class ? '达标' : '未达标' }}
            </span>
          </div>
          <div>训练时间：{{ summary.action.trained_at || '未训练' }}</div>
        </div>
        <div v-if="summary.action" class="table-wrap" style="margin-top:20px">
          <table class="model-table">
            <thead>
              <tr>
                <th>模型</th>
                <th>准确率</th>
                <th>单类表现</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in summary.action.models || []" :key="item.model_name">
                <td>{{ item.model_name }}</td>
                <td>{{ percent(item.accuracy) }}</td>
                <td>{{ perClassText(item.per_class_accuracy) }}</td>
              </tr>
            </tbody>
          </table>
        </div>

        <div class="panel-title" style="margin-top: 32px">
          <h3>任务 3：动作质量评估模型</h3>
          <span>Quality Assessment</span>
        </div>
        <div v-if="summary.quality" class="metric-grid">
          <div class="metric-card">
            <span>最佳模型</span>
            <strong>{{ summary.quality.best_model }}</strong>
          </div>
          <div class="metric-card">
            <span>整体准确率</span>
            <strong>{{ percent(summary.quality.best_accuracy) }}</strong>
          </div>
          <div class="metric-card">
            <span>训练样本</span>
            <strong>{{ summary.quality.train_rows }}</strong>
          </div>
          <div class="metric-card">
            <span>测试样本</span>
            <strong>{{ summary.quality.test_rows }}</strong>
          </div>
        </div>
        <div v-if="summary.quality" class="report-grid">
          <div>
            <span class="pill" :class="{ ok: qualityPassed(summary.quality) }">
              验收阈值 {{ qualityPassed(summary.quality) ? '达标' : '未达标' }}
            </span>
          </div>
          <div>文档要求：准确率 ≥ 82%</div>
          <div>训练时间：{{ summary.quality.trained_at || '未训练' }}</div>
        </div>
        <div v-if="summary.quality" class="table-wrap" style="margin-top:20px">
          <table class="model-table">
            <thead>
              <tr>
                <th>模型</th>
                <th>准确率</th>
                <th>good / bad 精确率</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in summary.quality.models || []" :key="item.model_name">
                <td>{{ item.model_name }}</td>
                <td>{{ percent(item.accuracy) }}</td>
                <td>{{ perClassText(item.per_class_precision) }}</td>
              </tr>
            </tbody>
          </table>
        </div>

        <div class="report-grid" style="margin-top: 24px">
          <div>MediaPipe Pose</div>
          <div>33 点标准化特征</div>
          <div>膝盖偏移 / 腰髋差 / 髋部幅度</div>
          <div>RandomForest / SVC</div>
          <div>6 帧滑动窗口平滑</div>
          <div>Flask REST API</div>
          <div>SQLite + MySQL Script</div>
        </div>
      </template>

      <p v-else>{{ summary.message }}</p>
    </div>
  </section>
</template>

<script setup>
import { onMounted, reactive } from 'vue'
import { requestJson } from '../composables/useApi.js'

const summary = reactive({
  ready: false,
  message: '正在加载模型训练信息...',
  action: null,
  quality: null,
})
const dataSummary = reactive({
  datasetLabelRows: 0,
  datasetQualityRows: 0,
  trainFeatureRows: 0,
  testFeatureRows: 0,
  trainQualityFeatureRows: 0,
  testQualityFeatureRows: 0,
})

function percent(value) {
  if (value === null || value === undefined) return '-'
  return `${(Number(value) * 100).toFixed(1)}%`
}

function perClassText(perClass) {
  if (!perClass) return '-'
  return Object.entries(perClass)
    .map(([label, score]) => `${label}: ${(Number(score) * 100).toFixed(1)}%`)
    .join(' | ')
}

function qualityPassed(section) {
  if (!section) return false
  if (typeof section.threshold_passed === 'boolean') return section.threshold_passed
  return Number(section.best_accuracy || 0) >= 0.82
}

async function loadSummary() {
  const [result, dataResult] = await Promise.all([
    requestJson('/api/ml/summary'),
    requestJson('/api/data/summary'),
  ])
  Object.assign(summary, result)
  Object.assign(dataSummary, dataResult)
}

onMounted(loadSummary)
</script>
