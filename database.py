"""
database.py — расширенная работа с базой данных.
Таблицы: tasks (задачи), subscriptions (подписки на цены).
"""
import sqlite3
import csv
from datetime import datetime
from config import DB_PATH


class Database:
    def __init__(self):
        self.conn = sqlite3.connect(DB_PATH)
        self.conn.row_factory = sqlite3.Row
        self._create_tables()

    def _create_tables(self):
        """Создаёт все таблицы, если их нет."""
        cursor = self.conn.cursor()
        
        # Таблица задач
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                text TEXT NOT NULL,
                user TEXT NOT NULL,
                user_id INTEGER,
                created_at TEXT NOT NULL,
                status TEXT DEFAULT 'новое',
                category TEXT DEFAULT 'общее'
            )
        """)
        
        # Таблица подписок на цены
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS subscriptions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                username TEXT,
                origin TEXT NOT NULL,
                destination TEXT NOT NULL,
                created_at TEXT NOT NULL,
                last_price INTEGER
            )
        """)
        
        self.conn.commit()

    # ========== ЗАДАЧИ ==========
    
    def add_task(self, text: str, user: str, user_id: int) -> int:
        """Добавляет новую задачу."""
        cursor = self.conn.cursor()
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute(
            "INSERT INTO tasks (text, user, user_id, created_at) VALUES (?, ?, ?, ?)",
            (text, user, user_id, now)
        )
        self.conn.commit()
        return cursor.lastrowid

    def get_all_tasks(self, status: str = None, search: str = None) -> list:
        """Получает задачи с фильтрацией."""
        cursor = self.conn.cursor()
        query = "SELECT * FROM tasks WHERE 1=1"
        params = []
        
        if status:
            query += " AND status = ?"
            params.append(status)
        if search:
            query += " AND text LIKE ?"
            params.append(f"%{search}%")
        
        query += " ORDER BY id DESC"
        cursor.execute(query, params)
        return cursor.fetchall()

    def update_task_status(self, task_id: int, status: str) -> bool:
        """Меняет статус задачи."""
        cursor = self.conn.cursor()
        cursor.execute("UPDATE tasks SET status = ? WHERE id = ?", (status, task_id))
        self.conn.commit()
        return cursor.rowcount > 0

    def update_task_category(self, task_id: int, category: str) -> bool:
        """Меняет категорию задачи."""
        cursor = self.conn.cursor()
        cursor.execute("UPDATE tasks SET category = ? WHERE id = ?", (category, task_id))
        self.conn.commit()
        return cursor.rowcount > 0

    def delete_task(self, task_id: int) -> bool:
        """Удаляет задачу."""
        cursor = self.conn.cursor()
        cursor.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        self.conn.commit()
        return cursor.rowcount > 0

    def get_task_by_id(self, task_id: int):
        """Получает одну задачу по ID."""
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM tasks WHERE id = ?", (task_id,))
        return cursor.fetchone()

    def export_to_csv(self, filename: str = "tasks.csv") -> str:
        """Экспорт задач в CSV."""
        tasks = self.get_all_tasks()
        with open(filename, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f, delimiter=";")
            writer.writerow(["ID", "Задача", "Пользователь", "Дата", "Статус", "Категория"])
            for t in tasks:
                writer.writerow([t["id"], t["text"], t["user"], t["created_at"], t["status"], t["category"]])
        return filename

    def get_stats(self) -> dict:
        """Статистика по задачам."""
        cursor = self.conn.cursor()
        cursor.execute("SELECT COUNT(*) as total FROM tasks")
        total = cursor.fetchone()["total"]
        
        cursor.execute("SELECT status, COUNT(*) as cnt FROM tasks GROUP BY status")
        by_status = {row["status"]: row["cnt"] for row in cursor.fetchall()}
        
        return {"total": total, "by_status": by_status}

    # ========== ПОДПИСКИ ==========
    
    def add_subscription(self, user_id: int, username: str, origin: str, destination: str) -> int:
        """Добавляет подписку на снижение цен."""
        cursor = self.conn.cursor()
        # Проверяем, нет ли уже такой подписки
        cursor.execute(
            "SELECT id FROM subscriptions WHERE user_id = ? AND origin = ? AND destination = ?",
            (user_id, origin, destination)
        )
        if cursor.fetchone():
            return -1  # Уже существует
        
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute(
            "INSERT INTO subscriptions (user_id, username, origin, destination, created_at) VALUES (?, ?, ?, ?, ?)",
            (user_id, username, origin, destination, now)
        )
        self.conn.commit()
        return cursor.lastrowid

    def get_user_subscriptions(self, user_id: int) -> list:
        """Получает все подписки пользователя."""
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM subscriptions WHERE user_id = ? ORDER BY id DESC", (user_id,))
        return cursor.fetchall()

    def delete_subscription(self, sub_id: int, user_id: int) -> bool:
        """Удаляет подписку (только свою)."""
        cursor = self.conn.cursor()
        cursor.execute("DELETE FROM subscriptions WHERE id = ? AND user_id = ?", (sub_id, user_id))
        self.conn.commit()
        return cursor.rowcount > 0

    def get_all_subscriptions(self) -> list:
        """Все подписки (для админа/фоновой проверки)."""
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM subscriptions")
        return cursor.fetchall()

    def close(self):
        self.conn.close()