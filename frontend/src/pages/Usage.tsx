import { useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { Search, Play, Square, Monitor, Activity } from 'lucide-react'
import LineChart from '@/components/charts/LineChart'
import BarChart from '@/components/charts/BarChart'
import { useDailyStats, useAppRankings } from '@/hooks/useAnalytics'
import { usageApi, categoriesApi, trackerApi } from '@/services/api'
import { useStore } from '@/store/useStore'
import { formatMinutes } from '@/lib/utils'
import Button from '@/components/ui/Button'

type TabType = 'history' | 'realtime'

export default function Usage() {
  const { dateRange } = useStore()
  const queryClient = useQueryClient()
  const [searchTerm, setSearchTerm] = useState('')
  const [selectedCategory, setSelectedCategory] = useState<number | null>(null)
  const [activeTab, setActiveTab] = useState<TabType>('realtime')

  // Use HTTP API for tracker
  const { data: trackerStatus, refetch: refetchStatus } = useQuery({
    queryKey: ['tracker-status'],
    queryFn: trackerApi.getStatus,
    refetchInterval: 3000,
    enabled: activeTab === 'realtime',
  })

  const { data: runningApps } = useQuery({
    queryKey: ['running-apps'],
    queryFn: trackerApi.getRunningApps,
    refetchInterval: 3000,
    enabled: activeTab === 'realtime',
  })

  const { data: todayTracking, refetch: refetchToday } = useQuery({
    queryKey: ['today-tracking'],
    queryFn: trackerApi.getTodayTracking,
    refetchInterval: trackerStatus?.is_tracking ? 3000 : false,
    enabled: activeTab === 'realtime',
  })

  const { data: dailyStats, isLoading: dailyLoading } = useDailyStats()
  const { data: appRankings, isLoading: rankingsLoading } = useAppRankings('usage_minutes', 10)
  const { data: categories } = useQuery({
    queryKey: ['categories'],
    queryFn: categoriesApi.getAll,
  })
  const { data: usageRecords, isLoading: recordsLoading } = useQuery({
    queryKey: ['usage', dateRange, selectedCategory],
    queryFn: () => usageApi.getRecords(
      dateRange.startDate,
      dateRange.endDate,
      undefined,
      100
    ),
    enabled: activeTab === 'history',
  })

  const isLoading = activeTab === 'history' && (dailyLoading || rankingsLoading || recordsLoading)

  // Use HTTP API data
  const isTracking = trackerStatus?.is_tracking
  const activeApp = trackerStatus?.active_app
  const currentRunningApps = runningApps || []
  const todayApps = todayTracking?.apps || []

  const handleStartTracking = async () => {
    await trackerApi.start()
    refetchStatus()
  }

  const handleStopTracking = async () => {
    await trackerApi.stop()
    refetchStatus()
    refetchToday()
    // Invalidate usage queries to refresh data
    queryClient.invalidateQueries({ queryKey: ['usage'] })
    queryClient.invalidateQueries({ queryKey: ['analytics'] })
  }

  // Transform data for charts
  const chartData = dailyStats?.map((stat) => ({
    date: stat.date,
    value: stat.total_usage_minutes,
  })) || []

  const barData = appRankings?.map((app) => ({
    name: app.app_name.length > 15 ? app.app_name.slice(0, 15) + '...' : app.app_name,
    value: app.total_minutes,
  })) || []

  // Filter records by search term
  const filteredRecords = usageRecords?.filter((record) =>
    record.app_name.toLowerCase().includes(searchTerm.toLowerCase())
  ) || []

  // Filter running apps by search term
  const filteredRunningApps = currentRunningApps.filter((app) =>
    app.name?.toLowerCase().includes(searchTerm.toLowerCase())
  )

  return (
    <div className="space-y-6">
      {/* Page Title with Tabs */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Usage</h1>
          <p className="text-muted">Track and view app usage data</p>
        </div>

        {/* Tabs */}
        <div className="flex gap-2 bg-surface rounded-lg p-1">
          <button
            onClick={() => setActiveTab('realtime')}
            className={`px-4 py-2 rounded-md text-sm font-medium transition-colors flex items-center gap-2 ${
              activeTab === 'realtime'
                ? 'bg-accent text-white'
                : 'text-muted hover:text-white'
            }`}
          >
            <Activity className="w-4 h-4" />
            Real-time
          </button>
          <button
            onClick={() => setActiveTab('history')}
            className={`px-4 py-2 rounded-md text-sm font-medium transition-colors flex items-center gap-2 ${
              activeTab === 'history'
                ? 'bg-accent text-white'
                : 'text-muted hover:text-white'
            }`}
          >
            <Monitor className="w-4 h-4" />
            History
          </button>
        </div>
      </div>

      {activeTab === 'realtime' ? (
        <>
          {/* Tracker Controls */}
          <div className="card">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-4">
                <div className={`w-3 h-3 rounded-full ${
                  isTracking ? 'bg-success animate-pulse' : 'bg-muted'
                }`} />
                <div>
                  <h2 className="text-lg font-semibold text-white">
                    {isTracking ? 'Tracking Active' : 'Tracking Paused'}
                  </h2>
                  <p className="text-sm text-muted">
                    {isTracking
                      ? `Currently using: ${activeApp || 'Unknown'}`
                      : 'Click Start to begin tracking your app usage'}
                  </p>
                </div>
              </div>
              <div className="flex gap-2">
                {isTracking ? (
                  <Button onClick={handleStopTracking} variant="secondary">
                    <Square className="w-4 h-4 mr-2" />
                    Stop Tracking
                  </Button>
                ) : (
                  <Button onClick={handleStartTracking}>
                    <Play className="w-4 h-4 mr-2" />
                    Start Tracking
                  </Button>
                )}
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Today's Tracked Usage */}
            <div className="card">
              <h2 className="text-lg font-semibold text-white mb-4">Today's Tracked Usage</h2>
              {todayApps.length > 0 ? (
                <div className="space-y-3 max-h-[400px] overflow-y-auto">
                  {todayApps
                    .sort((a, b) => b.minutes - a.minutes)
                    .map((app) => (
                      <div key={app.app_name} className="flex items-center justify-between p-3 rounded-lg bg-surface-light/50">
                        <div>
                          <div className="text-white font-medium">{app.app_name}</div>
                          <div className="text-xs text-muted">{app.opens} session{app.opens !== 1 ? 's' : ''}</div>
                        </div>
                        <div className="text-right">
                          <div className="text-white font-medium">{formatMinutes(app.minutes)}</div>
                        </div>
                      </div>
                    ))}
                </div>
              ) : (
                <div className="text-center py-8 text-muted">
                  {isTracking
                    ? 'Start using apps to see tracking data...'
                    : 'Start tracking to see your app usage'}
                </div>
              )}
            </div>

            {/* Running Apps */}
            <div className="card">
              <div className="flex items-center justify-between mb-4">
                <h2 className="text-lg font-semibold text-white">Running Apps</h2>
                <div className="relative">
                  <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted" />
                  <input
                    type="text"
                    placeholder="Search..."
                    value={searchTerm}
                    onChange={(e) => setSearchTerm(e.target.value)}
                    className="input pl-10 w-48"
                  />
                </div>
              </div>
              <div className="space-y-2 max-h-[400px] overflow-y-auto">
                {filteredRunningApps.length > 0 ? (
                  filteredRunningApps.map((app, index) => (
                    <div
                      key={`${app.pid}-${index}`}
                      className={`flex items-center justify-between p-3 rounded-lg ${
                        app.is_active ? 'bg-accent/20 border border-accent/50' : 'bg-surface-light/50'
                      }`}
                    >
                      <div className="flex items-center gap-3">
                        <div className={`w-2 h-2 rounded-full ${app.is_active ? 'bg-accent' : 'bg-muted'}`} />
                        <div>
                          <div className="text-white font-medium">{app.name}</div>
                          {app.bundle_id && (
                            <div className="text-xs text-muted truncate max-w-[200px]">{app.bundle_id}</div>
                          )}
                        </div>
                      </div>
                      {app.is_active && (
                        <span className="text-xs px-2 py-1 rounded bg-accent/30 text-accent">Active</span>
                      )}
                    </div>
                  ))
                ) : (
                  <div className="text-center py-8 text-muted">
                    No running apps found
                  </div>
                )}
              </div>
            </div>
          </div>
        </>
      ) : (
        <>
          {/* History Tab Content */}
          {isLoading ? (
            <div className="flex items-center justify-center h-64">
              <div className="text-muted">Loading...</div>
            </div>
          ) : (
            <>
              {/* Charts Row */}
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                {/* Daily Usage Chart */}
                <div className="card">
                  <h2 className="text-lg font-semibold text-white mb-4">Daily Usage</h2>
                  <LineChart data={chartData} height={250} />
                </div>

                {/* Top Apps Chart */}
                <div className="card">
                  <h2 className="text-lg font-semibold text-white mb-4">Top Apps</h2>
                  <BarChart data={barData} height={250} layout="horizontal" />
                </div>
              </div>

              {/* Usage Records Table */}
              <div className="card">
                <div className="flex items-center justify-between mb-4">
                  <h2 className="text-lg font-semibold text-white">Usage Records</h2>
                  <div className="flex items-center gap-4">
                    {/* Search */}
                    <div className="relative">
                      <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted" />
                      <input
                        type="text"
                        placeholder="Search apps..."
                        value={searchTerm}
                        onChange={(e) => setSearchTerm(e.target.value)}
                        className="input pl-10 w-64"
                      />
                    </div>

                    {/* Category Filter */}
                    <select
                      value={selectedCategory || ''}
                      onChange={(e) => setSelectedCategory(e.target.value ? Number(e.target.value) : null)}
                      className="input"
                    >
                      <option value="">All Categories</option>
                      {categories?.map((cat) => (
                        <option key={cat.id} value={cat.id}>
                          {cat.name}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>

                {/* Table */}
                <div className="overflow-x-auto">
                  <table className="w-full">
                    <thead>
                      <tr className="text-left border-b border-border">
                        <th className="pb-3 text-sm font-medium text-muted">Date</th>
                        <th className="pb-3 text-sm font-medium text-muted">App</th>
                        <th className="pb-3 text-sm font-medium text-muted">Category</th>
                        <th className="pb-3 text-sm font-medium text-muted text-right">Usage</th>
                        <th className="pb-3 text-sm font-medium text-muted text-right">Notifications</th>
                        <th className="pb-3 text-sm font-medium text-muted text-right">Opens</th>
                      </tr>
                    </thead>
                    <tbody>
                      {filteredRecords.slice(0, 20).map((record) => (
                        <tr key={record.id} className="border-b border-border/50 hover:bg-surface-light/50">
                          <td className="py-3 text-sm text-muted">{record.usage_date}</td>
                          <td className="py-3 text-sm text-white font-medium">{record.app_name}</td>
                          <td className="py-3 text-sm text-muted">{record.category_name || 'Uncategorized'}</td>
                          <td className="py-3 text-sm text-white text-right">{formatMinutes(record.usage_minutes)}</td>
                          <td className="py-3 text-sm text-muted text-right">{record.notifications}</td>
                          <td className="py-3 text-sm text-muted text-right">{record.times_opened}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                {filteredRecords.length === 0 && (
                  <div className="text-center py-8 text-muted">
                    No records found
                  </div>
                )}
              </div>
            </>
          )}
        </>
      )}
    </div>
  )
}
