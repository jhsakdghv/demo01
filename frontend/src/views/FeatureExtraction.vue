<template>
  <div class="feature-page">
    <div class="page-header">
      <h2>🧠 LSTM/GRU 下一首预测</h2>
      <p>基于深度学习模型预测你下一首可能收听的歌曲</p>
    </div>

    <!-- 模型信息卡片 -->
    <div class="model-info-bar" v-if="modelInfo">
      <div class="mi-item">
        <span class="mi-label">模型类型</span>
        <el-tag type="success" size="small">{{ modelInfo.pytorch_available ? 'LSTM/GRU (PyTorch)' : '统计推荐' }}</el-tag>
      </div>
      <div class="mi-item">
        <span class="mi-label">特征维度</span>
        <span class="mi-value">{{ modelInfo.feature_dim || '-' }}</span>
      </div>
      <div class="mi-item">
        <span class="mi-label">训练轮次</span>
        <span class="mi-value">{{ modelInfo.trained_epochs || 0 }}</span>
      </div>
      <div class="mi-item">
        <span class="mi-label">最终损失</span>
        <span class="mi-value">{{ modelInfo.final_loss ?? '-' }}</span>
      </div>
      <div class="mi-item">
        <span class="mi-label">预测方法</span>
        <span class="mi-value">{{ predictions.length ? predictions[0].model_used || model_used : '-' }}</span>
      </div>
    </div>

    <!-- 用户听歌序列预览 -->
    <el-card shadow="hover" class="section-card" v-if="recentHistory.length">
      <template #header>
        <div class="card-title-row">
          <span>📜 你最近的听歌序列</span>
          <el-tag size="small" type="info">最近 {{ recentHistory.length }} 首</el-tag>
        </div>
      </template>
      <div class="sequence-flow">
        <div
          v-for="(item, idx) in recentHistory"
          :key="idx"
          class="sequence-item"
        >
          <div class="seq-cover">
            <el-image :src="item.picurl" fit="cover">
              <template #error><span>🎵</span></template>
            </el-image>
          </div>
          <div class="seq-info">
            <div class="seq-title">{{ item.title }}</div>
            <div class="seq-author">{{ item.author }}</div>
          </div>
          <div class="seq-genre" v-if="item.genres?.length">
            <span v-for="g in item.genres.slice(0,2)" :key="g" class="genre-tag">{{ g }}</span>
          </div>
          <div class="seq-arrow" v-if="idx < recentHistory.length - 1">→</div>
        </div>
        <div class="sequence-end">
          <el-tag type="danger" size="small">❓ 下一首？</el-tag>
        </div>
      </div>
    </el-card>

    <!-- 预测结果 -->
    <el-card shadow="hover" class="section-card">
      <template #header>
        <div class="card-title-row">
          <span>🔮 LSTM/GRU 预测 — 你下一首可能听的歌</span>
          <div class="card-actions">
            <el-select v-model="selectedModel" size="small" style="width: 140px" @change="loadPredictions">
              <el-option label="LSTM 模型" value="lstm" />
              <el-option label="GRU 模型" value="gru" />
            </el-select>
            <el-button size="small" type="primary" :loading="loading" @click="loadPredictions">
              <el-icon><Refresh /></el-icon> 刷新预测
            </el-button>
          </div>
        </div>
      </template>

      <!-- 预测歌曲网格 -->
      <div v-if="predictions.length" class="predict-grid">
        <div
          v-for="(song, idx) in predictions"
          :key="song.id"
          class="predict-card"
          @click="playSong(song)"
        >
          <div class="rank-badge" :class="'rank-' + (idx + 1)">
            {{ idx + 1 }}
          </div>
          <div class="card-cover">
            <el-image :src="song.picurl" fit="cover" class="cover-img">
              <template #error><div class="cover-fb">🎵</div></template>
            </el-image>
            <div class="cover-overlay">
              <div class="play-circle">
                <el-icon :size="28"><VideoPlay /></el-icon>
              </div>
            </div>
          </div>
          <div class="card-body">
            <div class="card-title">{{ song.title }}</div>
            <div class="card-author">{{ song.author }}</div>
            <div class="card-score">
              <el-progress
                :percentage="Math.round((song.score || 0) * 100)"
                :stroke-width="6"
                :show-text="false"
                color="#0aa8c0"
              />
              <span class="score-text">{{ ((song.score || 0) * 100).toFixed(1) }}% 匹配</span>
            </div>
            <div class="card-genres">
              <span v-for="g in (song.genres || []).slice(0,3)" :key="g" class="genre-tag">{{ g }}</span>
            </div>
          </div>
        </div>
      </div>

      <el-empty v-else v-loading="loading" description="暂无预测结果，请多听一些歌曲后再试" />
    </el-card>

    <!-- 训练面板（管理员） -->
    <el-card shadow="hover" class="section-card" v-if="isAdmin">
      <template #header>
        <div class="card-title-row">
          <span>⚙️ 模型训练面板</span>
          <el-tag size="small" type="danger">管理员</el-tag>
        </div>
      </template>

      <div class="train-form">
        <div class="train-row">
          <span class="train-label">模型类型</span>
          <el-select v-model="trainConfig.model_type" size="small" style="width: 160px">
            <el-option label="LSTM" value="lstm" />
            <el-option label="GRU" value="gru" />
          </el-select>

          <span class="train-label">训练轮次</span>
          <el-input-number v-model="trainConfig.epochs" :min="5" :max="100" :step="5" size="small" style="width: 120px" />

          <span class="train-label">隐藏维度</span>
          <el-input-number v-model="trainConfig.hidden_dim" :min="32" :max="512" :step="32" size="small" style="width: 120px" />

          <el-button type="warning" size="small" :loading="training" @click="startTraining">
            <el-icon><Cpu /></el-icon> 开始训练
          </el-button>
        </div>

        <div v-if="trainResult" class="train-result">
          <el-alert
            :title="`训练完成！${trainResult.epochs}轮 | 训练损失: ${trainResult.final_train_loss ?? trainResult.final_loss ?? '-'} | 验证损失: ${trainResult.final_val_loss ?? 'N/A'}`"
            type="success"
            :closable="false"
            show-icon
          />
        </div>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import { ElMessage } from 'element-plus'
import { Refresh, VideoPlay, Cpu } from '@element-plus/icons-vue'
import request, { parseDuration } from '@/utils/request.js'
import { usePlayerStore } from '@/stores/player.js'
import { useUserStore } from '@/stores/user.js'

const player = usePlayerStore()
const userStore = useUserStore()

const isAdmin = computed(() => userStore.userInfo?.role === 'admin')

const loading = ref(false)
const training = ref(false)
const selectedModel = ref('lstm')
const model_used = ref('unknown')
const predictions = ref([])
const recentHistory = ref([])
const modelInfo = ref(null)
const trainResult = ref(null)

const trainConfig = ref({
  model_type: 'lstm',
  epochs: 30,
  hidden_dim: 128,
})

const loadModelInfo = async () => {
  try {
    const res = await request.get('/user/model-info/')
    if (res.code === 200) {
      modelInfo.value = res.data
    }
  } catch {}
}

const loadPredictions = async () => {
  loading.value = true
  try {
    const res = await request.get('/user/predict-next/', {
      params: { limit: 12, model: selectedModel.value }
    })
    if (res.code === 200) {
      predictions.value = res.data.predictions
      model_used.value = res.data.model_used
    }
  } catch (e) {
    ElMessage.error('预测失败，请确认后端服务已启动')
  } finally {
    loading.value = false
  }
}

const loadRecentHistory = async () => {
  try {
    const res = await request.get('/user/history/', { params: { page: 1, page_size: 15 } })
    if (res.code === 200 && res.data.list.length) {
      // 获取这些歌曲的详细信息
      const songIds = [...new Set(res.data.list.map(h => h.song_id))]
      if (songIds.length) {
        const songRes = await request.get('/user/songs/', {
          params: { page: 1, page_size: 50 }
        })
        if (songRes.code === 200) {
          const songMap = {}
          songRes.data.list.forEach(s => { songMap[s.id] = s })
          recentHistory.value = res.data.list
            .map(h => songMap[h.song_id])
            .filter(Boolean)
            .reverse()
        }
      }
    }
  } catch {}
}

const playSong = (song) => {
  player.setPlaylistAndPlay(predictions.value, song)
  request.post('/user/history/add/', {
    song_id: song.id,
    song_name: song.title,
    artist: song.author,
    duration: parseDuration(song)
  }).catch(() => {})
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
      timeout: 300000, // 训练需要较长时间，5分钟超时
    })
    if (res.code === 200) {
      trainResult.value = res.data
      ElMessage.success(`训练完成！${res.data.epochs}轮, 损失: ${res.data.final_train_loss ?? res.data.final_loss ?? '-'}`)
      await loadModelInfo()
      await loadPredictions()
    } else {
      ElMessage.error(res.message || '训练失败')
    }
  } catch (e) {
    const msg = e.response?.data?.message || e.message || '训练请求失败'
    ElMessage.error(msg)
  } finally {
    training.value = false
  }
}

onMounted(() => {
  loadModelInfo()
  loadPredictions()
  loadRecentHistory()
})
</script>

<style scoped>
.feature-page {
  max-width: 1400px;
  margin: 0 auto;
}

.page-header {
  margin-bottom: 20px;
}
.page-header h2 {
  margin: 0;
  font-size: 22px;
  font-weight: 600;
  color: #222;
}
.page-header p {
  margin: 6px 0 0;
  font-size: 13px;
  color: #999;
}

/* 模型信息栏 */
.model-info-bar {
  display: flex;
  flex-wrap: wrap;
  gap: 24px;
  padding: 14px 20px;
  background: #fff;
  border-radius: 8px;
  margin-bottom: 20px;
  box-shadow: 0 1px 4px rgba(0,0,0,0.04);
}
.mi-item {
  display: flex;
  align-items: center;
  gap: 8px;
}
.mi-label {
  font-size: 12px;
  color: #999;
}
.mi-value {
  font-size: 13px;
  font-weight: 600;
  color: #333;
}

/* 区块卡片 */
.section-card {
  margin-bottom: 20px;
}
.card-title-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 15px;
  font-weight: 600;
  color: #333;
}
.card-actions {
  display: flex;
  gap: 10px;
  align-items: center;
}

/* 听歌序列流 */
.sequence-flow {
  display: flex;
  align-items: center;
  overflow-x: auto;
  padding: 10px 0;
  gap: 4px;
}
.sequence-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  flex-shrink: 0;
  position: relative;
}
.seq-cover {
  width: 52px;
  height: 52px;
  border-radius: 8px;
  overflow: hidden;
  flex-shrink: 0;
}
.seq-cover :deep(img) {
  width: 100%;
  height: 100%;
  object-fit: cover;
}
.seq-cover span {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  height: 100%;
  background: #f0f2f5;
  font-size: 20px;
}
.seq-info {
  text-align: center;
  max-width: 72px;
}
.seq-title {
  font-size: 11px;
  font-weight: 500;
  color: #333;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.seq-author {
  font-size: 10px;
  color: #999;
}
.seq-genre {
  display: flex;
  gap: 2px;
}
.genre-tag {
  font-size: 9px;
  padding: 1px 5px;
  border-radius: 6px;
  color: #0aa8c0;
  background: rgba(10,168,192,0.06);
}
.seq-arrow {
  font-size: 18px;
  color: #ccc;
  margin: 0 4px;
  flex-shrink: 0;
}
.sequence-end {
  flex-shrink: 0;
  margin-left: 8px;
}

/* 预测网格 */
.predict-grid {
  display: grid;
  grid-template-columns: repeat(6, 1fr);
  gap: 16px;
}
.predict-card {
  position: relative;
  background: #fff;
  border-radius: 8px;
  overflow: hidden;
  cursor: pointer;
  transition: transform 0.2s, box-shadow 0.2s;
  border: 1px solid #f0f0f0;
}
.predict-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 8px 24px rgba(0,0,0,0.1);
}
.rank-badge {
  position: absolute;
  top: 8px;
  left: 8px;
  width: 24px;
  height: 24px;
  border-radius: 6px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  font-weight: 700;
  color: #fff;
  z-index: 2;
}
.rank-1 { background: #f56c6c; }
.rank-2 { background: #e6a23c; }
.rank-3 { background: #409eff; }
.rank-badge:not(.rank-1):not(.rank-2):not(.rank-3) { background: rgba(0,0,0,0.5); }

.card-cover {
  position: relative;
  width: 100%;
  padding-top: 100%;
  overflow: hidden;
}
.cover-img { position: absolute; inset: 0; }
.cover-img :deep(img) { width: 100%; height: 100%; object-fit: cover; }
.cover-fb {
  position: absolute; inset: 0;
  display: flex; align-items: center; justify-content: center;
  background: #e8e8e8; font-size: 36px; color: #ccc;
}
.cover-overlay {
  position: absolute; inset: 0;
  background: rgba(0,0,0,0);
  display: flex; align-items: center; justify-content: center;
  transition: background 0.25s;
}
.predict-card:hover .cover-overlay { background: rgba(0,0,0,0.35); }
.play-circle {
  width: 44px; height: 44px;
  border-radius: 50%;
  background: rgba(255,255,255,0.9);
  display: flex; align-items: center; justify-content: center;
  color: #0aa8c0;
  opacity: 0; transform: scale(0.8);
  transition: all 0.25s;
}
.predict-card:hover .play-circle { opacity: 1; transform: scale(1); }
.card-body { padding: 10px 12px; }
.card-title {
  font-size: 13px; font-weight: 500; color: #333;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.card-author { font-size: 12px; color: #999; margin-top: 2px; }
.card-score { margin-top: 6px; display: flex; align-items: center; gap: 6px; }
.card-score :deep(.el-progress) { flex: 1; }
.score-text { font-size: 11px; color: #0aa8c0; white-space: nowrap; }
.card-genres { display: flex; gap: 4px; margin-top: 6px; flex-wrap: wrap; }

/* 训练面板 */
.train-form {
  display: flex;
  flex-direction: column;
  gap: 14px;
}
.train-row {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}
.train-label {
  font-size: 13px;
  color: #666;
  white-space: nowrap;
}
.train-result {
  margin-top: 8px;
}

@media (max-width: 1400px) { .predict-grid { grid-template-columns: repeat(4, 1fr); } }
@media (max-width: 900px) { .predict-grid { grid-template-columns: repeat(3, 1fr); } }
</style>
