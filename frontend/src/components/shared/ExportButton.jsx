import React, { useState } from 'react'
import { Download } from 'lucide-react'
import { downloadUrl, taskStatus } from '../../api/reports'

export default function ExportButton({
  label = 'Exporter',
  onRequest,
  filename,
}) {
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  const handle = async () => {
    setError(null)
    setLoading(true)
    try {
      const resp = await onRequest()
      const finalName = resp?.filename || filename
      // Best-effort poll if Celery task — otherwise immediate inline result
      if (resp?.task_id && resp.task_id.startsWith('rapport_')) {
        // inline path returned name as task_id
      } else if (resp?.task_id) {
        for (let i = 0; i < 20; i++) {
          // eslint-disable-next-line no-await-in-loop
          await new Promise((r) => setTimeout(r, 1000))
          // eslint-disable-next-line no-await-in-loop
          const st = await taskStatus(resp.task_id).catch(() => null)
          if (st?.ready) break
        }
      }
      const url = downloadUrl(finalName)
      window.open(url, '_blank')
    } catch (e) {
      setError("Échec de l'export")
    } finally {
      setLoading(false)
    }
  }

  return (
    <div>
      <button onClick={handle} disabled={loading} className="btn-secondary">
        <Download className="h-4 w-4 mr-2" />
        {loading ? 'Génération…' : label}
      </button>
      {error && <p className="text-xs text-red-600 mt-1">{error}</p>}
    </div>
  )
}
