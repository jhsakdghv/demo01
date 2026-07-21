<template>
  <div class="profile-page">
    <div class="page-header">
      <h2>👤 个人中心</h2>
    </div>

    <!-- 听歌统计 -->
    <el-row :gutter="16" class="stats-row" v-if="visStats">
      <el-col :span="8">
        <div class="stat-card">
          <div class="stat-icon" style="background:rgba(10,168,192,0.1)">🎧</div>
          <div class="stat-info">
            <div class="stat-value">{{ visStats.stats?.total_listens || 0 }}</div>
            <div class="stat-label">总听歌次数</div>
          </div>
        </div>
      </el-col>
      <el-col :span="8">
        <div class="stat-card">
          <div class="stat-icon" style="background:rgba(103,194,58,0.1)">🎵</div>
          <div class="stat-info">
            <div class="stat-value">{{ visStats.stats?.unique_songs || 0 }}</div>
            <div class="stat-label">收听不同歌曲</div>
          </div>
        </div>
      </el-col>
      <el-col :span="8">
        <div class="stat-card">
          <div class="stat-icon" style="background:rgba(230,162,60,0.1)">❤️</div>
          <div class="stat-info">
            <div class="stat-value">{{ visStats.stats?.likes_count || 0 }}</div>
            <div class="stat-label">喜欢的歌曲</div>
          </div>
        </div>
      </el-col>
    </el-row>

    <!-- 近30天听歌趋势 -->
    <el-card shadow="hover" class="chart-card" v-if="dailyTrend.length">
      <template #header>
        <div class="card-title-row">
          <span>📈 近30天听歌趋势</span>
        </div>
      </template>
      <div ref="trendChartRef" class="chart-box"></div>
    </el-card>

    <!-- 最常听歌手 -->
    <el-card shadow="hover" class="chart-card" v-if="topArtists.length">
      <template #header>
        <div class="card-title-row">
          <span>🎤 最常听歌手 Top 15</span>
        </div>
      </template>
      <div ref="artistChartRef" class="chart-box"></div>
    </el-card>

    <!-- 基本信息 -->
    <el-card shadow="hover" class="profile-card">
      <div class="avatar-section">
        <div class="avatar-circle">
          {{ (form.nickname || form.username || '?').charAt(0) }}
        </div>
        <div class="avatar-info">
          <div class="display-name">{{ form.nickname || form.username }}</div>
          <div class="role-badge">
            <el-tag :type="form.role === 'admin' ? 'danger' : ''" size="small">
              {{ form.role === 'admin' ? '管理员' : '普通用户' }}
            </el-tag>
          </div>
        </div>
      </div>

      <el-divider />

      <el-form :model="form" label-width="80px" class="profile-form">
        <el-form-item label="用户名">
          <el-input v-model="form.username" disabled />
        </el-form-item>
        <el-form-item label="手机号">
          <el-input v-model="form.phone" disabled />
        </el-form-item>
        <el-form-item label="昵称">
          <el-input v-model="form.nickname" placeholder="设置昵称" />
        </el-form-item>
        <el-form-item label="简介">
          <el-input v-model="form.bio" type="textarea" :rows="3" placeholder="介绍一下自己..." />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" round :loading="saving" @click="handleSave">保存修改</el-button>
          <el-button round @click="handleLogout">退出登录</el-button>
        </el-form-item>
      </el-form>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, onUnmounted, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useUserStore } from '@/stores/user.js'
import * as echarts from 'echarts'
import request from '@/utils/request.js'

const router = useRouter()
const userStore = useUserStore()
const saving = ref(false)

const form = reactive({ username: '', phone: '', nickname: '', bio: '', role: '' })
const visStats = ref(null)
const dailyTrend = ref([])
const topArtists = ref([])

const trendChartRef = ref(null)
const artistChartRef = ref(null)
let trendChart = null
let artistChart = null

onMounted(async () => {
  try {
    const res = await userStore.getProfile()
    if (res.code === 200) Object.assign(form, res.data)
  } catch { ElMessage.error('加载个人信息失败') }

  try {
    const res = await request.get('/user/visualization/')
    if (res.code === 200) {
      visStats.value = res.data
      dailyTrend.value = res.data.daily_trend || []
      topArtists.value = res.data.top_artists || []
      await nextTick()
      renderCharts()
    }
  } catch {}
})

const renderCharts = () => {
  if (trendChartRef.value && dailyTrend.value.length) {
    if (!trendChart) trendChart = echarts.init(trendChartRef.value)
    const data = dailyTrend.value
    trendChart.setOption({
      tooltip: { trigger: 'axis' },
      grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
      xAxis: {
        type: 'category', data: data.map(d => d.date),
        axisLabel: { rotate: 45, fontSize: 10, formatter: v => v.slice(5) },
      },
      yAxis: { type: 'value', axisLabel: { fontSize: 10 } },
      series: [{
        type: 'line', data: data.map(d => d.count),
        smooth: true, symbol: 'circle', symbolSize: 5,
        lineStyle: { color: '#0aa8c0', width: 2.5 },
        itemStyle: { color: '#0aa8c0' },
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(10,168,192,0.3)' },
            { offset: 1, color: 'rgba(10,168,192,0.02)' },
          ]),
        },
        markLine: {
          silent: true, data: [{ type: 'average', name: '平均' }],
          lineStyle: { color: '#e6a23c', type: 'dashed' },
        },
      }],
    })
  }

  if (artistChartRef.value && topArtists.value.length) {
    if (!artistChart) artistChart = echarts.init(artistChartRef.value)
    const data = topArtists.value.slice().reverse()
    artistChart.setOption({
      tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
      grid: { left: '3%', right: '8%', bottom: '3%', containLabel: true },
      xAxis: { type: 'value', axisLabel: { fontSize: 10 } },
      yAxis: {
        type: 'category', data: data.map(d => d.name), inverse: true,
        axisLabel: { fontSize: 10, width: 80, overflow: 'truncate' },
      },
      series: [{
        type: 'bar', data: data.map(d => d.value),
        itemStyle: {
          borderRadius: [0, 4, 4, 0],
          color: new echarts.graphic.LinearGradient(0, 0, 1, 0, [
            { offset: 0, color: '#0aa8c0' }, { offset: 1, color: '#67c2c0' },
          ]),
        },
        label: { show: true, position: 'right', fontSize: 10, color: '#666' },
      }],
    })
  }
}

const handleResize = () => { trendChart?.resize(); artistChart?.resize() }
onMounted(() => { window.addEventListener('resize', handleResize) })
onUnmounted(() => {
  window.removeEventListener('resize', handleResize)
  trendChart?.dispose(); artistChart?.dispose()
})

const handleSave = async () => {
  saving.value = true
  try {
    const res = await userStore.updateProfile({ nickname: form.nickname, bio: form.bio })
    if (res.code === 200) {
      ElMessage.success('保存成功')
      userStore.setUserInfo(res.data)
    }
  } catch { ElMessage.error('保存失败') }
  finally { saving.value = false }
}

const handleLogout = () => {
  userStore.logout()
  ElMessage.success('已退出登录')
  router.push('/')
}
</script>

<style scoped>
.profile-page { max-width: 900px; margin: 0 auto; }
.page-header { margin-bottom: 16px; }
.page-header h2 { margin: 0; font-size: 22px; font-weight: 600; color: #222; }
.card-title-row { display: flex; justify-content: space-between; align-items: center; font-size: 14px; font-weight: 600; color: #333; }

.stats-row { margin-bottom: 16px; }
.stat-card {
  background: #fff; border-radius: 10px; padding: 18px 20px;
  display: flex; align-items: center; gap: 14px;
  box-shadow: 0 1px 4px rgba(0,0,0,0.04);
}
.stat-icon {
  width: 44px; height: 44px; border-radius: 10px;
  display: flex; align-items: center; justify-content: center; font-size: 22px; flex-shrink: 0;
}
.stat-value { font-size: 24px; font-weight: 700; color: #222; }
.stat-label { font-size: 12px; color: #999; margin-top: 2px; }

.chart-card { margin-bottom: 16px; }
.chart-box { width: 100%; height: 300px; }

.profile-card { }
.avatar-section { display: flex; align-items: center; gap: 20px; margin-bottom: 8px; }
.avatar-circle {
  width: 64px; height: 64px; border-radius: 50%;
  background: #0aa8c0; color: #fff;
  display: flex; align-items: center; justify-content: center;
  font-size: 26px; font-weight: 600;
}
.display-name { font-size: 18px; font-weight: 600; color: #222; }
.role-badge { margin-top: 4px; }
.profile-form { max-width: 400px; }
</style>
