"""SQLite 数据库连接 — 应用级单例，lifespan 管理生命周期"""
import aiosqlite
import os

DB_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
DB_PATH = os.path.join(DB_DIR, "travel.db")

os.makedirs(DB_DIR, exist_ok=True)

_db: aiosqlite.Connection = None


async def get_db() -> aiosqlite.Connection:
    """返回全局单例连接（不再每次新建/关闭）"""
    global _db
    if _db is None:
        _db = await aiosqlite.connect(DB_PATH)
        _db.row_factory = aiosqlite.Row
        await _db.execute("PRAGMA journal_mode=WAL")
        await _db.execute("PRAGMA foreign_keys=ON")
    return _db


async def close_db():
    """应用关闭时调用，释放连接"""
    global _db
    if _db is not None:
        await _db.close()
        _db = None
        print("[DB] 连接已关闭")


async def init_db():
    """创建表 + 自动迁移（幂等）"""
    db = await get_db()

    # ── 建表 ──
    await db.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            email       TEXT    NOT NULL UNIQUE,
            password    TEXT    NOT NULL,
            created_at  TEXT    NOT NULL DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS trips (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id         INTEGER NOT NULL DEFAULT 0,
            city            TEXT    NOT NULL,
            country         TEXT    NOT NULL DEFAULT '',
            start_date      TEXT,
            end_date        TEXT,
            days            INTEGER NOT NULL DEFAULT 1,
            budget_cny      REAL,
            preferences     TEXT,
            mode            TEXT    NOT NULL DEFAULT 'quick',
            trip_json       TEXT    NOT NULL DEFAULT '',
            report_path     TEXT,
            status          TEXT    NOT NULL DEFAULT 'processing',
            progress_pct    INTEGER NOT NULL DEFAULT 0,
            progress_msg    TEXT    NOT NULL DEFAULT '',
            progress_step   INTEGER NOT NULL DEFAULT 0,
            created_at      TEXT    NOT NULL DEFAULT (datetime('now'))
        );

        CREATE INDEX IF NOT EXISTS idx_trips_user_id ON trips(user_id);
        CREATE INDEX IF NOT EXISTS idx_trips_created ON trips(created_at DESC);
    """)

    # ── 兼容旧表：补充进度字段 ──
    existing = await db.execute("PRAGMA table_info(trips)")
    cols = [row[1] for row in await existing.fetchall()]
    migrations = {
        "progress_pct":  "ALTER TABLE trips ADD COLUMN progress_pct INTEGER NOT NULL DEFAULT 0",
        "progress_msg":  "ALTER TABLE trips ADD COLUMN progress_msg TEXT NOT NULL DEFAULT ''",
        "progress_step": "ALTER TABLE trips ADD COLUMN progress_step INTEGER NOT NULL DEFAULT 0",
    }
    for col_name, sql in migrations.items():
        if col_name not in cols:
            await db.execute(sql)
            print(f"[DB] 迁移: 已添加 {col_name} 字段")

    await db.commit()
    print(f"[DB] 数据库初始化完成: {DB_PATH}")
