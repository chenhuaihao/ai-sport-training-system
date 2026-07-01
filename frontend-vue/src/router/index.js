import { createRouter, createWebHistory } from 'vue-router'
import DashboardView from '../views/DashboardView.vue'
import HistoryView from '../views/HistoryView.vue'
import LoginView from '../views/LoginView.vue'
import MyHistoryView from '../views/MyHistoryView.vue'
import MyVideosView from '../views/MyVideosView.vue'
import ReportsView from '../views/ReportsView.vue'
import StudentsView from '../views/StudentsView.vue'
import VideosView from '../views/VideosView.vue'
import { fetchUserInfo, getAuthToken, useAuth } from '../composables/useAuth.js'

const routes = [
  {
    path: '/login',
    name: 'login',
    component: LoginView,
    meta: { title: '登录', public: true, layout: 'blank' },
  },
  {
    path: '/',
    redirect: '/dashboard',
  },
  {
    path: '/dashboard',
    name: 'dashboard',
    component: DashboardView,
    meta: { title: '数据总览', roles: ['teacher', 'student'] },
  },
  {
    path: '/students',
    name: 'students',
    component: StudentsView,
    meta: { title: '学生管理', roles: ['teacher'] },
  },
  {
    path: '/videos',
    name: 'videos',
    component: VideosView,
    meta: { title: '视频管理', roles: ['teacher'] },
  },
  {
    path: '/history',
    name: 'history',
    component: HistoryView,
    meta: { title: '历史成绩', roles: ['teacher'] },
  },
  {
    path: '/reports',
    name: 'reports',
    component: ReportsView,
    meta: { title: '模型中心', roles: ['teacher'] },
  },
  {
    path: '/my-videos',
    name: 'my-videos',
    component: MyVideosView,
    meta: { title: '我的训练视频', roles: ['student'] },
  },
  {
    path: '/my-history',
    name: 'my-history',
    component: MyHistoryView,
    meta: { title: '我的历史成绩', roles: ['student'] },
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach(async (to) => {
  document.title = to.meta?.title ? `${to.meta.title} - AI 智能体育训练系统` : 'AI 智能体育训练系统'

  const authToken = getAuthToken()
  const { user } = useAuth()

  if (to.meta?.public) {
    if (authToken) {
      try {
        if (!user.value?.role) {
          await fetchUserInfo()
        }
        return user.value?.role === 'teacher' ? '/students' : '/my-videos'
      } catch {
        return true
      }
    }
    return true
  }

  if (!authToken) {
    return '/login'
  }

  if (!user.value?.role) {
    try {
      await fetchUserInfo()
    } catch {
      return '/login'
    }
  }

  const role = user.value?.role
  if (to.meta?.roles && !to.meta.roles.includes(role)) {
    return role === 'student' ? '/my-videos' : '/dashboard'
  }

  return true
})

export default router
