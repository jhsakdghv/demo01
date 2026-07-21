<template>
  <div class="history-page">
    <div class="page-header">
      <h2>🎧 听歌记录</h2>
    </div>

    <div v-if="list.length" class="song-table-wrap">
      <div class="song-table-header">
        <span class="col-info">歌曲</span>
        <span class="col-artist">歌手</span>
        <span class="col-time">播放时间</span>
        <span class="col-dur">时长</span>
      </div>
      <div
        v-for="(row, idx) in list"
        :key="row.id"
        :class="['song-row', { even: idx % 2 === 0 }]"
      >
        <span class="col-info">
          <span class="song-name">{{ row.song_name }}</span>
        </span>
        <span class="col-artist">{{ row.artist }}</span>
        <span class="col-time">{{ row.timestamp_formatted }}</span>
        <span class="col-dur">{{ Math.floor(row.duration / 60) }}分{{ row.duration % 60 }}秒</span>
      </div>
    </div>

    <el-empty v-else v-loading="loading" description="暂无听歌记录" />

    <div v-if="total > pageSize" class="pagination-wrap">
      <el-pagination
        v-model:current-page="page"
        v-model:page-size="pageSize"
        :total="total"
        background
        layout="total, prev, pager, next"
        @current-change="loadHistory"
      />
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import request from '@/utils/request.js'

const list = ref([])
const loading = ref(false)
const page = ref(1)
const pageSize = ref(15)
const total = ref(0)

const loadHistory = async () => {
  loading.value = true
  try {
    const res = await request.get('/user/history/', {
      params: { page: page.value, page_size: pageSize.value }
    })
    if (res.code === 200) {
      list.value = res.data.list
      total.value = res.data.total
    }
  } catch {} finally { loading.value = false }
}

onMounted(loadHistory)
</script>

<style scoped>
.history-page { max-width: 900px; margin: 0 auto; }
.page-header { margin-bottom: 20px; }
.page-header h2 { margin: 0; font-size: 22px; font-weight: 600; color: #222; }

.song-table-wrap { background: #fff; border-radius: 8px; overflow: hidden; }
.song-table-header {
  display: flex; align-items: center;
  padding: 10px 16px; font-size: 12px; color: #999;
  background: #fafafa; border-bottom: 1px solid #f0f0f0;
}
.song-row {
  display: flex; align-items: center; padding: 10px 16px;
  font-size: 13px; transition: background 0.15s;
}
.song-row:hover { background: #f5f5f5; }
.song-row.even { background: #fafafa; }
.song-row.even:hover { background: #f0f0f0; }
.col-info { flex: 1; min-width: 0; }
.col-artist { width: 160px; flex-shrink: 0; }
.col-time { width: 180px; color: #999; font-size: 12px; flex-shrink: 0; }
.col-dur { width: 100px; color: #999; flex-shrink: 0; text-align: right; }
.song-name { font-weight: 500; color: #333; }

.pagination-wrap { margin-top: 24px; display: flex; justify-content: center; }
</style>
