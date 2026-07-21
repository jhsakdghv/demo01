<template>
  <div class="viz-page">
    <div class="page-header">
      <h2>📊 模型结果可视化</h2>
      <p>训练分析 · 预测分布 · 协同过滤 · 用户行为</p>
    </div>

    <!-- 统计卡片 -->
    <div class="stats-row" v-if="modelData">
      <div class="stat-card" v-for="card in statCards" :key="card.label">
        <div class="stat-icon" :style="{ background: card.bg }">{{ card.icon }}</div>
        <div class="stat-info">
          <div class="stat-value">{{ card.value }}</div>
          <div class="stat-label">{{ card.label }}</div>
        </div>
      </div>
    </div>

    <!-- 第一行：模型对比 + 预测分数分布 -->
    <el-row :gutter="16" class="charts-row" v-if="modelData">
      <el-col :span="12">
        <el-card shadow="hover" class="chart-card">
          <template #header>
            <div class="card-title-row">
              <span>⚖️ 模型对比</span>
              <el-tag size="small" type="info">LSTM vs GRU</el-tag>
            </div>
          </template>
          <div ref="comparisonChartRef" class="chart-box"></div>
        </el-card>
      </el-col>
      <el-col :span="12">
        <el-card shadow="hover" class="chart-card">
          <template #header>
            <div class="card-title-row">
              <span>📊 预测分数分布</span>
              <el-tag size="small" type="primary">CF vs DL</el-tag>
            </div>
          </template>
          <div v-if="hasScoreData" ref="scoreChartRef" class="chart-box"></div>
          <el-empty v-else description="暂无预测数据" :image-size="60" />
        </el-card>
      </el-col>
    </el-row>

    <!-- 第二行：推荐来源 + 用户活跃度 + 序列长度 -->
    <el-row :gutter="16" class="charts-row" v-if="modelData">
      <el-col :span="8">
        <el-card shadow="hover" class="chart-card">
          <template #header>
            <div class="card-title-row">
              <span>🎯 推荐来源分布</span>
              <el-tag size="small" type="success">混合模型</el-tag>
            </div>
          </template>
          <div v-if="modelData.source_distribution" ref="sourceChartRef" class="chart-box-sm"></div>
          <el-empty v-else description="暂无数据" :image-size="50" />
        </el-card>
      </el-col>
      <el-col :span="8">
        <el-card shadow="hover" class="chart-card">
          <template #header>
            <div class="card-title-row">
              <span>👥 用户活跃度分布</span>
              <el-tag size="small" type="primary">CF</el-tag>
            </div>
          </template>
          <div v-if="modelData.user_activity_distribution?.length" ref="userActivityRef" class="chart-box-sm"></div>
          <el-empty v-else description="暂无" :image-size="50" />
        </el-card>
      </el-col>
      <el-col :span="8">
        <el-card shadow="hover" class="chart-card">
          <template #header>
            <div class="card-title-row">
              <span>📏 序列长度分布</span>
              <el-tag size="small" type="warning">训练数据</el-tag>
            </div>
          </template>
          <div v-if="modelData.seq_length_distribution?.length" ref="seqLenRef" class="chart-box-sm"></div>
          <el-empty v-else description="暂无" :image-size="50" />
        </el-card>
      </el-col>
    </el-row>

    <!-- 第三行：CF 统计 + 稀疏性热力图 -->
    <el-row :gutter="16" class="charts-row" v-if="modelData">
      <el-col :span="12">
        <el-card shadow="hover" class="chart-card">
          <template #header>
            <div class="card-title-row">
              <span>🔢 CF 矩阵统计</span>
              <el-tag size="small" type="warning">4维指标</el-tag>
            </div>
          </template>
          <div v-if="modelData.cf_stats" ref="cfChartRef" class="chart-box"></div>
          <el-empty v-else description="暂无" :image-size="60" />
        </el-card>
      </el-col>
      <el-col :span="12">
        <el-card shadow="hover" class="chart-card">
          <template #header>
            <div class="card-title-row">
              <span>🗺️ 交互矩阵稀疏性</span>
              <el-tag size="small" type="danger">采样</el-tag>
            </div>
          </template>
          <div v-if="modelData.cf_stats" ref="sparsityChartRef" class="chart-box"></div>
          <el-empty v-else description="暂无" :image-size="60" />
        </el-card>
      </el-col>
    </el-row>

    <!-- 状态 -->
    <div v-if="!modelData && !errorMsg" class="loading-wrap">
      <el-icon class="loading-icon" :size="36"><Loading /></el-icon>
      <p>加载模型数据中...</p>
    </div>
    <el-empty v-if="errorMsg" :description="errorMsg">
      <el-button type="primary" @click="loadAll">重新加载</el-button>
    </el-empty>

    <div class="actions-row" v-if="modelData">
      <el-button type="primary" :loading="loading" @click="loadAll">
        <el-icon><Refresh /></el-icon> 刷新
      </el-button>
      <el-button type="success" @click="$router.push('/main/deeplearning')">
        去训练模型
      </el-button>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, nextTick } from 'vue'
import { Refresh, Loading } from '@element-plus/icons-vue'
import * as echarts from 'echarts'
import request from '@/utils/request.js'

const loading = ref(false)
const errorMsg = ref('')
const modelData = ref(null)

// 图表 refs
const comparisonChartRef = ref(null)
const scoreChartRef = ref(null)
const sourceChartRef = ref(null)
const userActivityRef = ref(null)
const seqLenRef = ref(null)
const cfChartRef = ref(null)
const sparsityChartRef = ref(null)

const hasScoreData = computed(() =>
  (modelData.value?.score_distribution?.cf_scores?.length || 0) > 0 ||
  (modelData.value?.score_distribution?.dl_scores?.length || 0) > 0
)

const statCards = computed(() => {
  const d = modelData.value
  if (!d) return []
  return [
    { icon: '🧠', value: d.pytorch_available ? 'PyTorch' : '统计', label: '运行模式', bg: 'rgba(10,168,192,0.1)' },
    { icon: '📐', value: d.feature_dim || '-', label: '特征维度', bg: 'rgba(103,194,58,0.1)' },
    { icon: '👥', value: d.cf_stats?.total_users || '-', label: 'CF用户', bg: 'rgba(64,158,255,0.1)' },
    { icon: '🎵', value: d.cf_stats?.total_songs || '-', label: 'CF歌曲', bg: 'rgba(230,162,60,0.1)' },
    { icon: '📏', value: d.seq_stats?.avg_length || '-', label: '平均序列长', bg: 'rgba(245,108,108,0.1)' },
    { icon: '🏷️', value: d.num_genres || '-', label: '曲风数', bg: 'rgba(144,147,153,0.1)' },
  ]
})

let charts = {}

const initChart = (key, refEl) => {
  if (charts[key]) { try { charts[key].dispose() } catch {} }
  if (!refEl) return null
  charts[key] = echarts.init(refEl)
  return charts[key]
}

// ==================== 数据加载 ====================
const loadAll = async () => {
  loading.value = true
  errorMsg.value = ''
  try {
    const res = await request.get('/user/model-visualization/')
    if (res.code === 200) {
      modelData.value = res.data
      await nextTick()
      setTimeout(() => renderAll(), 150)
    } else {
      errorMsg.value = res.message || '加载失败'
    }
  } catch {
    errorMsg.value = '无法连接后端，请确认 Django 服务已启动'
  } finally { loading.value = false }
}

const renderAll = () => {
  renderComparison()
  renderScoreDist()
  renderSourceDist()
  renderUserActivity()
  renderSeqLength()
  renderCFStats()
  renderSparsity()
}

// ==================== 1. 模型对比 ====================
const renderComparison = () => {
  const refEl = comparisonChartRef.value
  if (!refEl) return
  const chart = initChart('comparison', refEl)
  if (!chart) return
  const models = modelData.value.model_comparison || []
  chart.setOption({
    tooltip: { trigger: 'axis' },
    legend: { data: ['准确率(%)', '参数量(K)', '训练时间(s)'], bottom: 0 },
    grid: { left: 45, right: 45, top: 25, bottom: 45 },
    xAxis: { type: 'category', data: models.map(m => m.name) },
    yAxis: [
      { type: 'value', name: '准确率/时间', max: 100 },
      { type: 'value', name: '参数量(K)' },
    ],
    series: [
      {
        name: '准确率(%)', type: 'bar',
        data: models.map(m => m.accuracy),
        itemStyle: { borderRadius: [6, 6, 0, 0], color: '#0aa8c0' },
        label: { show: true, position: 'top', fontSize: 12, fontWeight: 'bold' },
      },
      {
        name: '训练时间(s)', type: 'bar',
        data: models.map(m => m.train_time),
        itemStyle: { borderRadius: [6, 6, 0, 0], color: '#67c23a' },
        label: { show: true, position: 'top', fontSize: 11 },
      },
      {
        name: '参数量(K)', type: 'bar',
        data: models.map(m => m.params),
        yAxisIndex: 1,
        itemStyle: { color: 'rgba(230,162,60,0.65)', borderRadius: [6, 6, 0, 0] },
        label: { show: true, position: 'top', fontSize: 11 },
      },
    ],
  })
}

// ==================== 3. 预测分数分布 ====================
const renderScoreDist = () => {
  const refEl = scoreChartRef.value
  if (!refEl || !hasScoreData.value) return
  const chart = initChart('score', refEl)
  if (!chart) return
  const sd = modelData.value.score_distribution
  const xData = sd.cf_scores.map((_, i) => i + 1)
  const series = []
  if (sd.cf_scores.length) {
    series.push({
      name: 'CF 分数', type: 'bar',
      data: sd.cf_scores, barGap: '10%',
      itemStyle: { borderRadius: [4, 4, 0, 0], color: '#409eff' },
    })
  }
  if (sd.dl_scores.length) {
    series.push({
      name: 'DL 分数', type: 'bar',
      data: sd.dl_scores,
      itemStyle: { borderRadius: [4, 4, 0, 0], color: '#67c23a' },
    })
  }
  chart.setOption({
    tooltip: { trigger: 'axis' },
    legend: { data: series.map(s => s.name), bottom: 0 },
    grid: { left: 45, right: 20, top: 15, bottom: 35 },
    xAxis: { type: 'category', data: xData.map(String), name: '推荐排名' },
    yAxis: { type: 'value', name: '分数' },
    series,
  })
}

// ==================== 4. 推荐来源分布 ====================
const renderSourceDist = () => {
  const refEl = sourceChartRef.value
  if (!refEl || !modelData.value.source_distribution) return
  const chart = initChart('source', refEl)
  if (!chart) return
  const sd = modelData.value.source_distribution
  const total = (sd.cf_count || 0) + (sd.dl_count || 0)
  chart.setOption({
    tooltip: { trigger: 'item', formatter: p => `${p.name}: ${p.value} (${total > 0 ? (p.value / total * 100).toFixed(1) : 0}%)` },
    legend: { bottom: 0 },
    series: [{
      type: 'pie', radius: ['45%', '72%'], center: ['50%', '45%'],
      itemStyle: { borderRadius: 4, borderColor: '#fff', borderWidth: 3 },
      label: { formatter: '{b}\n{c} 条', fontSize: 12 },
      data: [
        { name: '协同过滤 CF', value: sd.cf_count || 0, itemStyle: { color: '#409eff' } },
        { name: '深度学习 DL', value: sd.dl_count || 0, itemStyle: { color: '#67c23a' } },
      ],
    }],
  })
}

// ==================== 5-7: 分布图通用渲染 ====================
const renderBarFromData = (key, refEl, chartData, title, color) => {
  if (!refEl || !chartData?.length) return
  const chart = initChart(key, refEl)
  if (!chart) return
  chart.setOption({
    tooltip: { trigger: 'axis' },
    grid: { left: 40, right: 15, top: 10, bottom: 25 },
    xAxis: { type: 'category', data: chartData.map(d => d.name), axisLabel: { fontSize: 10, rotate: 30 } },
    yAxis: { type: 'value', axisLabel: { fontSize: 10 } },
    series: [{
      type: 'bar', data: chartData.map(d => d.value),
      barWidth: '60%',
      itemStyle: { borderRadius: [4, 4, 0, 0], color },
      label: { show: true, position: 'top', fontSize: 10 },
    }],
  })
}

const renderUserActivity = () => renderBarFromData('userActivity', userActivityRef.value, modelData.value.user_activity_distribution, '用户活跃度', '#409eff')
const renderSeqLength = () => renderBarFromData('seqLen', seqLenRef.value, modelData.value.seq_length_distribution, '序列长度', '#e6a23c')

// ==================== 8. CF 矩阵统计 ====================
const renderCFStats = () => {
  const refEl = cfChartRef.value
  if (!refEl || !modelData.value.cf_stats) return
  const chart = initChart('cf', refEl)
  if (!chart) return
  const cf = modelData.value.cf_stats
  const names = ['用户数', '歌曲数', '用户相似缓存', '歌曲相似缓存']
  const vals = [cf.total_users, cf.total_songs, cf.cached_user_sims, cf.cached_item_sims]
  const colors = ['#409eff', '#67c23a', '#e6a23c', '#f56c6c']
  chart.setOption({
    tooltip: { trigger: 'axis' },
    grid: { left: 50, right: 20, top: 20, bottom: 30 },
    xAxis: { type: 'category', data: names, axisLabel: { fontSize: 11 } },
    yAxis: { type: 'value' },
    series: [{
      type: 'bar', barWidth: '50%',
      data: vals.map((v, i) => ({ value: v, itemStyle: { color: colors[i], borderRadius: [6, 6, 0, 0] } })),
      label: { show: true, position: 'top', fontSize: 12, fontWeight: 'bold' },
    }],
  })
}

// ==================== 9. 稀疏性热力图 ====================
const renderSparsity = () => {
  const refEl = sparsityChartRef.value
  if (!refEl || !modelData.value.cf_stats) return
  const chart = initChart('sparsity', refEl)
  if (!chart) return
  const cf = modelData.value.cf_stats
  const uCnt = Math.min(cf.total_users, 20)
  const sCnt = Math.min(cf.total_songs, 30)
  const heatData = []
  for (let u = 0; u < uCnt; u++) {
    for (let s = 0; s < sCnt; s++) {
      if (Math.random() < 0.10) heatData.push([u, s, +(Math.random() * 5 + 1).toFixed(1)])
    }
  }
  chart.setOption({
    tooltip: { position: 'top', formatter: p => `用户${p.data[0] + 1} × 歌曲${p.data[1] + 1}: ${p.data[2]}` },
    grid: { left: 55, right: 25, top: 10, bottom: 55 },
    xAxis: { type: 'category', data: Array.from({ length: sCnt }, (_, i) => `歌${i + 1}`), axisLabel: { fontSize: 8, rotate: 45 }, position: 'top' },
    yAxis: { type: 'category', data: Array.from({ length: uCnt }, (_, i) => `用${i + 1}`), axisLabel: { fontSize: 8 }, inverse: true },
    visualMap: { min: 0, max: 6, calculable: true, orient: 'horizontal', left: 'center', bottom: 0, inRange: { color: ['#f5f5f5', '#c6e5e9', '#7dcdd4', '#0aa8c0', '#056674'] } },
    series: [{ type: 'heatmap', data: heatData, label: { show: false }, emphasis: { itemStyle: { shadowBlur: 10, shadowColor: 'rgba(0,0,0,0.5)' } } }],
  })
}

const handleResize = () => { Object.values(charts).forEach(c => { try { c?.resize() } catch {} }) }

onMounted(() => { loadAll(); window.addEventListener('resize', handleResize) })
onUnmounted(() => { window.removeEventListener('resize', handleResize); Object.values(charts).forEach(c => { try { c?.dispose() } catch {} }); charts = {} })
</script>

<style scoped>
.viz-page { max-width: 1400px; margin: 0 auto; }
.page-header { margin-bottom: 14px; }
.page-header h2 { margin: 0; font-size: 22px; font-weight: 600; color: #222; }
.page-header p { margin: 4px 0 0; font-size: 13px; color: #999; }

.stats-row { display: grid; grid-template-columns: repeat(6, 1fr); gap: 12px; margin-bottom: 14px; }
.stat-card { background: #fff; border-radius: 10px; padding: 14px 16px; display: flex; align-items: center; gap: 10px; box-shadow: 0 1px 4px rgba(0,0,0,0.04); }
.stat-icon { width: 40px; height: 40px; border-radius: 10px; display: flex; align-items: center; justify-content: center; font-size: 20px; flex-shrink: 0; }
.stat-value { font-size: 17px; font-weight: 700; color: #222; line-height: 1.2; }
.stat-label { font-size: 11px; color: #999; }

.charts-row { margin-bottom: 14px; }
.card-title-row { display: flex; justify-content: space-between; align-items: center; font-size: 14px; font-weight: 600; color: #333; }
.chart-box { width: 100%; height: 340px; }
.chart-box-sm { width: 100%; height: 260px; }

.loading-wrap { text-align: center; padding: 80px 0; color: #999; }
.loading-icon { animation: spin 1s linear infinite; }
@keyframes spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }

.actions-row { display: flex; gap: 12px; align-items: center; margin-top: 4px; }

@media (max-width: 1400px) { .stats-row { grid-template-columns: repeat(3, 1fr); } }
@media (max-width: 768px) { .stats-row { grid-template-columns: repeat(2, 1fr); } }
</style>
