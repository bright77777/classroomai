import { create } from 'zustand'

export const useSessionStore = create((set) => ({
  currentSessionId: null,
  currentSession: null,
  setSession: (session) =>
    set({ currentSession: session, currentSessionId: session?.id || null }),
  clear: () => set({ currentSession: null, currentSessionId: null }),
}))
