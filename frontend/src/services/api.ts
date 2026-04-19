// Types
export interface UsageSummary {
  total_minutes: number
  total_hours: number
  avg_daily_minutes: number
  total_notifications: number
  total_opens: number
  unique_apps: number
  unique_days: number
  days_tracked: number
  most_used_app: string | null
  most_used_app_minutes: number
  least_used_app: string | null
  least_used_app_minutes: number
  notifications_per_minute: number
}

export interface DailyStats {
  date: string
  total_minutes: number
  total_usage_minutes: number
  total_notifications: number
  total_opens: number
  total_times_opened: number
  app_count: number
  top_app: string | null
  top_app_usage: number
}

export interface CategoryBreakdown {
  id: number
  category_id: number | null
  name: string
  category_name: string
  color: string
  icon: string
  total_minutes: number
  percentage: number
}

export interface WeeklyTrend {
  week_start: string
  week_end: string
  total_usage_minutes: number
  avg_daily_usage: number
  change_from_previous: number | null
}

export interface AppRanking {
  app_name: string
  total_minutes: number
  total_notifications: number
  total_opens: number
  day_count: number
  category_name: string | null
}

export interface Goal {
  id: number
  name: string
  goal_type: string
  period: string
  target_minutes: number
  app_name: string | null
  category_id: number | null
  category_name: string | null
  start_time: string | null
  end_time: string | null
  is_active: boolean
  created_at: string
  current_minutes: number
  current_progress: number
  progress_percent: number
  progress_percentage: number
  is_exceeded: boolean
  is_warning: boolean
}

export interface GoalCreate {
  name: string
  target_minutes: number
  goal_type: string
  period: string
  app_name?: string
  category_id?: number
  start_time?: string
  end_time?: string
}

export interface Category {
  id: number
  name: string
  color: string
  icon: string
  is_default: boolean
  sort_order: number
}

export interface UsageRecord {
  id: number
  app_name: string
  category_id: number | null
  category_name: string | null
  category_color: string | null
  usage_date: string
  usage_minutes: number
  notifications: number
  times_opened: number
}

export interface SettingsFlat {
  theme: string
  notification_enabled: string
  notification_warning_threshold: string
  data_retention_days: string
  first_day_of_week: string
  time_format: string
}

export interface Settings {
  notification: {
    enabled: boolean
    warning_threshold: number
    sound_enabled: boolean
  }
  display: {
    theme: string
    time_format: string
    first_day_of_week: string
  }
  data: {
    retention_days: number
    default_goal_minutes: number
    auto_backup_enabled: boolean
    backup_interval_days: number
  }
  sidebar_collapsed: boolean
  last_import_path: string | null
}

export interface DayOfWeekStats {
  average: number
  total: number
  max: number
  min: number
  count: number
}

export interface DayOfWeekAnalysis {
  monday: DayOfWeekStats | null
  tuesday: DayOfWeekStats | null
  wednesday: DayOfWeekStats | null
  thursday: DayOfWeekStats | null
  friday: DayOfWeekStats | null
  saturday: DayOfWeekStats | null
  sunday: DayOfWeekStats | null
}

// Check if we're in Electron
const isElectron = () => {
  return typeof window !== 'undefined' && window.electronAPI !== undefined
}

// Get the Electron API
const getElectronAPI = () => {
  if (isElectron()) {
    return (window as unknown as { electronAPI: ElectronAPI }).electronAPI
  }
  return null
}

// Type for Electron API
interface ElectronAPI {
  tracker: {
    getActiveApp: () => Promise<{ name: string; title: string; bundleId: string; pid: number } | null>
    getRunningApps: () => Promise<{ name: string; bundleId: string; pid: number; isActive: boolean }[]>
    start: (interval?: number) => Promise<{ status: string }>
    stop: () => Promise<{ status: string; data: Record<string, { minutes: number; opens: number }> }>
    getStatus: () => Promise<{ isTracking: boolean; activeApp: string | null }>
    getTodayUsage: () => Promise<{ app_name: string; usage_minutes: number; times_opened: number; category_name: string | null; category_color: string | null }[]>
    save: () => Promise<{ status: string }>
  }
  analytics: {
    getSummary: (startDate: string, endDate: string) => Promise<UsageSummary>
    getDaily: (startDate: string, endDate: string) => Promise<DailyStats[]>
    getCategoryBreakdown: (startDate: string, endDate: string) => Promise<CategoryBreakdown[]>
    getAppRankings: (startDate: string, endDate: string, limit?: number) => Promise<AppRanking[]>
    getUsage: (startDate: string, endDate: string) => Promise<UsageRecord[]>
  }
  categories: {
    list: () => Promise<Category[]>
    create: (data: { name: string; color: string; icon: string }) => Promise<Category>
    update: (id: number, data: { name: string; color: string; icon: string }) => Promise<Category>
    delete: (id: number) => Promise<{ status: string }>
    assignApp: (appName: string, categoryId: number) => Promise<{ status: string }>
  }
  goals: {
    list: (activeOnly?: boolean, withProgress?: boolean) => Promise<Goal[]>
    create: (data: GoalCreate) => Promise<Goal>
    update: (id: number, data: GoalCreate) => Promise<Goal>
    delete: (id: number) => Promise<{ status: string }>
    toggle: (id: number, isActive: boolean) => Promise<{ status: string }>
  }
  settings: {
    get: () => Promise<SettingsFlat>
    update: (settings: Partial<SettingsFlat>) => Promise<SettingsFlat>
  }
}

// Default date range helper
const getDefaultDateRange = () => {
  const end = new Date()
  const start = new Date()
  start.setDate(start.getDate() - 7)
  return {
    startDate: start.toISOString().split('T')[0],
    endDate: end.toISOString().split('T')[0],
  }
}

// Analytics API
export const analyticsApi = {
  getSummary: async (startDate?: string, endDate?: string) => {
    const api = getElectronAPI()
    const { startDate: defaultStart, endDate: defaultEnd } = getDefaultDateRange()
    const start = startDate || defaultStart
    const end = endDate || defaultEnd

    if (api) {
      const result = await api.analytics.getSummary(start, end)
      return {
        ...result,
        total_hours: (result.total_minutes || 0) / 60,
        unique_days: result.days_tracked || 0,
      } as UsageSummary
    }
    throw new Error('Electron API not available')
  },

  getDailyStats: async (startDate?: string, endDate?: string) => {
    const api = getElectronAPI()
    const { startDate: defaultStart, endDate: defaultEnd } = getDefaultDateRange()
    const start = startDate || defaultStart
    const end = endDate || defaultEnd

    if (api) {
      const result = await api.analytics.getDaily(start, end)
      return result.map(r => ({
        ...r,
        total_usage_minutes: r.total_minutes,
        total_times_opened: r.total_opens,
      })) as DailyStats[]
    }
    throw new Error('Electron API not available')
  },

  getCategoryBreakdown: async (startDate?: string, endDate?: string) => {
    const api = getElectronAPI()
    const { startDate: defaultStart, endDate: defaultEnd } = getDefaultDateRange()
    const start = startDate || defaultStart
    const end = endDate || defaultEnd

    if (api) {
      const result = await api.analytics.getCategoryBreakdown(start, end)
      const total = result.reduce((sum, r) => sum + r.total_minutes, 0)
      return result.map(r => ({
        ...r,
        category_id: r.id,
        category_name: r.name,
        percentage: total > 0 ? (r.total_minutes / total) * 100 : 0,
      })) as CategoryBreakdown[]
    }
    throw new Error('Electron API not available')
  },

  getWeeklyTrends: async (_startDate?: string, _endDate?: string) => {
    // Not implemented in Electron version - return empty array
    return [] as WeeklyTrend[]
  },

  getAppRankings: async (startDate?: string, endDate?: string, _metric = 'usage_minutes', limit = 10) => {
    const api = getElectronAPI()
    const { startDate: defaultStart, endDate: defaultEnd } = getDefaultDateRange()
    const start = startDate || defaultStart
    const end = endDate || defaultEnd

    if (api) {
      return await api.analytics.getAppRankings(start, end, limit)
    }
    throw new Error('Electron API not available')
  },

  getDayOfWeekAnalysis: async (_startDate?: string, _endDate?: string) => {
    // Not implemented in Electron version - return null stats
    return {
      monday: null,
      tuesday: null,
      wednesday: null,
      thursday: null,
      friday: null,
      saturday: null,
      sunday: null,
    } as DayOfWeekAnalysis
  },
}

// Goals API
export const goalsApi = {
  getAll: async (activeOnly = true, withProgress = true) => {
    const api = getElectronAPI()
    if (api) {
      const result = await api.goals.list(activeOnly, withProgress)
      return result.map(g => ({
        ...g,
        is_active: Boolean(g.is_active),
        current_progress: g.current_minutes || 0,
        progress_percentage: g.progress_percent || 0,
        is_warning: g.progress_percent >= 80 && !g.is_exceeded,
      })) as Goal[]
    }
    throw new Error('Electron API not available')
  },

  get: async (id: number) => {
    const goals = await goalsApi.getAll(false, true)
    return goals.find(g => g.id === id) || null
  },

  create: async (goal: GoalCreate) => {
    const api = getElectronAPI()
    if (api) {
      return await api.goals.create(goal)
    }
    throw new Error('Electron API not available')
  },

  update: async (id: number, goal: Partial<GoalCreate>) => {
    const api = getElectronAPI()
    if (api) {
      return await api.goals.update(id, goal as GoalCreate)
    }
    throw new Error('Electron API not available')
  },

  delete: async (id: number) => {
    const api = getElectronAPI()
    if (api) {
      await api.goals.delete(id)
    } else {
      throw new Error('Electron API not available')
    }
  },

  activate: async (id: number) => {
    const api = getElectronAPI()
    if (api) {
      await api.goals.toggle(id, true)
      return await goalsApi.get(id)
    }
    throw new Error('Electron API not available')
  },

  deactivate: async (id: number) => {
    const api = getElectronAPI()
    if (api) {
      await api.goals.toggle(id, false)
      return await goalsApi.get(id)
    }
    throw new Error('Electron API not available')
  },
}

// Categories API
export const categoriesApi = {
  getAll: async () => {
    const api = getElectronAPI()
    if (api) {
      return await api.categories.list()
    }
    throw new Error('Electron API not available')
  },

  get: async (id: number) => {
    const categories = await categoriesApi.getAll()
    return categories.find(c => c.id === id) || null
  },

  create: async (category: { name: string; color?: string; icon?: string }) => {
    const api = getElectronAPI()
    if (api) {
      return await api.categories.create({
        name: category.name,
        color: category.color || '#6366f1',
        icon: category.icon || 'folder',
      })
    }
    throw new Error('Electron API not available')
  },

  update: async (id: number, category: { name?: string; color?: string; icon?: string }) => {
    const api = getElectronAPI()
    if (api) {
      const existing = await categoriesApi.get(id)
      return await api.categories.update(id, {
        name: category.name || existing?.name || '',
        color: category.color || existing?.color || '#6366f1',
        icon: category.icon || existing?.icon || 'folder',
      })
    }
    throw new Error('Electron API not available')
  },

  delete: async (id: number) => {
    const api = getElectronAPI()
    if (api) {
      await api.categories.delete(id)
    } else {
      throw new Error('Electron API not available')
    }
  },
}

// Usage API
export const usageApi = {
  getRecords: async (startDate?: string, endDate?: string, _appName?: string, _limit = 100) => {
    const api = getElectronAPI()
    const { startDate: defaultStart, endDate: defaultEnd } = getDefaultDateRange()
    const start = startDate || defaultStart
    const end = endDate || defaultEnd

    if (api) {
      return await api.analytics.getUsage(start, end)
    }
    throw new Error('Electron API not available')
  },

  getApps: async () => {
    const api = getElectronAPI()
    if (api) {
      const rankings = await api.analytics.getAppRankings(
        '2000-01-01',
        new Date().toISOString().split('T')[0],
        1000
      )
      return rankings.map(r => r.app_name)
    }
    throw new Error('Electron API not available')
  },

  getDateRange: async () => {
    // Return a reasonable default since we don't track this yet
    const today = new Date().toISOString().split('T')[0]
    return {
      start_date: today,
      end_date: today,
      has_data: true,
    }
  },

  importCSV: async (_file: File) => {
    // CSV import not implemented in Electron version yet
    throw new Error('CSV import not implemented')
  },
}

// Settings API
export const settingsApi = {
  get: async () => {
    const api = getElectronAPI()
    if (api) {
      const settings = await api.settings.get()
      return {
        notification: {
          enabled: settings.notification_enabled === 'true',
          warning_threshold: parseInt(settings.notification_warning_threshold || '80'),
          sound_enabled: true,
        },
        display: {
          theme: settings.theme || 'system',
          time_format: settings.time_format || '12h',
          first_day_of_week: settings.first_day_of_week || 'monday',
        },
        data: {
          retention_days: parseInt(settings.data_retention_days || '365'),
          default_goal_minutes: 60,
          auto_backup_enabled: false,
          backup_interval_days: 7,
        },
        sidebar_collapsed: false,
        last_import_path: null,
      }
    }
    throw new Error('Electron API not available')
  },

  update: async (settings: Record<string, unknown>) => {
    const api = getElectronAPI()
    if (api) {
      // Flatten nested settings for storage
      const flat: Record<string, string> = {}
      if (settings.notification) {
        const n = settings.notification as { enabled?: boolean; warning_threshold?: number }
        if (n.enabled !== undefined) flat.notification_enabled = String(n.enabled)
        if (n.warning_threshold !== undefined) flat.notification_warning_threshold = String(n.warning_threshold)
      }
      if (settings.display) {
        const d = settings.display as { theme?: string; time_format?: string; first_day_of_week?: string }
        if (d.theme) flat.theme = d.theme
        if (d.time_format) flat.time_format = d.time_format
        if (d.first_day_of_week) flat.first_day_of_week = d.first_day_of_week
      }
      if (settings.data) {
        const dt = settings.data as { retention_days?: number }
        if (dt.retention_days) flat.data_retention_days = String(dt.retention_days)
      }
      await api.settings.update(flat)
      return await settingsApi.get()
    }
    throw new Error('Electron API not available')
  },

  reset: async () => {
    // Reset not implemented - just return current settings
    return await settingsApi.get()
  },
}

// Tracker API
export interface TrackerStatus {
  is_tracking: boolean
  active_app: string | null
}

export interface RunningApp {
  name: string
  bundle_id: string | null
  is_active: boolean
  pid: number
}

export interface TrackedApp {
  app_name: string
  minutes: number
  usage_minutes: number
  opens: number
  times_opened: number
  category_name: string | null
  category_color: string | null
}

export interface TodayTracking {
  date: string
  apps: TrackedApp[]
}

export const trackerApi = {
  getStatus: async () => {
    const api = getElectronAPI()
    if (api) {
      const status = await api.tracker.getStatus()
      return {
        is_tracking: status.isTracking,
        active_app: status.activeApp,
      }
    }
    throw new Error('Electron API not available')
  },

  start: async () => {
    const api = getElectronAPI()
    if (api) {
      const result = await api.tracker.start()
      return { status: result.status, message: 'Tracking started' }
    }
    throw new Error('Electron API not available')
  },

  stop: async () => {
    const api = getElectronAPI()
    if (api) {
      const result = await api.tracker.stop()
      return { status: result.status, message: 'Tracking stopped' }
    }
    throw new Error('Electron API not available')
  },

  getRunningApps: async () => {
    const api = getElectronAPI()
    if (api) {
      const apps = await api.tracker.getRunningApps()
      return apps.map(a => ({
        name: a.name,
        bundle_id: a.bundleId,
        is_active: a.isActive,
        pid: a.pid,
      }))
    }
    throw new Error('Electron API not available')
  },

  getActiveApp: async () => {
    const api = getElectronAPI()
    if (api) {
      const app = await api.tracker.getActiveApp()
      return {
        app_name: app?.name || null,
        timestamp: new Date().toISOString(),
      }
    }
    throw new Error('Electron API not available')
  },

  getTodayTracking: async () => {
    const api = getElectronAPI()
    if (api) {
      const usage = await api.tracker.getTodayUsage()
      return {
        date: new Date().toISOString().split('T')[0],
        apps: usage.map(u => ({
          app_name: u.app_name,
          minutes: u.usage_minutes,
          usage_minutes: u.usage_minutes,
          opens: u.times_opened,
          times_opened: u.times_opened,
          category_name: u.category_name,
          category_color: u.category_color,
        })),
      }
    }
    throw new Error('Electron API not available')
  },

  saveTrackedData: async () => {
    const api = getElectronAPI()
    if (api) {
      const result = await api.tracker.save()
      return { status: result.status, apps_saved: 0 }
    }
    throw new Error('Electron API not available')
  },
}
