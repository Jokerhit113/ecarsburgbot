from aiogram.fsm.state import StatesGroup, State


class PhoneStates(StatesGroup):
    waiting_for_phone = State()
    waiting_for_question_about_car = State()
    waiting_for_phone_used_car = State()