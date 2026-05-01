import apiClient from './client'

export const requestSessionPdf = async (sid) => {
  const { data } = await apiClient.post(`/reports/session/${sid}/pdf`)
  return data
}

export const requestSessionCsv = async (sid) => {
  const { data } = await apiClient.post(`/reports/session/${sid}/csv`)
  return data
}

export const requestOrientationPdf = async (studentId) => {
  const { data } = await apiClient.post(`/reports/student/${studentId}/orientation/pdf`)
  return data
}

export const taskStatus = async (taskId) => {
  const { data } = await apiClient.get(`/reports/task/${taskId}`)
  return data
}

export const downloadUrl = (filename) => {
  const base = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1'
  return `${base}/reports/download/${filename}`
}
