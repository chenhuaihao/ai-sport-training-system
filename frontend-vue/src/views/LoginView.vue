<template>
  <section class="login-page">
    <div class="login-panel">
      <div class="login-copy">
        <p class="eyebrow">Task 4</p>
        <h1>AI 智能体育训练系统</h1>
        <div class="login-hints">
          <span>教师：`admin / admin123`</span>
          <span>学生：`student / 123456`</span>
        </div>
      </div>

      <form class="login-form-card" @submit.prevent="submitLogin">
        <label>
          账号
          <input v-model.trim="form.username" placeholder="请输入账号" />
        </label>
        <label>
          密码
          <input v-model.trim="form.password" type="password" placeholder="请输入密码" />
        </label>

        <div class="role-switch">
          <button type="button" :class="['segment-btn', { active: form.role === 'teacher' }]" @click="form.role = 'teacher'">教师端</button>
          <button type="button" :class="['segment-btn', { active: form.role === 'student' }]" @click="form.role = 'student'">学生端</button>
        </div>

        <label class="remember-line">
          <input v-model="remember" type="checkbox" />
          <span>记住我</span>
        </label>

        <button class="primary login-submit" type="submit" :disabled="submitting">
          {{ submitting ? '登录中...' : '登 录' }}
        </button>
      </form>
    </div>
  </section>
</template>

<script setup>
import { reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getRememberedLogin, login } from '../composables/useAuth.js'
import { useToast } from '../composables/useToast.js'

const route = useRoute()
const router = useRouter()
const { showToast } = useToast()

const remembered = getRememberedLogin()
const form = reactive({
  username: remembered?.username || '',
  password: remembered?.password || '',
  role: remembered?.role || '',
})

const remember = ref(Boolean(remembered))
const submitting = ref(false)

watch(
  () => route.query.role,
  (role) => {
    if (role === 'teacher' || role === 'student') {
      form.role = role
    }
  },
  { immediate: true },
)

async function submitLogin() {
  if (!form.username || !form.password) {
    showToast('请输入账号和密码')
    return
  }
  if (!form.role) {
    showToast('请选择教师端或学生端身份')
    return
  }
  submitting.value = true
  try {
    await login(
      {
        username: form.username,
        password: form.password,
        role: form.role,
      },
      remember.value,
    )
    showToast('登录成功')
    router.push(form.role === 'teacher' ? '/students' : '/my-videos')
  } catch (error) {
    showToast(error?.message || '登录失败')
  } finally {
    submitting.value = false
  }
}
</script>
