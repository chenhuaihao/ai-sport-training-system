import { computed, ref } from 'vue'

const LOCAL_TOKEN_KEY = 'ai_sport_token_local'
const LOCAL_USER_KEY = 'ai_sport_user_local'
const SESSION_TOKEN_KEY = 'ai_sport_token_session'
const SESSION_USER_KEY = 'ai_sport_user_session'
const REMEMBERED_LOGIN_KEY = 'ai_sport_remembered_login'

const token = ref(localStorage.getItem(LOCAL_TOKEN_KEY) || sessionStorage.getItem(SESSION_TOKEN_KEY) || '')
const user = ref(readStoredUser())

function readStoredUser() {
  const raw = localStorage.getItem(LOCAL_USER_KEY) || sessionStorage.getItem(SESSION_USER_KEY)
  if (!raw) return null
  try {
    return JSON.parse(raw)
  } catch {
    return null
  }
}

function saveAuthSession(nextToken, nextUser, remember = false) {
  clearAuth(true)
  token.value = nextToken
  user.value = nextUser
  if (remember) {
    localStorage.setItem(LOCAL_TOKEN_KEY, nextToken)
    localStorage.setItem(LOCAL_USER_KEY, JSON.stringify(nextUser))
  } else {
    sessionStorage.setItem(SESSION_TOKEN_KEY, nextToken)
    sessionStorage.setItem(SESSION_USER_KEY, JSON.stringify(nextUser))
  }
}

export function clearAuth(silent = false) {
  token.value = ''
  user.value = null
  localStorage.removeItem(LOCAL_TOKEN_KEY)
  localStorage.removeItem(LOCAL_USER_KEY)
  sessionStorage.removeItem(SESSION_TOKEN_KEY)
  sessionStorage.removeItem(SESSION_USER_KEY)
  if (!silent) {
    localStorage.removeItem(REMEMBERED_LOGIN_KEY)
  }
}

export function getAuthToken() {
  return token.value
}

function parsePayload(payload) {
  if (payload && typeof payload === 'object' && 'data' in payload) {
    return payload.data
  }
  return payload
}

async function authRequest(url, options = {}) {
  const headers = new Headers(options.headers || {})
  headers.set('Content-Type', 'application/json')
  if (token.value) {
    headers.set('Authorization', `Bearer ${token.value}`)
  }
  const response = await fetch(url, { ...options, headers })
  const payload = await response.json()
  if (!response.ok || Number(payload.code) === 401) {
    throw new Error(payload.msg || payload.message || '请求失败')
  }
  return payload
}

export async function login(credentials, remember = false) {
  const payload = await authRequest('/api/auth/login', {
    method: 'POST',
    body: JSON.stringify(credentials),
  })
  const result = parsePayload(payload)
  saveAuthSession(result.token, result, remember)
  if (remember) {
    localStorage.setItem(REMEMBERED_LOGIN_KEY, JSON.stringify(credentials))
  } else {
    localStorage.removeItem(REMEMBERED_LOGIN_KEY)
  }
  return result
}

export async function fetchUserInfo() {
  if (!token.value) return null
  const payload = await authRequest('/api/auth/userinfo')
  const info = parsePayload(payload)
  user.value = info
  if (localStorage.getItem(LOCAL_TOKEN_KEY)) {
    localStorage.setItem(LOCAL_USER_KEY, JSON.stringify(info))
  } else {
    sessionStorage.setItem(SESSION_USER_KEY, JSON.stringify(info))
  }
  return info
}

export async function logout() {
  if (token.value) {
    try {
      await authRequest('/api/auth/logout', { method: 'POST' })
    } catch {
      // Ignore logout network failures; local cleanup still matters.
    }
  }
  clearAuth(true)
}

export function getRememberedLogin() {
  const raw = localStorage.getItem(REMEMBERED_LOGIN_KEY)
  if (!raw) return null
  try {
    return JSON.parse(raw)
  } catch {
    return null
  }
}

export function useAuth() {
  return {
    token,
    user,
    isLoggedIn: computed(() => Boolean(token.value)),
    isTeacher: computed(() => user.value?.role === 'teacher'),
    isStudent: computed(() => user.value?.role === 'student'),
    displayName: computed(() => user.value?.name || user.value?.username || '用户'),
    roleLabel: computed(() => (user.value?.role === 'teacher' ? '教师端' : user.value?.role === 'student' ? '学生端' : '未登录')),
  }
}
