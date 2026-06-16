<template>
  <div class="history-container">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>🎧 我的听歌记录</span>
        </div>
      </template>

      <el-table :data="list" v-loading="loading" stripe empty-text="暂无听歌记录">
        <el-table-column prop="song_name" label="歌曲名" min-width="150" />
        <el-table-column prop="artist" label="歌手" min-width="120" />
        <el-table-column prop="timestamp_formatted" label="播放时间" min-width="180">
          <template #default="{ row }">
            <el-tag type="info">{{ row.timestamp_formatted }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="duration" label="时长" width="100">
          <template #default="{ row }">
            {{ Math.floor(row.duration / 60) }}分{{ row.duration % 60 }}秒
          </template>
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
import request from '@/utils/request.js'

const list = ref([])
const loading = ref(false)
const page = ref(1)
const pageSize = ref(10)
const total = ref(0)

const loadHistory = async () => {
  loading.value = true
  try {
    const res = await request.get('/user/history/', {
      params: {
        page: page.value,
        page_size: pageSize.value
      }
    })
    if (res.code === 200) {
      list.value = res.data.list
      total.value = res.data.total
    }
  } catch (error) {
    console.error('加载历史记录失败:', error)
  } finally {
    loading.value = false
  }
}

onMounted(loadHistory)
</script>

<style scoped>
.history-container { max-width: 1000px; margin: 0 auto; }
.card-header { display: flex; justify-content: space-between; align-items: center; font-size: 18px; font-weight: bold; }
.pagination { margin-top: 20px; display: flex; justify-content: flex-end; }
</style>
