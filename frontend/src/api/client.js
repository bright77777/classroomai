import axios from 'axios'
import { useAuthStore } from '../store/authStore'

const baseURL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1'

export const apiClient = axios.create({
  baseURL,
  timeout: 30000,
  withCredentials: false,
})

apiClient.interceptors.request.use((config) => {
  const token = useAuthStore.getState().accessToken
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

let isRefreshing = false
let pendingRequests = []

apiClient.interceptors.response.use(
  (r) => r,
  async (error) => {
    const original = error.config
    if (error.response?.status === 401 && !original._retry) {
      original._retry = true
      const refresh = useAuthStore.getState().refreshToken
      if (!refresh) {
        useAuthStore.getState().clear()
        return Promise.reject(error)
      }
      if (isRefreshing) {
        return new Promise((resolve) => {
          pendingRequests.push((newToken) => {
            original.headers.Authorization = `Bearer ${newToken}`
            resolve(apiClient(original))
          })
        })
      }
      isRefreshing = true
      try {
        const { data } = await axios.post(`${baseURL}/auth/refresh`, {
          refresh_token: refresh,
        })
        useAuthStore.getState().setAccessToken(data.access_token)
        pendingRequests.forEach((cb) => cb(data.access_token))
        pendingRequests = []
        original.headers.Authorization = `Bearer ${data.access_token}`
        return apiClient(original)
      } catch (e) {
        useAuthStore.getState().clear()
        return Promise.reject(e)
      } finally {
        isRefreshing = false
      }
    }
    return Promise.reject(error)
  }
)

export default apiClient
