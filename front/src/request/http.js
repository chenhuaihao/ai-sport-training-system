/* ===== 通用请求方法封装 ===== */
import service from './index'

export function get (url, params = {}) {
  return service({
    method: 'get',
    url,
    params
  })
}

export function post (url, data = {}) {
  return service({
    method: 'post',
    url,
    data
  })
}

export function put (url, data = {}) {
  return service({
    method: 'put',
    url,
    data
  })
}

export function del (url, params = {}) {
  return service({
    method: 'delete',
    url,
    params
  })
}

// 文件上传（自动设置 Content-Type）
export function upload (url, formData, onProgress) {
  return service({
    method: 'post',
    url,
    data: formData,
    headers: { 'Content-Type': 'multipart/form-data' },
    onUploadProgress: onProgress
  })
}
