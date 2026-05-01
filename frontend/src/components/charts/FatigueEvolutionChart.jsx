import React from 'react'
import {
  Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from 'recharts'

export default function FatigueEvolutionChart({ data = [], height = 220 }) {
  return (
    <ResponsiveContainer width="100%" height={height}>
      <AreaChart data={data}>
        <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
        <XAxis dataKey="label" tick={{ fontSize: 11 }} />
        <YAxis domain={[0, 1]} tick={{ fontSize: 11 }} />
        <Tooltip formatter={(v) => Number(v).toFixed(2)} />
        <Area
          type="monotone"
          dataKey="fatigue"
          stroke="#f59e0b"
          fill="#fde68a"
          strokeWidth={2}
        />
      </AreaChart>
    </ResponsiveContainer>
  )
}
