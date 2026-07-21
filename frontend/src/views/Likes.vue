<template>
  <div class="likes-page">
    <div class="page-header">
      <h2>❤ 我的喜欢</h2>
      <span class="count">共 {{ total }} 首</span>
    </div>

    <div v-if="likesList.length" class="song-table-wrap">
      <div class="song-table-header">
        <span class="col-num">#</span>
        <span class="col-info">歌曲</span>
        <span class="col-genre">曲风</span>
        <span class="col-time">喜欢时间</span>
        <span class="col-action">操作</span>
      </div>
      <div
        v-for="(row, idx) in likesList"
        :key="row.id"
        :class="['song-row', { even: idx % 2 === 0 }]"
        @dblclick="playSong(row)"
      >
        <span class="col-num">{{ (page - 1) * pageSize + idx + 1 }}</span>
        <span class="col-info song-row-info">
          <el-image :src="row.song_detail?.picurl" fit="cover" class="row-cover">
            <template #error><div class="row-cover-fb">🎵</div></template>
          </el-image>
          <div>
            <div class="row-title">{{ row.song_detail?.title || '未知歌曲' }}</div>
            <div class="row-author">{{ row.song_detail?.author || '未知歌手' }}</div>
          </div>
        </span>
        <span class="col-genre">
          <span v-for="g in (row.song_detail?.genres || []).slice(0,3)" :key="g" class="genre-tag">{{ g }}</span>
        </span>
        <span class="col-time">{{ row.created_at_formatted }}</span>
        <span class="col-action">
          <el-button size="small" round type="primary" @click.stop="playSong(row)">
            <el-icon :size="14"><VideoPlay /></el-icon> 播放
          </el-button>
          <el-button size="small" round type="danger" plain @click.stop="unlikeSong(row)">取消喜欢</el-button>
        </span>
      </div>
    </div>

    <el-empty v-else description="还没有喜欢的歌曲" />

    <div v-if="total > pageSize" class="pagination-wrap">
      <el-pagination
        background layout="prev, pager, next"
        :total="total" :page-size="pageSize"
        v-model:current-page="page"
        @current-change="loadLikes"
      />
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import { VideoPlay } from '@element-plus/icons-vue'
import request, { parseDuration } from '@/utils/request.js'
import { usePlayerStore } from '@/stores/player.js'

const player = usePlayerStore()
const likesList = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(20)

const loadLikes = async () => {
  try {
    const res = await request.get('/user/likes/', { params: { page: page.value, page_size: pageSize.value } })
    if (res.code === 200) {
      likesList.value = res.data.list
      total.value = res.data.total
    }
  } catch {}
}

const playSong = (row) => {
  const song = row.song_detail
  if (!song) return
  // 构建完整播放列表
  const allSongs = likesList.value
    .map(r => r.song_detail)
    .filter(Boolean)
  player.setPlaylistAndPlay(allSongs, song)
  // 记录听歌历史
  request.post('/user/history/add/', {
    song_id: song.id, song_name: song.title, artist: song.author, duration: parseDuration(song)
  }).catch(() => {})
}

const unlikeSong = async (row) => {
  try {
    const res = await request.post(`/user/songs/${row.song}/like/`)
    if (res.code === 200) {
      ElMessage.success('已取消喜欢')
      loadLikes()
    }
  } catch { ElMessage.error('操作失败') }
}

loadLikes()
</script>

<style scoped>
.likes-page { max-width: 1000px; margin: 0 auto; }
.page-header { display: flex; align-items: baseline; gap: 12px; margin-bottom: 20px; }
.page-header h2 { margin: 0; font-size: 22px; font-weight: 600; color: #222; }
.count { font-size: 13px; color: #999; }

/* 复用歌曲表格样式 */
.song-table-wrap { background: #fff; border-radius: 8px; overflow: hidden; }
.song-table-header {
  display: flex; align-items: center;
  padding: 10px 16px; font-size: 12px; color: #999;
  background: #fafafa; border-bottom: 1px solid #f0f0f0;
}
.song-row {
  display: flex; align-items: center; padding: 8px 16px;
  font-size: 13px; cursor: pointer; transition: background 0.15s;
}
.song-row:hover { background: #f5f5f5; }
.song-row.even { background: #fafafa; }
.song-row.even:hover { background: #f0f0f0; }
.col-num { width: 40px; text-align: center; color: #bbb; flex-shrink: 0; }
.col-info { flex: 1; min-width: 0; }
.col-genre { width: 180px; flex-shrink: 0; }
.col-time { width: 160px; color: #999; font-size: 12px; flex-shrink: 0; }
.col-action { width: 200px; text-align: right; flex-shrink: 0; display: flex; gap: 6px; justify-content: flex-end; }
.song-row-info { display: flex; align-items: center; gap: 10px; }
.row-cover { width: 40px; height: 40px; border-radius: 4px; flex-shrink: 0; }
.row-cover-fb {
  width: 40px; height: 40px;
  display: flex; align-items: center; justify-content: center;
  background: #f0f2f5; border-radius: 4px; font-size: 18px;
}
.row-title { font-weight: 500; color: #333; }
.row-author { font-size: 12px; color: #999; margin-top: 2px; }
.genre-tag {
  display: inline-block;
  padding: 1px 8px; border-radius: 10px; font-size: 11px;
  color: #0aa8c0; background: rgba(10,168,192,0.08);
  margin-right: 4px;
}
.pagination-wrap { margin-top: 24px; display: flex; justify-content: center; }
</style>
