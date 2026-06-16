<template>
  <div class="history-container">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>🎧 我的听歌记录</span>
          <el-button size="small" @click="$router.push('/profile')">← 返回个人中心</el-button>
        </div>
      </template>

      <el-table :data="list" v-loading="loading" stripe empty-text="暂无听歌记录">
        <el-table-column prop="song_name" label="歌曲名" min-width="150" />
        <el-table-column prop="artist" label="歌手" min-width="120" />
        <el-table-column prop="timestamp" label="播放时间" min-width="160">
          <template #default="{ row }">{{ formatDate(row.timestamp) }}</template>
        </el-table-column>
        <el-table-column prop="duration" label="时长" width="100">
          <template #default="{ row }">{{ Math.floor(row.duration / 60) }}分{{ row.duration % 60 }}秒</template>
        </el-table-column>
      </el-table>

      <div class="pagination">
        <el-pagination
          v-model:current-page="page"
          v-model:page-size="pageSize"
          :total="total"
          layout="total, prev, pager, next"
          @current-change="loadHistory"
        />
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import request from '@/utils/request'
import dayjs from 'dayjs'

const list = ref([])
const loading = ref(false)
const page = ref(1)
const pageSize = ref(10)
const total = ref(0)

const loadHistory = async () => {
  loading.value = true
  try {
    const res = await request.get('/user/history/', { params: { page: page.value, page_size: pageSize.value } })
    if (res.code === 200) { list.value = res.data.list; total.value = res.data.total }
  } finally { loading.value = false }
}

const formatDate = (t) => dayjs(t).format('YYYY-MM-DD HH:mm:ss')

onMounted(loadHistory)
</script>

<style scoped>
.history-container { max-width: 800px; margin: 40px auto; padding: 0 20px; }
.card-header { display: flex; justify-content: space-between; align-items: center; font-size: 18px; font-weight: bold; }
.pagination { margin-top: 20px; display: flex; justify-content: flex-end; }
</style>
