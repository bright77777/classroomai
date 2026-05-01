import apiClient from './client'

export const listSessions = async (params = {}) => {
  const { data } = await apiClient.get('/sessions/', { params })
  return data
}

export const startSession = async (payload) => {
  const { data } = await apiClient.post('/sessions/', payload)
  return data
}

export const getSession = async (id) => {
  const { data } = await apiClient.get(`/sessions/${id}`)
  return data
}

export const endSession = async (id) => {
  const { data } = await apiClient.put(`/sessions/${id}/end`)
  return data
}

export const pauseSession = async (id) => {
  const { data } = await apiClient.put(`/sessions/${id}/pause`)
  return data
}

export const resumeSession = async (id) => {
  const { data } = await apiClient.put(`/sessions/${id}/resume`)
  return data
}

export const liveSnapshot = async (id) => {
  const { data } = await apiClient.get(`/sessions/${id}/live`)
  return data
}
