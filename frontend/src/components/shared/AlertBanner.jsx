import React from 'react'
import { AlertTriangle, Info, X } from 'lucide-react'

const STYLES = {
  info: 'bg-blue-50 text-blue-800 border-blue-200',
  warning: 'bg-orange-50 text-orange-800 border-orange-200',
  critical: 'bg-red-50 text-red-800 border-red-200',
}

export default function AlertBanner({ severity = 'info', message, onClose }) {
  const Icon = severity === 'info' ? Info : AlertTriangle
  return (
    <div className={`flex items-start gap-3 rounded-md border px-4 py-3 ${STYLES[severity] || STYLES.info}`}>
      <Icon className="h-5 w-5 mt-0.5 flex-shrink-0" />
      <p className="flex-1 text-sm leading-relaxed">{message}</p>
      {onClose && (
        <button onClick={onClose} className="text-current opacity-60 hover:opacity-100" aria-label="Fermer">
          <X className="h-4 w-4" />
        </button>
      )}
    </div>
  )
}
