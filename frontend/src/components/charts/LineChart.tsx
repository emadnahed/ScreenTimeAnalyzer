import {
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Area,
  ComposedChart,
} from 'recharts'
import { format, parseISO } from 'date-fns'
import { formatMinutes } from '@/lib/utils'

interface LineChartProps {
  data: Array<{
    date: string
    value: number
    [key: string]: string | number
  }>
  dataKey?: string
  color?: string
  showArea?: boolean
  height?: number
}

export default function LineChart({
  data,
  dataKey = 'value',
  color = '#6C5DD3',
  showArea = true,
  height = 300,
}: LineChartProps) {
  const formatDate = (dateStr: string) => {
    try {
      return format(parseISO(dateStr), 'MMM d')
    } catch {
      return dateStr
    }
  }

  return (
    <ResponsiveContainer width="100%" height={height}>
      <ComposedChart data={data} margin={{ top: 10, right: 10, left: 0, bottom: 0 }}>
        <defs>
          <linearGradient id="colorValue" x1="0" y1="0" x2="0" y2="1">
            <stop offset="5%" stopColor={color} stopOpacity={0.3} />
            <stop offset="95%" stopColor={color} stopOpacity={0} />
          </linearGradient>
        </defs>
        <CartesianGrid
          strokeDasharray="3 3"
          stroke="#3A3A4D"
          vertical={false}
        />
        <XAxis
          dataKey="date"
          tickFormatter={formatDate}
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
          content={({ active, payload, label }) => {
            if (active && payload && payload.length) {
              return (
                <div className="bg-surface border border-border rounded-xl px-3 py-2">
                  <p className="text-white font-medium">{formatDate(label)}</p>
                  <p className="text-muted text-sm">
                    {formatMinutes(payload[0].value as number)}
                  </p>
                </div>
              )
            }
            return null
          }}
        />
        {showArea && (
          <Area
            type="monotone"
            dataKey={dataKey}
            stroke="none"
            fill="url(#colorValue)"
          />
        )}
        <Line
          type="monotone"
          dataKey={dataKey}
          stroke={color}
          strokeWidth={2}
          dot={false}
          activeDot={{ r: 6, fill: color }}
        />
      </ComposedChart>
    </ResponsiveContainer>
  )
}
