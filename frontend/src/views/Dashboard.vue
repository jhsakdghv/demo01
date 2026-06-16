<template>
  <div class="dashboard">
    <!-- 曲风分类导航 -->
    <el-card class="genre-card">
      <div class="genre-nav">
        <el-button :type="activeGenre === '' ? 'primary' : 'default'" size="small" @click="filterByGenre('')">全部</el-button>
        <el-button
          v-for="g in topGenres"
          :key="g.name"
          :type="activeGenre === g.name ? 'primary' : 'default'"
          size="small"
          @click="filterByGenre(g.name)"
        >
          {{ g.name }} ({{ g.count }})
        </el-button>
        <el-button v-if="moreGenres.length" text type="primary" size="small" @click="showGenreDialog = true">
          ...更多
        </el-button>
      </div>
    </el-card>

    <!-- 猜你想听 -->
    <el-card class="section-card guess-card">
      <template #header>
        <div class="card-header">
          <span>🎯 猜你想听</span>
          <el-tag type="warning" size="small">AI 音乐预测</el-tag>
        </div>
      </template>
      <div class="guess-content">
        <div class="upload-area">
          <el-upload
            drag
            :auto-upload="false"
            :on-change="onFileChange"
            :limit="1"
            accept=".mp3,.wav,.flac,.m4a"
          >
            <el-icon :size="40"><UploadFilled /></el-icon>
            <div class="upload-text">拖拽音频文件到此处或点击上传</div>
            <div class="upload-hint">支持 .mp3 .wav .flac .m4a，最大 50MB</div>
          </el-upload>
          <el-button type="primary" :disabled="!selectedFile" :loading="predicting" @click="startPrediction" style="margin-top:12px;width:100%">
            {{ predicting ? '预测中...' : '开始预测' }}
          </el-button>
        </div>
        <div v-if="predictionResult" class="result-area">
          <div class="result-header">
            <span class="result-label">预测结果：</span>
            <el-tag type="warning" size="large">{{ predictionResult.genre }}</el-tag>
            <span class="confidence">置信度: {{ (predictionResult.confidence * 100).toFixed(1) }}%</span>
          </div>
          <el-progress :percentage="predictionResult.confidence * 100" :color="'#409EFF'" />
        </div>
      </div>
    </el-card>

    <!-- 热门推荐 -->
    <el-card class="section-card">
      <template #header>
        <div class="card-header">
          <span>🔥 热门推荐</span>
          <el-button text type="primary" @click="viewAllSongs">查看全部 →</el-button>
        </div>
      </template>
      <el-row :gutter="20">
        <el-col :span="6" v-for="song in hotSongs" :key="song.id">
          <el-card shadow="hover" class="song-card">
            <div @click="playSong(song)">
              <el-image :src="song.picurl" fit="cover" class="song-cover">
                <template #error><div class="img-fb">🎵</div></template>
              </el-image>
              <div class="song-info">
                <h4>{{ song.title }}</h4>
                <p>{{ song.author }}</p>
                <div class="genre-tags">
                  <el-tag v-for="g in (song.genres || []).slice(0,2)" :key="g" size="small">{{ g }}</el-tag>
                </div>
                <el-tag size="small" type="info">{{ formatHits(song.hits) }}次播放</el-tag>
              </div>
            </div>
            <div class="card-actions">
              <el-button size="small" type="primary" @click.stop="playSong(song)">播放</el-button>
              <el-button size="small" :type="isLiked(song.id) ? 'danger' : 'success'" @click.stop="toggleLike(song)">
                {{ isLiked(song.id) ? '已喜欢' : '喜欢' }}
              </el-button>
            </div>
          </el-card>
        </el-col>
      </el-row>
      <el-empty v-if="!hotSongs.length" description="暂无歌曲" />
    </el-card>

    <!-- 最新歌曲 -->
    <el-card class="section-card">
      <template #header>
        <div class="card-header">
          <span>🆕 最新歌曲</span>
          <el-button text type="primary" @click="viewAllSongs">查看全部 →</el-button>
        </div>
      </template>
      <el-table :data="newSongs" stripe>
        <el-table-column label="歌曲信息" min-width="300">
          <template #default="{ row }">
            <div class="table-song-info">
              <el-image :src="row.picurl" fit="cover" class="table-cover">
                <template #error><div class="img-sm">🎵</div></template>
              </el-image>
              <div>
                <div class="table-title">{{ row.title }}</div>
                <div class="table-author">{{ row.author }}</div>
              </div>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="曲风" width="200">
          <template #default="{ row }">
            <el-tag v-for="g in (row.genres || []).slice(0,2)" :key="g" size="small" style="margin-right:4px">{{ g }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="播放量" width="100">
          <template #default="{ row }">{{ formatHits(row.hits) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="160">
          <template #default="{ row }">
            <el-button size="small" type="primary" @click="playSong(row)">播放</el-button>
            <el-button size="small" :type="isLiked(row.id) ? 'danger' : 'success'" @click="toggleLike(row)">
              {{ isLiked(row.id) ? '已喜欢' : '喜欢' }}
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 全部歌曲对话框 -->
    <el-dialog v-model="allSongsVisible" title="全部歌曲" width="85%" top="5vh">
      <div style="display:flex;gap:10px;margin-bottom:20px">
        <el-input v-model="allSongsSearch" placeholder="搜索歌曲名或歌手..." clearable @keyup.enter="loadAllSongs" style="flex:1">
          <template #prefix><el-icon><Search /></el-icon></template>
        </el-input>
        <el-select v-model="allSongsGenre" placeholder="曲风筛选" clearable @change="loadAllSongs" style="width:180px">
          <el-option v-for="g in allGenresList" :key="g.name" :label="`${g.name} (${g.count})`" :value="g.name" />
        </el-select>
      </div>

      <el-table :data="allSongsList" v-loading="allSongsLoading" stripe max-height="500" empty-text="暂无歌曲数据">
        <el-table-column prop="id" label="ID" width="90" sortable />
        <el-table-column label="歌曲信息" min-width="280">
          <template #default="{ row }">
            <div class="table-song-info">
              <el-image :src="row.picurl" fit="cover" class="table-cover">
                <template #error><div class="img-sm">🎵</div></template>
              </el-image>
              <div>
                <div class="table-title">{{ row.title }}</div>
                <div class="table-author">{{ row.author }}</div>
              </div>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="曲风" width="220">
          <template #default="{ row }">
            <el-tag v-for="g in (row.genres || []).slice(0,4)" :key="g" size="small" style="margin-right:4px">{{ g }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="hits" label="播放量" width="100" sortable>
          <template #default="{ row }">{{ formatHits(row.hits) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="160" fixed="right">
          <template #default="{ row }">
            <el-button size="small" type="primary" @click="playSong(row)">播放</el-button>
            <el-button size="small" :type="isLiked(row.id) ? 'danger' : 'success'" @click="toggleLike(row)">
              {{ isLiked(row.id) ? '已喜欢' : '喜欢' }}
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <div style="margin-top:20px;display:flex;justify-content:center">
        <el-pagination
          v-model:current-page="allSongsPage"
          v-model:page-size="allSongsPageSize"
          :total="allSongsTotal"
          layout="total, sizes, prev, pager, next, jumper"
          :page-sizes="[10, 20, 50, 100]"
          @current-change="loadAllSongs"
          @size-change="loadAllSongs"
        />
      </div>
    </el-dialog>

    <!-- 全部曲风对话框 -->
    <el-dialog v-model="showGenreDialog" title="全部曲风" width="600px">
      <el-button
        v-for="g in allGenresList"
        :key="g.name"
        :type="activeGenre === g.name ? 'primary' : 'default'"
        style="margin:4px"
        @click="filterByGenre(g.name); showGenreDialog = false"
      >
        {{ g.name }} ({{ g.count }})
      </el-button>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Search, UploadFilled } from '@element-plus/icons-vue'
import request from '@/utils/request.js'
import { useUserStore } from '@/stores/user.js'

const userStore = useUserStore()
const hotSongs = ref([])
const newSongs = ref([])
const activeGenre = ref('')
const topGenres = ref([])
const allGenresList = ref([])
const moreGenres = ref([])
const showGenreDialog = ref(false)
const likedSongIds = ref(new Set())

// 猜你想听
const selectedFile = ref(null)
const predicting = ref(false)
const predictionResult = ref(null)

// 全部歌曲
const allSongsVisible = ref(false)
const allSongsLoading = ref(false)
const allSongsList = ref([])
const allSongsPage = ref(1)
const allSongsPageSize = ref(20)
const allSongsTotal = ref(0)
const allSongsSearch = ref('')
const allSongsGenre = ref('')

// 加载曲风列表
const loadGenres = async () => {
  try {
    const res = await request.get('/user/songs/genres/')
    if (res.code === 200) {
      allGenresList.value = res.data.genres
      topGenres.value = res.data.genres.slice(0, 8)
      moreGenres.value = res.data.genres.slice(8)
    }
  } catch {}
}

// 加载喜欢列表
const loadLikedSongs = async () => {
  if (!userStore.isLoggedIn) return
  try {
    const res = await request.get('/user/likes/', { params: { page_size: 9999 } })
    if (res.code === 200) {
      const ids = new Set(res.data.list.map(l => l.song))
      likedSongIds.value = ids
    }
  } catch {}
}

const isLiked = (songId) => likedSongIds.value.has(songId)

// 按曲风筛选
const filterByGenre = (genre) => {
  activeGenre.value = genre
  loadSongs()
}

// 加载歌曲
const loadSongs = async () => {
  try {
    const params = { page: 1, page_size: 8 }
    if (activeGenre.value) params.genre = activeGenre.value
    const res = await request.get('/user/songs/', { params })
    if (res.code === 200) {
      hotSongs.value = res.data.list.slice(0, 4)
      newSongs.value = res.data.list.slice(4, 8)
    }
  } catch {}
}

// 播放歌曲
const playSong = (song) => {
  ElMessage.success(`正在播放: ${song.title} - ${song.author}`)
  request.post('/user/history/add/', {
    song_id: song.id, song_name: song.title, artist: song.author, duration: 0
  }).catch(() => {})
}

// 喜欢/取消喜欢
const toggleLike = async (song) => {
  if (!userStore.isLoggedIn) { ElMessage.warning('请先登录'); return }
  try {
    const res = await request.post(`/user/songs/${song.id}/like/`)
    if (res.data.liked) {
      likedSongIds.value.add(song.id)
      ElMessage.success('已喜欢')
    } else {
      likedSongIds.value.delete(song.id)
      ElMessage.success('已取消喜欢')
    }
  } catch { ElMessage.error('操作失败') }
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

// 猜你想听
const onFileChange = (file) => { selectedFile.value = file.raw }

const startPrediction = async () => {
  if (!selectedFile.value) return
  predicting.value = true
  try {
    const formData = new FormData()
    formData.append('audio', selectedFile.value)
    const res = await request.post('/user/predict/', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
    if (res.code === 200) {
      predictionResult.value = res.data
    }
  } catch {
    // 预测API暂未实现时使用模拟结果
    const mockGenres = ['华语流行', '说唱', '独立流行', '欧美流行', 'R&B', 'K-Pop', '摇滚']
    predictionResult.value = {
      genre: mockGenres[Math.floor(Math.random() * mockGenres.length)],
      confidence: Math.random() * 0.4 + 0.6
    }
    ElMessage.info('预测演示（后端 API 待实现）')
  } finally { predicting.value = false }
}

const formatHits = (hits) => {
  if (hits >= 10000) return (hits / 10000).toFixed(1) + '万'
  return hits
}

onMounted(() => {
  loadGenres()
  loadLikedSongs()
  loadSongs()
})
</script>

<style scoped>
.dashboard { max-width: 1400px; margin: 0 auto; }
.genre-card { margin-bottom: 16px; }
.genre-nav { display: flex; flex-wrap: wrap; gap: 8px; }
.section-card { margin-bottom: 20px; }
.card-header { font-size: 18px; font-weight: bold; display: flex; justify-content: space-between; align-items: center; }
.guess-card { background: linear-gradient(135deg, #fff 0%, #f0f5ff 100%); }
.guess-content { display: flex; gap: 30px; align-items: flex-start; }
.upload-area { flex: 0 0 320px; }
.upload-text { margin-top: 10px; font-size: 14px; color: #606266; }
.upload-hint { font-size: 12px; color: #c0c4cc; margin-top: 6px; }
.result-area { flex: 1; padding: 20px; background: #fafafa; border-radius: 8px; }
.result-header { margin-bottom: 12px; display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }
.result-label { font-weight: 600; }
.confidence { color: #409EFF; font-size: 14px; }

.song-card { margin-bottom: 20px; }
.song-card:hover { transform: translateY(-5px); transition: all 0.3s; }
.song-cover { width: 100%; height: 150px; border-radius: 4px; cursor: pointer; }
.img-fb { width:100%;height:150px;display:flex;align-items:center;justify-content:center;background:#f0f2f5;font-size:40px }
.song-info { padding: 10px 0; cursor: pointer; }
.song-info h4 { margin: 0 0 5px 0; font-size: 14px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.song-info p { margin: 0 0 5px 0; font-size: 12px; color: #909399; }
.genre-tags { display: flex; gap: 4px; margin-bottom: 5px; flex-wrap: wrap; }
.card-actions { display: flex; gap: 8px; padding-top: 8px; border-top: 1px solid #ebeef5; justify-content: center; }
.table-song-info { display: flex; align-items: center; gap: 10px; }
.table-cover { width: 50px; height: 50px; border-radius: 4px; }
.img-sm { width:50px;height:50px;display:flex;align-items:center;justify-content:center;background:#f0f2f5;font-size:20px }
.table-title { font-weight: bold; font-size: 14px; }
.table-author { font-size: 12px; color: #909399; }
</style>
