const { contextBridge, ipcRenderer } = require('electron')

contextBridge.exposeInMainWorld('electronAPI', {
  getAppPath: () => ipcRenderer.invoke('get-app-path'),
  getUserDataPath: () => ipcRenderer.invoke('get-user-data-path'),
  platform: process.platform,

  // Native app tracking
  tracker: {
    getActiveApp: () => ipcRenderer.invoke('tracker:get-active-app'),
    getRunningApps: () => ipcRenderer.invoke('tracker:get-running-apps'),
    start: (interval) => ipcRenderer.invoke('tracker:start', interval),
    stop: () => ipcRenderer.invoke('tracker:stop'),
    getStatus: () => ipcRenderer.invoke('tracker:status'),
    getTodayUsage: () => ipcRenderer.invoke('tracker:get-today-usage'),
    save: () => ipcRenderer.invoke('tracker:save'),
  },

  // Analytics
  analytics: {
    getSummary: (startDate, endDate) => ipcRenderer.invoke('analytics:summary', startDate, endDate),
    getDaily: (startDate, endDate) => ipcRenderer.invoke('analytics:daily', startDate, endDate),
    getCategoryBreakdown: (startDate, endDate) => ipcRenderer.invoke('analytics:category-breakdown', startDate, endDate),
    getAppRankings: (startDate, endDate, limit) => ipcRenderer.invoke('analytics:app-rankings', startDate, endDate, limit),
    getUsage: (startDate, endDate) => ipcRenderer.invoke('analytics:usage', startDate, endDate),
  },

  // Categories
  categories: {
    list: () => ipcRenderer.invoke('categories:list'),
    create: (data) => ipcRenderer.invoke('categories:create', data),
    update: (id, data) => ipcRenderer.invoke('categories:update', id, data),
    delete: (id) => ipcRenderer.invoke('categories:delete', id),
    assignApp: (appName, categoryId) => ipcRenderer.invoke('categories:assign-app', appName, categoryId),
  },

  // Goals
  goals: {
    list: (activeOnly, withProgress) => ipcRenderer.invoke('goals:list', activeOnly, withProgress),
    create: (data) => ipcRenderer.invoke('goals:create', data),
    update: (id, data) => ipcRenderer.invoke('goals:update', id, data),
    delete: (id) => ipcRenderer.invoke('goals:delete', id),
    toggle: (id, isActive) => ipcRenderer.invoke('goals:toggle', id, isActive),
  },

  // Settings
  settings: {
    get: () => ipcRenderer.invoke('settings:get'),
    update: (settings) => ipcRenderer.invoke('settings:update', settings),
  },
})
