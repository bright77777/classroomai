import apiClient from './client'

export const login = async (email, password) => {
  const { data } = await apiClient.post('/auth/login', { email, password })
  return data
}

export const me = async () => {
  const { data } = await apiClient.get('/auth/me')
  return data
}
