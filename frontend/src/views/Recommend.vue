<template>
  <div class="recommend-page">
    <el-card v-loading="loading">
      <template #header>
        <span class="card-title">🎯 个性推荐</span>
        <span class="card-subtitle">基于你的听歌历史和喜欢，为你推荐</span>
      </template>

      <!-- 推荐依据 -->
      <div v-if="basedOn.artists?.length" class="based-on">
        <span class="label">推荐依据：</span>
        <span>偏好的歌手：</span>
        <el-tag v-for="a in basedOn.artists.slice(0,5)" :key="a" size="small" type="warning" style="margin:0 4px">
          {{ a }}
        </el-tag>
        <span style="margin-left:12px">偏好的曲风：</span>
        <el-tag v-for="g in basedOn.genres?.slice(0,5)" :key="g.name" size="small" style="margin:0 4px">
          {{ g.name }}({{ g.count }})
        </el-tag>
      </div>

      <!-- 推荐歌曲网格 -->
      <div v-if="songs.length" class="song-grid">
        <div v-for="song in songs" :key="song.id" class="song-card" @click="playSong(song)">
          <el-image :src="song.picurl" fit="cover" class="cover">
            <template #error><div class="img-fallback">🎵</div></template>
          </el-image>
          <div class="info">
            <div class="title">{{ song.title }}</div>
            <div class="author">{{ song.author }}</div>
            <div class="genres">
              <el-tag v-for="g in song.genres.slice(0,3)" :key="g" size="small">{{ g }}</el-tag>
            </div>
          </div>
          <div class="actions">
            <el-button type="primary" size="small" circle @click.stop="likeSong(song)">
              <el-icon><Star /></el-icon>
            </el-button>
          </div>
        </div>
      </div>

      <el-empty v-else description="多听一些歌曲，系统就能为你推荐啦！" />
    </el-card>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import { Star } from '@element-plus/icons-vue'
import request from '@/utils/request.js'

const loading = ref(false)
const songs = ref([])
const basedOn = ref({ artists: [], genres: [] })

const loadRecommend = async () => {
  loading.value = true
  try {
    const res = await request.get('/user/recommend/', { params: { limit: 24 } })
    if (res.code === 200) {
      songs.value = res.data.recommendations
      basedOn.value = res.data.based_on
    }
  } finally {
    loading.value = false
  }
}

const playSong = (song) => {
  ElMessage.info(`正在播放: ${song.title} - ${song.author}`)
  request.post('/user/history/add/', {
    song_id: song.id,
    song_name: song.title,
    artist: song.author,
    duration: 0
  }).catch(() => {})
}

const likeSong = async (song) => {
  try {
    const res = await request.post(`/user/songs/${song.id}/like/`)
    ElMessage.success(res.data.liked ? '已喜欢' : '已取消喜欢')
  } catch {
    ElMessage.error('操作失败')
  }
}

loadRecommend()
</script>

<style scoped>
.card-title { font-size: 18px; font-weight: 600; }
.card-subtitle { font-size: 13px; color: #909399; margin-left: 12px; }
.based-on { padding: 12px 0; font-size: 13px; color: #606266; border-bottom: 1px solid #ebeef5; margin-bottom: 20px; }
.based-on .label { font-weight: 600; }
.song-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 16px; }
.song-card { border: 1px solid #ebeef5; border-radius: 8px; overflow: hidden; cursor: pointer; transition: transform .2s, box-shadow .2s; position: relative; }
.song-card:hover { transform: translateY(-4px); box-shadow: 0 8px 25px rgba(0,0,0,.1); }
.cover { width: 100%; height: 180px; }
.img-fallback { width:100%;height:100%;display:flex;align-items:center;justify-content:center;background:#f0f2f5;font-size:40px }
.info { padding: 10px; }
.title { font-size: 14px; font-weight: 500; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.author { font-size: 12px; color: #909399; margin: 4px 0; }
.genres { display: flex; gap: 4px; flex-wrap: wrap; margin-top: 6px; }
.actions { position: absolute; top: 8px; right: 8px; }
</style>
