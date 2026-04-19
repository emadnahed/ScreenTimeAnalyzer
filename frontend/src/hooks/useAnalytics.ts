import { useQuery } from '@tanstack/react-query'
import { analyticsApi } from '@/services/api'
import { useStore } from '@/store/useStore'

export function useSummary() {
  const { dateRange } = useStore()

  return useQuery({
    queryKey: ['summary', dateRange],
    queryFn: () => analyticsApi.getSummary(dateRange.startDate, dateRange.endDate),
  })
}

export function useDailyStats() {
  const { dateRange } = useStore()

  return useQuery({
    queryKey: ['dailyStats', dateRange],
    queryFn: () => analyticsApi.getDailyStats(dateRange.startDate, dateRange.endDate),
  })
}

export function useCategoryBreakdown() {
  const { dateRange } = useStore()

  return useQuery({
    queryKey: ['categoryBreakdown', dateRange],
    queryFn: () => analyticsApi.getCategoryBreakdown(dateRange.startDate, dateRange.endDate),
  })
}

export function useWeeklyTrends() {
  const { dateRange } = useStore()

  return useQuery({
    queryKey: ['weeklyTrends', dateRange],
    queryFn: () => analyticsApi.getWeeklyTrends(dateRange.startDate, dateRange.endDate),
  })
}

export function useAppRankings(metric = 'usage_minutes', limit = 10) {
  const { dateRange } = useStore()

  return useQuery({
    queryKey: ['appRankings', dateRange, metric, limit],
    queryFn: () => analyticsApi.getAppRankings(dateRange.startDate, dateRange.endDate, metric, limit),
  })
}

export function useDayOfWeekAnalysis() {
  const { dateRange } = useStore()

  return useQuery({
    queryKey: ['dayOfWeek', dateRange],
    queryFn: () => analyticsApi.getDayOfWeekAnalysis(dateRange.startDate, dateRange.endDate),
  })
}
