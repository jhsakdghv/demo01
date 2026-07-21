<template>
  <div class="main-layout">
    <!-- 侧边栏 — 网易云深色风格 -->
    <el-aside width="220px" class="sidebar">
      <!-- Logo 区 -->
      <div class="logo-area">
        <div class="logo-icon">🎵</div>
        <span class="logo-text">音乐推荐</span>
      </div>

      <!-- 用户信息 -->
      <div class="user-area">
        <div class="user-avatar">
          {{ (userStore.userInfo.nickname || userStore.userInfo.username || '?').charAt(0) }}
        </div>
        <div class="user-name">{{ userStore.userInfo.nickname || userStore.userInfo.username }}</div>
        <el-tag :type="isAdmin ? 'danger' : ''" size="small" class="role-tag">
          {{ isAdmin ? '管理员' : '用户' }}
        </el-tag>
      </div>

      <!-- 导航菜单 -->
      <div class="nav-section">
        <div class="nav-label">推荐</div>
        <div
          v-for="item in navItems"
          :key="item.path"
          :class="['nav-item', { active: activeMenu === item.path }]"
          @click="router.push(item.path)"
        >
          <el-icon :size="18"><component :is="item.icon" /></el-icon>
          <span>{{ item.label }}</span>
        </div>
      </div>

      <!-- 管理模块 -->
      <div v-if="isAdmin" class="nav-section">
        <div class="nav-label">管理</div>
        <div
          v-for="item in adminNavItems"
          :key="item.path"
          :class="['nav-item', { active: activeMenu === item.path }]"
          @click="router.push(item.path)"
        >
          <el-icon :size="18"><component :is="item.icon" /></el-icon>
          <span>{{ item.label }}</span>
        </div>
      </div>

      <!-- 底部退出 -->
      <div class="sidebar-bottom">
        <div class="nav-item" @click="handleLogout">
          <el-icon :size="18"><SwitchButton /></el-icon>
          <span>退出登录</span>
        </div>
      </div>
    </el-aside>

    <!-- 右侧主体 -->
    <div class="main-area">
      <!-- 顶部栏 -->
      <div class="topbar">
        <!-- 搜索 -->
        <div class="topbar-search">
          <el-input
            v-model="searchKeyword"
            placeholder="搜索音乐"
            :prefix-icon="Search"
            clearable
            size="default"
            class="search-input"
            @input="onSearchInput"
            @focus="showSearchPanel = true"
            @clear="clearSearch"
          />
          <div v-if="showSearchPanel && searchKeyword" class="search-panel" @mouseleave="showSearchPanel = false">
            <div v-if="searching" class="search-status">搜索中...</div>
            <template v-else>
              <div v-if="searchResults.length" class="search-list">
                <div
                  v-for="song in searchResults"
                  :key="song.id"
                  class="search-item"
                  @click="playSearchResult(song)"
                >
                  <el-image :src="song.picurl" fit="cover" class="search-cover">
                    <template #error><span class="cover-icon">🎵</span></template>
                  </el-image>
                  <div class="search-info">
                    <div class="search-title">{{ song.title }}</div>
                    <div class="search-author">{{ song.author }}</div>
                  </div>
                </div>
              </div>
              <div v-else class="search-empty">
                <el-icon :size="28"><WarningFilled /></el-icon>
                <p>未找到相关歌曲</p>
                <p class="search-contact">请联系工作人员添加</p>
              </div>
            </template>
          </div>
        </div>
      </div>

      <!-- 内容区域 -->
      <div class="main-content">
        <router-view />
      </div>
    </div>

    <!-- 全局播放器 -->
    <MusicPlayer />
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import {
  House, Star, Clock, User, Connection, Cpu, MagicStick,
  DataAnalysis, Setting, SwitchButton, Search, WarningFilled
} from '@element-plus/icons-vue'
import { useUserStore } from '@/stores/user.js'
import { usePlayerStore } from '@/stores/player.js'
import MusicPlayer from '@/components/MusicPlayer.vue'
import request from '@/utils/request.js'

const router = useRouter()
const route = useRoute()
const userStore = useUserStore()
const player = usePlayerStore()

const isAdmin = computed(() => userStore.userInfo?.role === 'admin')
const activeMenu = computed(() => route.path)

// 导航
const navItems = [
  { path: '/main/dashboard', label: '发现音乐', icon: House },
  { path: '/main/recommend', label: '个性推荐', icon: Star },
  { path: '/main/likes', label: '我的喜欢', icon: Star },
  { path: '/main/history', label: '听歌记录', icon: Clock },
  { path: '/main/profile', label: '个人中心', icon: User },
]

const adminNavItems = [
  { path: '/main/collaborative', label: '协同过滤', icon: Connection },
  { path: '/main/deeplearning', label: '深度学习', icon: Cpu },
  { path: '/main/feature', label: 'LSTM预测', icon: MagicStick },
  { path: '/main/visualization', label: '结果可视化', icon: DataAnalysis },
  { path: '/main/admin', label: '管理面板', icon: Setting },
]

// ===== 搜索 =====
const searchKeyword = ref('')
const showSearchPanel = ref(false)
const searching = ref(false)
const searchResults = ref([])
let searchTimer = null

const onSearchInput = () => {
  clearTimeout(searchTimer)
  if (!searchKeyword.value.trim()) {
    searchResults.value = []
    return
  }
  searchTimer = setTimeout(() => performSearch(), 300)
}

const performSearch = async () => {
  const keyword = searchKeyword.value.trim()
  if (!keyword) { searchResults.value = []; return }
  searching.value = true
  try {
    const res = await request.get('/user/songs/', { params: { search: keyword, page_size: 8 } })
    if (res.code === 200) searchResults.value = res.data.list
  } catch { searchResults.value = [] }
  finally { searching.value = false }
}

const clearSearch = () => {
  searchKeyword.value = ''
  searchResults.value = []
  showSearchPanel.value = false
}

const playSearchResult = (song) => {
  player.setPlaylistAndPlay(searchResults.value.length ? searchResults.value : [song], song)
  showSearchPanel.value = false
}

const handleLogout = () => {
  userStore.logout()
  ElMessage.success('已退出登录')
  router.push('/')
}
</script>

<style scoped>
.main-layout { display: flex; height: 100vh; overflow: hidden; }

/* ===== 侧边栏 ===== */
.sidebar {
  background: #fafafa;
  display: flex;
  flex-direction: column;
  width: 220px !important;
  flex-shrink: 0;
  user-select: none;
}
.logo-area {
  height: 64px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  background: #0aa8c0;
}
.logo-icon { font-size: 24px; }
.logo-text { color: #fff; font-size: 17px; font-weight: 700; letter-spacing: 1px; }

/* 用户区 */
.user-area {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 18px 16px;
  border-bottom: 1px solid #e8e8e8;
}
.user-avatar {
  width: 36px; height: 36px;
  border-radius: 50%;
  background: #0aa8c0;
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 15px;
  font-weight: 600;
  flex-shrink: 0;
}
.user-name {
  color: #555;
  font-size: 13px;
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.role-tag { flex-shrink: 0; }

/* 导航区 */
.nav-section {
  padding: 8px 0;
  border-bottom: 1px solid #e8e8e8;
}
.nav-label {
  color: #999;
  font-size: 11px;
  padding: 8px 16px 4px;
  text-transform: uppercase;
  letter-spacing: 1px;
}
.nav-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 16px;
  color: #555;
  cursor: pointer;
  font-size: 13px;
  transition: all 0.15s;
  border-left: 3px solid transparent;
}
.nav-item:hover {
  color: #333;
  background: rgba(0,0,0,0.04);
}
.nav-item.active {
  color: #0aa8c0;
  background: rgba(10,168,192,0.1);
  border-left-color: #0aa8c0;
}

/* 侧栏底部 */
.sidebar-bottom {
  margin-top: auto;
  border-top: 1px solid #e8e8e8;
}

/* ===== 右侧主体 ===== */
.main-area {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}
.topbar {
  height: 56px;
  background: #0aa8c0;
  display: flex;
  align-items: center;
  padding: 0 24px;
  flex-shrink: 0;
}
.topbar-search {
  position: relative;
  flex: 1;
  display: flex;
  justify-content: center;
}
.search-input {
  width: 400px;
}
.search-input :deep(.el-input__wrapper) {
  border-radius: 20px;
  background: rgba(255,255,255,0.15);
  border: none;
  box-shadow: none;
}
.search-input :deep(.el-input__inner) {
  color: #fff;
}
.search-input :deep(.el-input__inner::placeholder) {
  color: rgba(255,255,255,0.6);
}
.search-input :deep(.el-input__prefix) {
  color: rgba(255,255,255,0.7);
}
.search-input :deep(.el-input__suffix) {
  color: rgba(255,255,255,0.5);
}

/* 搜索下拉 */
.search-panel {
  position: absolute;
  top: 42px;
  width: 400px;
  background: #fff;
  border-radius: 8px;
  box-shadow: 0 8px 30px rgba(0,0,0,0.15);
  z-index: 2000;
  max-height: 380px;
  overflow-y: auto;
}
.search-status {
  padding: 24px; text-align: center; color: #999; font-size: 13px;
}
.search-list { padding: 4px 0; }
.search-item {
  display: flex; align-items: center; gap: 10px;
  padding: 8px 16px; cursor: pointer; transition: background 0.15s;
}
.search-item:hover { background: #f5f5f5; }
.search-cover {
  width: 40px; height: 40px; border-radius: 4px; flex-shrink: 0;
}
.cover-icon {
  display: flex; align-items: center; justify-content: center;
  width: 40px; height: 40px; background: #f0f2f5; border-radius: 4px; font-size: 18px;
}
.search-info { overflow: hidden; }
.search-title {
  font-size: 13px; font-weight: 500; color: #333;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.search-author { font-size: 12px; color: #999; margin-top: 2px; }
.search-empty {
  padding: 28px 20px; text-align: center; color: #999;
}
.search-empty p { margin: 6px 0 0; font-size: 13px; }
.search-contact { color: #0aa8c0 !important; font-size: 12px !important; }

/* ===== 内容区 ===== */
.main-content {
  flex: 1;
  overflow-y: auto;
  padding: 20px 24px;
  padding-bottom: 92px;
  background: #f5f5f5;
}
</style>
