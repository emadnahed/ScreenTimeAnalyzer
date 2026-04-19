import {
  BarChart as RechartsBarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from 'recharts'
import { formatMinutes } from '@/lib/utils'

interface BarChartProps {
  data: Array<{
    name: string
    value: number
    color?: string
  }>
  color?: string
  height?: number
  layout?: 'horizontal' | 'vertical'
}

export default function BarChart({
  data,
  color = '#6C5DD3',
  height = 300,
  layout = 'vertical',
}: BarChartProps) {
  if (layout === 'horizontal') {
    return (
      <ResponsiveContainer width="100%" height={height}>
        <RechartsBarChart
          data={data}
          layout="vertical"
          margin={{ top: 0, right: 0, left: 0, bottom: 0 }}
        >
          <CartesianGrid strokeDasharray="3 3" stroke="#3A3A4D" horizontal={false} />
          <XAxis
            type="number"
            tickFormatter={(v) => formatMinutes(v)}
            stroke="#92929D"
            fontSize={12}
            tickLine={false}
            axisLine={false}
          />
          <YAxis
            type="category"
            dataKey="name"
            stroke="#92929D"
            fontSize={12}
            tickLine={false}
            axisLine={false}
            width={100}
          />
          <Tooltip
            content={({ active, payload }) => {
              if (active && payload && payload.length) {
                const item = payload[0].payload
                return (
                  <div className="bg-surface border border-border rounded-xl px-3 py-2">
                    <p className="text-white font-medium">{item.name}</p>
                    <p className="text-muted text-sm">{formatMinutes(item.value)}</p>
                  </div>
                )
              }
              return null
            }}
          />
          <Bar dataKey="value" fill={color} radius={[0, 4, 4, 0]} />
        </RechartsBarChart>
      </ResponsiveContainer>
    )
  }

  return (
    <ResponsiveContainer width="100%" height={height}>
      <RechartsBarChart data={data} margin={{ top: 0, right: 0, left: 0, bottom: 0 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="#3A3A4D" vertical={false} />
        <XAxis
          dataKey="name"
          stroke="#92929D"
          fontSize={12}
          tickLine={false}
          axisLine={false}
        />
        <YAxis
          tickFormatter={(v) => formatMinutes(v)}
          stroke="#92929D"
          fontSize={12}
          tickLine={false}
          axisLine={false}
          width={50}
        />
        <Tooltip
          content={({ active, payload }) => {
            if (active && payload && payload.length) {
              const item = payload[0].payload
              return (
                <div className="bg-surface border border-border rounded-xl px-3 py-2">
                  <p className="text-white font-medium">{item.name}</p>
                  <p className="text-muted text-sm">{formatMinutes(item.value)}</p>
                </div>
              )
            }
            return null
          }}
        />
        <Bar dataKey="value" fill={color} radius={[4, 4, 0, 0]} />
      </RechartsBarChart>
    </ResponsiveContainer>
  )
}
