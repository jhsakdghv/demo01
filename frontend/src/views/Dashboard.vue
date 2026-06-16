<template>
  <div class="dashboard">
    <!-- 顶部用户信息区域 -->
    <el-card class="user-info-card">
      <div class="user-info-header">
        <div class="quick-actions">
          <el-button type="primary" plain @click="goToHistory">
            <el-icon><Headset /></el-icon> 听歌记录
          </el-button>
          <el-button type="success" plain @click="goToProfile">
            <el-icon><UserFilled /></el-icon> 个人中心
          </el-button>
        </div>
        <div class="user-badge">
          <el-tag type="success" size="large">{{ userStore.userInfo.nickname || userStore.userInfo.username }}</el-tag>
        </div>
      </div>
    </el-card>

    <!-- 搜索栏 + 全部歌曲按钮 -->
    <el-card class="search-card">
      <div style="display: flex; gap: 10px;">
        <el-input v-model="searchQuery" placeholder="搜索歌曲、歌手..." size="large" clearable @keyup.enter="handleSearch" style="flex: 1;">
          <template #append>
            <el-button :icon="Search" @click="handleSearch">搜索</el-button>
          </template>
        </el-input>
        <el-button type="primary" size="large" @click="viewAllSongs">
          <el-icon><List /></el-icon> 全部歌曲
        </el-button>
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
              <img :src="song.picurl" alt="cover" class="song-cover" />
              <div class="song-info">
                <h4>{{ song.title }}</h4>
                <p>{{ song.author }}</p>
                <el-tag size="small">{{ formatHits(song.hits) }}次播放</el-tag>
              </div>
            </div>
            <div class="card-actions">
              <el-button size="small" type="primary" @click.stop="playSong(song)">播放</el-button>
              <el-button size="small" type="success" @click.stop="addToHistory(song)">收藏</el-button>
            </div>
          </el-card>
        </el-col>
      </el-row>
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
              <img :src="row.picurl" alt="cover" class="table-cover" />
              <div>
                <div class="table-title">{{ row.title }}</div>
                <div class="table-author">{{ row.author }}</div>
              </div>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="type" label="类型" width="200">
          <template #default="{ row }">
            <el-tag size="small" v-for="(tag, i) in row.type.split(',').slice(0, 2)" :key="i" style="margin-right: 5px;">{{ tag }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="hits" label="播放量" width="120">
          <template #default="{ row }">{{ formatHits(row.hits) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="150">
          <template #default="{ row }">
            <el-button size="small" type="primary" @click="playSong(row)">播放</el-button>
            <el-button size="small" type="success" @click="addToHistory(row)">收藏</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 全部歌曲对话框 -->
    <el-dialog v-model="allSongsVisible" title="全部歌曲" width="85%" top="5vh">
      <el-input
        v-model="allSongsSearch"
        placeholder="搜索歌曲名或歌手..."
        style="margin-bottom: 20px;"
        clearable
        @keyup.enter="loadAllSongs"
      >
        <template #prefix>
          <el-icon><Search /></el-icon>
        </template>
      </el-input>

      <el-table
        :data="allSongsList"
        v-loading="allSongsLoading"
        stripe
        max-height="500"
        empty-text="暂无歌曲数据"
      >
        <el-table-column prop="id" label="ID" width="80" sortable />
        <el-table-column label="歌曲信息" min-width="300">
          <template #default="{ row }">
            <div class="table-song-info">
              <img :src="row.picurl || 'https://via.placeholder.com/50'" alt="cover" class="table-cover" />
              <div>
                <div class="table-title">{{ row.title }}</div>
                <div class="table-author">{{ row.author }}</div>
              </div>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="type" label="类型" width="200">
          <template #default="{ row }">
            <el-tag
              v-if="row.type"
              size="small"
              v-for="(tag, i) in row.type.split(',').slice(0, 3)"
              :key="i"
              style="margin-right: 5px;"
            >
              {{ tag.trim() }}
            </el-tag>
            <span v-else style="color: #909399;">-</span>
          </template>
        </el-table-column>
        <el-table-column prop="hits" label="播放量" width="120" sortable>
          <template #default="{ row }">{{ formatHits(row.hits) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="150" fixed="right">
          <template #default="{ row }">
            <el-button size="small" type="primary" @click="playSong(row)">播放</el-button>
            <el-button size="small" type="success" @click="addToHistory(row)">收藏</el-button>
          </template>
        </el-table-column>
      </el-table>

      <div style="margin-top: 20px; display: flex; justify-content: center;">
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
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Search, List, Headset, UserFilled } from '@element-plus/icons-vue'
import request from '@/utils/request.js'
import { useUserStore } from '@/stores/user.js'

const router = useRouter()
const userStore = useUserStore()
const searchQuery = ref('')
const hotSongs = ref([])
const newSongs = ref([])
const historyCount = ref(0)

// 全部歌曲相关
const allSongsVisible = ref(false)
const allSongsLoading = ref(false)
const allSongsList = ref([])
const allSongsPage = ref(1)
const allSongsPageSize = ref(20)
const allSongsTotal = ref(0)
const allSongsSearch = ref('')

const loadSongs = async () => {
  try {
    const res = await request.get('/user/songs/', { params: { page: 1, page_size: 8 } })
    if (res.code === 200) {
      hotSongs.value = res.data.list.slice(0, 4)
      newSongs.value = res.data.list.slice(4, 8)
    }
  } catch (error) {
    console.error('加载歌曲失败:', error)
  }
}

const loadHistoryCount = async () => {
  if (!userStore.isLoggedIn) return
  try {
    const res = await request.get('/user/history/', { params: { page: 1, page_size: 1 } })
    if (res.code === 200) {
      historyCount.value = res.data.total
    }
  } catch (error) {
    console.error('加载历史记录数量失败:', error)
  }
}

const handleSearch = () => {
  if (!searchQuery.value) return
  allSongsSearch.value = searchQuery.value
  allSongsPage.value = 1
  allSongsVisible.value = true
  loadAllSongs()
}

const goToHistory = () => {
  router.push('/main/history')
}

const goToProfile = () => {
  router.push('/main/profile')
}

const viewAllSongs = async () => {
  allSongsVisible.value = true
  allSongsPage.value = 1
  await loadAllSongs()
}

const loadAllSongs = async () => {
  allSongsLoading.value = true
  try {
    const params = {
      page: allSongsPage.value,
      page_size: allSongsPageSize.value
    }

    if (allSongsSearch.value) {
      params.search = allSongsSearch.value
    }

    const res = await request.get('/user/songs/', { params })
    if (res.code === 200) {
      allSongsList.value = res.data.list
      allSongsTotal.value = res.data.total
    }
  } catch (_) {
    // 拦截器已显示错误提示，此处不再重复
  } finally {
    allSongsLoading.value = false
  }
}

// 从 intro 字段解析歌曲时长(秒)，intro 格式如 "3分50秒"
const parseDuration = (intro) => {
  if (!intro) return 0
  const match = intro.match(/(\d+)分(\d+)秒/)
  if (match) return parseInt(match[1]) * 60 + parseInt(match[2])
  return 0
}

// 内部方法：添加听歌记录，静默执行不弹消息
const addToHistoryInternal = async (song) => {
  if (!userStore.isLoggedIn) return false
  try {
    const res = await request.post('/user/history/add/', {
      song_id: song.id,
      song_name: song.title,
      artist: song.author,
      duration: parseDuration(song.intro)
    })
    if (res.code === 200) {
      historyCount.value++
      return true
    }
  } catch (_) {
    // 拦截器已弹错误消息，这里不重复
  }
  return false
}

const playSong = async (song) => {
  ElMessage.success(`正在播放: ${song.title} - ${song.author}`)
  // 播放时自动记录到听歌历史
  await addToHistoryInternal(song)
}

const addToHistory = async (song) => {
  if (!userStore.isLoggedIn) {
    ElMessage.warning('请先登录')
    return
  }
  const ok = await addToHistoryInternal(song)
  if (ok) ElMessage.success('已加入听歌记录')
}

const formatHits = (hits) => {
  if (hits >= 10000) return (hits / 10000).toFixed(1) + '万'
  return hits
}

onMounted(() => {
  loadSongs()
  loadHistoryCount()
})
</script>

<style scoped>
.dashboard { max-width: 1400px; margin: 0 auto; }
.user-info-card { margin-bottom: 20px; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); }
.user-info-card :deep(.el-card__body) { padding: 15px 20px; }
.user-info-header { display: flex; justify-content: space-between; align-items: center; }
.quick-actions { display: flex; gap: 10px; }
.user-badge .el-tag { font-size: 14px; padding: 8px 16px; }
.search-card { margin-bottom: 20px; }
.section-card { margin-bottom: 20px; }
.card-header { font-size: 18px; font-weight: bold; display: flex; justify-content: space-between; align-items: center; color: #fff; }
.song-card { margin-bottom: 20px; }
.song-card:hover { transform: translateY(-5px); transition: all 0.3s; }
.song-cover { width: 100%; height: 150px; object-fit: cover; border-radius: 4px; cursor: pointer; }
.song-info { padding: 10px 0; cursor: pointer; }
.song-info h4 { margin: 0 0 5px 0; font-size: 14px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.song-info p { margin: 0 0 5px 0; font-size: 12px; color: #909399; }
.card-actions { display: flex; gap: 8px; padding-top: 8px; border-top: 1px solid #ebeef5; justify-content: center; }
.table-song-info { display: flex; align-items: center; gap: 10px; }
.table-cover { width: 50px; height: 50px; border-radius: 4px; object-fit: cover; }
.table-title { font-weight: bold; font-size: 14px; }
.table-author { font-size: 12px; color: #909399; }
</style>
