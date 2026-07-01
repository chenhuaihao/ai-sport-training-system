<template>
  <header class="topbar">
    <div>
      <p class="eyebrow">任务 4 · 前后端联调前端</p>
      <h2>{{ title }}</h2>
    </div>
    <div class="topbar-actions">
      <button class="ghost compact" @click="toggleSidebar">{{ collapsed ? '展开侧栏' : '折叠侧栏' }}</button>
      <button class="ghost compact switch-role-btn" @click="switchRole">
        {{ user?.role === 'teacher' ? '切到学生端' : '切到教师端' }}
      </button>
      <div class="user-card dropdown-wrap">
        <span class="pulse"></span>
        <div class="user-info">
          <small>{{ roleLabel }}</small>
          <strong>{{ displayName }}</strong>
        </div>
        <details class="dropdown">
          <summary class="more-trigger">更多</summary>
          <div class="dropdown-menu">
            <button class="ghost" @click="openProfile">个人信息</button>
            <button class="ghost" @click="backHome">返回总览</button>
            <button class="ghost" @click="handleLogout">退出登录</button>
          </div>
        </details>
      </div>
    </div>
  </header>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuth, logout } from '../../composables/useAuth.js'
import { useLayout } from '../../composables/useLayout.js'
import { useToast } from '../../composables/useToast.js'

const route = useRoute()
const router = useRouter()
const { collapsed, toggleSidebar } = useLayout()
const { displayName, roleLabel, user } = useAuth()
const { showToast } = useToast()
const title = computed(() => route.meta.title || '数据总览')

function backHome() {
  router.push('/dashboard')
}

function openProfile() {
  showToast(`${displayName.value} · ${roleLabel.value}${user.value?.uid ? ` · ${user.value.uid}` : ''}`)
}

async function switchRole() {
  const targetRole = user.value?.role === 'teacher' ? 'student' : 'teacher'
  await logout()
  showToast(`请切换到${targetRole === 'teacher' ? '教师端' : '学生端'}账号登录`)
  await router.replace(`/login?role=${targetRole}`)
  if (!window.location.pathname.startsWith('/login')) {
    window.location.href = `/login?role=${targetRole}`
  }
}

async function handleLogout() {
  await logout()
  showToast('已退出登录')
  await router.replace('/login')
  if (window.location.pathname !== '/login') {
    window.location.href = '/login'
  }
}
</script>
