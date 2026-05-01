import apiClient from './client'

export const listCameras = async () => {
  const { data } = await apiClient.get('/cameras/')
  return data
}

export const createCamera = async (payload) => {
  const { data } = await apiClient.post('/cameras/', payload)
  return data
}

export const updateCamera = async (id, payload) => {
  const { data } = await apiClient.put(`/cameras/${id}`, payload)
  return data
}

export const deleteCamera = async (id) => {
  await apiClient.delete(`/cameras/${id}`)
}

export const testCamera = async (id) => {
  const { data } = await apiClient.post(`/cameras/${id}/test`)
  return data
}

export const cameraSnapshot = async (id) => {
  const { data } = await apiClient.get(`/cameras/${id}/snapshot`)
  return data
}

export const mobileToken = async () => {
  const { data } = await apiClient.post('/cameras/mobile/token')
  return data
}
