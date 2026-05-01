import apiClient from './client'

export const sessionMetrics = async (sid) => {
  const { data } = await apiClient.get(`/metrics/session/${sid}`)
  return data
}

export const sessionTimeline = async (sid, bucket = 60) => {
  const { data } = await apiClient.get(`/metrics/session/${sid}/timeline`, {
    params: { bucket_seconds: bucket },
  })
  return data
}

export const studentSessions = async (sid) => {
  const { data } = await apiClient.get(`/metrics/student/${sid}/sessions`)
  return data
}

export const studentProfile = async (sid) => {
  const { data } = await apiClient.get(`/metrics/student/${sid}/profile`)
  return data
}

export const classSummary = async (sid) => {
  const { data } = await apiClient.get(`/metrics/class/summary/${sid}`)
  return data
}

export const orientationReport = async (sid) => {
  const { data } = await apiClient.get(`/metrics/orientation/${sid}`)
  return data
}

export const dashboardOverview = async () => {
  const { data } = await apiClient.get('/dashboard/overview')
  return data
}

export const dashboardAlerts = async () => {
  const { data } = await apiClient.get('/dashboard/alerts')
  return data
}
