import React from 'react'

const Pill = ({ label, value, color }) => (
  <div className="flex flex-col items-center bg-white border rounded-md px-3 py-2 flex-1">
    <span className="text-xs text-gray-500">{label}</span>
    <span className="text-lg font-semibold" style={{ color }}>
      {value != null ? `${Math.round(value)} %` : '—'}
    </span>
  </div>
)

export default function ClassSummaryBar({ summary }) {
  if (!summary) {
    return <div className="text-sm text-gray-500">En attente de données…</div>
  }
  return (
    <div className="flex gap-2">
      <Pill label="% Attentifs" value={summary.pct_attentive} color="#10b981" />
      <Pill label="% Distraits" value={summary.pct_distracted} color="#f59e0b" />
      <Pill label="% Confusion" value={summary.pct_confused} color="#ef4444" />
    </div>
  )
}
