"""
main.py — точка входа. Запускает бота со всеми модулями.
"""
import asyncio
import logging
from aiogram import Bot, Dispatcher

from config import BOT_TOKEN
from handlers import router
from flights import router_flights

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")


async def main():
    if not BOT_TOKEN:
        print("❌ BOT_TOKEN не задан! Проверь файл .env")
        return

    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()
    
    # Подключаем все роутеры
    dp.include_router(router)
    dp.include_router(router_flights)

    print("🤖 Бот запущен! Команды:")
    print("  /start — приветствие")
    print("  /flights Москва Стамбул — поиск билетов")
    print("  /stats — статистика")
    
    await dp.start_polling(bot)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        print("🛑 Бот остановлен.")