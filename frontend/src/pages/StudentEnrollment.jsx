import React, { useEffect, useRef, useState } from 'react'
import { Camera as CameraIcon, RotateCcw, UserPlus } from 'lucide-react'
import { createStudent, embeddingStatus, enrollImage, listStudents, resetEmbedding } from '../api/students'
import LoadingSpinner from '../components/shared/LoadingSpinner'
import StudentCard from '../components/student/StudentCard'

export default function StudentEnrollment() {
  const [students, setStudents] = useState([])
  const [form, setForm] = useState({ first_name: '', last_name: '', student_code: '', class_group: '' })
  const [creating, setCreating] = useState(false)
  const [activeStudent, setActiveStudent] = useState(null)
  const [progress, setProgress] = useState({ count: 0, ready: false })
  const [error, setError] = useState(null)
  const [stream, setStream] = useState(null)
  const videoRef = useRef(null)

  const reload = async () => {
    setStudents(await listStudents())
  }

  useEffect(() => {
    reload()
    return () => {
      if (stream) stream.getTracks().forEach((t) => t.stop())
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const startWebcam = async () => {
    try {
      const s = await navigator.mediaDevices.getUserMedia({ video: { width: 640, height: 480 } })
      setStream(s)
      if (videoRef.current) videoRef.current.srcObject = s
    } catch (e) {
      setError("Impossible d'accéder à la caméra.")
    }
  }

  const stopWebcam = () => {
    if (stream) stream.getTracks().forEach((t) => t.stop())
    setStream(null)
  }

  const create = async (e) => {
    e.preventDefault()
    setCreating(true)
    setError(null)
    try {
      const s = await createStudent(form)
      setActiveStudent(s)
      setProgress({ count: 0, ready: false })
      setForm({ first_name: '', last_name: '', student_code: '', class_group: '' })
      await startWebcam()
      reload()
    } catch (e) {
      setError("Création impossible — code étudiant déjà utilisé ?")
    } finally {
      setCreating(false)
    }
  }

  const capture = async () => {
    if (!activeStudent || !videoRef.current) return
    const video = videoRef.current
    const canvas = document.createElement('canvas')
    canvas.width = video.videoWidth
    canvas.height = video.videoHeight
    canvas.getContext('2d').drawImage(video, 0, 0)
    const blob = await new Promise((r) => canvas.toBlob(r, 'image/jpeg', 0.9))
    try {
      await enrollImage(activeStudent.id, blob)
      const st = await embeddingStatus(activeStudent.id)
      setProgress({ count: st.images_count, ready: st.is_ready && st.images_count >= 5 })
      if (st.images_count >= 5) {
        stopWebcam()
        reload()
      }
    } catch (e) {
      setError(e.response?.data?.detail || "Échec de la capture.")
    }
  }

  const handleReset = async (id) => {
    if (!confirm("Réinitialiser l'enrôlement de cet étudiant ?")) return
    await resetEmbedding(id)
    reload()
  }

  return (
    <div className="space-y-6">
      <div className="card p-4">
        <h2 className="text-lg font-semibold text-gray-800 mb-3">Nouvel étudiant</h2>
        <form onSubmit={create} className="grid grid-cols-1 md:grid-cols-4 gap-3">
          <input className="input-base" required placeholder="Prénom" value={form.first_name} onChange={(e) => setForm({ ...form, first_name: e.target.value })} />
          <input className="input-base" required placeholder="Nom" value={form.last_name} onChange={(e) => setForm({ ...form, last_name: e.target.value })} />
          <input className="input-base" required placeholder="Code étudiant" value={form.student_code} onChange={(e) => setForm({ ...form, student_code: e.target.value })} />
          <input className="input-base" placeholder="Classe (ex. Terminale A)" value={form.class_group} onChange={(e) => setForm({ ...form, class_group: e.target.value })} />
          <button type="submit" disabled={creating} className="btn-primary md:col-span-4 md:w-fit">
            <UserPlus className="h-4 w-4 mr-2" />
            {creating ? 'Création…' : 'Créer et démarrer l’enrôlement'}
          </button>
        </form>
        {error && <div className="text-sm text-red-600 mt-2">{error}</div>}
      </div>

      {activeStudent && (
        <div className="card p-4">
          <h3 className="text-sm font-semibold text-gray-700 mb-2">
            Enrôlement de {activeStudent.first_name} {activeStudent.last_name}
          </h3>
          <div className="flex flex-col md:flex-row gap-4">
            <div className="md:w-1/2">
              <video ref={videoRef} autoPlay playsInline muted className="w-full rounded-md bg-black" />
            </div>
            <div className="md:w-1/2 flex flex-col justify-between">
              <div>
                <div className="text-sm text-gray-700 mb-2">
                  Photos capturées : <span className="font-semibold">{progress.count}/5</span>
                </div>
                <div className="text-xs text-gray-500">
                  Conseil : variez légèrement l'angle (face, ¾ gauche, ¾ droite) et la luminosité.
                </div>
              </div>
              <div className="flex gap-2 mt-4">
                <button onClick={capture} className="btn-primary" disabled={!stream}>
                  <CameraIcon className="h-4 w-4 mr-2" /> Capturer
                </button>
                {progress.count >= 5 && (
                  <span className="text-sm text-green-700">Enregistrement terminé — étudiant prêt.</span>
                )}
              </div>
            </div>
          </div>
        </div>
      )}

      <div>
        <h3 className="text-sm font-semibold text-gray-700 mb-2">Étudiants enregistrés</h3>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
          {students.map((s) => (
            <div key={s.id} className="flex items-center gap-2">
              <div className="flex-1">
                <StudentCard student={s} />
              </div>
              {s.has_embedding && (
                <button onClick={() => handleReset(s.id)} className="btn-secondary !px-2" title="Réinitialiser">
                  <RotateCcw className="h-4 w-4" />
                </button>
              )}
            </div>
          ))}
          {!students.length && <LoadingSpinner label="Aucun étudiant enregistré." />}
        </div>
      </div>
    </div>
  )
}
