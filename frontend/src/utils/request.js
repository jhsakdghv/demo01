import axios from 'axios'
import { ElMessage } from 'element-plus'

const request = axios.create({
  baseURL: '/api',
  timeout: 10000
})

// 防止多个请求同时触发刷新
let isRefreshing = false
let refreshQueue = []

const processQueue = (error, token = null) => {
  refreshQueue.forEach(({ resolve, reject }) => {
    if (error) reject(error)
    else resolve(token)
  })
  refreshQueue = []
}

const redirectToLogin = () => {
  localStorage.removeItem('token')
  localStorage.removeItem('refreshToken')
  localStorage.removeItem('userInfo')
  ElMessage.warning('登录已过期，请重新登录')
  setTimeout(() => { window.location.href = '/' }, 1500)
}

// 请求拦截器 - 自动带上 token
request.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('token')
    if (token && token !== 'undefined' && token !== 'null') {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => Promise.reject(error)
)

// 响应拦截器 - 统一处理返回值 + 自动刷新 token
request.interceptors.response.use(
  (response) => {
    const res = response.data
    if (res.code !== 200) {
      // 只有 token 相关的 401 才跳转登录页，登录接口的 401（用户名或密码错误）不跳转
      const isTokenError = res.detail && (
        res.detail.includes('token') || res.detail.includes('Token')
      )
      if (res.code === 401 && isTokenError) {
        redirectToLogin()
        return Promise.reject(new Error(res.message || 'token 已过期'))
      }
      ElMessage.error(res.message || '请求失败')
      return Promise.reject(new Error(res.message))
    }
    return res
  },
  async (error) => {
    const originalRequest = error.config

    // HTTP 401 — 尝试刷新 token
    if (error.response?.status === 401 && !originalRequest._retry) {
      const refreshToken = localStorage.getItem('refreshToken')
      if (!refreshToken) {
        redirectToLogin()
        return Promise.reject(error)
      }

      if (isRefreshing) {
        // 已有刷新请求在进行，排队等待
        return new Promise((resolve, reject) => {
          refreshQueue.push({ resolve, reject })
        }).then(token => {
          originalRequest.headers.Authorization = `Bearer ${token}`
          return request(originalRequest)
        })
      }

      originalRequest._retry = true
      isRefreshing = true

      try {
        const res = await axios.post('/api/user/token/refresh/', {
          refresh: refreshToken
        })
        if (res.data.code === 200) {
          const newToken = res.data.data.token
          const newRefresh = res.data.data.refresh
          localStorage.setItem('token', newToken)
          localStorage.setItem('refreshToken', newRefresh)
          originalRequest.headers.Authorization = `Bearer ${newToken}`
          processQueue(null, newToken)
          return request(originalRequest)
        }
        throw new Error('refresh failed')
      } catch (refreshError) {
        processQueue(refreshError, null)
        redirectToLogin()
        return Promise.reject(refreshError)
      } finally {
        isRefreshing = false
      }
    }

    // 其他 HTTP 错误
    if (error.response?.status === 401) {
      redirectToLogin()
    } else {
      const msg = error.response?.data?.detail || error.response?.data?.message || '网络错误，请检查后端是否启动'
      ElMessage.error(msg)
    }
    return Promise.reject(error)
  }
)

// 从歌曲 intro 字段解析时长（秒），如 "3分45秒" → 225
export function parseDuration(song) {
  if (!song) return 180
  const intro = song.intro || ''
  const match = intro.match(/(\d+)分(\d+)秒/)
  if (match) return parseInt(match[1]) * 60 + parseInt(match[2])
  return 180 // 默认3分钟
}

export default request
