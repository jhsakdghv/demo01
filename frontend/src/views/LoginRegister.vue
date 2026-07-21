<template>
  <div class="login-page">
    <!-- 背景装饰 -->
    <div class="bg-decor">
      <div class="decor-circle circle-1" />
      <div class="decor-circle circle-2" />
    </div>

    <!-- 卡片 -->
    <div class="login-card">
      <!-- Logo -->
      <div class="card-logo">
        <div class="logo-icon">🎵</div>
        <h1>音乐推荐</h1>
        <p>发现你的音乐世界</p>
      </div>

      <!-- 切换 -->
      <div class="tab-switch">
        <span :class="['tab', { active: activeTab === 'login' }]" @click="activeTab = 'login'">登录</span>
        <span class="tab-div">|</span>
        <span :class="['tab', { active: activeTab === 'register' }]" @click="activeTab = 'register'">注册</span>
      </div>

      <!-- 登录表单 -->
      <form v-if="activeTab === 'login'" @submit.prevent="handleLogin">
        <div class="input-group">
          <el-input
            v-model="loginForm.username"
            placeholder="用户名"
            size="large"
            :prefix-icon="User"
            class="custom-input"
          />
        </div>
        <div class="input-group">
          <el-input
            v-model="loginForm.password"
            type="password"
            placeholder="密码"
            size="large"
            :prefix-icon="Lock"
            show-password
            class="custom-input"
          />
        </div>
        <el-button
          type="primary"
          size="large"
          class="submit-btn"
          :loading="loading"
          @click="handleLogin"
        >
          登 录
        </el-button>
      </form>

      <!-- 注册表单 -->
      <form v-else @submit.prevent="handleRegister">
        <div class="input-group">
          <el-input
            v-model="registerForm.username"
            placeholder="用户名"
            size="large"
            :prefix-icon="User"
            class="custom-input"
          />
        </div>
        <div class="input-group">
          <el-input
            v-model="registerForm.phone"
            placeholder="手机号"
            size="large"
            :prefix-icon="Phone"
            class="custom-input"
          />
        </div>
        <div class="input-group">
          <el-input
            v-model="registerForm.password"
            type="password"
            placeholder="密码"
            size="large"
            :prefix-icon="Lock"
            show-password
            class="custom-input"
          />
        </div>
        <div class="input-group">
          <el-input
            v-model="registerForm.confirmPassword"
            type="password"
            placeholder="确认密码"
            size="large"
            :prefix-icon="Lock"
            show-password
            class="custom-input"
          />
        </div>
        <div class="input-group">
          <el-input
            v-model="registerForm.nickname"
            placeholder="昵称（可选）"
            size="large"
            :prefix-icon="Avatar"
            class="custom-input"
          />
        </div>
        <el-button
          type="primary"
          size="large"
          class="submit-btn"
          :loading="loading"
          @click="handleRegister"
        >
          注 册
        </el-button>
      </form>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { User, Lock, Phone, Avatar } from '@element-plus/icons-vue'
import { useUserStore } from '@/stores/user.js'

const router = useRouter()
const userStore = useUserStore()
const activeTab = ref('login')
const loading = ref(false)

const loginForm = reactive({ username: '', password: '' })

const registerForm = reactive({
  username: '', phone: '', password: '', confirmPassword: '', nickname: ''
})

const handleLogin = async () => {
  if (!loginForm.username || !loginForm.password) {
    ElMessage.warning('请输入用户名和密码'); return
  }
  loading.value = true
  try {
    const res = await userStore.login(loginForm)
    if (res.code === 200) {
      ElMessage.success('登录成功！')
      router.push('/main/dashboard')
    }
  } finally { loading.value = false }
}

const handleRegister = async () => {
  if (!registerForm.username || !registerForm.phone || !registerForm.password || !registerForm.confirmPassword) {
    ElMessage.warning('请填写必填字段'); return
  }
  if (registerForm.password !== registerForm.confirmPassword) {
    ElMessage.error('两次密码不一致'); return
  }
  loading.value = true
  try {
    const res = await userStore.register(registerForm)
    if (res.code === 200) {
      ElMessage.success('注册成功！请登录')
      activeTab.value = 'login'
      loginForm.username = registerForm.username
    } else {
      ElMessage.error(res.message || '注册失败')
    }
  } catch (error) {
    const msg = error.response?.data?.errors
      ? Object.values(error.response.data.errors).flat().join(', ')
      : error.response?.data?.message || '注册失败'
    ElMessage.error(msg)
  } finally { loading.value = false }
}
</script>

<style scoped>
.login-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #f0f4f5;
  position: relative;
  overflow: hidden;
}

/* 背景装饰 */
.bg-decor { position: absolute; inset: 0; pointer-events: none; }
.decor-circle {
  position: absolute; border-radius: 50%; opacity: 0.04; background: #0aa8c0;
}
.circle-1 { width: 500px; height: 500px; top: -150px; right: -100px; }
.circle-2 { width: 350px; height: 350px; bottom: -80px; left: -80px; }

/* 卡片 */
.login-card {
  position: relative;
  width: 400px;
  background: #fff;
  border-radius: 12px;
  padding: 40px 36px;
  box-shadow: 0 20px 60px rgba(0,0,0,0.3);
}

/* Logo */
.card-logo { text-align: center; margin-bottom: 24px; }
.logo-icon { font-size: 40px; margin-bottom: 8px; }
.card-logo h1 { margin: 0; font-size: 22px; font-weight: 700; color: #222; }
.card-logo p { margin: 6px 0 0; font-size: 13px; color: #999; }

/* 切换标签 */
.tab-switch { text-align: center; margin-bottom: 24px; }
.tab {
  font-size: 16px; color: #999; cursor: pointer; padding: 0 12px;
  transition: color 0.2s;
}
.tab.active { color: #0aa8c0; font-weight: 600; }
.tab-div { color: #ddd; }

/* 输入 */
.input-group { margin-bottom: 14px; }
.custom-input :deep(.el-input__wrapper) {
  border-radius: 6px;
  background: #f8f8f8;
  box-shadow: none;
  border: 1px solid #eee;
}
.custom-input :deep(.el-input__wrapper:hover) { border-color: #ddd; }
.custom-input :deep(.el-input__wrapper.is-focus) {
  border-color: #0aa8c0;
  box-shadow: 0 0 0 2px rgba(10,168,192,0.1);
}

/* 提交按钮 */
.submit-btn {
  width: 100%;
  margin-top: 8px;
  height: 44px;
  font-size: 16px;
  border-radius: 22px;
  letter-spacing: 2px;
}
</style>
