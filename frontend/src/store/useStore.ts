import { create } from 'zustand'
import { persist } from 'zustand/middleware'

interface DateRange {
  startDate: string
  endDate: string
}

interface AppState {
  sidebarCollapsed: boolean
  dateRange: DateRange
  selectedApp: string | null
  selectedCategory: number | null

  setSidebarCollapsed: (collapsed: boolean) => void
  setDateRange: (range: DateRange) => void
  setSelectedApp: (app: string | null) => void
  setSelectedCategory: (category: number | null) => void
}

const getDefaultDateRange = (): DateRange => {
  const end = new Date()
  const start = new Date()
  start.setDate(start.getDate() - 7)

  return {
    startDate: start.toISOString().split('T')[0],
    endDate: end.toISOString().split('T')[0],
  }
}

export const useStore = create<AppState>()(
  persist(
    (set) => ({
      sidebarCollapsed: false,
      dateRange: getDefaultDateRange(),
      selectedApp: null,
      selectedCategory: null,

      setSidebarCollapsed: (collapsed) => set({ sidebarCollapsed: collapsed }),
      setDateRange: (range) => set({ dateRange: range }),
      setSelectedApp: (app) => set({ selectedApp: app }),
      setSelectedCategory: (category) => set({ selectedCategory: category }),
    }),
    {
      name: 'screentime-storage',
      partialize: (state) => ({
        sidebarCollapsed: state.sidebarCollapsed,
        // Don't persist dateRange - fetch from API on startup
      }),
    }
  )
)
