<template>
  <div class="profile-container">
    <el-card class="profile-card">
      <template #header>
        <div class="card-header"><span>👤 个人中心</span></div>
      </template>

      <el-form :model="form" :rules="rules" ref="formRef" label-width="80px">
        <el-form-item label="用户名">
          <el-input v-model="form.username" disabled />
        </el-form-item>
        <el-form-item label="手机号">
          <el-input v-model="form.phone" disabled />
        </el-form-item>
        <el-form-item label="昵称" prop="nickname">
          <el-input v-model="form.nickname" placeholder="请输入昵称" />
        </el-form-item>
        <el-form-item label="简介" prop="bio">
          <el-input v-model="form.bio" type="textarea" :rows="3" placeholder="介绍一下自己..." />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="handleSave" :loading="saving">保存修改</el-button>
          <el-button type="danger" plain @click="handleLogout">退出登录</el-button>
        </el-form-item>
      </el-form>

      <el-divider />

      <div class="actions">
        <el-button type="primary" @click="$router.push('/history')">
          查看听歌记录 →
        </el-button>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useUserStore } from '@/stores/user'

const router = useRouter()
const userStore = useUserStore()
const formRef = ref()
const saving = ref(false)

const form = reactive({ username: '', phone: '', nickname: '', bio: '' })

onMounted(async () => {
  await userStore.getProfile()
  Object.assign(form, userStore.userInfo)
})

const handleSave = async () => {
  saving.value = true
  try {
    const res = await userStore.updateProfile({ nickname: form.nickname, bio: form.bio })
    if (res.code === 200) ElMessage.success('保存成功')
  } finally { saving.value = false }
}

const handleLogout = () => {
  ElMessageBox.confirm('确定要退出登录吗？', '提示', { confirmButtonText: '确定', cancelButtonText: '取消', type: 'warning' })
    .then(() => { userStore.logout(); ElMessage.success('已退出'); router.push('/login') })
    .catch(() => {})
}
</script>

<style scoped>
.profile-container { max-width: 600px; margin: 40px auto; padding: 0 20px; }
.card-header { font-size: 18px; font-weight: bold; }
.actions { text-align: center; margin-top: 10px; }
</style>
