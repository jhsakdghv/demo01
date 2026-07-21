<template>
  <div class="cf-page">
    <div class="page-header">
      <h2>🤝 协同过滤推荐</h2>
      <p>基于用户行为相似度的协同过滤推荐算法（User-Based + Item-Based）</p>
    </div>

    <!-- 模型说明 -->
    <el-row :gutter="20" class="info-row">
      <el-col :span="8">
        <el-card shadow="hover" class="method-card">
          <div class="method-icon">👥</div>
          <div class="method-title">User-Based CF</div>
          <div class="method-desc">找到与你听歌品味最相似的用户，推荐他们喜欢但你还没听过的歌曲</div>
          <div class="method-formula">sim(u,v) = cos(听歌向量ᵤ, 听歌向量ᵥ)</div>
        </el-card>
      </el-col>
      <el-col :span="8">
        <el-card shadow="hover" class="method-card">
          <div class="method-icon">🎵</div>
          <div class="method-title">Item-Based CF</div>
          <div class="method-desc">分析歌曲间的共现关系，推荐与你常听歌曲相似的其他歌曲</div>
          <div class="method-formula">sim(i,j) = cos(用户向量ᵢ, 用户向量ⱼ)</div>
        </el-card>
      </el-col>
      <el-col :span="8">
        <el-card shadow="hover" class="method-card">
          <div class="method-icon">⚡</div>
          <div class="method-title">混合策略</div>
          <div class="method-desc">User-CF 和 Item-CF 各占 50% 权重，取长补短、提升推荐精度</div>
          <div class="method-formula">score = 0.5×UserCF + 0.5×ItemCF</div>
        </el-card>
      </el-col>
    </el-row>

    <!-- CF 数据统计 -->
    <el-card shadow="hover" class="section-card" v-if="cfStats">
      <template #header>
        <div class="card-title-row">
          <span>📊 协同过滤引擎状态</span>
          <el-tag size="small" :type="cfStats.fitted ? 'success' : 'warning'">
            {{ cfStats.fitted ? '已就绪' : '初始化中' }}
          </el-tag>
        </div>
      </template>
      <div class="stats-mini">
        <div class="stat-mini-item">
          <span class="smi-value">{{ cfStats.total_users }}</span>
          <span class="smi-label">用户矩阵</span>
        </div>
        <div class="stat-mini-item">
          <span class="smi-value">{{ cfStats.total_songs }}</span>
          <span class="smi-label">歌曲矩阵</span>
        </div>
        <div class="stat-mini-item">
          <span class="smi-value">{{ cfStats.cached_user_sims }}</span>
          <span class="smi-label">用户相似度缓存</span>
        </div>
        <div class="stat-mini-item">
          <span class="smi-value">{{ cfStats.cached_item_sims }}</span>
          <span class="smi-label">歌曲相似度缓存</span>
        </div>
      </div>
    </el-card>

    <!-- 方法选择 & 推荐结果 -->
    <el-card shadow="hover" class="section-card">
      <template #header>
        <div class="card-title-row">
          <span>🎯 协同过滤推荐结果</span>
          <div class="card-actions">
            <el-radio-group v-model="cfMethod" size="small" @change="loadRecommendations">
              <el-radio-button value="hybrid">混合推荐</el-radio-button>
              <el-radio-button value="user">User-CF</el-radio-button>
              <el-radio-button value="item">Item-CF</el-radio-button>
            </el-radio-group>
            <el-button size="small" type="primary" :loading="loading" @click="loadRecommendations">
              <el-icon><Refresh /></el-icon> 刷新
            </el-button>
          </div>
        </div>
      </template>

      <div v-if="recommendations.length" class="song-grid">
        <div
          v-for="(song, idx) in recommendations"
          :key="song.id"
          class="song-card"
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
                :color="song.method?.includes('user') ? '#409eff' : '#67c23a'"
              />
              <span class="score-text">{{ ((song.score || 0) * 100).toFixed(1) }}%</span>
            </div>
            <div class="card-method">
              <el-tag size="small" :type="song.method?.includes('user') ? 'primary' : 'success'" effect="plain">
                {{ song.method === 'user_cf' ? 'User-CF' : song.method === 'item_cf' ? 'Item-CF' : 'Hybrid' }}
              </el-tag>
            </div>
          </div>
        </div>
      </div>
      <el-empty v-else v-loading="loading" description="加载推荐结果中..." />
    </el-card>

    <!-- 相似用户 -->
    <el-card shadow="hover" class="section-card" v-if="similarUsers.length">
      <template #header>
        <div class="card-title-row">
          <span>👥 与你品味相似的用户</span>
          <el-tag size="small" type="info">User-Based CF</el-tag>
        </div>
      </template>
      <div class="similar-users-grid">
        <div v-for="u in similarUsers" :key="u.user_id" class="sim-user-card">
          <div class="sim-avatar">{{ (u.nickname || u.username).charAt(0) }}</div>
          <div class="sim-info">
            <div class="sim-name">{{ u.nickname || u.username }}</div>
            <div class="sim-detail">
              相似度: {{ (u.similarity * 100).toFixed(1) }}%
              <span class="sim-sep">|</span>
              共同歌曲: {{ u.common_songs }}
            </div>
          </div>
          <el-progress
            :percentage="Math.round(u.similarity * 100)"
            :stroke-width="6"
            :show-text="false"
            color="#0aa8c0"
            style="width: 100px"
          />
        </div>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { Refresh, VideoPlay } from '@element-plus/icons-vue'
import request, { parseDuration } from '@/utils/request.js'
import { usePlayerStore } from '@/stores/player.js'

const player = usePlayerStore()
const loading = ref(false)
const cfMethod = ref('hybrid')
const cfStats = ref(null)
const recommendations = ref([])
const similarUsers = ref([])

const loadCFStats = async () => {
  try {
    const res = await request.get('/user/collaborative/settings/')
    if (res.code === 200) cfStats.value = res.data
  } catch {}
}

const loadRecommendations = async () => {
  loading.value = true
  try {
    const res = await request.get('/user/collaborative/', {
      params: { limit: 12, method: cfMethod.value }
    })
    if (res.code === 200) {
      recommendations.value = res.data.recommendations
      similarUsers.value = res.data.similar_users || []
    }
  } catch {}
  finally { loading.value = false }
}

const playSong = (song) => {
  player.setPlaylistAndPlay(recommendations.value, song)
  request.post('/user/history/add/', {
    song_id: song.id, song_name: song.title, artist: song.author, duration: parseDuration(song)
  }).catch(() => {})
}

onMounted(() => {
  loadCFStats()
  loadRecommendations()
})
</script>

<style scoped>
.cf-page { max-width: 1400px; margin: 0 auto; }
.page-header { margin-bottom: 20px; }
.page-header h2 { margin: 0; font-size: 22px; font-weight: 600; color: #222; }
.page-header p { margin: 6px 0 0; font-size: 13px; color: #999; }

.info-row { margin-bottom: 20px; }
.method-card { text-align: center; padding: 8px; }
.method-icon { font-size: 40px; margin-bottom: 10px; }
.method-title { font-size: 16px; font-weight: 600; color: #333; margin-bottom: 8px; }
.method-desc { font-size: 12px; color: #999; line-height: 1.6; min-height: 40px; }
.method-formula {
  margin-top: 10px; padding: 6px 12px; border-radius: 6px;
  font-size: 11px; color: #0aa8c0; background: rgba(10,168,192,0.06);
  font-family: monospace;
}

.section-card { margin-bottom: 20px; }
.card-title-row { display: flex; justify-content: space-between; align-items: center; font-size: 15px; font-weight: 600; color: #333; }
.card-actions { display: flex; gap: 10px; align-items: center; }

.stats-mini { display: flex; gap: 32px; }
.stat-mini-item { display: flex; flex-direction: column; }
.smi-value { font-size: 22px; font-weight: 700; color: #0aa8c0; }
.smi-label { font-size: 12px; color: #999; margin-top: 2px; }

/* 歌曲网格 */
.song-grid { display: grid; grid-template-columns: repeat(6, 1fr); gap: 16px; }
.song-card {
  position: relative; background: #fff; border-radius: 8px; overflow: hidden;
  cursor: pointer; transition: transform 0.2s, box-shadow 0.2s; border: 1px solid #f0f0f0;
}
.song-card:hover { transform: translateY(-4px); box-shadow: 0 8px 24px rgba(0,0,0,0.1); }
.rank-badge {
  position: absolute; top: 8px; left: 8px; width: 24px; height: 24px;
  border-radius: 6px; display: flex; align-items: center; justify-content: center;
  font-size: 12px; font-weight: 700; color: #fff; z-index: 2;
}
.rank-1 { background: #f56c6c; }
.rank-2 { background: #e6a23c; }
.rank-3 { background: #409eff; }
.rank-badge:not(.rank-1):not(.rank-2):not(.rank-3) { background: rgba(0,0,0,0.5); }

.card-cover { position: relative; width: 100%; padding-top: 100%; overflow: hidden; }
.cover-img { position: absolute; inset: 0; }
.cover-img :deep(img) { width: 100%; height: 100%; object-fit: cover; }
.cover-fb { position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; background: #e8e8e8; font-size: 36px; color: #ccc; }
.cover-overlay { position: absolute; inset: 0; background: rgba(0,0,0,0); display: flex; align-items: center; justify-content: center; transition: background 0.25s; }
.song-card:hover .cover-overlay { background: rgba(0,0,0,0.35); }
.play-circle { width: 44px; height: 44px; border-radius: 50%; background: rgba(255,255,255,0.9); display: flex; align-items: center; justify-content: center; color: #0aa8c0; opacity: 0; transform: scale(0.8); transition: all 0.25s; }
.song-card:hover .play-circle { opacity: 1; transform: scale(1); }
.card-body { padding: 10px 12px; }
.card-title { font-size: 13px; font-weight: 500; color: #333; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.card-author { font-size: 12px; color: #999; margin-top: 2px; }
.card-score { margin-top: 6px; display: flex; align-items: center; gap: 6px; }
.card-score :deep(.el-progress) { flex: 1; }
.score-text { font-size: 11px; color: #0aa8c0; white-space: nowrap; }
.card-method { margin-top: 4px; }

/* 相似用户 */
.similar-users-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; }
.sim-user-card {
  display: flex; align-items: center; gap: 10px;
  padding: 12px; border-radius: 8px; background: #fafafa; border: 1px solid #f0f0f0;
}
.sim-avatar {
  width: 36px; height: 36px; border-radius: 50%;
  background: #0aa8c0; color: #fff; display: flex;
  align-items: center; justify-content: center; font-size: 15px; font-weight: 600; flex-shrink: 0;
}
.sim-info { flex: 1; min-width: 0; }
.sim-name { font-size: 13px; font-weight: 500; color: #333; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.sim-detail { font-size: 11px; color: #999; margin-top: 2px; }
.sim-sep { margin: 0 6px; color: #ddd; }

@media (max-width: 1400px) { .song-grid { grid-template-columns: repeat(4, 1fr); } .similar-users-grid { grid-template-columns: repeat(2, 1fr); } }
@media (max-width: 900px) { .song-grid { grid-template-columns: repeat(3, 1fr); } .similar-users-grid { grid-template-columns: 1fr; } }
</style>
