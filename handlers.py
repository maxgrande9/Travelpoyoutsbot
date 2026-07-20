"""
handlers.py — обработчики команд для задач.
Расширенная версия: статусы, категории, поиск, фильтры, удаление.
"""
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, FSInputFile, CallbackQuery
from aiogram.fsm.context import FSMContext

from states import AddTaskStates, ChangeStatusStates, ChangeCategoryStates, SearchStates
from database import Database
from keyboards import main_keyboard, task_actions_keyboard, status_filter_keyboard

router = Router()
db = Database()

# Допустимые статусы и категории
VALID_STATUSES = ["новое", "в работе", "готово", "отменено"]
VALID_CATEGORIES = ["общее", "работа", "личное", "покупки", "путешествия", "идеи"]


@router.message(Command("start"))
async def cmd_start(message: Message):
    """Приветствие и главное меню."""
    await message.answer(
        f"👋 Привет, {message.from_user.first_name}!\n\n"
        "Я бот для задач и путешествий ✈️\n\n"
        "<b>📋 Задачи:</b>\n"
        "/add — добавить задачу\n"
        "/list — список задач\n"
        "/search — поиск по задачам\n"
        "/filter — фильтр по статусу\n"
        "/status — изменить статус\n"
        "/category — изменить категорию\n"
        "/delete — удалить задачу\n"
        "/list_csv — скачать CSV\n\n"
        "<b>✈️ Путешествия:</b>\n"
        "/flights Москва Стамбул — дешёвые билеты\n"
        "/cheap Москва Стамбул 2026-08 — календарь цен\n"
        "/direct Москва Стамбул — прямые рейсы\n"
        "/popular Москва — популярные направления\n"
        "/subscribe Москва Стамбул — подписка на цены\n"
        "/subscriptions — мои подписки",
        reply_markup=main_keyboard(),
        parse_mode="HTML"
    )


@router.message(Command("add"))
async def cmd_add(message: Message, state: FSMContext):
    """Начало добавления задачи."""
    await message.answer("✍️ Напиши текст задачи:")
    await state.set_state(AddTaskStates.waiting_for_text)


@router.message(AddTaskStates.waiting_for_text)
async def save_task(message: Message, state: FSMContext):
    """Сохранение задачи."""
    text = message.text
    user = message.from_user.username or message.from_user.first_name
    task_id = db.add_task(text=text, user=user, user_id=message.from_user.id)

    await message.answer(
        f"✅ Задача #{task_id} сохранена!\n"
        f"📝 {text}\n\n"
        f"Используй /status {task_id} <статус> чтобы изменить статус."
    )
    await state.clear()


@router.message(Command("list"))
async def cmd_list(message: Message):
    """Список всех задач с inline-кнопками."""
    tasks = db.get_all_tasks()
    if not tasks:
        await message.answer(" Задач пока нет. Добавь через /add")
        return

    lines = ["📋 <b>Список задач:</b>\n"]
    keyboard = []
    for t in tasks:
        status_emoji = {"новое": "🆕", "в работе": "⏳", "готово": "✅", "отменено": ""}.get(t["status"], "")
        lines.append(f"{status_emoji} #{t['id']} | {t['text']}\n   👤 {t['user']} | 🕒 {t['created_at']}\n   🏷 {t['category']} | 📊 {t['status']}\n")
        keyboard.append([InlineKeyboardButton(
            text=f"⚙️ Задача #{t['id']}",
            callback_data=f"task_{t['id']}"
        )])

    text = "\n".join(lines)
    if len(text) > 4000:
        text = text[:4000] + "\n\n... (список обрезан)"

    from aiogram.types import InlineKeyboardMarkup
    await message.answer(text, reply_markup=InlineKeyboardMarkup(inline_keyboard=keyboard), parse_mode="HTML")


@router.callback_query(F.data.startswith("task_"))
async def callback_task_info(callback: CallbackQuery):
    """Показывает детали задачи и кнопки управления."""
    task_id = int(callback.data.split("_")[1])
    task = db.get_task_by_id(task_id)
    if not task:
        await callback.answer(" Задача не найдена", show_alert=True)
        return

    text = (
        f"<b>Задача #{task['id']}</b>\n"
        f"📝 {task['text']}\n"
        f"👤 {task['user']}\n"
        f"🕒 {task['created_at']}\n"
        f" Статус: {task['status']}\n"
        f"🏷 Категория: {task['category']}"
    )
    await callback.message.edit_text(
        text,
        reply_markup=task_actions_keyboard(task_id),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data.startswith("status_"))
async def callback_change_status(callback: CallbackQuery):
    """Быстрая смена статуса через inline-кнопку."""
    parts = callback.data.split("_")
    task_id = int(parts[1])
    new_status = "_".join(parts[2:])  # На случай если статус содержит пробелы
    
    if db.update_task_status(task_id, new_status):
        await callback.message.edit_text(f"✅ Статус задачи #{task_id} изменён на «{new_status}».")
    else:
        await callback.message.edit_text("❌ Ошибка при изменении статуса.")
    await callback.answer()


@router.callback_query(F.data.startswith("delete_"))
async def callback_delete_task(callback: CallbackQuery):
    """Быстрое удаление задачи."""
    task_id = int(callback.data.split("_")[1])
    if db.delete_task(task_id):
        await callback.message.edit_text(f" Задача #{task_id} удалена.")
    else:
        await callback.message.edit_text("❌ Не удалось удалить.")
    await callback.answer()


@router.message(Command("status"))
async def cmd_status(message: Message):
    """
    /status <id> <статус>
    Пример: /status 5 в работе
    """
    args = message.text.split(maxsplit=2)
    if len(args) < 3:
        await message.answer(
            f"📊 <b>Изменение статуса</b>\n\n"
            f"Использование: <code>/status ID статус</code>\n"
            f"Пример: <code>/status 5 в работе</code>\n\n"
            f"Доступные статусы: {', '.join(VALID_STATUSES)}",
            parse_mode="HTML"
        )
        return

    task_id = int(args[1])
    new_status = args[2].lower()

    if new_status not in VALID_STATUSES:
        await message.answer(f"❌ Недопустимый статус. Выбери из: {', '.join(VALID_STATUSES)}")
        return

    if db.update_task_status(task_id, new_status):
        await message.answer(f"✅ Статус задачи #{task_id} изменён на «{new_status}».")
    else:
        await message.answer(f"❌ Задача #{task_id} не найдена.")


@router.message(Command("category"))
async def cmd_category(message: Message):
    """
    /category <id> <категория>
    Пример: /category 5 работа
    """
    args = message.text.split(maxsplit=2)
    if len(args) < 3:
        await message.answer(
            f"🏷 <b>Изменение категории</b>\n\n"
            f"Использование: <code>/category ID категория</code>\n"
            f"Пример: <code>/category 5 работа</code>\n\n"
            f"Доступные категории: {', '.join(VALID_CATEGORIES)}",
            parse_mode="HTML"
        )
        return

    task_id = int(args[1])
    new_cat = args[2].lower()

    if new_cat not in VALID_CATEGORIES:
        await message.answer(f"❌ Недопустимая категория. Выбери из: {', '.join(VALID_CATEGORIES)}")
        return

    if db.update_task_category(task_id, new_cat):
        await message.answer(f"✅ Категория задачи #{task_id} изменена на «{new_cat}».")
    else:
        await message.answer(f"❌ Задача #{task_id} не найдена.")


@router.message(Command("delete"))
async def cmd_delete(message: Message):
    """
    /delete <id>
    Удаляет задачу.
    """
    args = message.text.split()
    if len(args) < 2:
        await message.answer("Использование: <code>/delete 5</code>", parse_mode="HTML")
        return

    task_id = int(args[1])
    if db.delete_task(task_id):
        await message.answer(f"🗑 Задача #{task_id} удалена.")
    else:
        await message.answer(f"❌ Задача #{task_id} не найдена.")


@router.message(Command("search"))
async def cmd_search(message: Message, state: FSMContext):
    """Начало поиска по задачам."""
    await message.answer("🔍 Введи текст для поиска:")
    await state.set_state(SearchStates.waiting_for_query)


@router.message(SearchStates.waiting_for_query)
async def process_search(message: Message, state: FSMContext):
    """Выполняет поиск."""
    query = message.text
    tasks = db.get_all_tasks(search=query)
    
    if not tasks:
        await message.answer(f"🔍 По запросу «{query}» ничего не найдено.")
    else:
        lines = [f"🔍 <b>Найдено задач: {len(tasks)}</b>\n"]
        for t in tasks:
            lines.append(f"#{t['id']} | {t['text']} | {t['status']}")
        await message.answer("\n".join(lines), parse_mode="HTML")
    
    await state.clear()


@router.message(Command("filter"))
async def cmd_filter(message: Message):
    """Фильтрация задач по статусу через inline-кнопки."""
    await message.answer(
        "Выбери статус для фильтрации:",
        reply_markup=status_filter_keyboard()
    )


@router.callback_query(F.data.startswith("filter_"))
async def callback_filter(callback: CallbackQuery):
    """Применяет фильтр."""
    status = callback.data.split("_")[1]
    if status == "all":
        tasks = db.get_all_tasks()
        title = "Все задачи"
    else:
        tasks = db.get_all_tasks(status=status)
        title = f"Задачи со статусом «{status}»"

    if not tasks:
        await callback.message.edit_text(f" {title}: ничего не найдено.")
    else:
        lines = [f"📋 <b>{title} ({len(tasks)}):</b>\n"]
        for t in tasks:
            lines.append(f"#{t['id']} | {t['text']} | {t['status']}")
        await callback.message.edit_text("\n".join(lines), parse_mode="HTML")
    
    await callback.answer()


@router.message(Command("list_csv"))
async def cmd_list_csv(message: Message):
    """Экспорт задач в CSV."""
    tasks = db.get_all_tasks()
    if not tasks:
        await message.answer("📭 Нет задач для выгрузки.")
        return

    filename = db.export_to_csv("tasks.csv")
    await message.answer_document(
        FSInputFile(filename),
        caption="📎 Твои задачи в CSV (открой в Excel через Данные → Из текста/CSV → UTF-8)"
    )


@router.message(Command("stats"))
async def cmd_stats(message: Message):
    """Статистика (для всех пользователей)."""
    stats = db.get_stats()
    text = (
        f"📊 <b>Статистика задач</b>\n\n"
        f"Всего задач: {stats['total']}\n\n"
        f"<b>По статусам:</b>\n"
    )
    for status, count in stats["by_status"].items():
        text += f"  {status}: {count}\n"
    
    await message.answer(text, parse_mode="HTML")


# Импортируем InlineKeyboardMarkup для callback-обработчиков
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton