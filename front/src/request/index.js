/* ===== Axios 实例 + 拦截器 ===== */
import axios from 'axios'
import { Message } from 'element-ui'
import store from '@/store'
import router from '@/router'

const service = axios.create({
  baseURL: '/',
  timeout: 60000
})

// 请求拦截 —— 自动附加 Token
service.interceptors.request.use(
  config => {
    const token = store.getters.token
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  error => Promise.reject(error)
)

// 响应拦截 —— 统一处理异常
service.interceptors.response.use(
  response => {
    const res = response.data
    // 后端约定：code !== 0 视为业务异常
    if (res.code !== undefined && res.code !== 0) {
      Message.error(res.msg || '请求失败')
      return Promise.reject(new Error(res.msg || '请求失败'))
    }
    return res
  },
  error => {
    if (error.response) {
      switch (error.response.status) {
        case 401:
          Message.error('登录已过期，请重新登录')
          store.dispatch('logout')
          router.push('/login')
          break
        case 403:
          Message.error('没有权限访问')
          break
        case 404:
          Message.error('请求的资源不存在')
          break
        case 500:
          Message.error('服务器内部错误')
          break
        default:
          Message.error(error.response.data.msg || '请求失败')
      }
    } else if (error.message.includes('timeout')) {
      Message.error('请求超时，请稍后重试')
    } else {
      Message.error('网络异常，请检查网络连接')
    }
    return Promise.reject(error)
  }
)

export default service
