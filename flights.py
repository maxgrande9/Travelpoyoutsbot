"""
flights.py — полноценный клиент Travelpayouts API.
Команды: /flights, /cheap, /direct, /popular, /hotels, /subscribe, /subscriptions, /unsubscribe
"""
import aiohttp
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from aiogram.fsm.context import FSMContext
from config import TP_TOKEN, TP_CURRENCY, ADMIN_ID
from cache import api_cache
from database import Database

router_flights = Router()
db = Database()

# Словарь городов IATA (можно расширять)
CITY_CODES = {
    "москва": "MOW", "питер": "LED", "санкт-петербург": "LED",
    "сочи": "AER", "казань": "KZN", "новосибирск": "OVB",
    "екатеринбург": "SVX", "стамбул": "IST", "дубай": "DXB",
    "бангкок": "BKK", "тбилиси": "TBS", "ереван": "EVN",
    "баку": "GYD", "анталья": "AYT", "пхукет": "HKT",
    "бали": "DPS", "гоа": "GOI", "минск": "MSQ",
    "ташкент": "TAS", "бишкек": "FRU", "пекин": "PEK",
    "шанхай": "PVG", "токио": "TYO", "париж": "PAR",
    "лондон": "LON", "берлин": "BER", "рим": "ROM",
    "барселона": "BCN", "амстердам": "AMS", "прага": "PRG",
    "вена": "VIE", "будапешт": "BUD", "варшава": "WAW",
    "хельсинки": "HEL", "осло": "OSL", "стокгольм": "STO",
    "копенгаген": "CPH", "лисабон": "LIS", "мадрид": "MAD",
    "афины": "ATH", "телавив": "TLV", "каир": "CAI",
    "марракеш": "RAK", "нью-йорк": "NYC", "лос-анджелес": "LAX",
    "майами": "MIA", "торонто": "YTO", "вancouver": "YVR",
    "сидней": "SYD", "мельбурн": "MEL", "оукленд": "AKL",
}


def get_city_code(name: str) -> str | None:
    """Возвращает IATA-код города по названию."""
    return CITY_CODES.get(name.lower().strip())


async def api_get(url: str, params: dict) -> dict | None:
    """
    Делает GET-запрос к Travelpayouts API с кэшированием.
    Возвращает JSON-ответ или None при ошибке.
    """
    # Формируем ключ кэша из URL и параметров
    cache_key = f"{url}:{sorted(params.items())}"
    cached = api_cache.get(cache_key)
    if cached:
        return cached

    try:
        params["token"] = TP_TOKEN
        params["currency"] = TP_CURRENCY
        async with aiohttp.ClientSession() as session:
            async with session.get(url, params=params, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    api_cache.set(cache_key, data)  # Сохраняем в кэш
                    return data
                else:
                    return None
    except Exception as e:
        print(f"API error: {e}")
        return None


# ========== КОМАНДЫ ==========

@router_flights.message(Command("flights"))
async def cmd_flights(message: Message):
    """
    /flights <откуда> <куда>
    Пример: /flights Москва Стамбул
    Показывает 5 самых дешёвых билетов за последние 48 часов.
    """
    args = message.text.split()
    if len(args) < 3:
        await message.answer(
            "✈️ <b>Поиск дешёвых билетов</b>\n\n"
            "Использование: <code>/flights откуда куда</code>\n"
            "Пример: <code>/flights Москва Стамбул</code>\n\n"
            "📝 Доступные города:\n"
            + ", ".join(sorted(CITY_CODES.keys())[:15]) + " и др.",
            parse_mode="HTML"
        )
        return

    origin = get_city_code(args[1])
    destination = get_city_code(args[2])

    if not origin:
        await message.answer(f"❌ Город «{args[1]}» не найден. Проверь написание.")
        return
    if not destination:
        await message.answer(f"❌ Город «{args[2]}» не найден. Проверь написание.")
        return

    msg = await message.answer(f"🔍 Ищу билеты {args[1].title()} → {args[2].title()}...")

    data = await api_get(
        "https://api.travelpayouts.com/v2/prices/latest",
        {"origin": origin, "destination": destination, "limit": 5}
    )

    if not data or not data.get("success") or not data.get("data"):
        await msg.edit_text(f"😔 Билеты {args[1].title()} → {args[2].title()} не найдены.")
        return

    lines = [f"✈️ <b>Дешёвые билеты: {args[1].title()} → {args[2].title()}</b>\n"]
    for i, t in enumerate(data["data"][:5], 1):
        price = t.get("value", 0)
        airline = t.get("airline", "?")
        depart = t.get("depart_date", "?")
        ret = t.get("return_date", "—")
        transfers = "прямой" if t.get("transfers", 0) == 0 else f"{t['transfers']} пересад."
        lines.append(
            f"{i}. 💰 <b>{price:,} ₽</b>\n"
            f"   🛫 {depart} | 🛬 {ret}\n"
            f"   🏢 {airline} |  {transfers}\n"
        )
    lines.append("\n💡 <i>Цены за последние 48 часов. Кэш: 1 час.</i>")

    await msg.edit_text("\n".join(lines), parse_mode="HTML")


@router_flights.message(Command("cheap"))
async def cmd_cheap(message: Message):
    """
    /cheap <откуда> <куда> <месяц>
    Пример: /cheap Москва Стамбул 2026-08
    Календарь низких цен на месяц.
    """
    args = message.text.split()
    if len(args) < 4:
        await message.answer(
            "📅 <b>Календарь низких цен</b>\n\n"
            "Использование: <code>/cheap откуда куда ГГГГ-ММ</code>\n"
            "Пример: <code>/cheap Москва Стамбул 2026-08</code>",
            parse_mode="HTML"
        )
        return

    origin = get_city_code(args[1])
    destination = get_city_code(args[2])
    month = args[3]

    if not origin or not destination:
        await message.answer(" Не знаю один из городов.")
        return

    msg = await message.answer(f"📅 Ищу календарь цен на {month}...")

    data = await api_get(
        "https://api.travelpayouts.com/aviasales/v3/prices_calendar",
        {"origin": origin, "destination": destination, "month": month, "limit": 10}
    )

    if not data or not data.get("success") or not data.get("data"):
        await msg.edit_text("😔 Не удалось найти цены на этот месяц.")
        return

    lines = [f"📅 <b>Календарь цен: {args[1].title()} → {args[2].title()} ({month})</b>\n"]
    for t in data["data"][:10]:
        price = t.get("value", 0)
        depart = t.get("depart_date", "?")
        ret = t.get("return_date", "—")
        lines.append(f"   {depart} → {ret}  |  💰 <b>{price:,} ₽</b>")

    await msg.edit_text("\n".join(lines), parse_mode="HTML")


@router_flights.message(Command("direct"))
async def cmd_direct(message: Message):
    """
    /direct <откуда> <куда>
    Только прямые рейсы (без пересадок).
    """
    args = message.text.split()
    if len(args) < 3:
        await message.answer("✈️ Использование: <code>/direct Москва Стамбул</code>", parse_mode="HTML")
        return

    origin = get_city_code(args[1])
    destination = get_city_code(args[2])

    if not origin or not destination:
        await message.answer("❌ Не знаю один из городов.")
        return

    msg = await message.answer(f"✈️ Ищу прямые рейсы {args[1].title()} → {args[2].title()}...")

    data = await api_get(
        "https://api.travelpayouts.com/v2/prices/direct",
        {"origin": origin, "destination": destination}
    )

    if not data or not data.get("success") or not data.get("data"):
        await msg.edit_text("😔 Прямых рейсов не найдено.")
        return

    # data["data"] — словарь {дата: {авиакомпания: {...}}}
    results = []
    for date, airlines in data["data"].items():
        for airline, info in airlines.items():
            price = info.get("price", 0)
            results.append((date, airline, price))

    if not results:
        await msg.edit_text("😔 Прямых рейсов не найдено.")
        return

    # Сортируем по цене
    results.sort(key=lambda x: x[2])

    lines = [f"✈️ <b>Прямые рейсы: {args[1].title()} → {args[2].title()}</b>\n"]
    for date, airline, price in results[:5]:
        lines.append(f"  🗓 {date} | 🏢 {airline} | 💰 <b>{price:,} ₽</b>")

    await msg.edit_text("\n".join(lines), parse_mode="HTML")


@router_flights.message(Command("popular"))
async def cmd_popular(message: Message):
    """
    /popular [откуда]
    Топ-20 популярных направлений из города.
    По умолчанию — из Москвы.
    """
    args = message.text.split()
    origin_name = args[1] if len(args) > 1 else "москва"
    origin = get_city_code(origin_name)

    if not origin:
        await message.answer(f"❌ Город «{origin_name}» не найден.")
        return

    msg = await message.answer(f" Ищу популярные направления из {origin_name.title()}...")

    data = await api_get(
        "https://api.travelpayouts.com/v1/popular-airline-routes",
        {"origin": origin, "limit": 20}
    )

    if not data or not data.get("success") or not data.get("data"):
        await msg.edit_text("😔 Не удалось получить данные.")
        return

    lines = [f"🔥 <b>Популярные направления из {origin_name.title()}:</b>\n"]
    for i, route in enumerate(data["data"][:20], 1):
        dest = route.get("destination", "?")
        price = route.get("price", 0)
        airline = route.get("airline", "?")
        depart = route.get("depart_date", "?")
        lines.append(f"{i}. 🌍 {dest} | 💰 <b>{price:,} ₽</b> |  {airline} | 🛫 {depart}")

    await msg.edit_text("\n".join(lines), parse_mode="HTML")


@router_flights.message(Command("hotels"))
async def cmd_hotels(message: Message):
    """
    /hotels <город>
    Показывает информацию об отелях (через API Aviasales).
    """
    args = message.text.split()
    if len(args) < 2:
        await message.answer("🏨 Использование: <code>/hotels Стамбул</code>", parse_mode="HTML")
        return

    city = args[1].lower()
    # Для отелей Travelpayouts использует другой подход — через cities API
    # Покажем заглушку с полезной ссылкой
    await message.answer(
        f"🏨 <b>Отели в городе {args[1].title()}</b>\n\n"
        f"К сожалению, API отелей требует дополнительного маркет-ID.\n"
        f"Но ты можешь посмотреть отели здесь:\n"
        f"https://www.aviasales.ru/hotels/{city}\n\n"
        f"💡 Используй команды /flights и /subscribe для отслеживания билетов!",
        parse_mode="HTML",
        disable_web_page_preview=False
    )


# ========== ПОДПИСКИ ==========

@router_flights.message(Command("subscribe"))
async def cmd_subscribe(message: Message):
    """
    /subscribe <откуда> <куда>
    Подписаться на снижение цен по направлению.
    """
    args = message.text.split()
    if len(args) < 3:
        await message.answer(
            "🔔 <b>Подписка на снижение цен</b>\n\n"
            "Использование: <code>/subscribe откуда куда</code>\n"
            "Пример: <code>/subscribe Москва Стамбул</code>",
            parse_mode="HTML"
        )
        return

    origin = get_city_code(args[1])
    destination = get_city_code(args[2])

    if not origin or not destination:
        await message.answer("❌ Не знаю один из городов.")
        return

    username = message.from_user.username or message.from_user.first_name
    sub_id = db.add_subscription(
        user_id=message.from_user.id,
        username=username,
        origin=origin,
        destination=destination
    )

    if sub_id == -1:
        await message.answer(f"⚠️ У тебя уже есть подписка {args[1].title()} → {args[2].title()}.")
    else:
        await message.answer(
            f"🔔 Подписка #{sub_id} создана!\n"
            f"Буду следить за ценами {args[1].title()} → {args[2].title()}.\n"
            f"Проверь список: /subscriptions"
        )


@router_flights.message(Command("subscriptions"))
async def cmd_subscriptions(message: Message):
    """Показывает все подписки пользователя."""
    subs = db.get_user_subscriptions(message.from_user.id)
    if not subs:
        await message.answer("📭 У тебя нет активных подписок. Создай через /subscribe")
        return

    lines = ["🔔 <b>Твои подписки:</b>\n"]
    keyboard = []
    for s in subs:
        origin_name = [k for k, v in CITY_CODES.items() if v == s["origin"]][0].title()
        dest_name = [k for k, v in CITY_CODES.items() if v == s["destination"]][0].title()
        lines.append(f"#{s['id']} | {origin_name} → {dest_name}")
        # Inline-кнопка для быстрой отписки
        keyboard.append([InlineKeyboardButton(
            text=f"❌ Отписаться #{s['id']}",
            callback_data=f"unsub_{s['id']}"
        )])

    await message.answer(
        "\n".join(lines),
        reply_markup=InlineKeyboardMarkup(inline_keyboard=keyboard),
        parse_mode="HTML"
    )


@router_flights.callback_query(F.data.startswith("unsub_"))
async def callback_unsubscribe(callback: CallbackQuery):
    """Обработчик нажатия на кнопку отписки."""
    sub_id = int(callback.data.split("_")[1])
    if db.delete_subscription(sub_id, callback.from_user.id):
        await callback.message.edit_text(f"✅ Подписка #{sub_id} удалена.")
    else:
        await callback.message.edit_text("❌ Не удалось удалить подписку.")
    await callback.answer()


@router_flights.message(Command("unsubscribe"))
async def cmd_unsubscribe(message: Message):
    """
    /unsubscribe <id>
    Отписаться по ID.
    """
    args = message.text.split()
    if len(args) < 2:
        await message.answer("Использование: <code>/unsubscribe 1</code>", parse_mode="HTML")
        return
    
    sub_id = int(args[1])
    if db.delete_subscription(sub_id, message.from_user.id):
        await message.answer(f"✅ Подписка #{sub_id} удалена.")
    else:
        await message.answer("❌ Подписка не найдена или не принадлежит тебе.")