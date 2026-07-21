<template>
  <div class="recommend-page">
    <div class="page-header">
      <h2>🎯 个性推荐</h2>
      <p>混合推荐模型：协同过滤 (40%) + LSTM/GRU 深度学习 (35%) + 内容推荐 (25%)</p>
    </div>

    <!-- 推荐模型信息 -->
    <div class="model-bar" v-if="modelInfo">
      <div class="model-bar-item">
        <span class="mb-label">模型</span>
        <el-tag type="success" size="small">{{ modelInfo.name }}</el-tag>
      </div>
      <div class="model-bar-item">
        <span class="mb-label">权重</span>
        <span class="mb-weight cf">CF {{ (modelInfo.weights.cf * 100).toFixed(0) }}%</span>
        <span class="mb-weight dl">DL {{ (modelInfo.weights.dl * 100).toFixed(0) }}%</span>
        <span class="mb-weight ct">内容 {{ (modelInfo.weights.content * 100).toFixed(0) }}%</span>
      </div>
      <div class="model-bar-item">
        <span class="mb-label">来源分布</span>
        <span class="mb-stat">CF: {{ reasonStats.cf_count }}首</span>
        <span class="mb-stat">DL: {{ reasonStats.dl_count }}首</span>
        <span class="mb-stat">内容: {{ reasonStats.content_count }}首</span>
      </div>
    </div>

    <!-- 推荐结果 -->
    <div v-if="songs.length" class="recommendations-layout">
      <!-- 重点推荐（第1首） -->
      <div class="hero-recommend" v-if="songs[0]" @click="playSong(songs[0])">
        <div class="hero-cover">
          <el-image :src="songs[0].picurl" fit="cover" class="hero-img">
            <template #error><div class="hero-fb">🎵</div></template>
          </el-image>
          <div class="hero-overlay">
            <div class="hero-play">
              <el-icon :size="40"><VideoPlay /></el-icon>
              <span>立即播放</span>
            </div>
          </div>
          <div class="hero-badge">🏆 首推</div>
        </div>
        <div class="hero-info">
          <div class="hero-score">
            <el-progress type="dashboard" :percentage="Math.round((songs[0].hybrid_score || 0) * 100)" :color="customColors" :stroke-width="8">
              <template #default="{ percentage }">
                <span class="hero-percent">{{ percentage }}%</span>
              </template>
            </el-progress>
          </div>
          <h3 class="hero-title">{{ songs[0].title }}</h3>
          <p class="hero-author">{{ songs[0].author }}</p>
          <p class="hero-reason">{{ songs[0].reason }}</p>
          <div class="hero-sources">
            <el-tag v-if="songs[0].sources?.cf" size="small" type="primary" effect="plain">
              CF {{ (songs[0].sources.cf * 100).toFixed(0) }}%
            </el-tag>
            <el-tag v-if="songs[0].sources?.dl" size="small" type="success" effect="plain">
              DL {{ (songs[0].sources.dl * 100).toFixed(0) }}%
            </el-tag>
            <el-tag v-if="songs[0].sources?.content" size="small" type="warning" effect="plain">
              内容 {{ (songs[0].sources.content * 100).toFixed(0) }}%
            </el-tag>
          </div>
          <div class="hero-genres" v-if="songs[0].genres?.length">
            <span v-for="g in songs[0].genres.slice(0,5)" :key="g" class="genre-tag">{{ g }}</span>
          </div>
        </div>
      </div>

      <!-- 剩余推荐网格 -->
      <div class="song-grid">
        <div
          v-for="(song, idx) in songs.slice(1)"
          :key="song.id"
          class="song-card"
          @click="playSong(song)"
        >
          <div class="rank-badge" :class="'rank-' + (idx + 2)">
            {{ idx + 2 }}
          </div>
          <div class="card-cover">
            <el-image :src="song.picurl" fit="cover" class="cover-img">
              <template #error><div class="cover-fb">🎵</div></template>
            </el-image>
            <div class="cover-overlay">
              <div class="play-circle">
                <el-icon :size="26"><VideoPlay /></el-icon>
              </div>
            </div>
            <div class="like-btn" @click.stop="likeSong(song)">
              <el-icon :size="16"><StarFilled v-if="likedIds.has(song.id)" /><Star v-else /></el-icon>
            </div>
          </div>
          <div class="card-body">
            <div class="card-title">{{ song.title }}</div>
            <div class="card-author">{{ song.author }}</div>
            <div class="card-reason">{{ song.reason?.slice(0, 30) || '' }}</div>
            <div class="card-score-bar">
              <el-progress
                :percentage="Math.round((song.hybrid_score || 0) * 100)"
                :stroke-width="5"
                :show-text="false"
                :color="getScoreColor(song.hybrid_score || 0)"
              />
              <span class="score-text">{{ ((song.hybrid_score || 0) * 100).toFixed(0) }}%</span>
            </div>
            <div class="card-sources">
              <span v-if="song.sources?.cf" class="source-dot cf-dot" title="协同过滤"></span>
              <span v-if="song.sources?.dl" class="source-dot dl-dot" title="深度学习"></span>
              <span v-if="song.sources?.content" class="source-dot ct-dot" title="内容推荐"></span>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 与你品味相似的用户 -->
    <el-card shadow="hover" class="section-card" v-if="similarUsers.length">
      <template #header>
        <div class="card-title-row">
          <span>👥 与你品味相似的用户</span>
          <el-tag size="small" type="info">协同过滤发现</el-tag>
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
              共同歌曲: {{ u.common_songs }}首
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

    <el-empty v-else v-loading="loading" description="多听一些歌曲，系统就能为你精准推荐啦！" />
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Star, StarFilled, VideoPlay } from '@element-plus/icons-vue'
import request, { parseDuration } from '@/utils/request.js'
import { usePlayerStore } from '@/stores/player.js'

const player = usePlayerStore()
const loading = ref(false)
const songs = ref([])
const modelInfo = ref(null)
const reasonStats = ref({ cf_count: 0, dl_count: 0, content_count: 0 })
const similarUsers = ref([])
const likedIds = ref(new Set())

const customColors = [
  { color: '#f56c6c', percentage: 20 },
  { color: '#e6a23c', percentage: 40 },
  { color: '#0aa8c0', percentage: 60 },
  { color: '#67c23a', percentage: 80 },
  { color: '#409eff', percentage: 100 },
]

const getScoreColor = (score) => {
  if (score >= 0.7) return '#67c23a'
  if (score >= 0.4) return '#0aa8c0'
  if (score >= 0.2) return '#e6a23c'
  return '#f56c6c'
}

const loadRecommend = async () => {
  loading.value = true
  try {
    const res = await request.get('/user/recommend/hybrid/', { params: { limit: 13 } })
    if (res.code === 200) {
      songs.value = res.data.recommendations
      modelInfo.value = res.data.model_info
      reasonStats.value = res.data.reason_stats || { cf_count: 0, dl_count: 0, content_count: 0 }
    }
  } catch {
    // 回退到旧版推荐
    try {
      const res = await request.get('/user/recommend/', { params: { limit: 13 } })
      if (res.code === 200) {
        songs.value = (res.data.recommendations || []).map(s => ({
          ...s,
          hybrid_score: 0.5,
          reason: '基于你的听歌偏好',
          sources: { content: 0.5 }
        }))
      }
    } catch {}
  }
  finally { loading.value = false }
}

const loadLikes = async () => {
  try {
    const res = await request.get('/user/likes/', { params: { page_size: 9999 } })
    if (res.code === 200) {
      likedIds.value = new Set(res.data.list.map(l => l.song))
    }
  } catch {}
}

const playSong = (song) => {
  player.setPlaylistAndPlay(songs.value, song)
  request.post('/user/history/add/', {
    song_id: song.id, song_name: song.title, artist: song.author, duration: parseDuration(song)
  }).catch(() => {})
}

const likeSong = async (song) => {
  try {
    const res = await request.post(`/user/songs/${song.id}/like/`)
    if (res.data.liked) { likedIds.value.add(song.id); ElMessage.success('已喜欢') }
    else { likedIds.value.delete(song.id); ElMessage.success('已取消喜欢') }
  } catch { ElMessage.error('操作失败') }
}

const loadSimilarUsers = async () => {
  try {
    const res = await request.get('/user/collaborative/', { params: { limit: 1, method: 'hybrid' } })
    if (res.code === 200 && res.data.similar_users) {
      similarUsers.value = res.data.similar_users.slice(0, 8)
    }
  } catch {}
}

onMounted(() => { loadRecommend(); loadLikes(); loadSimilarUsers() })
</script>

<style scoped>
.recommend-page { max-width: 1200px; margin: 0 auto; }
.page-header { margin-bottom: 16px; }
.page-header h2 { margin: 0; font-size: 22px; font-weight: 600; color: #222; }
.page-header p { margin: 6px 0 0; font-size: 13px; color: #999; }

/* 模型信息栏 */
.model-bar {
  display: flex; flex-wrap: wrap; gap: 20px; align-items: center;
  padding: 12px 18px; background: #fff; border-radius: 8px;
  margin-bottom: 20px; font-size: 13px;
}
.mb-label { color: #999; margin-right: 6px; font-size: 12px; }
.mb-weight {
  padding: 2px 8px; border-radius: 10px; font-size: 11px; font-weight: 600; margin-right: 6px;
  color: #fff;
}
.mb-weight.cf { background: #409eff; }
.mb-weight.dl { background: #67c23a; }
.mb-weight.ct { background: #e6a23c; }
.mb-stat { font-size: 12px; color: #666; margin-right: 10px; }

/* 重点推荐 */
.hero-recommend {
  display: flex; gap: 24px;
  background: linear-gradient(135deg, #0aa8c0, #056674);
  border-radius: 14px; overflow: hidden; cursor: pointer;
  margin-bottom: 24px; padding: 0; min-height: 260px;
  transition: transform 0.2s, box-shadow 0.2s;
}
.hero-recommend:hover { transform: translateY(-2px); box-shadow: 0 10px 30px rgba(10,168,192,0.3); }
.hero-cover {
  position: relative; width: 260px; flex-shrink: 0; overflow: hidden;
}
.hero-img { width: 100%; height: 100%; }
.hero-img :deep(img) { width: 100%; height: 100%; object-fit: cover; }
.hero-fb {
  width: 100%; height: 100%; display: flex; align-items: center; justify-content: center;
  background: rgba(0,0,0,0.2); font-size: 64px;
}
.hero-overlay {
  position: absolute; inset: 0;
  background: rgba(0,0,0,0); display: flex; align-items: center; justify-content: center;
  transition: background 0.3s;
}
.hero-recommend:hover .hero-overlay { background: rgba(0,0,0,0.4); }
.hero-play {
  display: flex; flex-direction: column; align-items: center; gap: 6px;
  color: #fff; opacity: 0; transform: scale(0.8); transition: all 0.3s;
}
.hero-recommend:hover .hero-play { opacity: 1; transform: scale(1); }
.hero-badge {
  position: absolute; top: 12px; left: 12px;
  padding: 4px 12px; border-radius: 14px; background: rgba(255,255,255,0.95);
  font-size: 13px; font-weight: 700; color: #0aa8c0;
}
.hero-info {
  flex: 1; padding: 24px 20px 24px 0; display: flex; flex-direction: column;
  color: #fff; justify-content: center;
}
.hero-score { margin-bottom: 10px; }
.hero-score :deep(.el-progress) { width: 80px; height: 80px; }
.hero-percent { font-size: 18px; font-weight: 700; color: #fff; }
.hero-title { margin: 0; font-size: 22px; font-weight: 700; }
.hero-author { margin: 6px 0 8px; font-size: 14px; opacity: 0.85; }
.hero-reason { margin: 4px 0 10px; font-size: 12px; opacity: 0.7; }
.hero-sources { display: flex; gap: 6px; margin-bottom: 8px; }
.hero-genres { display: flex; flex-wrap: wrap; gap: 4px; }
.hero-genres .genre-tag {
  font-size: 10px; padding: 2px 8px; border-radius: 8px;
  background: rgba(255,255,255,0.2); color: #fff;
}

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
.rank-2 { background: #f56c6c; }
.rank-3 { background: #e6a23c; }
.rank-4 { background: #409eff; }
.rank-badge:not(.rank-2):not(.rank-3):not(.rank-4) { background: rgba(0,0,0,0.5); }

.card-cover { position: relative; width: 100%; padding-top: 100%; overflow: hidden; }
.cover-img { position: absolute; inset: 0; }
.cover-img :deep(img) { width: 100%; height: 100%; object-fit: cover; }
.cover-fb { position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; background: #e8e8e8; font-size: 36px; color: #ccc; }
.cover-overlay { position: absolute; inset: 0; background: rgba(0,0,0,0); display: flex; align-items: center; justify-content: center; transition: background 0.25s; }
.song-card:hover .cover-overlay { background: rgba(0,0,0,0.35); }
.play-circle { width: 44px; height: 44px; border-radius: 50%; background: rgba(255,255,255,0.9); display: flex; align-items: center; justify-content: center; color: #0aa8c0; opacity: 0; transform: scale(0.8); transition: all 0.25s; }
.song-card:hover .play-circle { opacity: 1; transform: scale(1); }
.like-btn { position: absolute; top: 8px; right: 8px; color: #0aa8c0; opacity: 0; transition: opacity 0.2s; }
.song-card:hover .like-btn { opacity: 1; }
.card-body { padding: 10px 12px; }
.card-title { font-size: 13px; font-weight: 500; color: #333; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.card-author { font-size: 12px; color: #999; margin-top: 2px; }
.card-reason { font-size: 10px; color: #bbb; margin-top: 3px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.card-score-bar { margin-top: 6px; display: flex; align-items: center; gap: 6px; }
.card-score-bar :deep(.el-progress) { flex: 1; }
.score-text { font-size: 11px; color: #0aa8c0; font-weight: 600; white-space: nowrap; }
.card-sources { display: flex; gap: 4px; margin-top: 4px; }
.source-dot { width: 8px; height: 8px; border-radius: 50%; }
.cf-dot { background: #409eff; }
.dl-dot { background: #67c23a; }
.ct-dot { background: #e6a23c; }

/* 相似用户 */
.section-card { margin-top: 24px; }
.card-title-row { display: flex; justify-content: space-between; align-items: center; font-size: 15px; font-weight: 600; color: #333; }
.similar-users-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; }
.sim-user-card {
  display: flex; align-items: center; gap: 10px;
  padding: 12px; border-radius: 8px; background: #fafafa; border: 1px solid #f0f0f0;
}
.sim-avatar {
  width: 36px; height: 36px; border-radius: 50%;
  background: linear-gradient(135deg, #0aa8c0, #0891a6); color: #fff;
  display: flex; align-items: center; justify-content: center;
  font-size: 15px; font-weight: 600; flex-shrink: 0;
}
.sim-info { flex: 1; min-width: 0; }
.sim-name { font-size: 13px; font-weight: 500; color: #333; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.sim-detail { font-size: 11px; color: #999; margin-top: 2px; }
.sim-sep { margin: 0 6px; color: #ddd; }

@media (max-width: 1400px) { .song-grid { grid-template-columns: repeat(4, 1fr); } .similar-users-grid { grid-template-columns: repeat(2, 1fr); } }
@media (max-width: 900px) { .song-grid { grid-template-columns: repeat(3, 1fr); } .similar-users-grid { grid-template-columns: 1fr; } }
@media (max-width: 768px) {
  .hero-recommend { flex-direction: column; }
  .hero-cover { width: 100%; height: 200px; }
  .hero-info { padding: 16px; }
}
</style>
