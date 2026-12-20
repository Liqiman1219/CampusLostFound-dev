// 极简请求封装：自动携带 Bearer 令牌、统一错误对象
// 作者：李其蔓 2024214355（班级号 13002403）
const TOKEN_KEY = 'lf_token'

export function readToken() {
  return localStorage.getItem(TOKEN_KEY) || ''
}

export function writeToken(token) {
  if (token) localStorage.setItem(TOKEN_KEY, token)
  else localStorage.removeItem(TOKEN_KEY)
}

export class ApiError extends Error {
  constructor(message, status = 0, details = []) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.details = details
  }
}

async function request(path, { method = 'GET', body, auth = true } = {}) {
  const headers = {}
  if (body !== undefined) headers['Content-Type'] = 'application/json'
  const token = readToken()
  if (auth && token) headers.Authorization = `Bearer ${token}`
  let response
  try {
    response = await fetch(`/api${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body)
    })
  } catch (err) {
    throw new ApiError('无法连接服务器，请确认后端已启动', 0)
  }
  let data = {}
  try {
    data = await response.json()
  } catch (err) {
    data = {}
  }
  if (!response.ok) {
    throw new ApiError(data.error || `请求失败（${response.status}）`, response.status, data.details || [])
  }
  return data
}

function qs(params = {}) {
  const search = new URLSearchParams()
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== '') search.set(key, value)
  })
  const text = search.toString()
  return text ? `?${text}` : ''
}

export const api = {
  register: (payload) => request('/auth/register', { method: 'POST', body: payload, auth: false }),
  login: (payload) => request('/auth/login', { method: 'POST', body: payload, auth: false }),
  logout: () => request('/auth/logout', { method: 'POST' }),
  me: () => request('/auth/me'),

  categories: () => request('/categories', { auth: false }),

  items: (params) => request(`/items${qs(params)}`),
  item: (id) => request(`/items/${id}`),
  createItem: (payload) => request('/items', { method: 'POST', body: payload }),
  updateItem: (id, payload) => request(`/items/${id}`, { method: 'PUT', body: payload }),
  closeItem: (id) => request(`/items/${id}/close`, { method: 'POST' }),
  reopenItem: (id) => request(`/items/${id}/reopen`, { method: 'POST' }),
  deleteItem: (id) => request(`/items/${id}`, { method: 'DELETE' }),

  itemClaims: (id) => request(`/items/${id}/claims`),
  applyClaim: (id, payload) => request(`/items/${id}/claims`, { method: 'POST', body: payload }),
  approveClaim: (id) => request(`/claims/${id}/approve`, { method: 'POST' }),
  rejectClaim: (id) => request(`/claims/${id}/reject`, { method: 'POST' }),
  completeClaim: (id) => request(`/claims/${id}/complete`, { method: 'POST' }),
  myClaims: () => request('/claims/my'),

  clues: (id) => request(`/items/${id}/clues`),
  addClue: (id, content) => request(`/items/${id}/clues`, { method: 'POST', body: { content } }),

  stats: () => request('/stats/overview', { auth: false })
}
