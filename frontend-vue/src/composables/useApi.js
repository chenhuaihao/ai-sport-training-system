import { clearAuth, getAuthToken } from './useAuth.js'

const BASE = ''

function parseErrorMessage(payload, fallbackText) {
  if (!payload) return fallbackText || '请求失败'
  if (typeof payload === 'string') return payload
  if (payload.msg) return payload.msg
  if (payload.message) return payload.message
  if (payload.error) return payload.error
  return fallbackText || '请求失败'
}

function unwrapPayload(payload) {
  if (payload && typeof payload === 'object' && 'data' in payload) {
    return payload.data
  }
  return payload
}

export async function requestJson(url, options = {}) {
  const headers = new Headers(options.headers || {})
  const authToken = getAuthToken()
  if (authToken) {
    headers.set('Authorization', `Bearer ${authToken}`)
  }

  const response = await fetch(`${BASE}${url}`, { ...options, headers })
  const contentType = response.headers.get('content-type') || ''
  const payload = contentType.includes('application/json')
    ? await response.json()
    : await response.text()

  if (!response.ok) {
    if (response.status === 401) {
      clearAuth(true)
      if (window.location.pathname !== '/login') {
        window.location.href = '/login'
      }
    }
    throw new Error(parseErrorMessage(payload, `请求失败：${response.status}`))
  }

  if (payload && typeof payload === 'object' && Number(payload.code) === 401) {
    clearAuth(true)
    if (window.location.pathname !== '/login') {
      window.location.href = '/login'
    }
    throw new Error(parseErrorMessage(payload, '登录已过期'))
  }

  return payload
}

export async function requestData(url, options = {}) {
  return unwrapPayload(await requestJson(url, options))
}

export async function uploadJson(url, body, { onProgress } = {}) {
  const authToken = getAuthToken()

  return await new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest()
    xhr.open('POST', `${BASE}${url}`, true)
    if (authToken) {
      xhr.setRequestHeader('Authorization', `Bearer ${authToken}`)
    }

    xhr.upload.onprogress = (event) => {
      if (!event.lengthComputable || typeof onProgress !== 'function') return
      onProgress(Math.round((event.loaded / event.total) * 100))
    }

    xhr.onerror = () => reject(new Error('上传失败，请检查网络连接'))

    xhr.onload = () => {
      const contentType = xhr.getResponseHeader('content-type') || ''
      const payload = contentType.includes('application/json')
        ? JSON.parse(xhr.responseText || '{}')
        : xhr.responseText

      if (xhr.status === 401 || (payload && typeof payload === 'object' && Number(payload.code) === 401)) {
        clearAuth(true)
        if (window.location.pathname !== '/login') {
          window.location.href = '/login'
        }
        reject(new Error(parseErrorMessage(payload, '登录已过期')))
        return
      }

      if (xhr.status < 200 || xhr.status >= 300) {
        reject(new Error(parseErrorMessage(payload, `上传失败：${xhr.status}`)))
        return
      }

      resolve(payload)
    }

    xhr.send(body)
  })
}

export async function requestList(url, options = {}) {
  const payload = await requestData(url, options)
  if (Array.isArray(payload)) return payload
  if (Array.isArray(payload?.list)) return payload.list
  if (Array.isArray(payload?.rows)) return payload.rows
  if (Array.isArray(payload?.value)) return payload.value
  return []
}

export function readTotal(payload) {
  if (!payload || typeof payload !== 'object') return 0
  if (typeof payload.total === 'number') return payload.total
  if (typeof payload.count === 'number') return payload.count
  return 0
}
