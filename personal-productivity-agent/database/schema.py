
import sqlite3


SCHEMA = """

-- ==========================================
-- CATEGORIES
-- ==========================================

CREATE TABLE IF NOT EXISTS categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    description TEXT,
    color TEXT DEFAULT '#10B981',
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);


-- ==========================================
-- TASKS
-- ==========================================

CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    title TEXT NOT NULL,
    description TEXT,

    category_id INTEGER,

    priority TEXT NOT NULL DEFAULT 'Medium'
        CHECK(priority IN (
            'Low', 'Medium', 'High', 'Critical'
        )),

    status TEXT NOT NULL DEFAULT 'Pending'
        CHECK(status IN (
            'Pending', 'In Progress', 'Completed', 'Cancelled'
        )),

    start_date TEXT,
    due_date TEXT,

    estimated_minutes INTEGER
        CHECK(
            estimated_minutes IS NULL
            OR estimated_minutes > 0
        ),

    completed_at TEXT,

    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY(category_id)
        REFERENCES categories(id)
        ON DELETE SET NULL
);


-- ==========================================
-- GOALS
-- ==========================================

CREATE TABLE IF NOT EXISTS goals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    title TEXT NOT NULL,
    description TEXT,

    target_date TEXT,

    status TEXT NOT NULL DEFAULT 'Active'
        CHECK(status IN (
            'Active', 'Completed', 'Paused', 'Cancelled'
        )),

    progress REAL DEFAULT 0
        CHECK(progress >= 0 AND progress <= 100),

    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);


-- ==========================================
-- MILESTONES
-- ==========================================

CREATE TABLE IF NOT EXISTS milestones (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    goal_id INTEGER NOT NULL,

    title TEXT NOT NULL,
    description TEXT,

    target_date TEXT,

    is_completed INTEGER DEFAULT 0
        CHECK(is_completed IN (0, 1)),

    completed_at TEXT,

    created_at TEXT DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY(goal_id)
        REFERENCES goals(id)
        ON DELETE CASCADE
);


-- ==========================================
-- SCHEDULES
-- ==========================================

CREATE TABLE IF NOT EXISTS schedules (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    task_id INTEGER,

    title TEXT NOT NULL,
    description TEXT,

    start_time TEXT NOT NULL,
    end_time TEXT NOT NULL,

    status TEXT DEFAULT 'Scheduled'
        CHECK(status IN (
            'Scheduled', 'Completed', 'Cancelled'
        )),

    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,

    CHECK(end_time > start_time),

    FOREIGN KEY(task_id)
        REFERENCES tasks(id)
        ON DELETE SET NULL
);


-- ==========================================
-- AI CONVERSATIONS
-- ==========================================

CREATE TABLE IF NOT EXISTS conversations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    title TEXT NOT NULL DEFAULT 'New Conversation',

    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);


-- ==========================================
-- AI MESSAGES
-- ==========================================

CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    conversation_id INTEGER NOT NULL,

    role TEXT NOT NULL
        CHECK(role IN ('user', 'assistant', 'system')),

    content TEXT NOT NULL,

    created_at TEXT DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY(conversation_id)
        REFERENCES conversations(id)
        ON DELETE CASCADE
);


-- ==========================================
-- APPLICATION SETTINGS
-- ==========================================

CREATE TABLE IF NOT EXISTS settings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    setting_key TEXT NOT NULL UNIQUE,
    setting_value TEXT,

    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);


-- ==========================================
-- DATABASE INDEXES
-- ==========================================

CREATE INDEX IF NOT EXISTS idx_tasks_status
ON tasks(status);

CREATE INDEX IF NOT EXISTS idx_tasks_priority
ON tasks(priority);

CREATE INDEX IF NOT EXISTS idx_tasks_due_date
ON tasks(due_date);

CREATE INDEX IF NOT EXISTS idx_tasks_category
ON tasks(category_id);

CREATE INDEX IF NOT EXISTS idx_milestones_goal
ON milestones(goal_id);

CREATE INDEX IF NOT EXISTS idx_schedules_start
ON schedules(start_time);

CREATE INDEX IF NOT EXISTS idx_messages_conversation
ON messages(conversation_id);


"""


def initialize_schema(connection):
    """
    Create all application tables and indexes.
    """

    connection.executescript(SCHEMA)

    connection.commit()
