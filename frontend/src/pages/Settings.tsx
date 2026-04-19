import { useState, useRef } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Bell, Monitor, Database, Upload, RotateCcw } from 'lucide-react'
import Button from '@/components/ui/Button'
import { settingsApi, usageApi, Settings as SettingsType } from '@/services/api'
import { cn } from '@/lib/utils'

export default function Settings() {
  const queryClient = useQueryClient()
  const fileInputRef = useRef<HTMLInputElement>(null)
  const [importStatus, setImportStatus] = useState<string | null>(null)

  const { data: settings, isLoading } = useQuery({
    queryKey: ['settings'],
    queryFn: settingsApi.get,
  })

  const updateSettings = useMutation({
    mutationFn: (newSettings: Partial<SettingsType>) => settingsApi.update(newSettings),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['settings'] })
    },
  })

  const resetSettings = useMutation({
    mutationFn: settingsApi.reset,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['settings'] })
    },
  })

  const handleNotificationChange = (key: string, value: boolean | number) => {
    if (!settings) return
    updateSettings.mutate({
      notification: {
        ...settings.notification,
        [key]: value,
      },
    })
  }

  const handleDisplayChange = (key: string, value: string) => {
    if (!settings) return
    updateSettings.mutate({
      display: {
        ...settings.display,
        [key]: value,
      },
    })
  }

  const handleDataChange = (key: string, value: number | boolean) => {
    if (!settings) return
    updateSettings.mutate({
      data: {
        ...settings.data,
        [key]: value,
      },
    })
  }

  const handleImport = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return

    setImportStatus('Importing...')
    try {
      await usageApi.importCSV(file)
      setImportStatus('Import completed')
      queryClient.invalidateQueries()
    } catch {
      setImportStatus('CSV import not available in this version')
    }
  }

  if (isLoading || !settings) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="text-muted">Loading...</div>
      </div>
    )
  }

  return (
    <div className="space-y-6 max-w-3xl">
      {/* Page Title */}
      <div>
        <h1 className="text-2xl font-bold text-white">Settings</h1>
        <p className="text-muted">Customize your experience</p>
      </div>

      {/* Notifications Section */}
      <div className="card">
        <div className="flex items-center gap-3 mb-6">
          <div className="w-10 h-10 bg-accent/10 rounded-xl flex items-center justify-center">
            <Bell className="w-5 h-5 text-accent" />
          </div>
          <div>
            <h2 className="text-lg font-semibold text-white">Notifications</h2>
            <p className="text-sm text-muted">Manage alert preferences</p>
          </div>
        </div>

        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <p className="font-medium text-white">Enable Notifications</p>
              <p className="text-sm text-muted">Receive alerts when goals are exceeded</p>
            </div>
            <button
              onClick={() => handleNotificationChange('enabled', !settings.notification.enabled)}
              className={cn(
                'w-12 h-6 rounded-full transition-colors relative',
                settings.notification.enabled ? 'bg-accent' : 'bg-surface-light'
              )}
            >
              <div
                className={cn(
                  'w-5 h-5 bg-white rounded-full absolute top-0.5 transition-transform',
                  settings.notification.enabled ? 'translate-x-6' : 'translate-x-0.5'
                )}
              />
            </button>
          </div>

          <div className="flex items-center justify-between">
            <div>
              <p className="font-medium text-white">Sound</p>
              <p className="text-sm text-muted">Play sound with notifications</p>
            </div>
            <button
              onClick={() => handleNotificationChange('sound_enabled', !settings.notification.sound_enabled)}
              className={cn(
                'w-12 h-6 rounded-full transition-colors relative',
                settings.notification.sound_enabled ? 'bg-accent' : 'bg-surface-light'
              )}
            >
              <div
                className={cn(
                  'w-5 h-5 bg-white rounded-full absolute top-0.5 transition-transform',
                  settings.notification.sound_enabled ? 'translate-x-6' : 'translate-x-0.5'
                )}
              />
            </button>
          </div>

          <div className="flex items-center justify-between">
            <div>
              <p className="font-medium text-white">Warning Threshold</p>
              <p className="text-sm text-muted">Alert when usage reaches this percentage</p>
            </div>
            <select
              value={settings.notification.warning_threshold}
              onChange={(e) => handleNotificationChange('warning_threshold', Number(e.target.value))}
              className="input w-24"
            >
              <option value={50}>50%</option>
              <option value={70}>70%</option>
              <option value={80}>80%</option>
              <option value={90}>90%</option>
            </select>
          </div>
        </div>
      </div>

      {/* Display Section */}
      <div className="card">
        <div className="flex items-center gap-3 mb-6">
          <div className="w-10 h-10 bg-accent/10 rounded-xl flex items-center justify-center">
            <Monitor className="w-5 h-5 text-accent" />
          </div>
          <div>
            <h2 className="text-lg font-semibold text-white">Display</h2>
            <p className="text-sm text-muted">Appearance settings</p>
          </div>
        </div>

        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <p className="font-medium text-white">Theme</p>
              <p className="text-sm text-muted">Choose your preferred theme</p>
            </div>
            <select
              value={settings.display.theme}
              onChange={(e) => handleDisplayChange('theme', e.target.value)}
              className="input w-32"
            >
              <option value="system">System</option>
              <option value="dark">Dark</option>
              <option value="light">Light</option>
            </select>
          </div>

          <div className="flex items-center justify-between">
            <div>
              <p className="font-medium text-white">Time Format</p>
              <p className="text-sm text-muted">12-hour or 24-hour clock</p>
            </div>
            <select
              value={settings.display.time_format}
              onChange={(e) => handleDisplayChange('time_format', e.target.value)}
              className="input w-32"
            >
              <option value="12h">12 Hour</option>
              <option value="24h">24 Hour</option>
            </select>
          </div>

          <div className="flex items-center justify-between">
            <div>
              <p className="font-medium text-white">First Day of Week</p>
              <p className="text-sm text-muted">Week starts on</p>
            </div>
            <select
              value={settings.display.first_day_of_week}
              onChange={(e) => handleDisplayChange('first_day_of_week', e.target.value)}
              className="input w-32"
            >
              <option value="monday">Monday</option>
              <option value="sunday">Sunday</option>
            </select>
          </div>
        </div>
      </div>

      {/* Data Section */}
      <div className="card">
        <div className="flex items-center gap-3 mb-6">
          <div className="w-10 h-10 bg-accent/10 rounded-xl flex items-center justify-center">
            <Database className="w-5 h-5 text-accent" />
          </div>
          <div>
            <h2 className="text-lg font-semibold text-white">Data Management</h2>
            <p className="text-sm text-muted">Import and manage your data</p>
          </div>
        </div>

        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <p className="font-medium text-white">Data Retention</p>
              <p className="text-sm text-muted">How long to keep historical data</p>
            </div>
            <select
              value={settings.data.retention_days}
              onChange={(e) => handleDataChange('retention_days', Number(e.target.value))}
              className="input w-32"
            >
              <option value={90}>90 days</option>
              <option value={180}>180 days</option>
              <option value={365}>1 year</option>
              <option value={730}>2 years</option>
            </select>
          </div>

          <div className="border-t border-border pt-4">
            <p className="font-medium text-white mb-2">Import Data</p>
            <p className="text-sm text-muted mb-4">
              Import screen time data from a CSV file
            </p>
            <input
              ref={fileInputRef}
              type="file"
              accept=".csv"
              onChange={handleImport}
              className="hidden"
            />
            <Button
              variant="secondary"
              onClick={() => fileInputRef.current?.click()}
            >
              <Upload className="w-4 h-4 mr-2" />
              Choose File
            </Button>
            {importStatus && (
              <p className="text-sm text-muted mt-2">{importStatus}</p>
            )}
          </div>
        </div>
      </div>

      {/* Reset Section */}
      <div className="card border border-error/20">
        <div className="flex items-center justify-between">
          <div>
            <p className="font-medium text-white">Reset Settings</p>
            <p className="text-sm text-muted">Restore all settings to default values</p>
          </div>
          <Button
            variant="danger"
            onClick={() => {
              if (confirm('Are you sure you want to reset all settings?')) {
                resetSettings.mutate()
              }
            }}
          >
            <RotateCcw className="w-4 h-4 mr-2" />
            Reset
          </Button>
        </div>
      </div>
    </div>
  )
}
