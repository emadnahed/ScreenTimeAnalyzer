import { Clock, Bell, Smartphone, Target, Play, Square, Monitor } from 'lucide-react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import StatCard from '@/components/cards/StatCard'
import GoalCard from '@/components/cards/GoalCard'
import DonutChart from '@/components/charts/DonutChart'
import LineChart from '@/components/charts/LineChart'
import Button from '@/components/ui/Button'
import { useSummary, useDailyStats, useCategoryBreakdown } from '@/hooks/useAnalytics'
import { useGoals } from '@/hooks/useGoals'
import { trackerApi } from '@/services/api'
import { formatMinutes, formatHours } from '@/lib/utils'

export default function Dashboard() {
  const queryClient = useQueryClient()
  const { data: summary, isLoading: summaryLoading } = useSummary()
  const { data: dailyStats, isLoading: dailyLoading } = useDailyStats()
  const { data: categoryBreakdown, isLoading: categoryLoading } = useCategoryBreakdown()
  const { data: goals, isLoading: goalsLoading } = useGoals()

  // Real-time tracker data
  const { data: trackerStatus, refetch: refetchStatus } = useQuery({
    queryKey: ['tracker-status'],
    queryFn: trackerApi.getStatus,
    refetchInterval: 3000,
  })

  const { data: runningApps } = useQuery({
    queryKey: ['running-apps'],
    queryFn: trackerApi.getRunningApps,
    refetchInterval: 5000,
  })

  const { data: todayTracking, refetch: refetchToday } = useQuery({
    queryKey: ['today-tracking'],
    queryFn: trackerApi.getTodayTracking,
    refetchInterval: trackerStatus?.is_tracking ? 3000 : 10000,
  })

  const handleStartTracking = async () => {
    await trackerApi.start()
    refetchStatus()
  }

  const handleStopTracking = async () => {
    await trackerApi.stop()
    refetchStatus()
    refetchToday()
    queryClient.invalidateQueries({ queryKey: ['analytics'] })
  }

  const isLoading = summaryLoading || dailyLoading || categoryLoading || goalsLoading

  // Transform daily stats for line chart
  const chartData = dailyStats?.map((stat) => ({
    date: stat.date,
    value: stat.total_usage_minutes,
  })) || []

  // Transform category breakdown for donut chart
  const donutData = categoryBreakdown?.map((cat) => ({
    name: cat.category_name,
    value: cat.total_minutes,
    color: cat.color,
    percentage: cat.percentage,
  })) || []

  // Get sparkline data from last 7 days
  const sparklineData = dailyStats?.slice(-7).map((stat) => stat.total_usage_minutes) || []

  // Get top 3 active goals
  const activeGoals = goals?.filter((g) => g.is_active).slice(0, 3) || []

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="text-muted">Loading...</div>
      </div>
    )
  }

  // Get today's tracked apps sorted by usage
  const todayApps = todayTracking?.apps?.sort((a, b) => b.minutes - a.minutes) || []
  const todayTotalMinutes = todayApps.reduce((sum, app) => sum + app.minutes, 0)

  return (
    <div className="space-y-6">
      {/* Page Title */}
      <div>
        <h1 className="text-2xl font-bold text-white">Dashboard</h1>
        <p className="text-muted">Overview of your screen time</p>
      </div>

      {/* Today's Activity - Real-time Tracking */}
      <div className="card border-2 border-accent/30">
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-3">
            <div className={`w-3 h-3 rounded-full ${trackerStatus?.is_tracking ? 'bg-success animate-pulse' : 'bg-muted'}`} />
            <h2 className="text-lg font-semibold text-white">Today's Activity</h2>
            {trackerStatus?.is_tracking && trackerStatus?.active_app && (
              <span className="text-sm text-muted">Currently: {trackerStatus.active_app}</span>
            )}
          </div>
          <div className="flex items-center gap-3">
            {todayTotalMinutes > 0 && (
              <span className="text-accent font-semibold">{formatMinutes(todayTotalMinutes)} tracked</span>
            )}
            {trackerStatus?.is_tracking ? (
              <Button onClick={handleStopTracking} variant="secondary" className="!py-1.5 !px-3">
                <Square className="w-4 h-4 mr-1" />
                Stop
              </Button>
            ) : (
              <Button onClick={handleStartTracking} className="!py-1.5 !px-3">
                <Play className="w-4 h-4 mr-1" />
                Start Tracking
              </Button>
            )}
          </div>
        </div>

        {todayApps.length > 0 ? (
          <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-3">
            {todayApps.slice(0, 8).map((app) => (
              <div key={app.app_name} className="flex items-center gap-2 p-2 rounded-lg bg-surface-light/50">
                <Monitor className="w-4 h-4 text-accent" />
                <div className="flex-1 min-w-0">
                  <p className="text-sm text-white truncate">{app.app_name}</p>
                  <p className="text-xs text-muted">{formatMinutes(app.minutes)}</p>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="flex items-center gap-4">
            <div className="flex -space-x-2">
              {runningApps?.slice(0, 5).map((app, i) => (
                <div key={i} className="w-8 h-8 rounded-full bg-surface-light border-2 border-surface flex items-center justify-center text-xs text-white">
                  {app.name?.charAt(0)}
                </div>
              ))}
            </div>
            <p className="text-sm text-muted">
              {runningApps?.length || 0} apps running. {trackerStatus?.is_tracking ? 'Tracking your usage...' : 'Start tracking to record usage.'}
            </p>
          </div>
        )}
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          title="Total Screen Time"
          value={summary ? formatHours(summary.total_hours) : '0h'}
          subtitle={summary ? `${formatMinutes(summary.avg_daily_minutes)} daily avg` : ''}
          sparklineData={sparklineData}
          icon={<Clock className="w-6 h-6" />}
        />
        <StatCard
          title="Notifications"
          value={summary?.total_notifications.toLocaleString() || '0'}
          subtitle="Total received"
          icon={<Bell className="w-6 h-6" />}
        />
        <StatCard
          title="Apps Used"
          value={summary?.unique_apps.toString() || '0'}
          subtitle={summary?.most_used_app ? `Top: ${summary.most_used_app}` : ''}
          icon={<Smartphone className="w-6 h-6" />}
        />
        <StatCard
          title="Active Goals"
          value={activeGoals.length.toString()}
          subtitle={`${activeGoals.filter((g) => g.is_warning || g.is_exceeded).length} need attention`}
          icon={<Target className="w-6 h-6" />}
        />
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Usage Over Time */}
        <div className="card lg:col-span-2">
          <h2 className="text-lg font-semibold text-white mb-4">Usage Over Time</h2>
          <LineChart data={chartData} />
        </div>

        {/* Category Breakdown */}
        <div className="card">
          <h2 className="text-lg font-semibold text-white mb-4">By Category</h2>
          <DonutChart
            data={donutData}
            centerValue={summary ? formatHours(summary.total_hours) : '0h'}
            centerLabel="Total"
          />
        </div>
      </div>

      {/* Goals Section */}
      {activeGoals.length > 0 && (
        <div>
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold text-white">Active Goals</h2>
            <a href="/goals" className="text-sm text-accent hover:text-accent-light">
              View all
            </a>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {activeGoals.map((goal) => (
              <GoalCard key={goal.id} goal={goal} />
            ))}
          </div>
        </div>
      )}

      {/* Top Apps */}
      {summary?.most_used_app && (
        <div className="card">
          <h2 className="text-lg font-semibold text-white mb-4">Most Used Apps</h2>
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-accent/10 rounded-xl flex items-center justify-center">
                  <Smartphone className="w-5 h-5 text-accent" />
                </div>
                <div>
                  <p className="font-medium text-white">{summary.most_used_app}</p>
                  <p className="text-sm text-muted">Most used</p>
                </div>
              </div>
              <p className="font-semibold text-white">
                {formatMinutes(summary.most_used_app_minutes)}
              </p>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
