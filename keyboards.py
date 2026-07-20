"""
keyboards.py — клавиатуры бота (Reply и Inline).
"""
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton


def main_keyboard() -> ReplyKeyboardMarkup:
    """Главная клавиатура с основными командами."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="/add"), KeyboardButton(text="/list")],
            [KeyboardButton(text="/flights"), KeyboardButton(text="/cheap")],
            [KeyboardButton(text="/subscribe"), KeyboardButton(text="/subscriptions")],
            [KeyboardButton(text="/list_csv")],
        ],
        resize_keyboard=True
    )


def task_actions_keyboard(task_id: int) -> InlineKeyboardMarkup:
    """Inline-кнопки для управления задачей."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ В работе", callback_data=f"status_{task_id}_в работе"),
            InlineKeyboardButton(text="✔️ Готово", callback_data=f"status_{task_id}_готово"),
        ],
        [
            InlineKeyboardButton(text=" Удалить", callback_data=f"delete_{task_id}"),
        ],
    ])


def status_filter_keyboard() -> InlineKeyboardMarkup:
    """Кнопки фильтрации по статусу."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="Все", callback_data="filter_all"),
            InlineKeyboardButton(text="Новые", callback_data="filter_новое"),
            InlineKeyboardButton(text="В работе", callback_data="filter_в работе"),
        ],
        [
            InlineKeyboardButton(text="Готово", callback_data="filter_готово"),
        ],
    ])