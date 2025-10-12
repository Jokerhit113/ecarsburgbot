from aiogram.fsm.state import StatesGroup, State


class PhoneStates(StatesGroup):
    waiting_for_phone_number = State()
    waiting_for_phone = State()
    waiting_for_question_about_car = State()
    waiting_for_phone_used_car = State()
    
class FeedBackStates(StatesGroup):
    waiting_for_feedback_text = State()
    waiting_for_feedback = State()

class AdminMenu(StatesGroup):
    waiting_for_contact_user = State()
    waiting_for_contact = State()
    waiting_for_message_to_all = State()
    waiting_for_gift_bonus_user = State()
    waiting_for_add_balance_user = State()
    waiting_for_find_user_telegram_id = State()
    waiting_for_find_user_phone_number = State()
    waiting_for_money_count = State()
    waiting_for_phone_number = State()