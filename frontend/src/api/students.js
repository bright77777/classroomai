import apiClient from './client'

export const listStudents = async (classGroup) => {
  const params = classGroup ? { class_group: classGroup } : {}
  const { data } = await apiClient.get('/students/', { params })
  return data
}

export const createStudent = async (payload) => {
  const { data } = await apiClient.post('/students/', payload)
  return data
}

export const getStudent = async (id) => {
  const { data } = await apiClient.get(`/students/${id}`)
  return data
}

export const updateStudent = async (id, payload) => {
  const { data } = await apiClient.put(`/students/${id}`, payload)
  return data
}

export const enrollImage = async (id, blob) => {
  const fd = new FormData()
  fd.append('image', blob, 'capture.jpg')
  const { data } = await apiClient.post(`/students/${id}/enroll`, fd, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return data
}

export const embeddingStatus = async (id) => {
  const { data } = await apiClient.get(`/students/${id}/embedding-status`)
  return data
}

export const resetEmbedding = async (id) => {
  const { data } = await apiClient.delete(`/students/${id}/embedding`)
  return data
}
