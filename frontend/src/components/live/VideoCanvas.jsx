import React, { useEffect, useRef, useState } from 'react'
import { engagementColor } from '../../utils/colors'
import { cameraSnapshot } from '../../api/cameras'

/**
 * Polls /cameras/:id/snapshot for a still frame at ~2 FPS, draws bounding boxes
 * from the live WebSocket stream on top of it.
 *
 * For real continuous video the backend would stream MJPEG; we use snapshot polling
 * to keep the UI dependency surface small.
 */
export default function VideoCanvas({ cameraId, students = [], onStudentClick }) {
  const canvasRef = useRef(null)
  const imageRef = useRef(null)
  const [imgSrc, setImgSrc] = useState(null)
  const [size, setSize] = useState({ w: 1280, h: 720 })

  useEffect(() => {
    if (!cameraId) return undefined
    let alive = true
    const tick = async () => {
      try {
        const snap = await cameraSnapshot(cameraId)
        if (!alive) return
        const dataUrl = `data:${snap.mime};base64,${snap.image_base64}`
        setImgSrc(dataUrl)
      } catch {
        if (!alive) return
      }
    }
    tick()
    const interval = setInterval(tick, 500)
    return () => {
      alive = false
      clearInterval(interval)
    }
  }, [cameraId])

  useEffect(() => {
    const canvas = canvasRef.current
    const img = imageRef.current
    if (!canvas || !img) return
    const ctx = canvas.getContext('2d')
    ctx.clearRect(0, 0, canvas.width, canvas.height)
    students.forEach((s) => {
      const bbox = s.bbox || []
      if (bbox.length < 4) return
      const [x, y, w, h] = bbox
      const color = engagementColor(s.engagement_index)
      ctx.strokeStyle = color
      ctx.lineWidth = 3
      ctx.strokeRect(x, y, w, h)
      ctx.fillStyle = color
      ctx.fillRect(x, y - 18, Math.max(80, w), 18)
      ctx.fillStyle = 'white'
      ctx.font = '12px Inter, sans-serif'
      const name = s.display_name || (s.student_id ? `ID ${String(s.student_id).slice(0,6)}` : (s.anonymous_id || 'Anon'))
      ctx.fillText(name, x + 4, y - 5)
    })
  }, [students])

  return (
    <div className="relative w-full bg-black rounded-md overflow-hidden">
      {imgSrc ? (
        <img
          ref={imageRef}
          src={imgSrc}
          alt="Flux caméra"
          className="w-full block"
          onLoad={(e) => {
            const w = e.target.naturalWidth
            const h = e.target.naturalHeight
            setSize({ w, h })
            if (canvasRef.current) {
              canvasRef.current.width = w
              canvasRef.current.height = h
            }
          }}
        />
      ) : (
        <div className="w-full aspect-video flex items-center justify-center text-gray-400">
          En attente du flux caméra…
        </div>
      )}
      <canvas
        ref={canvasRef}
        className="absolute inset-0 w-full h-full pointer-events-auto cursor-pointer"
        onClick={(e) => {
          if (!onStudentClick) return
          const rect = e.target.getBoundingClientRect()
          const sx = (e.clientX - rect.left) * (size.w / rect.width)
          const sy = (e.clientY - rect.top) * (size.h / rect.height)
          const hit = students.find((s) => {
            const [x, y, w, h] = s.bbox || []
            return sx >= x && sx <= x + w && sy >= y && sy <= y + h
          })
          if (hit) onStudentClick(hit)
        }}
      />
    </div>
  )
}
