import { useEffect, useState } from 'react'
import { Routes, Route, Navigate } from 'react-router-dom'
import MainLayout from './components/layout/MainLayout'
import Dashboard from './pages/Dashboard'
import Usage from './pages/Usage'
import Goals from './pages/Goals'
import Trends from './pages/Trends'
import Settings from './pages/Settings'
import { usageApi } from './services/api'
import { useStore } from './store/useStore'

function App() {
  const { setDateRange } = useStore()
  const [isReady, setIsReady] = useState(false)

  useEffect(() => {
    // Fetch available date range on startup
    usageApi.getDateRange().then((range) => {
      if (range.has_data) {
        setDateRange({
          startDate: range.start_date,
          endDate: range.end_date,
        })
      }
      setIsReady(true)
    }).catch(() => {
      setIsReady(true)
    })
  }, [setDateRange])

  if (!isReady) {
    return (
      <div className="h-screen w-screen bg-background flex items-center justify-center">
        <div className="text-muted">Loading...</div>
      </div>
    )
  }

  return (
    <MainLayout>
      <Routes>
        <Route path="/" element={<Navigate to="/dashboard" replace />} />
        <Route path="/dashboard" element={<Dashboard />} />
        <Route path="/usage" element={<Usage />} />
        <Route path="/goals" element={<Goals />} />
        <Route path="/trends" element={<Trends />} />
        <Route path="/settings" element={<Settings />} />
      </Routes>
    </MainLayout>
  )
}

export default App
