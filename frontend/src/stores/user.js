import { defineStore } from 'pinia'
import request from '@/utils/request.js'

export const useUserStore = defineStore('user', {
  // 状态
  state: () => ({
    token: localStorage.getItem('token') || '',
    userInfo: JSON.parse(localStorage.getItem('userInfo') || '{}')
  }),

  // 计算属性
  getters: {
    isLoggedIn: (state) => !!state.token
  },

  // 方法
  actions: {
    // 保存 token
    setToken(token) {
      this.token = token
      localStorage.setItem('token', token)
    },

    // 保存用户信息
    setUserInfo(info) {
      this.userInfo = info
      localStorage.setItem('userInfo', JSON.stringify(info))
    },

    // 登录
    async login(data) {
      const res = await request.post('/user/login/', data)
      if (res.code === 200) {
        this.setToken(res.data.token)
        if (res.data.refresh) {
          localStorage.setItem('refreshToken', res.data.refresh)
        }
        this.setUserInfo(res.data.user)
      }
      return res
    },

    // 注册
    async register(data) {
      // 字段名转换: 前端驼峰 → 后端蛇形
      const payload = {
        username: data.username,
        phone: data.phone,
        password: data.password,
        confirm_password: data.confirmPassword,
        nickname: data.nickname,
      }
      return await request.post('/user/register/', payload)
    },

    // 获取个人信息
    async getProfile() {
      const res = await request.get('/user/profile/')
      if (res.code === 200) {
        this.setUserInfo(res.data)
      }
      return res
    },
    // 更新个人信息
    async updateProfile(data) {
      return await request.put('/user/profile/', data)
    },


    // 退出登录
    logout() {
      this.token = ''
      this.userInfo = {}
      localStorage.removeItem('token')
      localStorage.removeItem('refreshToken')
      localStorage.removeItem('userInfo')
    }
  }
})
