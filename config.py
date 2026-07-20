"""
config.py — все настройки проекта в одном месте.
"""
import os
from dotenv import load_dotenv

load_dotenv()

# Telegram
BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", 0))  # 0 если не задан

# Travelpayouts
TP_TOKEN = os.getenv("TP_TOKEN")
TP_CURRENCY = "rub"
TP_LOCALE = "ru"

# База данных
DB_PATH = "tasks.db"

# Кэш API (в секундах)
CACHE_TTL = 3600  # 1 час