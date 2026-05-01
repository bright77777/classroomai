import React from 'react'
import { engagementColor } from '../../utils/colors'

export default function ClassHeatmap({ rows = [] }) {
  // rows: [{student_label, cells: [{minute, engagement}]}]
  if (!rows.length) {
    return <div className="text-center text-sm text-gray-500 py-8">Aucune donnée</div>
  }
  const maxMinute = Math.max(0, ...rows.flatMap((r) => r.cells.map((c) => c.minute)))
  return (
    <div className="overflow-auto">
      <table className="border-collapse text-xs">
        <thead>
          <tr>
            <th className="px-2 py-1 text-left text-gray-600 sticky left-0 bg-white">Étudiant</th>
            {Array.from({ length: maxMinute + 1 }).map((_, i) => (
              <th key={i} className="px-1 py-1 text-gray-500 font-normal">{i}m</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.student_label}>
              <td className="px-2 py-1 sticky left-0 bg-white text-gray-800 whitespace-nowrap">
                {r.student_label}
              </td>
              {Array.from({ length: maxMinute + 1 }).map((_, i) => {
                const cell = r.cells.find((c) => c.minute === i)
                const v = cell?.engagement
                return (
                  <td
                    key={i}
                    title={cell ? `min ${i}: ${v?.toFixed(2)}` : '—'}
                    style={{ background: cell ? engagementColor(v) : '#f3f4f6' }}
                    className="w-6 h-6 border border-white"
                  />
                )
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
