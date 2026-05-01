import { useEffect, useRef } from 'react'
import { useAuthStore } from '../store/authStore'
import { useMetricsStore } from '../store/metricsStore'

export const useSessionWebSocket = (sessionId, enabled = true) => {
  const wsRef = useRef(null)
  const reconnectTimer = useRef(null)
  const setLiveFrame = useMetricsStore((s) => s.setLiveFrame)
  const pushAlert = useMetricsStore((s) => s.pushAlert)
  const accessToken = useAuthStore((s) => s.accessToken)

  useEffect(() => {
    if (!enabled || !sessionId || !accessToken) return undefined
    let alive = true
    const wsBase = import.meta.env.VITE_WS_BASE_URL || 'ws://localhost:8000/ws'

    const connect = () => {
      if (!alive) return
      const url = `${wsBase}/session/${sessionId}?token=${encodeURIComponent(accessToken)}`
      const ws = new WebSocket(url)
      wsRef.current = ws

      ws.onmessage = (ev) => {
        try {
          const msg = JSON.parse(ev.data)
          if (msg.type === 'frame_update') {
            setLiveFrame(msg.data)
          } else if (msg.type === 'alert') {
            pushAlert(msg.data)
          }
        } catch (e) {
          console.warn('WS parse error', e)
        }
      }
      ws.onclose = () => {
        if (!alive) return
        reconnectTimer.current = setTimeout(connect, 2000)
      }
      ws.onerror = () => {
        try { ws.close() } catch {}
      }
    }
    connect()

    return () => {
      alive = false
      if (reconnectTimer.current) clearTimeout(reconnectTimer.current)
      if (wsRef.current) {
        try { wsRef.current.close() } catch {}
      }
    }
  }, [sessionId, enabled, accessToken, setLiveFrame, pushAlert])
}
