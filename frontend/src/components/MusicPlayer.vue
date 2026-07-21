<template>
  <div v-if="player.hasSong" class="music-player">
    <!-- 隐藏音频 -->
    <audio ref="audioRef" :src="player.getAudioUrl(player.currentSong)"
      @timeupdate="onTimeUpdate" @loadedmetadata="onLoadedMetadata"
      @ended="player.onEnded" @play="player.onPlay" @pause="player.onPause" />

    <!-- 进度条 -->
    <div class="progress-bar" @click="onProgressClick">
      <div class="progress-fill" :style="{ width: player.progress + '%' }" />
    </div>

    <!-- 主体（点击打开全屏） -->
    <div class="player-body" @click="player.toggleFullScreen()">
      <!-- 左：歌曲信息 -->
      <div class="player-left">
        <el-image :src="player.currentSong?.picurl" fit="cover" class="cover">
          <template #error><div class="cover-fb">🎵</div></template>
        </el-image>
        <div class="song-info">
          <div class="title">{{ player.currentSong?.title || '未知歌曲' }}</div>
          <div class="author">{{ player.currentSong?.author || '未知歌手' }}</div>
        </div>
      </div>

      <!-- 中：控制 -->
      <div class="player-center" @click.stop>
        <span class="ctrl-icon" @click="player.prev()"><el-icon :size="20"><ArrowLeft /></el-icon></span>
        <span class="play-btn" @click="player.togglePlay()">
          <el-icon :size="22"><VideoPause v-if="player.isPlaying" /><VideoPlay v-else /></el-icon>
        </span>
        <span class="ctrl-icon" @click="player.next()"><el-icon :size="20"><ArrowRight /></el-icon></span>
      </div>

      <!-- 右：倍速 + 喜欢 + 音量 -->
      <div class="player-right" @click.stop>
        <span class="speed-btn" @click="cycleSpeed">
          {{ speedLabel }}
        </span>
        <span class="like-btn" @click="toggleLike">
          <el-icon :size="18" :color="player.isLiked ? '#0aa8c0' : '#999'">
            <StarFilled v-if="player.isLiked" /><Star v-else />
          </el-icon>
        </span>
        <span class="volume-label">🔊</span>
        <el-slider :model-value="player.volume * 100" :min="0" :max="100"
          size="small" class="volume-slider" @update:model-value="onVolumeChange" />
      </div>
    </div>

    <!-- ===== 全屏播放器 ===== -->
    <Teleport to="body">
      <div v-if="player.showFullScreen" class="fullscreen-overlay" @click="player.toggleFullScreen()">
        <div class="fs-container" @click.stop>
          <!-- 关闭按钮 -->
          <span class="fs-close" @click="player.toggleFullScreen()">✕</span>

          <!-- 专辑封面 -->
          <div class="fs-cover">
            <el-image :src="player.currentSong?.picurl" fit="cover" class="fs-cover-img">
              <template #error><div class="fs-cover-fb">🎵</div></template>
            </el-image>
          </div>

          <!-- 歌曲信息 -->
          <div class="fs-info">
            <div class="fs-title">{{ player.currentSong?.title || '未知歌曲' }}</div>
            <div class="fs-author">{{ player.currentSong?.author || '未知歌手' }}</div>
          </div>

          <!-- 进度条 -->
          <div class="fs-progress" @click="onProgressClick">
            <div class="fs-progress-bg">
              <div class="fs-progress-fill" :style="{ width: player.progress + '%' }" />
            </div>
            <div class="fs-time">
              <span>{{ player.formatTime(player.currentTime) }}</span>
              <span>{{ player.formatTime(player.duration) }}</span>
            </div>
          </div>

          <!-- 控制按钮 -->
          <div class="fs-controls">
            <span class="fs-icon" @click="player.prev()"><el-icon :size="24"><ArrowLeft /></el-icon></span>
            <span class="fs-play" @click="player.togglePlay()">
              <el-icon :size="32"><VideoPause v-if="player.isPlaying" /><VideoPlay v-else /></el-icon>
            </span>
            <span class="fs-icon" @click="player.next()"><el-icon :size="24"><ArrowRight /></el-icon></span>
          </div>

          <!-- 操作按钮 -->
          <div class="fs-actions">
            <span class="fs-action-btn" @click="toggleLike">
              <el-icon :size="20" :color="player.isLiked ? '#0aa8c0' : '#666'">
                <StarFilled v-if="player.isLiked" /><Star v-else />
              </el-icon>
              <span>{{ player.isLiked ? '已喜欢' : '喜欢' }}</span>
            </span>
            <span class="fs-action-btn" @click="cycleSpeed" style="margin-left:12px">
              <span style="font-weight:700">{{ speedLabel }}</span>
              <span>倍速</span>
            </span>
          </div>
        </div>
      </div>
    </Teleport>
  </div>
</template>

<script setup>
import { ref, watch, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { VideoPlay, VideoPause, ArrowLeft, ArrowRight, Star, StarFilled } from '@element-plus/icons-vue'
import { usePlayerStore } from '@/stores/player.js'
import request from '@/utils/request.js'

const player = usePlayerStore()
const audioRef = ref(null)

// 倍速
const speeds = [0.5, 0.75, 1.0, 1.25, 1.5, 2.0]
const speedIdx = ref(2) // 默认 1x
const speedLabel = ref('1x')

const cycleSpeed = () => {
  speedIdx.value = (speedIdx.value + 1) % speeds.length
  const rate = speeds[speedIdx.value]
  speedLabel.value = rate + 'x'
  if (audioRef.value) {
    audioRef.value.playbackRate = rate
  }
}

onMounted(() => { if (audioRef.value) player.setAudio(audioRef.value) })
watch(audioRef, (el) => { if (el) player.setAudio(el) })
watch(() => player.volume, (vol) => { if (audioRef.value) audioRef.value.volume = vol })

const onTimeUpdate = () => { if (audioRef.value) player.onTimeUpdate(audioRef.value.currentTime) }
const onLoadedMetadata = () => {
  if (audioRef.value) {
    player.onDurationChange(audioRef.value.duration)
    audioRef.value.volume = player.volume
  }
}
const onProgressClick = (e) => {
  const rect = e.currentTarget.getBoundingClientRect()
  player.seekTo(((e.clientX - rect.left) / rect.width) * 100)
}
const onVolumeChange = (val) => player.setVolume(val / 100)

// 喜欢/取消喜欢
const toggleLike = async () => {
  const song = player.currentSong
  if (!song) return
  try {
    const res = await request.post(`/user/songs/${song.id}/like/`)
    if (res.code === 200) {
      player.setLiked(res.data.liked)
      ElMessage.success(res.data.liked ? '已喜欢' : '已取消喜欢')
    }
  } catch { ElMessage.error('操作失败') }
}

// 歌曲切换时检查是否已喜欢
watch(() => player.currentSong, async (song) => {
  if (!song) return
  try {
    const res = await request.get('/user/likes/', { params: { page_size: 9999 } })
    if (res.code === 200) {
      const ids = new Set(res.data.list.map(l => l.song))
      player.setLiked(ids.has(song.id))
    }
  } catch { player.setLiked(false) }
})
</script>

<style scoped>
.music-player {
  position: fixed; bottom: 0; left: 0; right: 0;
  height: 64px; background: #fff;
  border-top: 1px solid #e8e8e8;
  box-shadow: 0 -2px 10px rgba(0,0,0,0.05);
  z-index: 1000; display: flex; flex-direction: column;
}
.progress-bar { height: 3px; background: #e8e8e8; cursor: pointer; flex-shrink: 0; }
.progress-fill { height: 100%; background: #0aa8c0; transition: width 0.15s linear; }
.player-body {
  flex: 1; display: flex; align-items: center; padding: 0 16px; cursor: pointer;
}
.player-left { display: flex; align-items: center; gap: 10px; width: 220px; flex-shrink: 0; }
.cover { width: 40px; height: 40px; border-radius: 4px; flex-shrink: 0; }
.cover-fb { width:40px;height:40px;display:flex;align-items:center;justify-content:center;background:#f0f2f5;border-radius:4px;font-size:18px }
.song-info { overflow: hidden; min-width: 0; }
.title { font-size:13px;font-weight:500;color:#333;white-space:nowrap;overflow:hidden;text-overflow:ellipsis }
.author { font-size:11px;color:#999;margin-top:2px }
.player-center { flex:1;display:flex;justify-content:center;align-items:center;gap:18px }
.ctrl-icon { color:#666;cursor:pointer;padding:4px }
.ctrl-icon:hover { color:#0aa8c0 }
.play-btn { width:34px;height:34px;border-radius:50%;background:#0aa8c0;color:#fff;display:flex;align-items:center;justify-content:center;cursor:pointer }
.play-btn:hover { background:#0891a6 }
.player-right { width:220px;display:flex;align-items:center;justify-content:flex-end;gap:6px;flex-shrink:0 }
.speed-btn {
  padding: 2px 8px; border-radius: 10px;
  font-size: 11px; font-weight: 700; color: #0aa8c0;
  background: rgba(10,168,192,0.08); border: 1px solid rgba(10,168,192,0.2);
  cursor: pointer; user-select: none; white-space: nowrap;
  transition: all 0.15s;
}
.speed-btn:hover { background: rgba(10,168,192,0.15); }
.like-btn { cursor:pointer;padding:4px;display:flex;align-items:center }
.volume-label { flex-shrink:0 }
.volume-slider { width:60px }

/* ===== 全屏播放器 ===== */
.fullscreen-overlay {
  position: fixed; inset: 0;
  background: rgba(0,0,0,0.6);
  backdrop-filter: blur(20px);
  z-index: 9999;
  display: flex; align-items: center; justify-content: center;
}
.fs-container {
  position: relative;
  width: 420px;
  background: #fff;
  border-radius: 16px;
  padding: 40px 36px 32px;
  text-align: center;
  box-shadow: 0 20px 60px rgba(0,0,0,0.2);
}
.fs-close {
  position: absolute; top: 14px; right: 18px;
  font-size: 20px; color: #999; cursor: pointer;
}
.fs-close:hover { color: #333; }

.fs-cover { width: 260px; height: 260px; margin: 0 auto 20px; border-radius: 12px; overflow: hidden; box-shadow: 0 8px 30px rgba(0,0,0,0.12); }
.fs-cover-img { width:100%;height:100% }
.fs-cover-img :deep(img) { width:100%;height:100%;object-fit:cover }
.fs-cover-fb { width:100%;height:100%;display:flex;align-items:center;justify-content:center;background:#f0f2f5;font-size:80px;color:#ccc }
.fs-info { margin-bottom: 20px; }
.fs-title { font-size: 20px; font-weight: 600; color: #222; margin-bottom: 6px; }
.fs-author { font-size: 14px; color: #999; }

.fs-progress { margin-bottom: 16px; }
.fs-progress-bg { height: 4px; background: #e8e8e8; border-radius: 2px; cursor: pointer; }
.fs-progress-fill { height: 100%; background: #0aa8c0; border-radius: 2px; transition: width 0.15s linear; }
.fs-time { display: flex; justify-content: space-between; margin-top: 6px; font-size: 11px; color: #bbb; font-variant-numeric: tabular-nums; }

.fs-controls { display: flex; align-items: center; justify-content: center; gap: 28px; margin-bottom: 20px; }
.fs-icon { color: #666; cursor: pointer; padding: 6px; }
.fs-icon:hover { color: #0aa8c0; }
.fs-play { width: 56px; height: 56px; border-radius: 50%; background: #0aa8c0; color: #fff; display: flex; align-items: center; justify-content: center; cursor: pointer; }
.fs-play:hover { background: #0891a6; }

.fs-actions { display: flex; justify-content: center; }
.fs-action-btn {
  display: flex; align-items: center; gap: 6px;
  padding: 8px 20px; border-radius: 20px;
  border: 1px solid #e8e8e8; cursor: pointer; font-size: 13px; color: #666;
  transition: all 0.15s;
}
.fs-action-btn:hover { border-color: #0aa8c0; color: #0aa8c0; }
</style>
