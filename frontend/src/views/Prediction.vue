<template>
  <div class="prediction-container">
    <el-card class="prediction-card">
      <template #header>
        <div class="card-header">
          <h2>🎯 音乐预测</h2>
          <p class="subtitle">基于深度学习的音乐流派预测与推荐</p>
        </div>
      </template>

      <!-- 上传音频文件区域 -->
      <el-card shadow="hover" class="upload-section">
        <h3>📁 上传音频文件</h3>
        <el-upload
          drag
          action="#"
          :auto-upload="false"
          :on-change="handleFileChange"
          accept=".mp3,.wav,.flac,.m4a"
          :limit="1"
        >
          <el-icon class="el-icon--upload"><UploadFilled /></el-icon>
          <div class="el-upload__text">
            拖拽文件到此处或 <em>点击上传</em>
          </div>
          <template #tip>
            <div class="el-upload__tip">
              支持 MP3、WAV、FLAC、M4A 格式，文件大小不超过 50MB
            </div>
          </template>
        </el-upload>

        <!-- 显示已选择的文件 -->
        <div v-if="selectedFile" class="file-info">
          <el-tag type="success" size="large">
            <el-icon><Document /></el-icon>
            {{ selectedFile.name }}
          </el-tag>
          <el-button type="primary" @click="startPrediction" :loading="predicting">
            <el-icon><VideoPlay /></el-icon>
            开始预测
          </el-button>
        </div>
      </el-card>

      <!-- 预测结果展示 -->
      <el-card v-if="predictionResult" shadow="hover" class="result-section">
        <h3> 预测结果</h3>

        <!-- 主要预测结果 -->
        <div class="main-result">
          <div class="genre-badge">
            <el-icon :size="48" color="#409EFF"><Headset /></el-icon>
            <div class="genre-info">
              <h4>预测流派</h4>
              <el-tag type="primary" size="large">{{ predictionResult.genre }}</el-tag>
            </div>
          </div>
          <div class="confidence">
            <span>置信度:</span>
            <el-progress
              :percentage="predictionResult.confidence"
              :color="getProgressColor(predictionResult.confidence)"
              :stroke-width="20"
            />
          </div>
        </div>

        <!-- 所有流派的概率分布 -->
        <div class="probability-distribution">
          <h4>流派概率分布</h4>
          <el-table :data="predictionResult.probabilities" stripe max-height="300">
            <el-table-column prop="genre" label="流派" width="120">
              <template #default="{ row }">
                <el-tag>{{ row.genre }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="probability" label="概率" width="150">
              <template #default="{ row }">
                <el-progress
                  :percentage="row.probability"
                  :color="getProgressColor(row.probability)"
                  :show-text="true"
                />
              </template>
            </el-table-column>
          </el-table>
        </div>

        <!-- 推荐相似歌曲 -->
        <div class="recommendations">
          <h4>🎶 推荐相似歌曲</h4>
          <el-row :gutter="20">
            <el-col :span="6" v-for="song in recommendedSongs" :key="song.id">
              <el-card shadow="hover" class="song-card">
                <img :src="song.picurl" alt="cover" class="song-cover" />
                <div class="song-info">
                  <h5>{{ song.title }}</h5>
                  <p>{{ song.author }}</p>
                  <el-tag size="small">{{ song.type.split(',')[0] }}</el-tag>
                </div>
              </el-card>
            </el-col>
          </el-row>
        </div>
      </el-card>

      <!-- 历史记录 -->
      <el-card shadow="hover" class="history-section">
        <template #header>
          <div class="section-header">
            <h3> 预测历史</h3>
            <el-button size="small" @click="clearHistory">清空历史</el-button>
          </div>
        </template>
        <el-table :data="predictionHistory" stripe>
          <el-table-column prop="filename" label="文件名" width="200" />
          <el-table-column prop="genre" label="预测流派" width="120">
            <template #default="{ row }">
              <el-tag>{{ row.genre }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="confidence" label="置信度" width="150">
            <template #default="{ row }">
              {{ row.confidence }}%
            </template>
          </el-table-column>
          <el-table-column prop="timestamp" label="预测时间" width="180" />
          <el-table-column label="操作" width="100">
            <template #default="{ row }">
              <el-button size="small" type="primary" @click="viewDetail(row)">详情</el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-card>
    </el-card>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import { UploadFilled, Document, VideoPlay, Headset } from '@element-plus/icons-vue'
import request from '@/utils/request.js'

const selectedFile = ref(null)
const predicting = ref(false)
const predictionResult = ref(null)
const predictionHistory = ref([])
const recommendedSongs = ref([])

// 处理文件选择
const handleFileChange = (file) => {
  selectedFile.value = file.raw
  predictionResult.value = null
}

// 开始预测
const startPrediction = async () => {
  if (!selectedFile.value) {
    ElMessage.warning('请先选择音频文件')
    return
  }

  predicting.value = true

  try {
    // 构建FormData
    const formData = new FormData()
    formData.append('audio_file', selectedFile.value)

    // 调用后端API进行预测
    const response = await request.post('/user/predict/', formData, {
      headers: {
        'Content-Type': 'multipart/form-data'
      }
    })

    if (response.code === 200) {
      predictionResult.value = response.data

      // 添加到历史记录
      addToHistory(selectedFile.value.name, response.data)

      // 获取推荐歌曲
      await fetchRecommendations(response.data.genre)

      ElMessage.success('预测完成！')
    } else {
      ElMessage.error(response.message || '预测失败')
    }
  } catch (error) {
    console.error('预测错误:', error)
    ElMessage.error('预测过程中发生错误')
  } finally {
    predicting.value = false
  }
}

// 添加到历史记录
const addToHistory = (filename, result) => {
  const record = {
    filename,
    genre: result.genre,
    confidence: result.confidence,
    timestamp: new Date().toLocaleString('zh-CN'),
    details: result
  }

  predictionHistory.value.unshift(record)

  // 只保留最近20条记录
  if (predictionHistory.value.length > 20) {
    predictionHistory.value = predictionHistory.value.slice(0, 20)
  }
}

// 获取推荐歌曲
const fetchRecommendations = async (genre) => {
  try {
    const response = await request.get('/user/songs/', {
      params: {
        page: 1,
        page_size: 4,
        search: genre
      }
    })

    if (response.code === 200) {
      recommendedSongs.value = response.data.list
    }
  } catch (error) {
    console.error('获取推荐歌曲失败:', error)
  }
}

// 获取进度条颜色
const getProgressColor = (percentage) => {
  if (percentage >= 80) return '#67C23A'
  if (percentage >= 60) return '#409EFF'
  if (percentage >= 40) return '#E6A23C'
  return '#F56C6C'
}

// 查看详情
const viewDetail = (record) => {
  predictionResult.value = record.details
  ElMessage.info(`查看 ${record.filename} 的预测详情`)
}

// 清空历史
const clearHistory = () => {
  predictionHistory.value = []
  ElMessage.success('历史记录已清空')
}
</script>

<style scoped>
.prediction-container {
  max-width: 1400px;
  margin: 0 auto;
}

.prediction-card {
  min-height: calc(100vh - 140px);
}

.card-header h2 {
  margin: 0 0 10px 0;
  font-size: 24px;
  color: #303133;
}

.subtitle {
  margin: 0;
  color: #909399;
  font-size: 14px;
}

.upload-section {
  margin-bottom: 20px;
}

.upload-section h3 {
  margin: 0 0 15px 0;
  font-size: 18px;
  color: #303133;
}

.file-info {
  margin-top: 20px;
  display: flex;
  align-items: center;
  gap: 15px;
}

.result-section {
  margin-bottom: 20px;
}

.result-section h3 {
  margin: 0 0 20px 0;
  font-size: 18px;
  color: #303133;
}

.main-result {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 20px;
  background: #f5f7fa;
  border-radius: 8px;
  margin-bottom: 20px;
}

.genre-badge {
  display: flex;
  align-items: center;
  gap: 15px;
}

.genre-info h4 {
  margin: 0 0 10px 0;
  font-size: 16px;
  color: #606266;
}

.confidence {
  width: 300px;
}

.confidence span {
  display: block;
  margin-bottom: 10px;
  font-size: 14px;
  color: #606266;
}

.probability-distribution {
  margin-bottom: 20px;
}

.probability-distribution h4 {
  margin: 0 0 15px 0;
  font-size: 16px;
  color: #606266;
}

.recommendations h4 {
  margin: 0 0 15px 0;
  font-size: 16px;
  color: #606266;
}

.song-card {
  cursor: pointer;
  margin-bottom: 15px;
  transition: all 0.3s;
}

.song-card:hover {
  transform: translateY(-5px);
}

.song-cover {
  width: 100%;
  height: 120px;
  object-fit: cover;
  border-radius: 4px;
}

.song-info {
  padding: 10px 0;
}

.song-info h5 {
  margin: 0 0 5px 0;
  font-size: 14px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.song-info p {
  margin: 0 0 5px 0;
  font-size: 12px;
  color: #909399;
}

.history-section .section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.history-section h3 {
  margin: 0;
  font-size: 18px;
  color: #303133;
}
</style>

