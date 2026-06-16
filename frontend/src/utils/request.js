import axios from 'axios'
import { ElMessage } from 'element-plus'

const request = axios.create({
  baseURL: '/api',
  timeout: 10000
})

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

// 响应拦截器 - 统一处理返回值
request.interceptors.response.use(
  (response) => {
    const res = response.data
    if (res.code !== 200) {
      // Token无效时自动清除并提示重新登录
      if (res.code === 401 || (res.detail && res.detail.includes('token'))) {
        localStorage.removeItem('token')
        localStorage.removeItem('userInfo')
        ElMessage.warning('登录已过期，请重新登录')
        setTimeout(() => {
          window.location.href = '/'
        }, 1500)
        return Promise.reject(new Error(res.message))
      }
      ElMessage.error(res.message || '请求失败')
      return Promise.reject(new Error(res.message))
    }
    return res
  },
  (error) => {
    // 处理HTTP错误
    if (error.response?.status === 401) {
      localStorage.removeItem('token')
      localStorage.removeItem('userInfo')
      ElMessage.warning('登录已过期，请重新登录')
      setTimeout(() => {
        window.location.href = '/'
      }, 1500)
    } else {
      const msg = error.response?.data?.detail || error.response?.data?.message || '网络错误，请检查后端是否启动'
      ElMessage.error(msg)
    }
    return Promise.reject(error)
  }
)

export default request
