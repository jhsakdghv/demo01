<template>
  <div class="main-layout">
    <!-- 侧边栏 -->
    <el-aside width="200px" class="sidebar">
      <div class="logo">🎵 音乐推荐</div>
      <el-menu :default-active="activeMenu" router background-color="#304156" text-color="#bfcbd9" active-text-color="#409EFF">
        <!-- 所有用户可见 -->
        <el-menu-item index="/main/dashboard">
          <el-icon><House /></el-icon>
          <span>首页</span>
        </el-menu-item>
        <el-menu-item index="/main/recommend">
          <el-icon><Star /></el-icon>
          <span>个性推荐</span>
        </el-menu-item>

        <!-- 管理员可见 -->
        <template v-if="isAdmin">
          <el-divider style="margin:8px 0;border-color:#4a5a6a" />
          <div style="color:#8a9aaa;font-size:12px;padding:8px 20px">管理模块</div>
          <el-menu-item index="/main/collaborative">
            <el-icon><Connection /></el-icon>
            <span>协同过滤</span>
          </el-menu-item>
          <el-menu-item index="/main/deeplearning">
            <el-icon><Cpu /></el-icon>
            <span>深度学习</span>
          </el-menu-item>
          <el-menu-item index="/main/feature">
            <el-icon><MagicStick /></el-icon>
            <span>特征提取</span>
          </el-menu-item>
          <el-menu-item index="/main/visualization">
            <el-icon><DataAnalysis /></el-icon>
            <span>结果可视化</span>
          </el-menu-item>
          <el-menu-item index="/main/admin">
            <el-icon><Setting /></el-icon>
            <span>管理面板</span>
          </el-menu-item>
        </template>
      </el-menu>

      <!-- 侧边栏底部：角色标签 -->
      <div class="sidebar-footer">
        <el-tag :type="isAdmin ? 'danger' : 'info'" size="small">
          {{ isAdmin ? '管理员' : '普通用户' }}
        </el-tag>
      </div>
    </el-aside>

    <!-- 主体内容 -->
    <el-container>
      <!-- 顶部导航 -->
      <el-header class="header">
        <div class="header-left">
          <span class="page-title">{{ route.meta.title || '' }}</span>
        </div>
        <div class="header-right">
          <router-link to="/main/likes" class="header-link">
            <el-icon><Star /></el-icon> 我的喜欢
          </router-link>
          <router-link to="/main/history" class="header-link">
            <el-icon><Clock /></el-icon> 听歌记录
          </router-link>
          <router-link to="/main/profile" class="header-link">
            <el-icon><User /></el-icon> 个人中心
          </router-link>
          <el-dropdown>
            <span class="user-info">
              {{ userStore.userInfo.nickname || userStore.userInfo.username }}
              <el-icon><ArrowDown /></el-icon>
            </span>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item divided @click="handleLogout">
                  <el-icon><SwitchButton /></el-icon> 退出登录
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </el-header>

      <!-- 内容区域 -->
      <el-main class="main-content">
        <router-view />
      </el-main>
    </el-container>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import {
  House, Connection, Cpu, MagicStick, TrendCharts, DataAnalysis,
  ArrowDown, SwitchButton, Star, Setting, Clock, User
} from '@element-plus/icons-vue'
import { useUserStore } from '@/stores/user.js'

const router = useRouter()
const route = useRoute()
const userStore = useUserStore()

const isAdmin = computed(() => userStore.userInfo?.role === 'admin')
const activeMenu = computed(() => route.path)

const handleLogout = () => {
  userStore.logout()
  ElMessage.success('已退出登录')
  router.push('/')
}
</script>

<style scoped>
.main-layout { display: flex; height: 100vh; }
.sidebar {
  background-color: #304156;
  display: flex;
  flex-direction: column;
}
.logo {
  height: 60px; line-height: 60px; text-align: center;
  color: #fff; font-size: 18px; font-weight: bold;
  background-color: #2b3a4a;
}
.sidebar-footer {
  margin-top: auto;
  padding: 16px;
  text-align: center;
}
.header {
  background: #fff; box-shadow: 0 1px 4px rgba(0,21,41,.08);
  display: flex; justify-content: space-between; align-items: center;
  padding: 0 20px;
}
.header-left .page-title {
  font-size: 16px; font-weight: 600; color: #303133;
}
.header-right {
  display: flex; align-items: center; gap: 15px;
}
.header-link {
  color: #606266; text-decoration: none; font-size: 14px;
  display: flex; align-items: center; gap: 4px;
}
.header-link:hover { color: #409eff; }
.user-info { cursor: pointer; color: #409eff; display: flex; align-items: center; gap: 5px; }
.main-content { background: #f0f2f5; padding: 20px; }
</style>
