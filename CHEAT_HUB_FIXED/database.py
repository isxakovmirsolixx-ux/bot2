import aiosqlite
from pathlib import Path

DB_PATH = Path(__file__).with_name("cheat_hub.sqlite3")

INITIAL_RESOURCES = [
    (
        "roblox_pc",
        "Xeno Executor (Roblox PC)",
        "Исполнитель скриптов для Roblox на ПК.",
        "https://www.xeno.onl/executor"
    ),
    (
        "roblox_android",
        "Delta Executor Android (Roblox Mobile)",
        "Версия Delta Executor для Roblox на Android.",
        "https://deltaexploits.gg/delta-executor-android"
    ),
    (
        "minecraft",
        "New Launchers (Minecraft PC)",
        "Подборка лаунчеров и сборок для Minecraft на ПК.",
        "https://t.me/newlaunchers"
    ),
    (
        "cs16",
        "ExLoader CS 1.6",
        "Софт и сборки для Counter-Strike 1.6.",
        "https://exloader.net/tree/games/cs16/"
    ),
    (
        "cs2",
        "CS2 Aim / WH Build",
        "Сборка Counter-Strike 2 с функциями Aim и WH.",
        "https://cs16-go.ru/build/counter-strike-2/cs2-s-chitami-aim-wh"
    ),
]

async def init_db():
    async with aiosqlite.connect(DB_PATH) as con:
        await con.executescript("""
        CREATE TABLE IF NOT EXISTS users(
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            language TEXT,
            ref_source TEXT,
            joined_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS resources(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            game TEXT NOT NULL,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            url TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS favorites(
            user_id INTEGER,
            resource_id INTEGER,
            PRIMARY KEY(user_id, resource_id)
        );
        CREATE TABLE IF NOT EXISTS referral_sources(
            code TEXT PRIMARY KEY,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS referrals(
            source_code TEXT,
            user_id INTEGER UNIQUE,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        """)
        # Миграция старых записей 'roblox', если они остались в базе
        await con.execute("UPDATE resources SET game='roblox_pc' WHERE game='roblox'")

        cur = await con.execute("SELECT COUNT(*) FROM resources")
        count = (await cur.fetchone())[0]
        if count == 0:
            for game, title, desc, url in INITIAL_RESOURCES:
                await con.execute(
                    "INSERT INTO resources(game, title, description, url) VALUES(?, ?, ?, ?)",
                    (game, title, desc, url)
                )
        await con.commit()

async def add_user(user_id, username, ref_source=None):
    async with aiosqlite.connect(DB_PATH) as con:
        cur = await con.execute("SELECT 1 FROM users WHERE user_id=?", (user_id,))
        exists = await cur.fetchone()
        if exists:
            return False
        valid_source = None
        if ref_source:
            cur = await con.execute("SELECT 1 FROM referral_sources WHERE code=?", (ref_source,))
            if await cur.fetchone():
                valid_source = ref_source
        await con.execute(
            "INSERT INTO users(user_id, username, language, ref_source) VALUES(?, ?, NULL, ?)",
            (user_id, username, valid_source)
        )
        await con.commit()
        return True

async def get_language(user_id):
    async with aiosqlite.connect(DB_PATH) as con:
        cur = await con.execute("SELECT language FROM users WHERE user_id=?", (user_id,))
        row = await cur.fetchone()
        if not row:
            return None
        return row[0]

async def set_language(user_id, lang):
    async with aiosqlite.connect(DB_PATH) as con:
        cur = await con.execute("SELECT 1 FROM users WHERE user_id=?", (user_id,))
        if await cur.fetchone():
            await con.execute("UPDATE users SET language=? WHERE user_id=?", (lang, user_id))
        else:
            await con.execute("INSERT INTO users(user_id, language) VALUES(?, ?)", (user_id, lang))
        await con.commit()

async def add_resource(game, title, description, url):
    async with aiosqlite.connect(DB_PATH) as con:
        cur = await con.execute(
            "INSERT INTO resources(game, title, description, url) VALUES(?, ?, ?, ?)",
            (game, title, description, url)
        )
        await con.commit()
        return cur.lastrowid

async def delete_resource(resource_id):
    async with aiosqlite.connect(DB_PATH) as con:
        await con.execute("DELETE FROM favorites WHERE resource_id=?", (resource_id,))
        cur = await con.execute("DELETE FROM resources WHERE id=?", (resource_id,))
        await con.commit()
        return cur.rowcount > 0

async def update_resource(resource_id, title, description, url):
    async with aiosqlite.connect(DB_PATH) as con:
        cur = await con.execute(
            "UPDATE resources SET title=?, description=?, url=? WHERE id=?",
            (title, description, url, resource_id)
        )
        await con.commit()
        return cur.rowcount > 0

async def get_resources(game):
    async with aiosqlite.connect(DB_PATH) as con:
        con.row_factory = aiosqlite.Row
        cur = await con.execute("SELECT * FROM resources WHERE game=? ORDER BY id DESC", (game,))
        return [dict(x) for x in await cur.fetchall()]

async def get_all_resources():
    async with aiosqlite.connect(DB_PATH) as con:
        con.row_factory = aiosqlite.Row
        cur = await con.execute("SELECT * FROM resources ORDER BY game, id DESC")
        return [dict(x) for x in await cur.fetchall()]

async def get_favorites(user_id):
    async with aiosqlite.connect(DB_PATH) as con:
        con.row_factory = aiosqlite.Row
        cur = await con.execute(
            """SELECT r.* FROM resources r
               JOIN favorites f ON r.id = f.resource_id
               WHERE f.user_id = ?
               ORDER BY r.id DESC""",
            (user_id,)
        )
        return [dict(x) for x in await cur.fetchall()]

async def toggle_favorite(user_id, resource_id):
    async with aiosqlite.connect(DB_PATH) as con:
        cur = await con.execute(
            "SELECT 1 FROM favorites WHERE user_id=? AND resource_id=?",
            (user_id, resource_id)
        )
        if await cur.fetchone():
            await con.execute(
                "DELETE FROM favorites WHERE user_id=? AND resource_id=?",
                (user_id, resource_id)
            )
            saved = False
        else:
            await con.execute(
                "INSERT OR IGNORE INTO favorites(user_id, resource_id) VALUES(?, ?)",
                (user_id, resource_id)
            )
            saved = True
        await con.commit()
        return saved

async def create_referral_source(code):
    async with aiosqlite.connect(DB_PATH) as con:
        await con.execute("INSERT OR IGNORE INTO referral_sources(code) VALUES(?)", (code,))
        await con.commit()

async def count_referral(code, user_id):
    async with aiosqlite.connect(DB_PATH) as con:
        await con.execute(
            "INSERT OR IGNORE INTO referrals(source_code, user_id) VALUES(?, ?)",
            (code, user_id)
        )
        await con.commit()

async def referral_stats():
    async with aiosqlite.connect(DB_PATH) as con:
        con.row_factory = aiosqlite.Row
        cur = await con.execute(
            """SELECT s.code, COUNT(r.user_id) AS total
               FROM referral_sources s
               LEFT JOIN referrals r ON s.code = r.source_code
               GROUP BY s.code
               ORDER BY total DESC"""
        )
        return [dict(x) for x in await cur.fetchall()]

async def stats():
    async with aiosqlite.connect(DB_PATH) as con:
        cur = await con.execute("SELECT COUNT(*) FROM users")
        total = (await cur.fetchone())[0]
        cur = await con.execute("SELECT COUNT(*) FROM users WHERE date(joined_at)=date('now')")
        today = (await cur.fetchone())[0]
        cur = await con.execute("SELECT COUNT(*) FROM referrals")
        referred = (await cur.fetchone())[0]
        return total, today, referred
