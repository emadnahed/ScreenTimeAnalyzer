import { PieChart, Pie, Cell, ResponsiveContainer, Tooltip } from 'recharts'
import { formatMinutes, formatPercentage } from '@/lib/utils'

interface DonutChartProps {
  data: Array<{
    name: string
    value: number
    color: string
    percentage?: number
  }>
  centerLabel?: string
  centerValue?: string
}

export default function DonutChart({ data, centerLabel, centerValue }: DonutChartProps) {
  return (
    <div className="relative">
      <ResponsiveContainer width="100%" height={240}>
        <PieChart>
          <Pie
            data={data}
            cx="50%"
            cy="50%"
            innerRadius={70}
            outerRadius={100}
            paddingAngle={2}
            dataKey="value"
          >
            {data.map((entry, index) => (
              <Cell key={`cell-${index}`} fill={entry.color} />
            ))}
          </Pie>
          <Tooltip
            content={({ active, payload }) => {
              if (active && payload && payload.length) {
                const item = payload[0].payload
                return (
                  <div className="bg-surface border border-border rounded-xl px-3 py-2">
                    <p className="text-white font-medium">{item.name}</p>
                    <p className="text-muted text-sm">
                      {formatMinutes(item.value)} ({formatPercentage(item.percentage || 0)})
                    </p>
                  </div>
                )
              }
              return null
            }}
          />
        </PieChart>
      </ResponsiveContainer>

      {/* Center Label */}
      {(centerLabel || centerValue) && (
        <div className="absolute inset-0 flex items-center justify-center">
          <div className="text-center">
            {centerValue && (
              <p className="text-2xl font-bold text-white">{centerValue}</p>
            )}
            {centerLabel && (
              <p className="text-sm text-muted">{centerLabel}</p>
            )}
          </div>
        </div>
      )}

      {/* Legend */}
      <div className="flex flex-wrap justify-center gap-4 mt-4">
        {data.slice(0, 4).map((item, index) => (
          <div key={index} className="flex items-center gap-2">
            <div
              className="w-3 h-3 rounded-full"
              style={{ backgroundColor: item.color }}
            />
            <span className="text-sm text-muted">{item.name}</span>
          </div>
        ))}
      </div>
    </div>
  )
}
