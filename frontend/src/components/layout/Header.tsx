import { Calendar, Search } from 'lucide-react'
import { useStore } from '@/store/useStore'

export default function Header() {
  const { dateRange, setDateRange } = useStore()

  const handleStartDateChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setDateRange({ ...dateRange, startDate: e.target.value })
  }

  const handleEndDateChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setDateRange({ ...dateRange, endDate: e.target.value })
  }

  const getGreeting = () => {
    const hour = new Date().getHours()
    if (hour < 12) return 'Good morning'
    if (hour < 18) return 'Good afternoon'
    return 'Good evening'
  }

  return (
    <header className="h-16 bg-surface border-b border-border px-6 flex items-center justify-between">
      {/* Greeting */}
      <div>
        <h1 className="text-xl font-semibold text-white">
          {getGreeting()}
        </h1>
        <p className="text-sm text-muted">
          Track your digital wellness
        </p>
      </div>

      {/* Right side controls */}
      <div className="flex items-center gap-4">
        {/* Search */}
        <div className="relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted" />
          <input
            type="text"
            placeholder="Search..."
            className="input pl-10 w-48"
          />
        </div>

        {/* Date Range Picker */}
        <div className="flex items-center gap-2 bg-surface-light rounded-xl px-4 py-2">
          <Calendar className="w-4 h-4 text-muted" />
          <div className="flex items-center gap-2">
            <input
              type="date"
              value={dateRange.startDate}
              onChange={handleStartDateChange}
              className="bg-transparent border-none text-white text-sm focus:outline-none"
            />
            <span className="text-muted">-</span>
            <input
              type="date"
              value={dateRange.endDate}
              onChange={handleEndDateChange}
              className="bg-transparent border-none text-white text-sm focus:outline-none"
            />
          </div>
        </div>
      </div>
    </header>
  )
}
