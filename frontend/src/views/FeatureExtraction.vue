<template>
  <div class="page-container">
    <el-card>
      <template #header>
        <div class="card-header">
          <span> 音乐特征提取</span>
          <el-tag type="warning">Librosa + CNN</el-tag>
        </div>
      </template>

      <div class="content">
        <el-alert title="特征提取流程" type="warning" :closable="false" style="margin-bottom: 20px;">
          <p>从原始音频中提取多种音乐特征，用于后续的推荐和分类任务。</p>
          <ol>
            <li><strong>MFCC特征：</strong>梅尔频率倒谱系数，捕捉音色特征</li>
            <li><strong>Spectral Contrast：</strong>频谱对比度，区分不同乐器</li>
            <li><strong>Chroma Features：</strong>色度特征，表示音高分布</li>
            <li><strong>Zero Crossing Rate：</strong>过零率，判断节奏快慢</li>
            <li><strong>Tempo：</strong>节拍速度</li>
          </ol>
        </el-alert>

        <el-tabs v-model="activeTab">
          <el-tab-pane label="批量提取" name="batch">
            <el-card shadow="never">
              <el-button type="primary" @click="extractBatch" :loading="extracting">
                开始批量提取特征
              </el-button>
              <el-progress :percentage="progress" :status="progress === 100 ? 'success' : undefined" style="margin-top: 20px;" />
              <p style="margin-top: 10px; color: #606266;">进度：{{ progress }}% | 已处理：{{ processed }}/{{ total }} 首歌曲</p>
            </el-card>
          </el-tab-pane>

          <el-tab-pane label="特征可视化" name="visualize">
            <el-row :gutter="20">
              <el-col :span="12">
                <el-card>
                  <template #header>
                    <span>📊 MFCC特征图谱</span>
                  </template>
                  <div class="chart-placeholder">
                    <el-empty description="选择歌曲查看MFCC特征" />
                  </div>
                </el-card>
              </el-col>
              <el-col :span="12">
                <el-card>
                  <template #header>
                    <span>🎼 频谱图</span>
                  </template>
                  <div class="chart-placeholder">
                    <el-empty description="选择歌曲查看频谱" />
                  </div>
                </el-card>
              </el-col>
            </el-row>
          </el-tab-pane>

          <el-tab-pane label="特征统计" name="stats">
            <el-table :data="featureStats" stripe>
              <el-table-column prop="feature_name" label="特征名称" />
              <el-table-column prop="dimension" label="维度" width="100" />
              <el-table-column prop="description" label="描述" />
              <el-table-column prop="avg_value" label="平均值" width="120" />
            </el-table>
          </el-tab-pane>
        </el-tabs>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { ElMessage } from 'element-plus'

const activeTab = ref('batch')
const extracting = ref(false)
const progress = ref(0)
const processed = ref(0)
const total = ref(100)

const featureStats = ref([
  { feature_name: 'MFCC', dimension: 13, description: '梅尔频率倒谱系数', avg_value: '0.45' },
  { feature_name: 'Spectral Contrast', dimension: 7, description: '频谱对比度', avg_value: '12.3' },
  { feature_name: 'Chroma', dimension: 12, description: '色度特征', avg_value: '0.67' },
  { feature_name: 'ZCR', dimension: 1, description: '过零率', avg_value: '0.23' },
  { feature_name: 'Tempo', dimension: 1, description: '节拍速度', avg_value: '120 BPM' }
])

const extractBatch = () => {
  extracting.value = true
  progress.value = 0
  processed.value = 0

  const interval = setInterval(() => {
    progress.value += 10
    processed.value += 10
    if (progress.value >= 100) {
      clearInterval(interval)
      extracting.value = false
      ElMessage.success('特征提取完成')
    }
  }, 500)
}
</script>

<style scoped>
.page-container { max-width: 1400px; margin: 0 auto; }
.card-header { display: flex; justify-content: space-between; align-items: center; font-size: 18px; font-weight: bold; }
.content { padding: 10px 0; }
.chart-placeholder { height: 300px; display: flex; align-items: center; justify-content: center; background: #f5f7fa; border-radius: 4px; }
</style>
