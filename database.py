import aiosqlite
from datetime import datetime

DATABASE_PATH = "bot_database.db"

async def init_db():
    """
    Створює базу даних та всі необхідні таблиці
    якщо вони ще не існують.
    """
    async with aiosqlite.connect(DATABASE_PATH) as db:
        # Таблиця користувачів
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chat_id TEXT UNIQUE NOT NULL,
                username TEXT
            )
        """)

        # Таблиця тестів
        await db.execute("""
            CREATE TABLE IF NOT EXISTS tests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                test_name TEXT NOT NULL,
                time_limit INTEGER NOT NULL
            )
        """)

        # Таблиця результатів
        await db.execute("""
            CREATE TABLE IF NOT EXISTS results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                test_id INTEGER NOT NULL,
                score_percent REAL NOT NULL,
                completed_at DATETIME NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id),
                FOREIGN KEY (test_id) REFERENCES tests(id)
            )
        """)

        await db.commit()

async def get_or_create_user(chat_id: str, username: str) -> int:
    """
    Отримує користувача з БД або створює нового.
    Повертає id користувача.
    """
    async with aiosqlite.connect(DATABASE_PATH) as db:
        # Шукаємо чи існує вже такий користувач
        async with db.execute(
            "SELECT id FROM users WHERE chat_id = ?", (chat_id,)
        ) as cursor:
            row = await cursor.fetchone()

        if row:
            # Користувач вже існує — повертаємо його id
            return row[0]
        else:
            # Створюємо нового користувача
            await db.execute(
                "INSERT INTO users (chat_id, username) VALUES (?, ?)",
                (chat_id, username)
            )
            await db.commit()

            # Отримуємо id новоствореного користувача
            async with db.execute(
                "SELECT id FROM users WHERE chat_id = ?", (chat_id,)
            ) as cursor:
                row = await cursor.fetchone()
            return row[0]

async def get_or_create_test(test_name: str, time_limit: int) -> int:
    """
    Отримує тест з БД або створює новий.
    Повертає id тесту.
    """
    async with aiosqlite.connect(DATABASE_PATH) as db:
        # Шукаємо чи існує вже такий тест
        async with db.execute(
            "SELECT id FROM tests WHERE test_name = ?", (test_name,)
        ) as cursor:
            row = await cursor.fetchone()

        if row:
            return row[0]
        else:
            # Створюємо новий тест
            await db.execute(
                "INSERT INTO tests (test_name, time_limit) VALUES (?, ?)",
                (test_name, time_limit)
            )
            await db.commit()

            async with db.execute(
                "SELECT id FROM tests WHERE test_name = ?", (test_name,)
            ) as cursor:
                row = await cursor.fetchone()
            return row[0]

async def save_result(user_id: int, test_id: int, score_percent: float):
    """
    Зберігає результат тесту в базу даних.
    """
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute(
            """INSERT INTO results (user_id, test_id, score_percent, completed_at)
               VALUES (?, ?, ?, ?)""",
            (user_id, test_id, score_percent, datetime.now())
        )
        await db.commit()

async def get_user_results(chat_id: str) -> list:
    """
    Отримує всі результати конкретного користувача.
    Повертає список результатів.
    """
    async with aiosqlite.connect(DATABASE_PATH) as db:
        async with db.execute("""
            SELECT t.test_name, r.score_percent, r.completed_at
            FROM results r
            JOIN users u ON r.user_id = u.id
            JOIN tests t ON r.test_id = t.id
            WHERE u.chat_id = ?
            ORDER BY r.completed_at DESC
        """, (chat_id,)) as cursor:
            rows = await cursor.fetchall()
    return rows