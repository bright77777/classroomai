import { create } from 'zustand'

export const useMetricsStore = create((set, get) => ({
  liveStudents: [],
  classSummary: null,
  classHistory: [],
  alerts: [],
  setLiveFrame: (data) => {
    const summary = data?.class_summary
    set((state) => {
      const next = { liveStudents: data?.students || [], classSummary: summary }
      if (summary) {
        const point = {
          ts: new Date(data.timestamp).getTime(),
          eng: summary.avg_engagement,
          att: summary.avg_attention,
        }
        const history = [...state.classHistory, point].slice(-600)
        next.classHistory = history
      }
      return next
    })
  },
  pushAlert: (alert) =>
    set((state) => ({ alerts: [alert, ...state.alerts].slice(0, 50) })),
  clearAlerts: () => set({ alerts: [] }),
  reset: () => set({ liveStudents: [], classSummary: null, classHistory: [], alerts: [] }),
}))
