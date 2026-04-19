export interface ActiveApp {
  name: string
  title: string
  bundleId: string
  pid: number
}

export interface RunningApp {
  name: string
  bundleId: string
  pid: number
  isActive: boolean
}

export interface TrackerStatus {
  isTracking: boolean
  activeApp: string | null
}

export interface UsageData {
  [appName: string]: {
    minutes: number
    opens: number
  }
}

export interface ElectronTracker {
  getActiveApp: () => Promise<ActiveApp | null>
  getRunningApps: () => Promise<RunningApp[]>
  start: (interval?: number) => Promise<{ status: string }>
  stop: () => Promise<{ status: string; data: UsageData }>
  getStatus: () => Promise<TrackerStatus>
  getTodayUsage: () => Promise<UsageData>
}

export interface ElectronAPI {
  getAppPath: () => Promise<string>
  getUserDataPath: () => Promise<string>
  platform: string
  tracker: ElectronTracker
}

declare global {
  interface Window {
    electronAPI?: ElectronAPI
  }
}
