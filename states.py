"""
states.py — FSM-состояния для всех сценариев бота.
"""
from aiogram.fsm.state import StatesGroup, State


class AddTaskStates(StatesGroup):
    """Состояния добавления задачи."""
    waiting_for_text = State()


class ChangeStatusStates(StatesGroup):
    """Состояния изменения статуса."""
    waiting_for_id = State()
    waiting_for_status = State()


class ChangeCategoryStates(StatesGroup):
    """Состояния изменения категории."""
    waiting_for_id = State()
    waiting_for_category = State()


class SearchStates(StatesGroup):
    """Состояния поиска."""
    waiting_for_query = State()