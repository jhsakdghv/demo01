<template>
  <div class="main-layout">
    <!-- 侧边栏 -->
    <el-aside width="200px" class="sidebar">
      <div class="logo">🎵 音乐推荐</div>
      <el-menu :default-active="activeMenu" router background-color="#304156" text-color="#bfcbd9" active-text-color="#409EFF">
        <el-menu-item index="/main/dashboard">
          <el-icon><House /></el-icon>
          <span>首页</span>
        </el-menu-item>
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
        <el-menu-item index="/main/prediction">
          <el-icon><TrendCharts /></el-icon>
          <span>预测音乐</span>
        </el-menu-item>
        <el-menu-item index="/main/visualization">
          <el-icon><DataAnalysis /></el-icon>
          <span>结果可视化</span>
        </el-menu-item>
      </el-menu>
    </el-aside>

    <!-- 主体内容 -->
    <el-container>
      <!-- 顶部导航 -->
      <el-header class="header">
        <div class="header-right">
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
import { House, Connection, Cpu, MagicStick, TrendCharts, DataAnalysis, ArrowDown, SwitchButton } from '@element-plus/icons-vue'
import { useUserStore } from '@/stores/user.js'

const router = useRouter()
const route = useRoute()
const userStore = useUserStore()

const activeMenu = computed(() => route.path)

const handleLogout = () => {
  userStore.logout()
  ElMessage.success('已退出登录')
  router.push('/')
}
</script>

<style scoped>
.main-layout { display: flex; height: 100vh; }
.sidebar { background-color: #304156; }
.logo { height: 60px; line-height: 60px; text-align: center; color: #fff; font-size: 18px; font-weight: bold; background-color: #2b3a4a; }
.header { background: #fff; box-shadow: 0 1px 4px rgba(0,21,41,.08); display: flex; justify-content: flex-end; align-items: center; padding: 0 20px; }
.user-info { cursor: pointer; color: #409eff; display: flex; align-items: center; gap: 5px; }
.main-content { background: #f0f2f5; padding: 20px; }
</style>
