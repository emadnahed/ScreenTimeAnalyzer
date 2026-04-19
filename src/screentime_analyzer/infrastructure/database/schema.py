"""Database schema definitions and SQL statements."""

from __future__ import annotations

# Schema version for migration tracking
SCHEMA_VERSION = 1

# Table creation statements
CREATE_TABLES = """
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
    usage_minutes INTEGER NOT NULL DEFAULT 0,
    notifications INTEGER NOT NULL DEFAULT 0,
    times_opened INTEGER NOT NULL DEFAULT 0,
    source TEXT NOT NULL DEFAULT 'csv',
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

-- Goal progress log for historical tracking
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

-- Schema version tracking
CREATE TABLE IF NOT EXISTS schema_version (
    version INTEGER PRIMARY KEY,
    applied_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""

# Index creation for performance
CREATE_INDEXES = """
CREATE INDEX IF NOT EXISTS idx_app_usage_date ON app_usage(usage_date);
CREATE INDEX IF NOT EXISTS idx_app_usage_app ON app_usage(app_name);
CREATE INDEX IF NOT EXISTS idx_app_usage_category ON app_usage(category_id);
CREATE INDEX IF NOT EXISTS idx_goals_active ON goals(is_active);
CREATE INDEX IF NOT EXISTS idx_goal_progress_date ON goal_progress_log(log_date);
CREATE INDEX IF NOT EXISTS idx_import_history_date ON import_history(import_date);
"""

# Default categories to seed
DEFAULT_CATEGORIES = [
    ("Social", "#ec4899", "users", True, 1),
    ("Productivity", "#22c55e", "briefcase", True, 2),
    ("Entertainment", "#f59e0b", "film", True, 3),
    ("Games", "#8b5cf6", "gamepad", True, 4),
    ("Communication", "#3b82f6", "message-circle", True, 5),
    ("News & Reading", "#14b8a6", "book-open", True, 6),
    ("Health & Fitness", "#ef4444", "heart", True, 7),
    ("Education", "#6366f1", "graduation-cap", True, 8),
    ("Shopping", "#f97316", "shopping-cart", True, 9),
    ("Other", "#64748b", "folder", True, 10),
]

SEED_CATEGORIES = """
INSERT OR IGNORE INTO categories (name, color, icon, is_default, sort_order)
VALUES (?, ?, ?, ?, ?);
"""

# Default settings
DEFAULT_SETTINGS = [
    ("theme", "system"),
    ("notification_enabled", "true"),
    ("notification_warning_threshold", "80"),
    ("notification_sound", "true"),
    ("data_retention_days", "365"),
    ("first_day_of_week", "monday"),
    ("time_format", "12h"),
    ("default_goal_minutes", "60"),
]

SEED_SETTINGS = """
INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?);
"""

# App to category mappings for common apps
DEFAULT_APP_MAPPINGS = [
    # Social
    ("Instagram", "Social"),
    ("Facebook", "Social"),
    ("Twitter", "Social"),
    ("TikTok", "Social"),
    ("Snapchat", "Social"),
    ("LinkedIn", "Social"),
    ("Reddit", "Social"),
    # Communication
    ("Whatsapp", "Communication"),
    ("WhatsApp", "Communication"),
    ("Telegram", "Communication"),
    ("Messages", "Communication"),
    ("Messenger", "Communication"),
    ("Discord", "Communication"),
    ("Slack", "Communication"),
    ("Zoom", "Communication"),
    ("Teams", "Communication"),
    # Entertainment
    ("YouTube", "Entertainment"),
    ("Netflix", "Entertainment"),
    ("Spotify", "Entertainment"),
    ("Twitch", "Entertainment"),
    ("Prime Video", "Entertainment"),
    ("Disney+", "Entertainment"),
    # Games
    ("Candy Crush", "Games"),
    ("PUBG", "Games"),
    ("Fortnite", "Games"),
    ("Minecraft", "Games"),
    ("Roblox", "Games"),
    # Productivity
    ("Google Docs", "Productivity"),
    ("Microsoft Word", "Productivity"),
    ("Excel", "Productivity"),
    ("Notion", "Productivity"),
    ("Evernote", "Productivity"),
    ("Calendar", "Productivity"),
    ("Notes", "Productivity"),
    # News & Reading
    ("News", "News & Reading"),
    ("Kindle", "News & Reading"),
    ("Medium", "News & Reading"),
    ("Pocket", "News & Reading"),
    # Health & Fitness
    ("Health", "Health & Fitness"),
    ("Fitness", "Health & Fitness"),
    ("Strava", "Health & Fitness"),
    ("MyFitnessPal", "Health & Fitness"),
    # Education
    ("Duolingo", "Education"),
    ("Coursera", "Education"),
    ("Khan Academy", "Education"),
    # Shopping
    ("Amazon", "Shopping"),
    ("eBay", "Shopping"),
    ("Shopify", "Shopping"),
]

SEED_APP_MAPPINGS = """
INSERT OR IGNORE INTO app_category_mappings (app_name, category_id)
SELECT ?, id FROM categories WHERE name = ?;
"""


# Query templates
QUERIES = {
    # App Usage queries
    "get_usage_by_date_range": """
        SELECT u.*, c.name as category_name
        FROM app_usage u
        LEFT JOIN categories c ON u.category_id = c.id
        WHERE u.usage_date BETWEEN ? AND ?
        ORDER BY u.usage_date DESC, u.usage_minutes DESC
    """,
    "get_usage_by_app": """
        SELECT u.*, c.name as category_name
        FROM app_usage u
        LEFT JOIN categories c ON u.category_id = c.id
        WHERE u.app_name = ?
        ORDER BY u.usage_date DESC
    """,
    "get_daily_totals": """
        SELECT
            usage_date,
            SUM(usage_minutes) as total_minutes,
            SUM(notifications) as total_notifications,
            SUM(times_opened) as total_opens,
            COUNT(DISTINCT app_name) as app_count
        FROM app_usage
        WHERE usage_date BETWEEN ? AND ?
        GROUP BY usage_date
        ORDER BY usage_date
    """,
    "get_app_totals": """
        SELECT
            app_name,
            SUM(usage_minutes) as total_minutes,
            SUM(notifications) as total_notifications,
            SUM(times_opened) as total_opens,
            COUNT(*) as day_count
        FROM app_usage
        WHERE usage_date BETWEEN ? AND ?
        GROUP BY app_name
        ORDER BY total_minutes DESC
    """,
    "get_category_totals": """
        SELECT
            c.id,
            c.name,
            c.color,
            COALESCE(SUM(u.usage_minutes), 0) as total_minutes,
            COALESCE(SUM(u.notifications), 0) as total_notifications,
            COALESCE(SUM(u.times_opened), 0) as total_opens
        FROM categories c
        LEFT JOIN app_usage u ON u.category_id = c.id
            AND u.usage_date BETWEEN ? AND ?
        GROUP BY c.id
        ORDER BY total_minutes DESC
    """,
    # Goal queries
    "get_active_goals": """
        SELECT g.*, c.name as category_name
        FROM goals g
        LEFT JOIN categories c ON g.category_id = c.id
        WHERE g.is_active = 1
        ORDER BY g.created_at DESC
    """,
    "get_goal_progress": """
        SELECT
            g.*,
            c.name as category_name,
            COALESCE(SUM(u.usage_minutes), 0) as current_progress
        FROM goals g
        LEFT JOIN categories c ON g.category_id = c.id
        LEFT JOIN app_usage u ON (
            (g.goal_type = 'app' AND u.app_name = g.app_name)
            OR (g.goal_type = 'category' AND u.category_id = g.category_id)
            OR g.goal_type = 'total'
        )
        AND u.usage_date = ?
        WHERE g.id = ?
        GROUP BY g.id
    """,
    "get_all_goals_progress": """
        SELECT
            g.*,
            c.name as category_name,
            COALESCE(SUM(u.usage_minutes), 0) as current_progress
        FROM goals g
        LEFT JOIN categories c ON g.category_id = c.id
        LEFT JOIN app_usage u ON (
            (g.goal_type = 'app' AND u.app_name = g.app_name)
            OR (g.goal_type = 'category' AND u.category_id = g.category_id)
            OR g.goal_type = 'total'
        )
        AND u.usage_date = ?
        WHERE g.is_active = 1
        GROUP BY g.id
        ORDER BY g.created_at DESC
    """,
}
