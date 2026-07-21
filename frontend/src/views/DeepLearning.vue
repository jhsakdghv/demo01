<template>
  <div class="deeplearning-page">
    <div class="page-header">
      <h2>🧠 深度学习推荐</h2>
      <p>基于 LSTM/GRU 循环神经网络 + 协同过滤的混合推荐模型</p>
    </div>

    <!-- 混合模型架构 -->
    <el-card shadow="hover" class="section-card">
      <template #header>
        <div class="card-title-row">
          <span>🏗️ 混合模型架构</span>
          <el-tag type="success" size="small">{{ modelInfo?.pytorch_available ? 'PyTorch 已就绪' : '统计模式' }}</el-tag>
        </div>
      </template>

      <div class="architecture">
        <div class="arch-row">
          <div class="arch-block cf-block">
            <div class="arch-block-title">👥 协同过滤分支 (40%)</div>
            <div class="arch-block-body">
              <div class="arch-sub">User-Based CF</div>
              <div class="arch-sub">Item-Based CF</div>
              <div class="arch-sub">余弦相似度矩阵</div>
            </div>
          </div>
          <div class="arch-plus">+</div>
          <div class="arch-block dl-block">
            <div class="arch-block-title">🧠 LSTM/GRU 分支 (35%)</div>
            <div class="arch-block-body">
              <div class="arch-sub">听歌序列编码</div>
              <div class="arch-sub">2层循环网络</div>
              <div class="arch-sub">特征向量预测</div>
            </div>
          </div>
          <div class="arch-plus">+</div>
          <div class="arch-block content-block">
            <div class="arch-block-title">🎵 内容分支 (25%)</div>
            <div class="arch-block-body">
              <div class="arch-sub">曲风偏好分析</div>
              <div class="arch-sub">歌手偏好分析</div>
              <div class="arch-sub">热门度加权</div>
            </div>
          </div>
        </div>
        <div class="arch-arrow-down">⬇</div>
        <div class="arch-output">
          <div class="arch-block-title">🎯 加权融合 → Top-K 推荐</div>
          <div class="arch-formula">FinalScore = 0.40×CF + 0.35×LSTM + 0.25×Content</div>
        </div>
      </div>
    </el-card>

    <!-- 模型详情 + 训练图表 -->
    <el-row :gutter="20" class="info-row">
      <el-col :span="8">
        <el-card shadow="hover">
          <template #header>
            <span class="info-card-title">📋 模型参数</span>
          </template>
          <div class="info-list">
            <div class="info-item"><span class="info-label">特征维度</span><span class="info-value">{{ modelInfo?.feature_dim || '-' }}</span></div>
            <div class="info-item"><span class="info-label">隐藏层维度</span><span class="info-value">128</span></div>
            <div class="info-item"><span class="info-label">网络层数</span><span class="info-value">2</span></div>
            <div class="info-item"><span class="info-label">序列长度</span><span class="info-value">10</span></div>
            <div class="info-item"><span class="info-label">损失函数</span><span class="info-value">MSE Loss</span></div>
            <div class="info-item"><span class="info-label">优化器</span><span class="info-value">Adam + LR Scheduler</span></div>
            <div class="info-item"><span class="info-label">训练轮次</span><span class="info-value">{{ modelInfo?.trained_epochs || 0 }}</span></div>
            <div class="info-item"><span class="info-label">训练损失</span><span class="info-value">{{ modelInfo?.final_train_loss ?? '-' }}</span></div>
            <div class="info-item"><span class="info-label">验证损失</span><span class="info-value">{{ modelInfo?.final_val_loss ?? 'N/A' }}</span></div>
          </div>
        </el-card>
      </el-col>

      <el-col :span="8">
        <el-card shadow="hover">
          <template #header>
            <span class="info-card-title">🎯 训练状态 & 可用模型</span>
          </template>
          <div class="info-list">
            <div class="info-item">
              <span class="info-label">PyTorch</span>
              <el-tag :type="modelInfo?.pytorch_available ? 'success' : 'warning'" size="small">
                {{ modelInfo?.pytorch_available ? '可用' : '不可用' }}
              </el-tag>
            </div>
            <div class="info-item">
              <span class="info-label">模型已加载</span>
              <el-tag :type="modelInfo?.model_loaded ? 'success' : 'info'" size="small">
                {{ modelInfo?.model_loaded ? '是' : '否' }}
              </el-tag>
            </div>
          </div>
          <!-- 已训练模型列表 -->
          <div v-if="modelInfo?.available_models?.length" class="model-list">
            <div class="model-list-title">已训练模型</div>
            <div v-for="m in modelInfo.available_models" :key="m.name" class="model-item">
              <span class="model-name">{{ m.name }}</span>
              <span class="model-meta">{{ m.epochs }}轮 | {{ m.size_mb }}MB</span>
              <span class="model-meta" v-if="m.final_loss">loss: {{ m.final_loss }}</span>
            </div>
          </div>
          <el-empty v-else description="暂无已训练模型" :image-size="40" />

          <!-- 训练损失曲线 -->
          <div v-if="trainingHistory.epochs.length" class="mini-chart">
            <div class="mini-chart-title">训练损失曲线</div>
            <div ref="lossChartRef" class="chart-loss"></div>
          </div>
        </el-card>
      </el-col>

      <el-col :span="8">
        <el-card shadow="hover">
          <template #header>
            <span class="info-card-title">💡 LSTM vs GRU 对比</span>
          </template>
          <div class="comparison-table">
            <div class="comp-row comp-header">
              <span>特性</span><span>LSTM</span><span>GRU</span>
            </div>
            <div class="comp-row">
              <span>门控数量</span><span>3 (输入/遗忘/输出)</span><span>2 (重置/更新)</span>
            </div>
            <div class="comp-row">
              <span>参数量</span><span>较多</span><span class="highlight">较少 (约少 25%)</span>
            </div>
            <div class="comp-row">
              <span>训练速度</span><span>较慢</span><span class="highlight">较快</span>
            </div>
            <div class="comp-row">
              <span>长序列表现</span><span class="highlight">更好</span><span>相当</span>
            </div>
            <div class="comp-row">
              <span>小数据集</span><span>容易过拟合</span><span class="highlight">泛化更好</span>
            </div>
            <div class="comp-row">
              <span>适用场景</span><span>长序列、复杂依赖</span><span>中等序列、快速迭代</span>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 训练面板 -->
    <el-card shadow="hover" class="section-card" v-if="isAdmin">
      <template #header>
        <div class="card-title-row">
          <span>⚙️ 模型训练控制台</span>
          <el-tag size="small" type="danger">管理员</el-tag>
        </div>
      </template>

      <div class="train-controls">
        <div class="train-row">
          <span class="train-label">模型类型</span>
          <el-select v-model="trainConfig.model_type" size="small" style="width: 140px">
            <el-option label="LSTM" value="lstm" />
            <el-option label="GRU" value="gru" />
          </el-select>

          <span class="train-label">训练轮次</span>
          <el-input-number v-model="trainConfig.epochs" :min="5" :max="100" :step="5" size="small" style="width: 110px" />

          <span class="train-label">隐藏维度</span>
          <el-input-number v-model="trainConfig.hidden_dim" :min="32" :max="512" :step="32" size="small" style="width: 110px" />

          <el-button type="warning" size="small" :loading="training" @click="startTraining">
            <el-icon><Cpu /></el-icon> 开始训练
          </el-button>
        </div>

        <div v-if="trainResult" class="train-result">
          <el-alert
            :title="`训练完成！${trainResult.epochs}轮 | 训练损失: ${trainResult.final_train_loss ?? trainResult.final_loss ?? '-'} | 验证损失: ${trainResult.final_val_loss ?? 'N/A'}`"
            type="success" :closable="false" show-icon
          />
        </div>

        <!-- 实时损失图 -->
        <div v-if="trainingHistory.epochs.length" ref="fullLossChartRef" class="chart-loss-full"></div>
      </div>
    </el-card>

    <!-- 快速操作 -->
    <div class="quick-actions">
      <el-button type="primary" @click="$router.push('/main/feature')">
        <el-icon><MagicStick /></el-icon> LSTM/GRU 预测
      </el-button>
      <el-button type="success" @click="$router.push('/main/collaborative')">
        <el-icon><Connection /></el-icon> 协同过滤推荐
      </el-button>
      <el-button type="warning" @click="$router.push('/main/recommend')">
        <el-icon><Star /></el-icon> 混合推荐（个性推荐）
      </el-button>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, nextTick } from 'vue'
import { ElMessage } from 'element-plus'
import { Cpu, MagicStick, Connection, Star } from '@element-plus/icons-vue'
import * as echarts from 'echarts'
import request from '@/utils/request.js'
import { useUserStore } from '@/stores/user.js'

const userStore = useUserStore()
const isAdmin = computed(() => userStore.userInfo?.role === 'admin')

const modelInfo = ref(null)
const training = ref(false)
const trainResult = ref(null)
const trainingHistory = ref({ epochs: [], loss: [] })

const trainConfig = ref({
  model_type: 'lstm',
  epochs: 30,
  hidden_dim: 128,
})

const lossChartRef = ref(null)
const fullLossChartRef = ref(null)
let lossChart = null
let fullLossChart = null

const loadModelInfo = async () => {
  try {
    const [infoRes, vizRes] = await Promise.all([
      request.get('/user/model-info/'),
      request.get('/user/model-visualization/'),
    ])
    if (infoRes.code === 200) {
      modelInfo.value = infoRes.data
    }
    if (vizRes.code === 200 && vizRes.data.training_history?.epochs?.length > 0) {
      const h = vizRes.data.training_history
      trainingHistory.value = {
        epochs: h.epochs,
        loss: h.train_loss || h.loss || [],
        valLoss: h.val_loss || [],
      }
      if (trainingHistory.value.epochs.length > 0) {
        await nextTick()
        renderLossCharts()
      }
    }
  } catch {}
}

const renderLossCharts = () => {
  const theme = { textColor: '#666' }
  const data = trainingHistory.value
  const series = [{
    name: '训练损失', type: 'line',
    data: data.loss.map(v => +v.toFixed(4)),
    smooth: true, symbol: 'none',
    lineStyle: { color: '#0aa8c0', width: 1.5 },
    areaStyle: { color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
      { offset: 0, color: 'rgba(10,168,192,0.2)' }, { offset: 1, color: 'rgba(10,168,192,0)' },
    ])},
  }]
  if (data.valLoss?.length > 0) {
    series.push({
      name: '验证损失', type: 'line',
      data: data.valLoss.map(v => +v.toFixed(4)),
      smooth: true, symbol: 'none',
      lineStyle: { color: '#f56c6c', width: 1.5, type: 'dashed' },
    })
  }

  const renderChart = (chartRef, chartInst, showLegend) => {
    if (!chartRef) return
    if (!chartInst) chartInst = echarts.init(chartRef)
    chartInst.setOption({
      tooltip: { trigger: 'axis' },
      legend: showLegend ? { data: series.map(s => s.name), bottom: 0 } : undefined,
      grid: { left: 10, right: 15, top: 10, bottom: showLegend ? 35 : 20 },
      xAxis: { type: 'category', data: data.epochs.map(String), axisLabel: { fontSize: 10, color: theme.textColor } },
      yAxis: { type: 'value', axisLabel: { fontSize: 10, color: theme.textColor }, splitLine: { lineStyle: { color: '#f0f0f0' } } },
      series,
    }, { notMerge: true })
    return chartInst
  }

  lossChart = renderChart(lossChartRef.value, lossChart, false)
  fullLossChart = renderChart(fullLossChartRef.value, fullLossChart, true)
}

const startTraining = async () => {
  training.value = true
  trainResult.value = null
  try {
    const res = await request.post('/user/train-model/', {
      model_type: trainConfig.value.model_type,
      epochs: trainConfig.value.epochs,
      hidden_dim: trainConfig.value.hidden_dim,
    }, {
      timeout: 300000,
    })
    if (res.code === 200) {
      trainResult.value = res.data
      ElMessage.success(`训练完成！${res.data.epochs}轮, 最终损失: ${res.data.final_train_loss ?? res.data.final_loss ?? '-'}`)
      await loadModelInfo()
    } else {
      ElMessage.error(res.message || '训练失败')
    }
  } catch (e) {
    const msg = e.response?.data?.message || e.message || '训练请求失败'
    ElMessage.error(msg)
  }
  finally { training.value = false }
}

const handleResize = () => {
  lossChart?.resize()
  fullLossChart?.resize()
}

onMounted(() => {
  loadModelInfo()
  window.addEventListener('resize', handleResize)
})

onUnmounted(() => {
  window.removeEventListener('resize', handleResize)
  lossChart?.dispose()
  fullLossChart?.dispose()
})
</script>

<style scoped>
.deeplearning-page { max-width: 1400px; margin: 0 auto; }
.page-header { margin-bottom: 20px; }
.page-header h2 { margin: 0; font-size: 22px; font-weight: 600; color: #222; }
.page-header p { margin: 6px 0 0; font-size: 13px; color: #999; }

.section-card { margin-bottom: 20px; }
.card-title-row { display: flex; justify-content: space-between; align-items: center; font-size: 15px; font-weight: 600; color: #333; }

/* 架构图 */
.architecture { padding: 10px 0; }
.arch-row { display: flex; align-items: stretch; justify-content: center; gap: 12px; flex-wrap: wrap; }
.arch-block {
  flex: 1; min-width: 200px; max-width: 280px;
  border-radius: 12px; padding: 16px; text-align: center;
}
.cf-block { background: rgba(64,158,255,0.06); border: 2px solid rgba(64,158,255,0.2); }
.dl-block { background: rgba(103,194,58,0.06); border: 2px solid rgba(103,194,58,0.2); }
.content-block { background: rgba(230,162,60,0.06); border: 2px solid rgba(230,162,60,0.2); }
.arch-block-title { font-size: 14px; font-weight: 600; color: #333; margin-bottom: 10px; }
.arch-sub {
  font-size: 12px; color: #666; padding: 4px 0;
  margin: 2px 0; border-radius: 6px; background: rgba(255,255,255,0.6);
}
.arch-plus { display: flex; align-items: center; font-size: 24px; font-weight: 700; color: #0aa8c0; flex-shrink: 0; }
.arch-arrow-down { text-align: center; font-size: 24px; color: #0aa8c0; margin: 8px 0; }
.arch-output { text-align: center; padding: 14px; border-radius: 10px; background: rgba(10,168,192,0.06); border: 2px dashed rgba(10,168,192,0.3); }
.arch-formula { font-size: 12px; color: #0aa8c0; font-family: monospace; margin-top: 4px; }

/* 信息 */
.info-row { margin-bottom: 20px; }
.info-card-title { font-size: 14px; font-weight: 600; color: #333; }
.info-list { display: flex; flex-direction: column; gap: 10px; }
.info-item { display: flex; justify-content: space-between; align-items: center; font-size: 13px; }
.info-label { color: #999; }
.info-value { font-weight: 500; color: #333; }

/* 训练损失图 */
.mini-chart { margin-top: 14px; }
.mini-chart-title { font-size: 12px; color: #999; margin-bottom: 4px; }
.chart-loss { width: 100%; height: 140px; }
.chart-loss-full { width: 100%; height: 280px; margin-top: 16px; }

/* 对比表 */
.comparison-table { font-size: 12px; }
.comp-row { display: grid; grid-template-columns: 1fr 1.2fr 1.2fr; padding: 7px 6px; border-bottom: 1px solid #f5f5f5; }
.comp-header { font-weight: 600; color: #333; background: #fafafa; border-radius: 4px; }
.comp-row .highlight { color: #67c23a; font-weight: 500; }

/* 训练控制 */
.train-controls { display: flex; flex-direction: column; gap: 14px; }
.train-row { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }
.train-label { font-size: 13px; color: #666; white-space: nowrap; }
.train-result { margin-top: 4px; }

/* 模型列表 */
.model-list { margin-top: 12px; padding-top: 12px; border-top: 1px solid #f0f0f0; }
.model-list-title { font-size: 12px; color: #999; margin-bottom: 8px; }
.model-item { display: flex; align-items: center; gap: 10px; padding: 5px 0; font-size: 12px; }
.model-name { font-weight: 600; color: #0aa8c0; min-width: 45px; }
.model-meta { color: #999; font-size: 11px; }

/* 快速操作 */
.quick-actions { display: flex; gap: 12px; justify-content: center; margin-top: 8px; }
</style>
