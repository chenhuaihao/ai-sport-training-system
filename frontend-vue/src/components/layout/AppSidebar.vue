<template>
  <aside class="sidebar">
    <div class="brand" :class="{ collapsed }">
      <div class="brand-icon">AI</div>
      <div v-if="!collapsed">
        <h1>智能体育系统</h1>
        <p>MediaPipe 运动姿态分析</p>
      </div>
    </div>
    <nav class="nav">
      <router-link
        v-for="item in navItems"
        :key="item.page"
        :to="item.to"
        class="nav-item"
        active-class="active"
        :title="collapsed ? item.label : ''"
      >
        <span class="nav-symbol">{{ item.symbol }}</span>
        <span v-if="!collapsed">{{ item.label }}</span>
      </router-link>
    </nav>
    <button class="ghost collapse-btn" @click="toggleSidebar">
      {{ collapsed ? '展开菜单' : '折叠菜单' }}
    </button>
  </aside>
</template>

<script setup>
import { computed } from 'vue'
import { useAuth } from '../../composables/useAuth.js'
import { useLayout } from '../../composables/useLayout.js'

const { collapsed, toggleSidebar } = useLayout()
const { isTeacher, isStudent } = useAuth()

const teacherItems = [
  { page: 'dashboard', to: '/dashboard', label: '数据总览', symbol: '▦' },
  { page: 'students', to: '/students', label: '学生管理', symbol: '◎' },
  { page: 'videos', to: '/videos', label: '视频管理', symbol: '▶' },
  { page: 'history', to: '/history', label: '历史成绩', symbol: '◫' },
  { page: 'reports', to: '/reports', label: '模型中心', symbol: '◭' },
]

const studentItems = [
  { page: 'dashboard', to: '/dashboard', label: '数据总览', symbol: '▦' },
  { page: 'my-videos', to: '/my-videos', label: '我的训练视频', symbol: '▶' },
  { page: 'my-history', to: '/my-history', label: '我的历史成绩', symbol: '◫' },
]

const navItems = computed(() => {
  if (isTeacher.value) return teacherItems
  if (isStudent.value) return studentItems
  return [{ page: 'dashboard', to: '/dashboard', label: '数据总览', symbol: '▦' }]
})
</script>
