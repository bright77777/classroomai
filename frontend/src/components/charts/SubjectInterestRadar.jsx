import React from 'react'
import {
  PolarAngleAxis, PolarGrid, PolarRadiusAxis, Radar, RadarChart, ResponsiveContainer, Tooltip,
} from 'recharts'

export default function SubjectInterestRadar({ profiles = [], height = 280 }) {
  const data = profiles.map((p) => ({
    subject: p.subject,
    score: Number((p.interest_score || 0).toFixed(1)),
  }))
  if (!data.length) {
    return <div className="text-center text-sm text-gray-500 py-8">Aucune matière analysée</div>
  }
  return (
    <ResponsiveContainer width="100%" height={height}>
      <RadarChart data={data}>
        <PolarGrid />
        <PolarAngleAxis dataKey="subject" tick={{ fontSize: 11 }} />
        <PolarRadiusAxis angle={30} domain={[0, 100]} tick={{ fontSize: 10 }} />
        <Radar name="Intérêt" dataKey="score" stroke="#2563eb" fill="#2563eb" fillOpacity={0.3} />
        <Tooltip />
      </RadarChart>
    </ResponsiveContainer>
  )
}
