<template>
  <div class="admin-page">
    <!-- 统计卡片 -->
    <el-row :gutter="20" class="stats-row">
      <el-col :span="6" v-for="s in statsCards" :key="s.label">
        <el-card shadow="hover">
          <div class="stat-card">
            <div class="stat-icon">{{ s.icon }}</div>
            <div class="stat-info">
              <div class="stat-value">{{ s.value }}</div>
              <div class="stat-label">{{ s.label }}</div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 用户表格 -->
    <el-card style="margin-top:20px">
      <template #header>
        <span class="card-title">用户管理</span>
        <el-input v-model="search" placeholder="搜索用户名/昵称" style="width:250px;margin-left:20px" clearable @change="loadUsers" />
      </template>

      <el-table :data="users" stripe v-loading="loading" empty-text="暂无数据">
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="username" label="用户名" width="160" />
        <el-table-column prop="nickname" label="昵称" width="160" />
        <el-table-column prop="phone" label="手机号" width="140" />
        <el-table-column label="角色" width="100">
          <template #default="{ row }">
            <el-tag :type="row.role === 'admin' ? 'danger' : 'info'" size="small">
              {{ row.role === 'admin' ? '管理员' : '普通用户' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="注册时间" width="180" />
      </el-table>

      <el-pagination
        v-if="total > 0"
        style="margin-top:20px;text-align:center"
        background layout="total, prev, pager, next"
        :total="total" :page-size="pageSize"
        v-model:current-page="page"
        @current-change="loadUsers"
      />
    </el-card>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import request from '@/utils/request.js'

const loading = ref(false)
const users = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(20)
const search = ref('')

// 统计数据
const stats = ref({ total_users: 0, total_songs: 0, total_history: 0, total_likes: 0, admin_count: 0 })

const loadStats = async () => {
  try {
    const res = await request.get('/user/admin/stats/')
    if (res.code === 200) stats.value = res.data
  } catch {}
}

const statsCards = computed(() => [
  { icon: '👥', label: '总用户', value: stats.value.total_users },
  { icon: '🎵', label: '总歌曲', value: stats.value.total_songs },
  { icon: '▶', label: '播放记录', value: (stats.value.total_history / 10000).toFixed(1) + '万' },
  { icon: '❤', label: '喜欢数', value: (stats.value.total_likes / 1000).toFixed(1) + 'K' },
])

const loadUsers = async () => {
  loading.value = true
  try {
    const res = await request.get('/user/admin/users/', {
      params: { page: page.value, page_size: pageSize.value, search: search.value }
    })
    if (res.code === 200) {
      users.value = res.data.list
      total.value = res.data.total
    }
  } finally {
    loading.value = false
  }
}

loadStats()
loadUsers()
</script>

<style scoped>
.stats-row { margin-bottom: 10px; }
.stat-card { display: flex; align-items: center; gap: 16px; }
.stat-icon { font-size: 40px; }
.stat-info .stat-value { font-size: 24px; font-weight: 700; color: #303133; }
.stat-info .stat-label { font-size: 13px; color: #909399; }
.card-title { font-size: 18px; font-weight: 600; }
</style>
