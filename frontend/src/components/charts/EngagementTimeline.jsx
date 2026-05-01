import React from 'react'
import {
  CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from 'recharts'

export default function EngagementTimeline({ data = [], height = 240 }) {
  return (
    <div className="w-full">
      <ResponsiveContainer width="100%" height={height}>
        <LineChart data={data} margin={{ top: 10, right: 16, left: 0, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
          <XAxis dataKey="label" tick={{ fontSize: 11 }} />
          <YAxis domain={[-1, 1]} tick={{ fontSize: 11 }} />
          <Tooltip
            formatter={(v) => Number(v).toFixed(2)}
            labelStyle={{ color: '#374151' }}
            contentStyle={{ fontSize: 12 }}
          />
          <Line type="monotone" dataKey="engagement" stroke="#2563eb" strokeWidth={2} dot={false} />
          <Line type="monotone" dataKey="attention" stroke="#10b981" strokeWidth={2} dot={false} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}
