import React, { useEffect, useRef, useState } from 'react'
import { useParams } from 'react-router-dom'

const FPS = 4
const JPEG_QUALITY = 0.7

export default function MobileRelay() {
  const { token } = useParams()
  const videoRef = useRef(null)
  const canvasRef = useRef(null)
  const wsRef = useRef(null)
  const intervalRef = useRef(null)
  const [status, setStatus] = useState('init')
  const [error, setError] = useState(null)
  const [streaming, setStreaming] = useState(false)

  const start = async () => {
    setError(null)
    setStatus('camera')
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: 'environment', width: { ideal: 640 }, height: { ideal: 480 } },
        audio: false,
      })
      videoRef.current.srcObject = stream
      await videoRef.current.play()
    } catch (e) {
      setError("Impossible d'accéder à la caméra : " + (e.message || e.name))
      setStatus('error')
      return
    }

    setStatus('connecting')
    const wsProto = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
    const url = `${wsProto}//${window.location.host}/ws/camera/mobile/${token}`
    const ws = new WebSocket(url)
    ws.binaryType = 'arraybuffer'
    wsRef.current = ws

    ws.onopen = () => {
      setStatus('streaming')
      setStreaming(true)
      const canvas = canvasRef.current
      const ctx = canvas.getContext('2d')
      intervalRef.current = setInterval(() => {
        const v = videoRef.current
        if (!v || v.readyState < 2) return
        canvas.width = v.videoWidth
        canvas.height = v.videoHeight
        ctx.drawImage(v, 0, 0, canvas.width, canvas.height)
        canvas.toBlob(
          async (blob) => {
            if (!blob || ws.readyState !== WebSocket.OPEN) return
            const buf = await blob.arrayBuffer()
            ws.send(buf)
          },
          'image/jpeg',
          JPEG_QUALITY
        )
      }, 1000 / FPS)
    }

    ws.onerror = () => {
      setError('Erreur WebSocket — vérifiez le réseau et le jeton.')
      setStatus('error')
    }

    ws.onclose = () => {
      setStreaming(false)
      if (intervalRef.current) clearInterval(intervalRef.current)
      if (status !== 'error') setStatus('closed')
    }
  }

  const stop = () => {
    if (intervalRef.current) clearInterval(intervalRef.current)
    if (wsRef.current) wsRef.current.close()
    const stream = videoRef.current?.srcObject
    if (stream) stream.getTracks().forEach((t) => t.stop())
    setStreaming(false)
    setStatus('closed')
  }

  useEffect(() => {
    return () => stop()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  return (
    <div className="min-h-screen bg-black text-white flex flex-col">
      <div className="p-4 bg-slate-900 flex items-center justify-between">
        <div>
          <div className="text-sm font-semibold">ClassroomAI — Relais mobile</div>
          <div className="text-xs text-slate-400">Statut : {status}</div>
        </div>
        {streaming ? (
          <button onClick={stop} className="px-3 py-1.5 bg-red-600 rounded text-sm">Arrêter</button>
        ) : (
          <button onClick={start} className="px-3 py-1.5 bg-emerald-600 rounded text-sm">Démarrer</button>
        )}
      </div>

      <div className="flex-1 flex items-center justify-center p-2">
        <video ref={videoRef} className="max-w-full max-h-full rounded" playsInline muted />
        <canvas ref={canvasRef} className="hidden" />
      </div>

      {error && (
        <div className="p-3 bg-red-700 text-sm">{error}</div>
      )}

      <div className="p-3 text-xs text-slate-400 bg-slate-900">
        Maintenez l'appareil stable. Le flux est envoyé à {FPS} images/s.
      </div>
    </div>
  )
}
