<template>
  <div class="likes-page">
    <el-card>
      <template #header>
        <span class="card-title">❤ 我的喜欢</span>
        <span class="card-subtitle">共 {{ total }} 首喜欢的歌曲</span>
      </template>

      <el-table :data="likesList" stripe v-loading="loading" empty-text="还没有喜欢的歌曲，去首页发现喜欢的音乐吧！">
        <el-table-column label="歌曲信息" min-width="300">
          <template #default="{ row }">
            <div class="song-info">
              <el-image :src="row.song_detail?.picurl" style="width:50px;height:50px;border-radius:4px" fit="cover">
                <template #error><div class="img-placeholder">🎵</div></template>
              </el-image>
              <div class="song-text">
                <div class="song-title">{{ row.song_detail?.title || '未知歌曲' }}</div>
                <div class="song-author">{{ row.song_detail?.author || '未知歌手' }}</div>
              </div>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="曲风" width="180">
          <template #default="{ row }">
            <el-tag v-for="g in (row.song_detail?.genres || [])" :key="g" size="small" style="margin-right:4px">
              {{ g }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="喜欢时间" width="180">
          <template #default="{ row }">{{ row.created_at_formatted }}</template>
        </el-table-column>
        <el-table-column label="操作" width="120">
          <template #default="{ row }">
            <el-button type="danger" size="small" @click="unlikeSong(row)">取消喜欢</el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-pagination
        v-if="total > 0"
        style="margin-top:20px;text-align:center"
        background layout="prev, pager, next"
        :total="total" :page-size="pageSize"
        v-model:current-page="page"
        @current-change="loadLikes"
      />
    </el-card>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import request from '@/utils/request.js'

const loading = ref(false)
const likesList = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(20)

const loadLikes = async () => {
  loading.value = true
  try {
    const res = await request.get('/user/likes/', { params: { page: page.value, page_size: pageSize.value } })
    if (res.code === 200) {
      likesList.value = res.data.list
      total.value = res.data.total
    }
  } finally {
    loading.value = false
  }
}

const unlikeSong = async (row) => {
  try {
    const res = await request.post(`/user/songs/${row.song}/like/`)
    if (res.code === 200) {
      ElMessage.success('已取消喜欢')
      loadLikes()
    }
  } catch {
    ElMessage.error('操作失败')
  }
}

loadLikes()
</script>

<style scoped>
.card-title { font-size: 18px; font-weight: 600; }
.card-subtitle { font-size: 13px; color: #909399; margin-left: 12px; }
.song-info { display: flex; align-items: center; gap: 12px; }
.song-text .song-title { font-size: 14px; font-weight: 500; }
.song-text .song-author { font-size: 12px; color: #909399; }
.img-placeholder { width:50px;height:50px;display:flex;align-items:center;justify-content:center;background:#f0f2f5;font-size:20px }
</style>
