import React, { useEffect, useState } from 'react'
import { QRCodeSVG } from 'qrcode.react'
import { Trash2, RefreshCw, Image as ImageIcon, Plus } from 'lucide-react'
import * as Dialog from '@radix-ui/react-dialog'
import {
  cameraSnapshot,
  createCamera,
  deleteCamera,
  listCameras,
  mobileToken,
  testCamera,
  updateCamera,
} from '../api/cameras'
import LoadingSpinner from '../components/shared/LoadingSpinner'
import { formatDateTime } from '../utils/formatters'

export default function CameraSettings() {
  const [cameras, setCameras] = useState([])
  const [loading, setLoading] = useState(true)
  const [showAdd, setShowAdd] = useState(false)
  const [form, setForm] = useState({
    name: '', stream_url: '', username: '', password: '', fps_target: 4,
  })
  const [token, setToken] = useState(null)

  const reload = async () => {
    setLoading(true)
    try {
      setCameras(await listCameras())
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { reload() }, [])

  const submit = async (e) => {
    e.preventDefault()
    await createCamera(form)
    setShowAdd(false)
    setForm({ name: '', stream_url: '', username: '', password: '', fps_target: 4 })
    reload()
  }

  const handleTest = async (id) => {
    try {
      const r = await testCamera(id)
      alert(r.ok ? `Connexion OK (${r.latency_ms} ms)` : `Échec : ${r.error || '—'}`)
    } catch {
      alert('Échec du test.')
    }
  }

  const handleSnap = async (id) => {
    try {
      const s = await cameraSnapshot(id)
      const w = window.open()
      w.document.write(`<img src="data:${s.mime};base64,${s.image_base64}" />`)
    } catch {
      alert("Aucun cliché disponible.")
    }
  }

  const handleDelete = async (id) => {
    if (!confirm('Supprimer cette caméra ?')) return
    await deleteCamera(id)
    reload()
  }

  const generateMobileToken = async () => {
    try {
      const t = await mobileToken()
      setToken(t)
    } catch {
      alert("Erreur lors de la génération du jeton.")
    }
  }

  if (loading) return <LoadingSpinner />

  return (
    <div className="space-y-6">
      <div className="card p-4 flex items-center justify-between">
        <h2 className="text-lg font-semibold text-gray-800">Caméras configurées</h2>
        <button onClick={() => setShowAdd(true)} className="btn-primary">
          <Plus className="h-4 w-4 mr-1" /> Ajouter caméra
        </button>
      </div>

      <div className="card overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-gray-50 text-xs text-gray-500 uppercase">
            <tr>
              <th className="text-left px-4 py-2">Nom</th>
              <th className="text-left px-4 py-2">URL</th>
              <th className="text-center px-4 py-2">FPS</th>
              <th className="text-center px-4 py-2">Statut</th>
              <th className="text-right px-4 py-2">Actions</th>
            </tr>
          </thead>
          <tbody>
            {cameras.map((c) => (
              <tr key={c.id} className="border-t border-gray-100">
                <td className="px-4 py-2 font-medium text-gray-800">{c.name}</td>
                <td className="px-4 py-2 text-gray-600 truncate max-w-[260px]">{c.stream_url}</td>
                <td className="px-4 py-2 text-center">{c.fps_target}</td>
                <td className="px-4 py-2 text-center">
                  <span className={`badge ${c.online ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700'}`}>
                    {c.online ? 'En ligne' : 'Hors ligne'}
                  </span>
                </td>
                <td className="px-4 py-2 text-right">
                  <div className="inline-flex gap-1">
                    <button onClick={() => handleTest(c.id)} className="btn-secondary !px-2 !py-1" title="Tester">
                      <RefreshCw className="h-3.5 w-3.5" />
                    </button>
                    <button onClick={() => handleSnap(c.id)} className="btn-secondary !px-2 !py-1" title="Snapshot">
                      <ImageIcon className="h-3.5 w-3.5" />
                    </button>
                    <button onClick={() => handleDelete(c.id)} className="btn-danger !px-2 !py-1" title="Supprimer">
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </td>
              </tr>
            ))}
            {cameras.length === 0 && (
              <tr><td colSpan={5} className="px-4 py-6 text-center text-xs text-gray-500">Aucune caméra configurée.</td></tr>
            )}
          </tbody>
        </table>
      </div>

      <div className="card p-4">
        <h3 className="text-sm font-semibold text-gray-700">Mode test — caméra mobile</h3>
        <p className="text-xs text-gray-500 mb-3">
          Générez un jeton court pour relayer le flux d'un téléphone vers le serveur.
          Scannez le QR code avec l'application de test mobile.
        </p>
        <button onClick={generateMobileToken} className="btn-secondary">Générer un jeton</button>
        {token && (() => {
          const mobileUrl = `${window.location.protocol}//${window.location.host}/mobile/${token.token}`
          return (
            <div className="mt-4 flex items-center gap-6">
              <QRCodeSVG value={mobileUrl} size={160} />
              <div className="text-xs">
                <div className="text-gray-500">Expire le</div>
                <div className="text-gray-800 font-medium">{formatDateTime(token.expires_at)}</div>
                <div className="mt-2 text-gray-500">URL à scanner</div>
                <div className="text-gray-800 break-all max-w-md">{mobileUrl}</div>
              </div>
            </div>
          )
        })()}
      </div>

      <Dialog.Root open={showAdd} onOpenChange={setShowAdd}>
        <Dialog.Portal>
          <Dialog.Overlay className="fixed inset-0 bg-black/40" />
          <Dialog.Content className="fixed top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 bg-white rounded-lg shadow-lg p-6 w-full max-w-md">
            <Dialog.Title className="text-lg font-semibold mb-4">Nouvelle caméra</Dialog.Title>
            <form onSubmit={submit} className="space-y-3">
              <div>
                <label className="block text-sm text-gray-700 mb-1">Nom</label>
                <input className="input-base" required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
              </div>
              <div>
                <label className="block text-sm text-gray-700 mb-1">URL du flux (RTSP/HTTP)</label>
                <input className="input-base" required value={form.stream_url} onChange={(e) => setForm({ ...form, stream_url: e.target.value })} placeholder="rtsp://..." />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-sm text-gray-700 mb-1">Identifiant (optionnel)</label>
                  <input className="input-base" value={form.username} onChange={(e) => setForm({ ...form, username: e.target.value })} />
                </div>
                <div>
                  <label className="block text-sm text-gray-700 mb-1">Mot de passe (optionnel)</label>
                  <input type="password" className="input-base" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} />
                </div>
              </div>
              <div>
                <label className="block text-sm text-gray-700 mb-1">FPS cible : {form.fps_target}</label>
                <input type="range" min="3" max="5" value={form.fps_target} onChange={(e) => setForm({ ...form, fps_target: Number(e.target.value) })} className="w-full" />
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button type="button" className="btn-secondary" onClick={() => setShowAdd(false)}>Annuler</button>
                <button type="submit" className="btn-primary">Ajouter</button>
              </div>
            </form>
          </Dialog.Content>
        </Dialog.Portal>
      </Dialog.Root>
    </div>
  )
}
