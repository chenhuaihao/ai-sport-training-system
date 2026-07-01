/* ===== 全部后端接口统一管理 ===== */
import { get, post, put, del, upload } from './http'

/* ======== 认证 ======== */
export const loginApi = data => post('/api/auth/login', data)
export const logoutApi = () => post('/api/auth/logout')
export const getUserInfoApi = () => get('/api/auth/userinfo')

/* ======== 仪表盘 ======== */
export const dashboardApi = () => get('/api/dashboard')

/* ======== 学生管理 ======== */
export const studentListApi = params => get('/api/students', params)
export const studentAddApi = data => post('/api/students', data)
export const studentEditApi = data => put('/api/students', data)
export const studentDelApi = params => del('/api/students', params)

/* ======== 视频管理 ======== */
export const videoListApi = params => get('/api/videos', params)
export const videoUploadApi = (formData, onProgress) => upload('/api/upload', formData, onProgress)
export const videoScoreApi = id => post(`/api/videos/${id}/score`)
export const videoHistoryApi = id => get(`/api/videos/${id}/history`)
export const videoDelApi = id => del(`/api/videos/${id}`)

/* ======== 数据报告 ======== */
export const mlSummaryApi = () => get('/api/ml/summary')
export const dataSummaryApi = () => get('/api/data/summary')
