import Vue from 'vue'
import Router from 'vue-router'
import store from '@/store'

Vue.use(Router)

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/Login'),
    meta: { title: '登录', noAuth: true }
  },
  {
    path: '/',
    component: () => import('@/views/Index'),
    redirect: '/dashboard',
    children: [
      {
        path: 'dashboard',
        name: 'Dashboard',
        component: () => import('@/views/Dashboard'),
        meta: { title: '数据总览', roles: ['teacher', 'student'] }
      },
      // 教师端页面
      {
        path: 'students',
        name: 'StuManage',
        component: () => import('@/views/teacher/StuManage'),
        meta: { title: '学生管理', roles: ['teacher'] }
      },
      {
        path: 'videos',
        name: 'VideoManage',
        component: () => import('@/views/teacher/VideoManage'),
        meta: { title: '视频管理', roles: ['teacher'] }
      },
      {
        path: 'teacher-history',
        name: 'TeacherHistory',
        component: () => import('@/views/teacher/History'),
        meta: { title: '历史成绩', roles: ['teacher'] }
      },
      // 学生端页面
      {
        path: 'my-videos',
        name: 'MyVideo',
        component: () => import('@/views/student/MyVideo'),
        meta: { title: '我的训练视频', roles: ['student'] }
      },
      {
        path: 'my-history',
        name: 'MyHistory',
        component: () => import('@/views/student/MyHistory'),
        meta: { title: '我的历史成绩', roles: ['student'] }
      },
      // 报告中心（教师专属）
      {
        path: 'reports',
        name: 'Reports',
        component: () => import('@/views/Reports'),
        meta: { title: '模型中心', roles: ['teacher'] }
      }
    ]
  }
]

const router = new Router({
  mode: 'history',
  base: '/',
  routes
})

// ===== 路由守卫 =====
const whiteList = ['/login']

router.beforeEach(async (to, from, next) => {
  // 设置页面标题
  document.title = (to.meta && to.meta.title) ? `${to.meta.title} - AI 智能体育训练系统` : 'AI 智能体育训练系统'

  const hasToken = store.getters.token

  if (hasToken) {
    if (to.path === '/login') {
      next('/dashboard')
    } else {
      // 如果 store 里没有用户信息，尝试从后端获取
      if (!store.getters.userInfo.role && to.meta && !to.meta.noAuth) {
        try {
          await store.dispatch('fetchUserInfo')
        } catch (e) {
          // 获取失败 → token 失效，强制登出
          store.dispatch('logout')
          next('/login')
          return
        }
      }
      // 角色权限校验
      const role = store.getters.userInfo.role
      if (to.meta && to.meta.roles && !to.meta.roles.includes(role)) {
        next('/dashboard')
      } else {
        next()
      }
    }
  } else {
    if (whiteList.includes(to.path)) {
      next()
    } else {
      next('/login')
    }
  }
})

export default router
