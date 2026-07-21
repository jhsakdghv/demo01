<template>
  <div class="dashboard">
    <!-- ===== Banner ===== -->
    <div class="banner">
      <div class="banner-bg" />
      <div class="banner-content">
        <h1>发现音乐</h1>
        <p>探索你的音乐世界，发现更多好歌</p>
      </div>
    </div>

    <!-- ===== 为你推荐（LSTM/GRU 预测） ===== -->
    <div class="section" v-if="recommendedSongs.length">
      <div class="section-header">
        <h2>🤖 为你推荐</h2>
        <span class="section-badge">LSTM/GRU 深度学习预测</span>
      </div>
      <div class="song-grid">
        <div
          v-for="song in recommendedSongs"
          :key="song.id"
          class="song-card"
          @click="playSong(song, recommendedSongs)"
        >
          <div class="card-cover">
            <el-image :src="song.picurl" fit="cover" class="cover-img">
              <template #error><div class="cover-fb">🎵</div></template>
            </el-image>
            <div class="cover-overlay">
              <div class="play-circle">
                <el-icon :size="28"><VideoPlay /></el-icon>
              </div>
            </div>
            <div class="card-like" @click.stop="toggleLike(song)">
              <el-icon :size="16" :color="isLiked(song.id) ? '#0aa8c0' : '#fff'">
                <StarFilled v-if="isLiked(song.id)" /><Star v-else />
              </el-icon>
            </div>
            <div class="recommend-badge">
              {{ (song.score * 100).toFixed(0) }}% 匹配
            </div>
          </div>
          <div class="card-body">
            <div class="card-title">{{ song.title }}</div>
            <div class="card-author">{{ song.author }}</div>
          </div>
        </div>
      </div>
    </div>

    <!-- ===== 曲风导航 ===== -->
    <div class="genre-bar">
      <div
        :class="['genre-pill', { active: activeGenre === '' }]"
        @click="filterByGenre('')"
      >全部</div>
      <div
        v-for="g in topGenres"
        :key="g.name"
        :class="['genre-pill', { active: activeGenre === g.name }]"
        @click="filterByGenre(g.name)"
      >
        {{ g.name }}
      </div>
      <div v-if="moreGenres.length" class="genre-pill more" @click="showGenreDialog = true">
        ···
      </div>
    </div>

    <!-- ===== 热门推荐 ===== -->
    <div class="section">
      <div class="section-header">
        <h2>热门推荐</h2>
      </div>
      <div v-if="hotSongs.length" class="song-grid">
        <div
          v-for="song in hotSongs"
          :key="song.id"
          class="song-card"
          @click="playSong(song, [...hotSongs, ...recommendedSongs])"
        >
          <div class="card-cover">
            <el-image :src="song.picurl" fit="cover" class="cover-img">
              <template #error><div class="cover-fb">🎵</div></template>
            </el-image>
            <div class="cover-overlay">
              <div class="play-circle">
                <el-icon :size="28"><VideoPlay /></el-icon>
              </div>
            </div>
            <div class="card-like" @click.stop="toggleLike(song)">
              <el-icon :size="16" :color="isLiked(song.id) ? '#0aa8c0' : '#fff'">
                <StarFilled v-if="isLiked(song.id)" /><Star v-else />
              </el-icon>
            </div>
          </div>
          <div class="card-body">
            <div class="card-title">{{ song.title }}</div>
            <div class="card-author">{{ song.author }}</div>
          </div>
        </div>
      </div>
      <el-empty v-else description="暂无歌曲" />
    </div>

    <!-- ===== 推荐歌曲 ===== -->
    <div class="section">
      <div class="section-header">
        <h2>🔥 推荐歌曲</h2>
        <span class="section-more" @click="viewAllSongs">查看全部 →</span>
      </div>
      <div class="song-table-wrap">
        <div class="song-table-header">
          <span class="col-num">#</span>
          <span class="col-info">歌曲</span>
          <span class="col-genre">曲风</span>
          <span class="col-hits">播放量</span>
          <span class="col-action">操作</span>
        </div>
        <div
          v-for="(song, idx) in newSongs"
          :key="song.id"
          :class="['song-row', { even: idx % 2 === 0 }]"
        >
          <span class="col-num">{{ idx + 1 }}</span>
          <span class="col-info song-row-info">
            <el-image :src="song.picurl" fit="cover" class="row-cover">
              <template #error><div class="row-cover-fb">🎵</div></template>
            </el-image>
            <div>
              <div class="row-title">{{ song.title }}</div>
              <div class="row-author">{{ song.author }}</div>
            </div>
          </span>
          <span class="col-genre">
            <span v-for="g in (song.genres || []).slice(0,2)" :key="g" class="genre-tag">{{ g }}</span>
          </span>
          <span class="col-hits">{{ formatHits(song.hits) }}</span>
          <span class="col-action">
            <el-button size="small" round type="primary" @click.stop="playSong(song, [...hotSongs, ...newSongs])">
              <el-icon :size="14"><VideoPlay /></el-icon> 播放
            </el-button>
            <el-button size="small" round :type="isLiked(song.id) ? 'warning' : 'default'" @click.stop="toggleLike(song)" style="margin-left:6px">
              <el-icon :size="14"><StarFilled v-if="isLiked(song.id)" /><Star v-else /></el-icon>
            </el-button>
          </span>
        </div>
      </div>
    </div>

    <!-- ===== 全部歌曲对话框 ===== -->
    <el-dialog v-model="allSongsVisible" title="全部歌曲" width="80%" top="3vh" destroy-on-close>
      <div class="dialog-search">
        <el-input v-model="allSongsSearch" placeholder="搜索歌曲名或歌手..." clearable @keyup.enter="loadAllSongs" style="flex:1">
          <template #prefix><el-icon><Search /></el-icon></template>
        </el-input>
        <el-select v-model="allSongsGenre" placeholder="曲风筛选" clearable @change="loadAllSongs" style="width:180px">
          <el-option v-for="g in allGenresList" :key="g.name" :label="`${g.name}`" :value="g.name" />
        </el-select>
      </div>

      <div class="song-table-wrap" style="margin-top:16px">
        <div class="song-table-header">
          <span class="col-num">#</span>
          <span class="col-info">歌曲</span>
          <span class="col-genre">曲风</span>
          <span class="col-hits">播放量</span>
          <span class="col-action">操作</span>
        </div>
        <div v-loading="allSongsLoading">
          <div
            v-for="(song, idx) in allSongsList"
            :key="song.id"
            :class="['song-row', { even: idx % 2 === 0 }]"
          >
            <span class="col-num">{{ (allSongsPage - 1) * allSongsPageSize + idx + 1 }}</span>
            <span class="col-info song-row-info">
              <el-image :src="song.picurl" fit="cover" class="row-cover">
                <template #error><div class="row-cover-fb">🎵</div></template>
              </el-image>
              <div>
                <div class="row-title">{{ song.title }}</div>
                <div class="row-author">{{ song.author }}</div>
              </div>
            </span>
            <span class="col-genre">
              <span v-for="g in (song.genres || []).slice(0,3)" :key="g" class="genre-tag">{{ g }}</span>
            </span>
            <span class="col-hits">{{ formatHits(song.hits) }}</span>
            <span class="col-action">
              <el-button size="small" round type="primary" @click.stop="playSong(song, allSongsList)">
                <el-icon :size="14"><VideoPlay /></el-icon> 播放
              </el-button>
              <el-button size="small" round :type="isLiked(song.id) ? 'warning' : 'default'" @click.stop="toggleLike(song)" style="margin-left:6px">
                <el-icon :size="14"><StarFilled v-if="isLiked(song.id)" /><Star v-else /></el-icon>
              </el-button>
            </span>
          </div>
        </div>
      </div>

      <div class="dialog-pagination">
        <el-pagination
          v-model:current-page="allSongsPage"
          v-model:page-size="allSongsPageSize"
          :total="allSongsTotal"
          layout="total, sizes, prev, pager, next, jumper"
          :page-sizes="[10, 20, 50]"
          @current-change="loadAllSongs"
          @size-change="loadAllSongs"
        />
      </div>
    </el-dialog>

    <!-- 全部曲风对话框 -->
    <el-dialog v-model="showGenreDialog" title="全部曲风" width="520px">
      <div class="genre-dialog-list">
        <span
          v-for="g in allGenresList"
          :key="g.name"
          :class="['genre-pill', { active: activeGenre === g.name }]"
          @click="filterByGenre(g.name); showGenreDialog = false"
        >
          {{ g.name }}
        </span>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Search, VideoPlay, Star, StarFilled } from '@element-plus/icons-vue'
import request, { parseDuration } from '@/utils/request.js'
import { useUserStore } from '@/stores/user.js'
import { usePlayerStore } from '@/stores/player.js'

const userStore = useUserStore()
const player = usePlayerStore()
const hotSongs = ref([])
const newSongs = ref([])
const recommendedSongs = ref([])
const activeGenre = ref('')
const topGenres = ref([])
const allGenresList = ref([])
const moreGenres = ref([])
const showGenreDialog = ref(false)
const likedSongIds = ref(new Set())

// 全部歌曲
const allSongsVisible = ref(false)
const allSongsLoading = ref(false)
const allSongsList = ref([])
const allSongsPage = ref(1)
const allSongsPageSize = ref(20)
const allSongsTotal = ref(0)
const allSongsSearch = ref('')
const allSongsGenre = ref('')

// 加载曲风
const loadGenres = async () => {
  try {
    const res = await request.get('/user/songs/genres/')
    if (res.code === 200) {
      allGenresList.value = res.data.genres
      topGenres.value = res.data.genres.slice(0, 6)
      moreGenres.value = res.data.genres.slice(6)
    }
  } catch {}
}

// 加载歌曲
const loadSongs = async () => {
  try {
    const params = { page: 1, page_size: 15 }
    if (activeGenre.value) params.genre = activeGenre.value
    const res = await request.get('/user/songs/', { params })
    if (res.code === 200) {
      hotSongs.value = res.data.list.slice(0, 5)
      newSongs.value = res.data.list.slice(5, 15)
    }
  } catch {}
}

const filterByGenre = (genre) => {
  activeGenre.value = genre
  loadSongs()
}

// 加载混合推荐
const loadRecommended = async () => {
  try {
    const res = await request.get('/user/recommend/hybrid/', { params: { limit: 15 } })
    if (res.code === 200 && res.data.recommendations) {
      recommendedSongs.value = res.data.recommendations
    }
  } catch {
    // 回退到 DL 推荐
    try {
      const res = await request.get('/user/predict-next/', { params: { limit: 10 } })
      if (res.code === 200 && res.data.predictions) {
        recommendedSongs.value = res.data.predictions
      }
    } catch {}
  }
}

// 喜欢
const isLiked = (songId) => likedSongIds.value.has(songId)

const loadLikedSongs = async () => {
  if (!userStore.isLoggedIn) return
  try {
    const res = await request.get('/user/likes/', { params: { page_size: 9999 } })
    if (res.code === 200) {
      likedSongIds.value = new Set(res.data.list.map(l => l.song))
    }
  } catch {}
}

const toggleLike = async (song) => {
  if (!userStore.isLoggedIn) { ElMessage.warning('请先登录'); return }
  try {
    const res = await request.post(`/user/songs/${song.id}/like/`)
    if (res.data.liked) { likedSongIds.value.add(song.id); ElMessage.success('已喜欢') }
    else { likedSongIds.value.delete(song.id); ElMessage.success('已取消喜欢') }
  } catch { ElMessage.error('操作失败') }
}

// 播放
const playSong = (song, songList) => {
  if (songList && songList.length) {
    player.setPlaylistAndPlay(songList, song)
  } else {
    player.play(song)
  }
  request.post('/user/history/add/', {
    song_id: song.id, song_name: song.title, artist: song.author, duration: parseDuration(song)
  }).catch(() => {})
}

// 全部歌曲
const viewAllSongs = async () => {
  allSongsVisible.value = true
  allSongsPage.value = 1
  await loadAllSongs()
}

const loadAllSongs = async () => {
  allSongsLoading.value = true
  try {
    const params = { page: allSongsPage.value, page_size: allSongsPageSize.value }
    if (allSongsSearch.value) params.search = allSongsSearch.value
    if (allSongsGenre.value) params.genre = allSongsGenre.value
    const res = await request.get('/user/songs/', { params })
    if (res.code === 200) {
      allSongsList.value = res.data.list
      allSongsTotal.value = res.data.total
    }
  } finally { allSongsLoading.value = false }
}

const formatHits = (hits) => {
  if (hits >= 10000) return (hits / 10000).toFixed(1) + '万'
  return String(hits)
}

onMounted(() => {
  loadGenres()
  loadLikedSongs()
  loadSongs()
  loadRecommended()
})
</script>

<style scoped>
.dashboard { max-width: 1200px; margin: 0 auto; }

/* ===== Banner ===== */
.banner {
  position: relative;
  height: 180px;
  border-radius: 12px;
  overflow: hidden;
  margin-bottom: 20px;
}
.banner-bg {
  position: absolute; inset: 0;
  background: linear-gradient(135deg, #0aa8c0 0%, #0891a6 40%, #056674 100%);
}
.banner-content {
  position: relative; z-index: 1;
  padding: 36px 40px;
  color: #fff;
}
.banner-content h1 {
  margin: 0; font-size: 30px; font-weight: 700; letter-spacing: 2px;
}
.banner-content p {
  margin: 10px 0 0; font-size: 14px; opacity: 0.8;
}

/* ===== 曲风导航 ===== */
.genre-bar {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-bottom: 24px;
}
.genre-pill {
  padding: 6px 20px;
  border-radius: 20px;
  font-size: 13px;
  color: #666;
  background: #fff;
  cursor: pointer;
  transition: all 0.2s;
  border: 1px solid #e8e8e8;
  user-select: none;
}
.genre-pill:hover { color: #0aa8c0; border-color: #0aa8c0; }
.genre-pill.active {
  color: #fff;
  background: #0aa8c0;
  border-color: #0aa8c0;
}
.genre-pill.more {
  color: #999;
  border-style: dashed;
}

/* ===== 区块 ===== */
.section { margin-bottom: 28px; }
.section-header {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-bottom: 14px;
}
.section-header h2 { margin: 0; font-size: 20px; font-weight: 600; color: #222; }
.section-more { font-size: 13px; color: #999; cursor: pointer; }
.section-more:hover { color: #0aa8c0; }

/* ===== 歌曲网格卡片 ===== */
.song-grid {
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  gap: 16px;
}
.song-card {
  cursor: pointer;
  background: #fff;
  border-radius: 8px;
  overflow: hidden;
  transition: transform 0.2s, box-shadow 0.2s;
}
.song-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 8px 24px rgba(0,0,0,0.1);
}
.card-cover {
  position: relative;
  width: 100%;
  padding-top: 100%;
  overflow: hidden;
}
.cover-img {
  position: absolute; inset: 0;
}
.cover-img :deep(img) {
  width: 100%; height: 100%; object-fit: cover;
}
.cover-fb {
  position: absolute; inset: 0;
  display: flex; align-items: center; justify-content: center;
  background: #e8e8e8; font-size: 40px; color: #ccc;
}
.cover-overlay {
  position: absolute; inset: 0;
  background: rgba(0,0,0,0);
  display: flex;
  align-items: center;
  justify-content: center;
  transition: background 0.25s;
}
.song-card:hover .cover-overlay {
  background: rgba(0,0,0,0.35);
}
.play-circle {
  width: 48px; height: 48px;
  border-radius: 50%;
  background: rgba(255,255,255,0.9);
  display: flex;
  align-items: center;
  justify-content: center;
  color: #0aa8c0;
  opacity: 0;
  transform: scale(0.8);
  transition: all 0.25s;
}
.song-card:hover .play-circle {
  opacity: 1;
  transform: scale(1);
}
.card-like {
  position: absolute; top: 8px; right: 8px;
  opacity: 0; transition: opacity 0.2s;
  cursor: pointer;
}
.song-card:hover .card-like { opacity: 1; }
.card-body { padding: 10px 12px; }
.card-title {
  font-size: 13px; font-weight: 500; color: #333;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.card-author { font-size: 12px; color: #999; margin-top: 4px; }

/* ===== 歌曲列表 ===== */
.song-table-wrap {
  background: #fff;
  border-radius: 8px;
  overflow: hidden;
}
.song-table-header {
  display: flex;
  align-items: center;
  padding: 10px 16px;
  font-size: 12px;
  color: #999;
  background: #fafafa;
  border-bottom: 1px solid #f0f0f0;
}
.song-row {
  display: flex;
  align-items: center;
  padding: 8px 16px;
  font-size: 13px;
  cursor: pointer;
  transition: background 0.15s;
}
.song-row:hover { background: #f5f5f5; }
.song-row.even { background: #fafafa; }
.song-row.even:hover { background: #f0f0f0; }
.col-num { width: 40px; text-align: center; color: #bbb; flex-shrink: 0; }
.col-info { flex: 1; min-width: 0; }
.col-genre { width: 150px; flex-shrink: 0; }
.col-hits { width: 80px; text-align: right; color: #999; flex-shrink: 0; }
.col-action { width: 170px; text-align: right; flex-shrink: 0; }
.song-row-info {
  display: flex; align-items: center; gap: 10px;
}
.row-cover {
  width: 36px; height: 36px; border-radius: 4px; flex-shrink: 0;
}
.row-cover-fb {
  width: 36px; height: 36px;
  display: flex; align-items: center; justify-content: center;
  background: #f0f2f5; border-radius: 4px; font-size: 16px;
}
.row-title { font-weight: 500; color: #333; }
.row-author { font-size: 12px; color: #999; margin-top: 2px; }
.genre-tag {
  display: inline-block;
  padding: 1px 8px;
  border-radius: 10px;
  font-size: 11px;
  color: #0aa8c0;
  background: rgba(10,168,192,0.08);
  margin-right: 4px;
}

/* 推荐徽标 */
.recommend-badge {
  position: absolute;
  bottom: 8px;
  left: 8px;
  padding: 3px 8px;
  border-radius: 10px;
  font-size: 10px;
  font-weight: 600;
  color: #fff;
  background: linear-gradient(135deg, #0aa8c0, #0891a6);
  z-index: 2;
}
.section-badge {
  font-size: 12px;
  padding: 3px 12px;
  border-radius: 12px;
  color: #0aa8c0;
  background: rgba(10,168,192,0.08);
  border: 1px solid rgba(10,168,192,0.2);
}

/* ===== 对话框 ===== */
.dialog-search {
  display: flex; gap: 10px;
}
.dialog-pagination {
  margin-top: 20px; display: flex; justify-content: center;
}
.genre-dialog-list {
  display: flex; flex-wrap: wrap; gap: 10px;
}
</style>
