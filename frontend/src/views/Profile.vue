<template>
  <div class="profile-container">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>👤 个人中心</span>
        </div>
      </template>

      <el-form :model="form" label-width="100px" style="max-width: 500px; margin: 0 auto;">
        <el-form-item label="用户名">
          <el-input v-model="form.username" disabled />
        </el-form-item>

        <el-form-item label="手机号">
          <el-input v-model="form.phone" disabled />
        </el-form-item>

        <el-form-item label="昵称">
          <el-input v-model="form.nickname" placeholder="请输入昵称" />
        </el-form-item>

        <el-form-item label="简介">
          <el-input v-model="form.bio" type="textarea" :rows="4" placeholder="介绍一下自己..." />
        </el-form-item>

        <el-form-item>
          <el-button type="primary" @click="handleSave" :loading="saving">保存修改</el-button>
          <el-button type="danger" @click="handleLogout">退出登录</el-button>
        </el-form-item>
      </el-form>

      <el-divider />

      <div style="text-align: center;">
        <el-button type="primary" @click="$router.push('/main/history')">
          查看听歌记录 →
        </el-button>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useUserStore } from '@/stores/user.js'

const router = useRouter()
const userStore = useUserStore()
const saving = ref(false)

const form = reactive({
  username: '',
  phone: '',
  nickname: '',
  bio: ''
})

onMounted(async () => {
  try {
    const res = await userStore.getProfile()
    if (res.code === 200) {
      Object.assign(form, res.data)
    }
  } catch (error) {
    ElMessage.error('加载个人信息失败')
  }
})

const handleSave = async () => {
  saving.value = true
  try {
    const res = await userStore.updateProfile({
      nickname: form.nickname,
      bio: form.bio
    })
    if (res.code === 200) {
      ElMessage.success('保存成功')
      userStore.setUserInfo(res.data)
    }
  } catch (error) {
    ElMessage.error('保存失败')
  } finally {
    saving.value = false
  }
}

const handleLogout = () => {
  userStore.logout()
  ElMessage.success('已退出登录')
  router.push('/')
}
</script>

<style scoped>
.profile-container { max-width: 800px; margin: 0 auto; }
.card-header { display: flex; justify-content: space-between; align-items: center; font-size: 18px; font-weight: bold; }
</style>
