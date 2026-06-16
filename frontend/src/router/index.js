import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  // 登录注册页（未登录时访问）
  {
    path: '/',
    name: 'LoginRegister',
    component: () => import('@/views/LoginRegister.vue'),
    meta: { requiresAuth: false }
  },

  // 主布局（登录后访问）
  {
    path: '/main',
    component: () => import('@/views/MainLayout.vue'),
    meta: { requiresAuth: true },
    children: [
      {
        path: 'dashboard',
        name: 'Dashboard',
        component: () => import('@/views/Dashboard.vue'),
        meta: { title: '首页' }
      },
      {
        path: 'collaborative',
        name: 'CollaborativeFiltering',
        component: () => import('@/views/CollaborativeFiltering.vue'),
        meta: { title: '协同过滤' }
      },
      {
        path: 'deeplearning',
        name: 'DeepLearning',
        component: () => import('@/views/DeepLearning.vue'),
        meta: { title: '深度学习' }
      },
      {
        path: 'feature',
        name: 'FeatureExtraction',
        component: () => import('@/views/FeatureExtraction.vue'),
        meta: { title: '特征提取' }
      },
      {
        path: 'prediction',
        name: 'Prediction',
        component: () => import('@/views/Prediction.vue'),
        meta: { title: '预测音乐' }
      },
      {
        path: 'visualization',
        name: 'Visualization',
        component: () => import('@/views/Visualization.vue'),
        meta: { title: '结果可视化' }
      },
      {
        path: 'profile',
        name: 'Profile',
        component: () => import('@/views/Profile.vue'),
        meta: { title: '个人中心' }
      },
      {
        path: 'history',
        name: 'History',
        component: () => import('@/views/History.vue'),
        meta: { title: '听歌历史' }
      }
    ]
  }
]

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes
})

// 路由守卫 - 检查登录状态
router.beforeEach((to, from, next) => {
  const token = localStorage.getItem('token')

  if (to.meta.requiresAuth && !token) {
    // 需要登录但未登录，跳转到登录页
    next('/')
  } else if (!to.meta.requiresAuth && token) {
    // 已登录但访问登录页，跳转到首页
    next('/main/dashboard')
  } else {
    next()
  }
})

export default router
