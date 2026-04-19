import { useWeeklyTrends, useDayOfWeekAnalysis, useDailyStats } from '@/hooks/useAnalytics'
import LineChart from '@/components/charts/LineChart'
import BarChart from '@/components/charts/BarChart'
import { formatMinutes, formatChange, getChangeColor, cn } from '@/lib/utils'
import { TrendingUp, TrendingDown, Calendar } from 'lucide-react'

export default function Trends() {
  const { data: weeklyTrends, isLoading: weeklyLoading } = useWeeklyTrends()
  const { data: dayOfWeek, isLoading: dayLoading } = useDayOfWeekAnalysis()
  const { data: dailyStats, isLoading: dailyLoading } = useDailyStats()

  const isLoading = weeklyLoading || dayLoading || dailyLoading

  // Transform day of week data for bar chart
  const dayOrder = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']
  const dayLabels = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']

  const dayOfWeekData = dayOrder.map((day, index) => ({
    name: dayLabels[index],
    value: dayOfWeek?.[day as keyof typeof dayOfWeek]?.average || 0,
  }))

  // Daily trend chart data
  const dailyChartData = dailyStats?.map((stat) => ({
    date: stat.date,
    value: stat.total_usage_minutes,
  })) || []

  // Get latest trend
  const latestTrend = weeklyTrends?.[weeklyTrends.length - 1]

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="text-muted">Loading...</div>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* Page Title */}
      <div>
        <h1 className="text-2xl font-bold text-white">Trends</h1>
        <p className="text-muted">Analyze your usage patterns over time</p>
      </div>

      {/* Summary Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {/* Current Week */}
        <div className="card">
          <div className="flex items-center gap-3 mb-2">
            <div className="w-10 h-10 bg-accent/10 rounded-xl flex items-center justify-center">
              <Calendar className="w-5 h-5 text-accent" />
            </div>
            <div>
              <p className="text-sm text-muted">This Week</p>
              <p className="text-xl font-bold text-white">
                {latestTrend ? formatMinutes(latestTrend.total_usage_minutes) : '-'}
              </p>
            </div>
          </div>
          {latestTrend?.change_from_previous !== null && latestTrend?.change_from_previous !== undefined && (
            <div className={cn('flex items-center gap-1', getChangeColor(latestTrend.change_from_previous))}>
              {latestTrend.change_from_previous > 0 ? (
                <TrendingUp className="w-4 h-4" />
              ) : (
                <TrendingDown className="w-4 h-4" />
              )}
              <span className="text-sm font-medium">
                {formatChange(latestTrend.change_from_previous)} from last week
              </span>
            </div>
          )}
        </div>

        {/* Daily Average */}
        <div className="card">
          <div className="flex items-center gap-3 mb-2">
            <div className="w-10 h-10 bg-success/10 rounded-xl flex items-center justify-center">
              <TrendingDown className="w-5 h-5 text-success" />
            </div>
            <div>
              <p className="text-sm text-muted">Daily Average</p>
              <p className="text-xl font-bold text-white">
                {latestTrend ? formatMinutes(Math.round(latestTrend.avg_daily_usage)) : '-'}
              </p>
            </div>
          </div>
          <p className="text-sm text-muted">This week's daily average</p>
        </div>

        {/* Peak Day */}
        <div className="card">
          <div className="flex items-center gap-3 mb-2">
            <div className="w-10 h-10 bg-warning/10 rounded-xl flex items-center justify-center">
              <TrendingUp className="w-5 h-5 text-warning" />
            </div>
            <div>
              <p className="text-sm text-muted">Peak Day</p>
              <p className="text-xl font-bold text-white">
                {dayOfWeekData.reduce((max, day) => day.value > max.value ? day : max, dayOfWeekData[0])?.name || '-'}
              </p>
            </div>
          </div>
          <p className="text-sm text-muted">Highest average usage day</p>
        </div>
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Daily Usage Trend */}
        <div className="card">
          <h2 className="text-lg font-semibold text-white mb-4">Daily Usage</h2>
          <LineChart data={dailyChartData} height={300} />
        </div>

        {/* Day of Week Analysis */}
        <div className="card">
          <h2 className="text-lg font-semibold text-white mb-4">Usage by Day of Week</h2>
          <BarChart data={dayOfWeekData} height={300} />
        </div>
      </div>

      {/* Weekly Trends Table */}
      <div className="card">
        <h2 className="text-lg font-semibold text-white mb-4">Weekly Summary</h2>
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr className="text-left border-b border-border">
                <th className="pb-3 text-sm font-medium text-muted">Week</th>
                <th className="pb-3 text-sm font-medium text-muted text-right">Total Usage</th>
                <th className="pb-3 text-sm font-medium text-muted text-right">Daily Avg</th>
                <th className="pb-3 text-sm font-medium text-muted text-right">Change</th>
              </tr>
            </thead>
            <tbody>
              {weeklyTrends?.slice().reverse().map((trend, index) => (
                <tr key={index} className="border-b border-border/50 hover:bg-surface-light/50">
                  <td className="py-3 text-sm text-white">
                    {trend.week_start} - {trend.week_end}
                  </td>
                  <td className="py-3 text-sm text-white text-right">
                    {formatMinutes(trend.total_usage_minutes)}
                  </td>
                  <td className="py-3 text-sm text-muted text-right">
                    {formatMinutes(Math.round(trend.avg_daily_usage))}
                  </td>
                  <td className={cn('py-3 text-sm text-right', getChangeColor(trend.change_from_previous))}>
                    {formatChange(trend.change_from_previous)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
