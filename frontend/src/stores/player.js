import { defineStore } from 'pinia'
import { ref, computed } from 'vue'

/**
 * 音乐播放器状态管理
 * 全局管理当前播放的歌曲、播放列表和播放状态
 */
export const usePlayerStore = defineStore('player', () => {
  // ===== 状态 =====
  const currentSong = ref(null)       // 当前播放的歌曲对象
  const playlist = ref([])            // 播放列表
  const currentIndex = ref(-1)        // 当前歌曲在列表中的索引
  const isPlaying = ref(false)        // 是否正在播放
  const showFullScreen = ref(false)   // 全屏播放器
  const isLiked = ref(false)          // 当前歌曲是否已喜欢
  const volume = ref(0.7)             // 音量 0-1
  const currentTime = ref(0)          // 当前播放时间（秒）
  const duration = ref(0)             // 总时长（秒）
  const audio = ref(null)             // Audio 实例引用（由组件设置）

  // ===== 计算属性 =====
  const hasSong = computed(() => currentSong.value !== null)
  const hasPrev = computed(() => playlist.value.length > 1 && currentIndex.value > 0)
  const hasNext = computed(() => playlist.value.length > 1 && currentIndex.value < playlist.value.length - 1)

  /** 从歌曲数据中提取可播放的音频 URL */
  const getAudioUrl = (song) => {
    // NetEase outchain API — 从歌曲 ID 构建直接播放链接
    if (song.id) {
      return `https://music.163.com/song/media/outer/url?id=${song.id}.mp3`
    }
    // 兜底：尝试从 outline 字段提取
    if (song.outline) {
      const match = song.outline.match(/id=(\d+)/)
      if (match) {
        return `https://music.163.com/song/media/outer/url?id=${match[1]}.mp3`
      }
      return song.outline
    }
    return ''
  }

  /** 格式化时间为 mm:ss */
  const formatTime = (seconds) => {
    if (!seconds || isNaN(seconds)) return '00:00'
    const m = Math.floor(seconds / 60)
    const s = Math.floor(seconds % 60)
    return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`
  }

  /** 当前播放进度百分比 */
  const progress = computed(() => {
    if (!duration.value) return 0
    return (currentTime.value / duration.value) * 100
  })

  // ===== 方法 =====

  /** 设置 Audio 实例引用 */
  const setAudio = (el) => {
    audio.value = el
  }

  /** 播放指定歌曲 */
  const play = (song) => {
    if (!song) return
    currentSong.value = song

    // 如果歌曲不在当前列表中，添加到列表
    const idx = playlist.value.findIndex(s => s.id === song.id)
    if (idx === -1) {
      playlist.value.push(song)
      currentIndex.value = playlist.value.length - 1
    } else {
      currentIndex.value = idx
    }

    // 播放下标立即开始加载
    const url = getAudioUrl(song)
    if (audio.value) {
      audio.value.src = url
      audio.value.play().catch(() => {
        // 浏览器可能阻止自动播放
        isPlaying.value = false
      })
      isPlaying.value = true
    }
  }

  /** 播放 / 暂停切换 */
  const togglePlay = () => {
    if (!audio.value || !currentSong.value) return
    if (isPlaying.value) {
      audio.value.pause()
      isPlaying.value = false
    } else {
      audio.value.play().catch(() => {})
      isPlaying.value = true
    }
  }

  /** 上一首 */
  const prev = () => {
    if (!hasPrev.value) {
      // 循环到最后一首
      currentIndex.value = playlist.value.length - 1
    } else {
      currentIndex.value--
    }
    const song = playlist.value[currentIndex.value]
    play(song)
  }

  /** 下一首 */
  const next = () => {
    if (!hasNext.value) {
      // 循环到第一首
      currentIndex.value = 0
    } else {
      currentIndex.value++
    }
    const song = playlist.value[currentIndex.value]
    play(song)
  }

  /** 设置音量 */
  const setVolume = (val) => {
    volume.value = Math.max(0, Math.min(1, val))
    if (audio.value) {
      audio.value.volume = volume.value
    }
  }

  /** 跳转到指定时间 */
  const seekTo = (percent) => {
    if (!audio.value || !duration.value) return
    const time = (percent / 100) * duration.value
    audio.value.currentTime = time
    currentTime.value = time
  }

  /** Audio 事件回调 */
  const onTimeUpdate = (time) => {
    currentTime.value = time
  }

  const onDurationChange = (dur) => {
    duration.value = dur
  }

  const onEnded = () => {
    // 自动播放下一首
    if (hasNext.value) {
      next()
    } else if (playlist.value.length > 0) {
      // 循环到第一首
      currentIndex.value = 0
      play(playlist.value[0])
    } else {
      isPlaying.value = false
    }
  }

  const onPlay = () => {
    isPlaying.value = true
  }

  const onPause = () => {
    isPlaying.value = false
  }

  /** 设置播放列表并播放指定歌曲 */
  const setPlaylistAndPlay = (songs, startSong) => {
    playlist.value = songs
    play(startSong || songs[0])
  }

  /** 全屏播放器开关 */
  const toggleFullScreen = () => {
    showFullScreen.value = !showFullScreen.value
  }

  /** 设置当前歌曲喜欢状态 */
  const setLiked = (val) => {
    isLiked.value = val
  }

  return {
    // 状态
    currentSong,
    playlist,
    currentIndex,
    isPlaying,
    showFullScreen,
    isLiked,
    volume,
    currentTime,
    duration,
    audio,
    // 计算
    hasSong,
    hasPrev,
    hasNext,
    progress,
    formatTime,
    getAudioUrl,
    // 方法
    setAudio,
    play,
    togglePlay,
    prev,
    next,
    setVolume,
    seekTo,
    onTimeUpdate,
    onDurationChange,
    onEnded,
    onPlay,
    onPause,
    setPlaylistAndPlay,
    toggleFullScreen,
    setLiked,
  }
})
