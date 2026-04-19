const Database = require('better-sqlite3')
const path = require('path')
const { app } = require('electron')

let db = null

const SCHEMA_VERSION = 1

function getDbPath() {
  const userDataPath = app.getPath('userData')
  return path.join(userDataPath, 'screentime.db')
}

function initDatabase() {
  if (db) return db

  const dbPath = getDbPath()
  db = new Database(dbPath)
  db.pragma('journal_mode = WAL')

  // Create tables
  db.exec(`
    -- Categories table
    CREATE TABLE IF NOT EXISTS categories (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      name TEXT NOT NULL UNIQUE,
      color TEXT NOT NULL DEFAULT '#6366f1',
      icon TEXT NOT NULL DEFAULT 'folder',
      is_default INTEGER NOT NULL DEFAULT 0,
      sort_order INTEGER NOT NULL DEFAULT 0,
      created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
    );

    -- App usage records
    CREATE TABLE IF NOT EXISTS app_usage (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      app_name TEXT NOT NULL,
      category_id INTEGER REFERENCES categories(id),
      usage_date DATE NOT NULL,
      usage_minutes REAL NOT NULL DEFAULT 0,
      notifications INTEGER NOT NULL DEFAULT 0,
      times_opened INTEGER NOT NULL DEFAULT 0,
      source TEXT NOT NULL DEFAULT 'tracker',
      created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
      UNIQUE(app_name, usage_date)
    );

    -- App to category mappings
    CREATE TABLE IF NOT EXISTS app_category_mappings (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      app_name TEXT NOT NULL UNIQUE,
      category_id INTEGER NOT NULL REFERENCES categories(id)
    );

    -- Goals table
    CREATE TABLE IF NOT EXISTS goals (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      name TEXT NOT NULL,
      goal_type TEXT NOT NULL DEFAULT 'app',
      period TEXT NOT NULL DEFAULT 'daily',
      target_minutes INTEGER NOT NULL,
      app_name TEXT,
      category_id INTEGER REFERENCES categories(id),
      start_time TEXT,
      end_time TEXT,
      is_active INTEGER NOT NULL DEFAULT 1,
      created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
    );

    -- Goal progress log
    CREATE TABLE IF NOT EXISTS goal_progress_log (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      goal_id INTEGER NOT NULL REFERENCES goals(id) ON DELETE CASCADE,
      log_date DATE NOT NULL,
      target_minutes INTEGER NOT NULL,
      actual_minutes INTEGER NOT NULL,
      was_exceeded INTEGER NOT NULL DEFAULT 0,
      UNIQUE(goal_id, log_date)
    );

    -- Application settings
    CREATE TABLE IF NOT EXISTS settings (
      key TEXT PRIMARY KEY,
      value TEXT NOT NULL,
      updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
    );

    -- Import history
    CREATE TABLE IF NOT EXISTS import_history (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      source_type TEXT NOT NULL,
      file_path TEXT NOT NULL,
      records_imported INTEGER NOT NULL DEFAULT 0,
      records_skipped INTEGER NOT NULL DEFAULT 0,
      import_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
      status TEXT NOT NULL DEFAULT 'success',
      error_message TEXT
    );

    -- Schema version
    CREATE TABLE IF NOT EXISTS schema_version (
      version INTEGER PRIMARY KEY,
      applied_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
    );

    -- Indexes
    CREATE INDEX IF NOT EXISTS idx_app_usage_date ON app_usage(usage_date);
    CREATE INDEX IF NOT EXISTS idx_app_usage_app ON app_usage(app_name);
    CREATE INDEX IF NOT EXISTS idx_app_usage_category ON app_usage(category_id);
    CREATE INDEX IF NOT EXISTS idx_goals_active ON goals(is_active);
  `)

  // Seed default data
  seedDefaultData()

  return db
}

function seedDefaultData() {
  // Default categories
  const categories = [
    ['Social', '#ec4899', 'users', 1, 1],
    ['Productivity', '#22c55e', 'briefcase', 1, 2],
    ['Entertainment', '#f59e0b', 'film', 1, 3],
    ['Games', '#8b5cf6', 'gamepad', 1, 4],
    ['Communication', '#3b82f6', 'message-circle', 1, 5],
    ['News & Reading', '#14b8a6', 'book-open', 1, 6],
    ['Health & Fitness', '#ef4444', 'heart', 1, 7],
    ['Education', '#6366f1', 'graduation-cap', 1, 8],
    ['Shopping', '#f97316', 'shopping-cart', 1, 9],
    ['Other', '#64748b', 'folder', 1, 10],
  ]

  const insertCategory = db.prepare(
    'INSERT OR IGNORE INTO categories (name, color, icon, is_default, sort_order) VALUES (?, ?, ?, ?, ?)'
  )

  for (const cat of categories) {
    insertCategory.run(...cat)
  }

  // Default app mappings
  const appMappings = [
    ['Instagram', 'Social'], ['Facebook', 'Social'], ['Twitter', 'Social'],
    ['TikTok', 'Social'], ['Snapchat', 'Social'], ['LinkedIn', 'Social'], ['Reddit', 'Social'],
    ['WhatsApp', 'Communication'], ['Telegram', 'Communication'], ['Messages', 'Communication'],
    ['Messenger', 'Communication'], ['Discord', 'Communication'], ['Slack', 'Communication'],
    ['Zoom', 'Communication'], ['Teams', 'Communication'],
    ['YouTube', 'Entertainment'], ['Netflix', 'Entertainment'], ['Spotify', 'Entertainment'],
    ['Twitch', 'Entertainment'], ['Prime Video', 'Entertainment'],
    ['Safari', 'Productivity'], ['Chrome', 'Productivity'], ['Firefox', 'Productivity'],
    ['Code', 'Productivity'], ['Visual Studio Code', 'Productivity'],
    ['Terminal', 'Productivity'], ['Finder', 'Productivity'],
    ['Notes', 'Productivity'], ['Calendar', 'Productivity'], ['Mail', 'Productivity'],
  ]

  const insertMapping = db.prepare(`
    INSERT OR IGNORE INTO app_category_mappings (app_name, category_id)
    SELECT ?, id FROM categories WHERE name = ?
  `)

  for (const [appName, categoryName] of appMappings) {
    insertMapping.run(appName, categoryName)
  }

  // Default settings
  const defaultSettings = [
    ['theme', 'system'],
    ['notification_enabled', 'true'],
    ['notification_warning_threshold', '80'],
    ['data_retention_days', '365'],
    ['first_day_of_week', 'monday'],
    ['time_format', '12h'],
  ]

  const insertSetting = db.prepare(
    'INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)'
  )

  for (const [key, value] of defaultSettings) {
    insertSetting.run(key, value)
  }
}

function getDb() {
  if (!db) {
    initDatabase()
  }
  return db
}

function closeDatabase() {
  if (db) {
    db.close()
    db = null
  }
}

// Usage tracking functions
function saveAppUsage(appName, minutes, opens = 1, date = null) {
  const db = getDb()
  const usageDate = date || new Date().toISOString().split('T')[0]

  // Get category for app
  const mapping = db.prepare(
    'SELECT category_id FROM app_category_mappings WHERE app_name = ?'
  ).get(appName)

  const categoryId = mapping ? mapping.category_id : null

  db.prepare(`
    INSERT INTO app_usage (app_name, category_id, usage_date, usage_minutes, times_opened, source)
    VALUES (?, ?, ?, ?, ?, 'tracker')
    ON CONFLICT(app_name, usage_date) DO UPDATE SET
      usage_minutes = usage_minutes + excluded.usage_minutes,
      times_opened = times_opened + excluded.times_opened
  `).run(appName, categoryId, usageDate, minutes, opens)
}

function getTodayUsage() {
  const db = getDb()
  const today = new Date().toISOString().split('T')[0]

  return db.prepare(`
    SELECT u.*, c.name as category_name, c.color as category_color
    FROM app_usage u
    LEFT JOIN categories c ON u.category_id = c.id
    WHERE u.usage_date = ?
    ORDER BY u.usage_minutes DESC
  `).all(today)
}

function getUsageByDateRange(startDate, endDate) {
  const db = getDb()
  return db.prepare(`
    SELECT u.*, c.name as category_name, c.color as category_color
    FROM app_usage u
    LEFT JOIN categories c ON u.category_id = c.id
    WHERE u.usage_date BETWEEN ? AND ?
    ORDER BY u.usage_date DESC, u.usage_minutes DESC
  `).all(startDate, endDate)
}

function getDailyStats(startDate, endDate) {
  const db = getDb()
  return db.prepare(`
    SELECT
      usage_date as date,
      SUM(usage_minutes) as total_minutes,
      SUM(notifications) as total_notifications,
      SUM(times_opened) as total_opens,
      COUNT(DISTINCT app_name) as app_count
    FROM app_usage
    WHERE usage_date BETWEEN ? AND ?
    GROUP BY usage_date
    ORDER BY usage_date
  `).all(startDate, endDate)
}

function getCategoryBreakdown(startDate, endDate) {
  const db = getDb()
  return db.prepare(`
    SELECT
      c.id,
      c.name,
      c.color,
      c.icon,
      COALESCE(SUM(u.usage_minutes), 0) as total_minutes
    FROM categories c
    LEFT JOIN app_usage u ON u.category_id = c.id
      AND u.usage_date BETWEEN ? AND ?
    GROUP BY c.id
    HAVING total_minutes > 0
    ORDER BY total_minutes DESC
  `).all(startDate, endDate)
}

function getAppRankings(startDate, endDate, limit = 10) {
  const db = getDb()
  return db.prepare(`
    SELECT
      app_name,
      SUM(usage_minutes) as total_minutes,
      SUM(times_opened) as total_opens,
      COUNT(*) as day_count
    FROM app_usage
    WHERE usage_date BETWEEN ? AND ?
    GROUP BY app_name
    ORDER BY total_minutes DESC
    LIMIT ?
  `).all(startDate, endDate, limit)
}

function getSummary(startDate, endDate) {
  const db = getDb()
  const result = db.prepare(`
    SELECT
      SUM(usage_minutes) as total_minutes,
      SUM(times_opened) as total_opens,
      COUNT(DISTINCT app_name) as unique_apps,
      COUNT(DISTINCT usage_date) as days_tracked,
      AVG(daily_total) as avg_daily_minutes
    FROM (
      SELECT usage_date, SUM(usage_minutes) as daily_total
      FROM app_usage
      WHERE usage_date BETWEEN ? AND ?
      GROUP BY usage_date
    )
  `).get(startDate, endDate)

  return {
    total_minutes: result?.total_minutes || 0,
    total_opens: result?.total_opens || 0,
    unique_apps: result?.unique_apps || 0,
    days_tracked: result?.days_tracked || 0,
    avg_daily_minutes: result?.avg_daily_minutes || 0,
  }
}

// Categories
function getCategories() {
  const db = getDb()
  return db.prepare('SELECT * FROM categories ORDER BY sort_order').all()
}

function createCategory(name, color, icon) {
  const db = getDb()
  const maxOrder = db.prepare('SELECT MAX(sort_order) as max FROM categories').get()
  const sortOrder = (maxOrder?.max || 0) + 1

  const result = db.prepare(
    'INSERT INTO categories (name, color, icon, sort_order) VALUES (?, ?, ?, ?)'
  ).run(name, color, icon, sortOrder)

  return { id: result.lastInsertRowid, name, color, icon, sort_order: sortOrder }
}

function updateCategory(id, name, color, icon) {
  const db = getDb()
  db.prepare(
    'UPDATE categories SET name = ?, color = ?, icon = ? WHERE id = ?'
  ).run(name, color, icon, id)

  return { id, name, color, icon }
}

function deleteCategory(id) {
  const db = getDb()
  // Move apps to "Other" category
  const other = db.prepare('SELECT id FROM categories WHERE name = ?').get('Other')
  if (other) {
    db.prepare('UPDATE app_category_mappings SET category_id = ? WHERE category_id = ?').run(other.id, id)
    db.prepare('UPDATE app_usage SET category_id = ? WHERE category_id = ?').run(other.id, id)
  }
  db.prepare('DELETE FROM categories WHERE id = ? AND is_default = 0').run(id)
}

function assignAppToCategory(appName, categoryId) {
  const db = getDb()
  db.prepare(`
    INSERT INTO app_category_mappings (app_name, category_id) VALUES (?, ?)
    ON CONFLICT(app_name) DO UPDATE SET category_id = excluded.category_id
  `).run(appName, categoryId)

  // Update existing usage records
  db.prepare('UPDATE app_usage SET category_id = ? WHERE app_name = ?').run(categoryId, appName)
}

// Goals
function getGoals(activeOnly = false, withProgress = false) {
  const db = getDb()
  const today = new Date().toISOString().split('T')[0]

  if (withProgress) {
    const goals = db.prepare(`
      SELECT g.*, c.name as category_name
      FROM goals g
      LEFT JOIN categories c ON g.category_id = c.id
      ${activeOnly ? 'WHERE g.is_active = 1' : ''}
      ORDER BY g.created_at DESC
    `).all()

    // Calculate progress for each goal
    return goals.map(goal => {
      let currentMinutes = 0

      if (goal.goal_type === 'app' && goal.app_name) {
        const result = db.prepare(`
          SELECT SUM(usage_minutes) as total
          FROM app_usage WHERE app_name = ? AND usage_date = ?
        `).get(goal.app_name, today)
        currentMinutes = result?.total || 0
      } else if (goal.goal_type === 'category' && goal.category_id) {
        const result = db.prepare(`
          SELECT SUM(usage_minutes) as total
          FROM app_usage WHERE category_id = ? AND usage_date = ?
        `).get(goal.category_id, today)
        currentMinutes = result?.total || 0
      } else if (goal.goal_type === 'total') {
        const result = db.prepare(`
          SELECT SUM(usage_minutes) as total
          FROM app_usage WHERE usage_date = ?
        `).get(today)
        currentMinutes = result?.total || 0
      }

      return {
        ...goal,
        current_minutes: currentMinutes,
        progress_percent: Math.min(100, (currentMinutes / goal.target_minutes) * 100),
        is_exceeded: currentMinutes > goal.target_minutes,
      }
    })
  }

  return db.prepare(`
    SELECT g.*, c.name as category_name
    FROM goals g
    LEFT JOIN categories c ON g.category_id = c.id
    ${activeOnly ? 'WHERE g.is_active = 1' : ''}
    ORDER BY g.created_at DESC
  `).all()
}

function createGoal(data) {
  const db = getDb()
  const result = db.prepare(`
    INSERT INTO goals (name, goal_type, period, target_minutes, app_name, category_id)
    VALUES (?, ?, ?, ?, ?, ?)
  `).run(data.name, data.goal_type, data.period, data.target_minutes, data.app_name || null, data.category_id || null)

  return { id: result.lastInsertRowid, ...data }
}

function updateGoal(id, data) {
  const db = getDb()
  db.prepare(`
    UPDATE goals SET name = ?, goal_type = ?, period = ?, target_minutes = ?, app_name = ?, category_id = ?
    WHERE id = ?
  `).run(data.name, data.goal_type, data.period, data.target_minutes, data.app_name || null, data.category_id || null, id)

  return { id, ...data }
}

function deleteGoal(id) {
  const db = getDb()
  db.prepare('DELETE FROM goals WHERE id = ?').run(id)
}

function toggleGoal(id, isActive) {
  const db = getDb()
  db.prepare('UPDATE goals SET is_active = ? WHERE id = ?').run(isActive ? 1 : 0, id)
}

// Settings
function getSettings() {
  const db = getDb()
  const rows = db.prepare('SELECT key, value FROM settings').all()
  const settings = {}
  for (const row of rows) {
    settings[row.key] = row.value
  }
  return settings
}

function updateSettings(settings) {
  const db = getDb()
  const update = db.prepare('INSERT OR REPLACE INTO settings (key, value, updated_at) VALUES (?, ?, CURRENT_TIMESTAMP)')

  for (const [key, value] of Object.entries(settings)) {
    update.run(key, String(value))
  }

  return getSettings()
}

module.exports = {
  initDatabase,
  getDb,
  closeDatabase,
  saveAppUsage,
  getTodayUsage,
  getUsageByDateRange,
  getDailyStats,
  getCategoryBreakdown,
  getAppRankings,
  getSummary,
  getCategories,
  createCategory,
  updateCategory,
  deleteCategory,
  assignAppToCategory,
  getGoals,
  createGoal,
  updateGoal,
  deleteGoal,
  toggleGoal,
  getSettings,
  updateSettings,
}
