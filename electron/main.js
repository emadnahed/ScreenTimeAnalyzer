const { app, BrowserWindow, ipcMain } = require('electron')
const path = require('path')
const db = require('./database')

// Handle EPIPE errors on stdout/stderr to prevent crashes during shutdown
process.stdout.on('error', (err) => {
  if (err.code === 'EPIPE') return
  throw err
})
process.stderr.on('error', (err) => {
  if (err.code === 'EPIPE') return
  throw err
})

let mainWindow

// Native app tracking state
let trackingInterval = null
let usageData = {}
let lastApp = null
let lastAppStart = null

const isDev = !app.isPackaged

// Dynamic import for active-win (ESM module)
let activeWin = null
async function getActiveWin() {
  if (!activeWin) {
    activeWin = await import('active-win')
  }
  return activeWin.default || activeWin.activeWindow
}

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1400,
    height: 900,
    minWidth: 1000,
    minHeight: 700,
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
      preload: path.join(__dirname, 'preload.js'),
    },
    titleBarStyle: 'hiddenInset',
    backgroundColor: '#1E1E2E',
    show: false,
  })

  // Load the app
  if (isDev) {
    mainWindow.loadURL('http://localhost:5173')
    mainWindow.webContents.openDevTools()
  } else {
    mainWindow.loadFile(path.join(__dirname, '../frontend/dist/index.html'))
  }

  mainWindow.once('ready-to-show', () => {
    mainWindow.show()
  })

  mainWindow.on('closed', () => {
    mainWindow = null
  })
}

app.whenReady().then(() => {
  // Initialize database
  db.initDatabase()

  createWindow()

  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) {
      createWindow()
    }
  })
})

app.on('window-all-closed', () => {
  // Stop tracking and save data before quitting
  if (trackingInterval) {
    stopTracking()
  }
  db.closeDatabase()

  if (process.platform !== 'darwin') {
    app.quit()
  }
})

app.on('before-quit', () => {
  if (trackingInterval) {
    stopTracking()
  }
  db.closeDatabase()
})

// Helper to stop tracking and save data
function stopTracking() {
  if (!trackingInterval) return

  // Record final app usage
  if (lastApp && lastAppStart) {
    const duration = (Date.now() - lastAppStart) / 1000 / 60 // minutes
    if (!usageData[lastApp]) {
      usageData[lastApp] = { minutes: 0, opens: 0 }
    }
    usageData[lastApp].minutes += duration
    usageData[lastApp].opens += 1
  }

  // Save to database
  for (const [appName, data] of Object.entries(usageData)) {
    if (data.minutes > 0) {
      db.saveAppUsage(appName, data.minutes, data.opens)
    }
  }

  clearInterval(trackingInterval)
  trackingInterval = null
  usageData = {}
  lastApp = null
  lastAppStart = null
}

// IPC handlers
ipcMain.handle('get-app-path', () => {
  return app.getAppPath()
})

ipcMain.handle('get-user-data-path', () => {
  return app.getPath('userData')
})

// ============ TRACKER IPC HANDLERS ============

ipcMain.handle('tracker:get-active-app', async () => {
  try {
    const getActive = await getActiveWin()
    const window = await getActive()
    if (window) {
      return {
        name: window.owner.name,
        title: window.title,
        bundleId: window.owner.bundleId,
        pid: window.owner.processId,
      }
    }
  } catch (e) {
    console.error('Error getting active app:', e)
  }
  return null
})

ipcMain.handle('tracker:get-running-apps', async () => {
  try {
    const activeWinModule = await import('active-win')
    const openWindows = activeWinModule.openWindows || (await import('active-win')).openWindows
    if (openWindows) {
      const windows = await openWindows()
      const apps = new Map()
      const getActive = await getActiveWin()
      const activeWindow = await getActive()

      for (const win of windows) {
        if (!apps.has(win.owner.name)) {
          apps.set(win.owner.name, {
            name: win.owner.name,
            bundleId: win.owner.bundleId,
            pid: win.owner.processId,
            isActive: activeWindow && win.owner.name === activeWindow.owner.name,
          })
        }
      }
      return Array.from(apps.values())
    }
  } catch (e) {
    console.error('Error getting running apps:', e)
  }
  return []
})

ipcMain.handle('tracker:start', async (event, interval = 5000) => {
  if (trackingInterval) {
    return { status: 'already_running' }
  }

  usageData = {}
  lastApp = null
  lastAppStart = null

  const track = async () => {
    try {
      const getActive = await getActiveWin()
      const window = await getActive()
      const now = Date.now()

      if (window) {
        const currentApp = window.owner.name

        // Record time for previous app
        if (lastApp && lastApp !== currentApp && lastAppStart) {
          const duration = (now - lastAppStart) / 1000 / 60 // minutes
          if (!usageData[lastApp]) {
            usageData[lastApp] = { minutes: 0, opens: 0 }
          }
          usageData[lastApp].minutes += duration
          usageData[lastApp].opens += 1
        }

        // Update current app
        if (currentApp !== lastApp) {
          lastApp = currentApp
          lastAppStart = now
        }
      }
    } catch (e) {
      console.error('Tracking error:', e)
    }
  }

  await track() // Initial track
  trackingInterval = setInterval(track, interval)

  return { status: 'started' }
})

ipcMain.handle('tracker:stop', async () => {
  if (!trackingInterval) {
    return { status: 'not_running', data: {} }
  }

  // Record final app usage
  if (lastApp && lastAppStart) {
    const duration = (Date.now() - lastAppStart) / 1000 / 60
    if (!usageData[lastApp]) {
      usageData[lastApp] = { minutes: 0, opens: 0 }
    }
    usageData[lastApp].minutes += duration
    usageData[lastApp].opens += 1
  }

  // Save to database
  for (const [appName, data] of Object.entries(usageData)) {
    if (data.minutes > 0) {
      db.saveAppUsage(appName, data.minutes, data.opens)
    }
  }

  clearInterval(trackingInterval)
  trackingInterval = null

  const savedData = { ...usageData }
  usageData = {}
  lastApp = null
  lastAppStart = null

  return { status: 'stopped', data: savedData }
})

ipcMain.handle('tracker:status', async () => {
  let activeApp = null
  try {
    const getActive = await getActiveWin()
    const window = await getActive()
    if (window) {
      activeApp = window.owner.name
    }
  } catch (e) {
    console.error('Status error:', e)
  }

  return {
    isTracking: trackingInterval !== null,
    activeApp,
    currentSession: usageData,
  }
})

ipcMain.handle('tracker:get-today-usage', () => {
  // Combine in-memory session with database
  const dbUsage = db.getTodayUsage()

  // Merge with current session
  const merged = {}
  for (const record of dbUsage) {
    merged[record.app_name] = {
      app_name: record.app_name,
      usage_minutes: record.usage_minutes,
      times_opened: record.times_opened,
      category_name: record.category_name,
      category_color: record.category_color,
    }
  }

  // Add current session data
  for (const [appName, data] of Object.entries(usageData)) {
    if (merged[appName]) {
      merged[appName].usage_minutes += data.minutes
      merged[appName].times_opened += data.opens
    } else {
      merged[appName] = {
        app_name: appName,
        usage_minutes: data.minutes,
        times_opened: data.opens,
        category_name: null,
        category_color: null,
      }
    }
  }

  return Object.values(merged).sort((a, b) => b.usage_minutes - a.usage_minutes)
})

ipcMain.handle('tracker:save', () => {
  // Save current session to database
  for (const [appName, data] of Object.entries(usageData)) {
    if (data.minutes > 0) {
      db.saveAppUsage(appName, data.minutes, data.opens)
    }
  }
  usageData = {}
  return { status: 'saved' }
})

// ============ ANALYTICS IPC HANDLERS ============

ipcMain.handle('analytics:summary', (event, startDate, endDate) => {
  return db.getSummary(startDate, endDate)
})

ipcMain.handle('analytics:daily', (event, startDate, endDate) => {
  return db.getDailyStats(startDate, endDate)
})

ipcMain.handle('analytics:category-breakdown', (event, startDate, endDate) => {
  return db.getCategoryBreakdown(startDate, endDate)
})

ipcMain.handle('analytics:app-rankings', (event, startDate, endDate, limit = 10) => {
  return db.getAppRankings(startDate, endDate, limit)
})

ipcMain.handle('analytics:usage', (event, startDate, endDate) => {
  return db.getUsageByDateRange(startDate, endDate)
})

// ============ CATEGORIES IPC HANDLERS ============

ipcMain.handle('categories:list', () => {
  return db.getCategories()
})

ipcMain.handle('categories:create', (event, data) => {
  return db.createCategory(data.name, data.color, data.icon)
})

ipcMain.handle('categories:update', (event, id, data) => {
  return db.updateCategory(id, data.name, data.color, data.icon)
})

ipcMain.handle('categories:delete', (event, id) => {
  db.deleteCategory(id)
  return { status: 'deleted' }
})

ipcMain.handle('categories:assign-app', (event, appName, categoryId) => {
  db.assignAppToCategory(appName, categoryId)
  return { status: 'assigned' }
})

// ============ GOALS IPC HANDLERS ============

ipcMain.handle('goals:list', (event, activeOnly = false, withProgress = false) => {
  return db.getGoals(activeOnly, withProgress)
})

ipcMain.handle('goals:create', (event, data) => {
  return db.createGoal(data)
})

ipcMain.handle('goals:update', (event, id, data) => {
  return db.updateGoal(id, data)
})

ipcMain.handle('goals:delete', (event, id) => {
  db.deleteGoal(id)
  return { status: 'deleted' }
})

ipcMain.handle('goals:toggle', (event, id, isActive) => {
  db.toggleGoal(id, isActive)
  return { status: 'toggled' }
})

// ============ SETTINGS IPC HANDLERS ============

ipcMain.handle('settings:get', () => {
  return db.getSettings()
})

ipcMain.handle('settings:update', (event, settings) => {
  return db.updateSettings(settings)
})
