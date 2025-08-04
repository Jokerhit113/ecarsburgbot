from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.utils.keyboard import ReplyKeyboardBuilder

from StateFSM import PhoneStates
from aiogram.types import Message, ReplyKeyboardRemove, KeyboardButton

from create_lead_bitrix import create_lead, create_lead_used_car
from get_phone import normalize_phone, validate_phone
from logging_usrs import setup_user_logger

message_router = Router()


# Обработка автоматической отправки
@message_router.message(F.contact, PhoneStates.waiting_for_phone)
async def handle_contact(message: Message, state: FSMContext):
    user_logger = setup_user_logger(message.from_user.id)
    user_logger.info(f"{message.from_user.first_name} Отправил свои Контактные данные {message.contact.phone_number}")
    phone = message.contact.phone_number
    name = message.contact.first_name
    last_name = message.contact.last_name
    normalized = normalize_phone(phone)
    user = message.from_user.username
    user_id = message.from_user.id
    await create_lead(normalized, name, last_name, user, user_id)

    await message.answer(
        f"✅ Спасибо {name} {last_name}! Ваш номер {normalized} принят.\n"
        "Менеджер свяжется с вами в ближайшее время.",
        reply_markup=ReplyKeyboardRemove()
    )
    await state.clear()

    # Здесь сохраняем номер в базу данных


# Обработка ручного ввода
@message_router.message(F.text == "✏ Ввести вручную")
async def start_manual_input(message: Message, state: FSMContext):
    user_logger = setup_user_logger(message.from_user.id)
    user_logger.info(f"{message.from_user.first_name} Выбрал Ввести номер телефона вручную")
    await state.set_state(PhoneStates.waiting_for_phone)
    await message.answer(
        "Введите ваш номер телефона в любом формате:\n"
        "Примеры: +79991234567, 89991234567",
        reply_markup=ReplyKeyboardRemove()
    )


# Отмена ввода
@message_router.message(F.text == "🚫 Отменить")
async def cancel_input(message: Message, state: FSMContext):
    user_logger = setup_user_logger(message.from_user.id)
    user_logger.info(f"{message.from_user.first_name} Отменил ввод номера телефона")
    await state.clear()
    await message.answer(
        "Ввод номера отменён.",
        reply_markup=ReplyKeyboardRemove()
    )


# Проверка ручного ввода
@message_router.message(PhoneStates.waiting_for_phone)
async def process_manual_phone(message: Message, state: FSMContext):
    user_logger = setup_user_logger(message.from_user.id)
    user_logger.info(f"{message.from_user.first_name} Указал свой номер телефона {message.text}")
    if not validate_phone(message.text):
        await message.answer("❌ Неверный формат номера. Попробуйте ещё раз:")
        return

    normalized = normalize_phone(message.text)
    await state.clear()
    user = message.from_user.username
    name = message.from_user.first_name
    last_name = message.from_user.last_name
    user_id = message.from_user.id
    await create_lead(normalized, name, last_name, user, user_id)

    await message.answer(
        f"✅ Спасибо! Ваш номер {normalized} принят.\n"
        "Менеджер свяжется с вами в ближайшее время.",
        reply_markup=ReplyKeyboardRemove()
    )

# _________________________Обработчики Автомобилей с пробегом_________________________________


@message_router.message(PhoneStates.waiting_for_question_about_car)
async def get_text_info_auto(message: Message, state: FSMContext):
    user_logger = setup_user_logger(message.from_user.id)
    user_logger.info(f"{message.from_user.first_name} Указал что его интересует: {message.text}")
    builder = ReplyKeyboardBuilder()
    builder.row(
        KeyboardButton(text="Отправить номер телефона", request_contact=True),
        KeyboardButton(text="✏ Написать вручную")
    )
    builder.row(KeyboardButton(text="🚫 Отмена"))

    await state.update_data(comments_used_car=message.text)

    await message.answer(f"Отлично! Вас интересует: {message.text}\n\n"
                         f"Всё верно?\n"
                         f"Если Да, то поделитесь Вашим номером телефона и менеджер свяжется с Вами в ближайшее время.\n\n"
                         f"что бы ввести запрос заново нажмите /used_cars",
                         reply_markup=builder.as_markup(resize_keyboard=True, one_time_keyboard=True))
    await state.set_state(PhoneStates.waiting_for_phone_used_car)


@message_router.message(PhoneStates.waiting_for_phone_used_car, F.contact)
async def handle_contact_used_car(message: Message, state: FSMContext):
    user_logger = setup_user_logger(message.from_user.id)
    user_logger.info(f"{message.from_user.first_name} Отправил свои Контактные данные {message.contact.phone_number}")
    phone = message.contact.phone_number
    name = message.contact.first_name
    last_name = message.contact.last_name
    normalized = normalize_phone(phone)
    user = message.from_user.username
    user_id = message.from_user.id
    data = await state.get_data()
    comments = data['comments_used_car']
    await create_lead_used_car(normalized, name, last_name, user, user_id, comments)

    await message.answer(
        f"✅ Спасибо {name} {last_name}! Ваш номер {normalized} и запрос:\n\n"
        f"{comments} принят.\n\n"
        "Менеджер свяжется с вами в ближайшее время.\n\n"
        "Для вызова меню нажмите /start",
        reply_markup=ReplyKeyboardRemove()
    )

    # Здесь сохраняем номер в базу данных


# Обработка ручного ввода
@message_router.message(F.text == "✏ Написать вручную")
async def start_manual_input(message: Message, state: FSMContext):
    user_logger = setup_user_logger(message.from_user.id)
    user_logger.info(f"{message.from_user.first_name} Выбрал Ввести номер телефона вручную")
    await state.set_state(PhoneStates.waiting_for_phone_used_car)
    await message.answer(
        "Введите ваш номер телефона в любом формате:\n"
        "Примеры: +79991234567, 89991234567",
        reply_markup=ReplyKeyboardRemove()
    )


# Отмена ввода
@message_router.message(F.text == "🚫 Отмена")
async def cancel_input(message: Message, state: FSMContext):
    user_logger = setup_user_logger(message.from_user.id)
    user_logger.info(f"{message.from_user.first_name} Отменил ввод номера телефона")
    await state.clear()
    await message.answer(
        "Ввод номера отменён.",
        reply_markup=ReplyKeyboardRemove()
    )


# Проверка ручного ввода
@message_router.message(PhoneStates.waiting_for_phone_used_car)
async def process_manual_phone(message: Message, state: FSMContext):
    user_logger = setup_user_logger(message.from_user.id)
    user_logger.info(f"{message.from_user.first_name} Указал свой номер телефона {message.text}")
    if not validate_phone(message.text):
        await message.answer("❌ Неверный формат номера. Попробуйте ещё раз:")
        return

    normalized = normalize_phone(message.text)
    await state.clear()
    user = message.from_user.username
    name = message.from_user.first_name
    last_name = message.from_user.last_name
    user_id = message.from_user.id
    data = await state.get_data()
    comments = data['comments_used_car']
    await create_lead_used_car(normalized, name, last_name, user, user_id, comments)

    await message.answer(
        f"✅ Спасибо! Ваш номер {normalized} и запрос\n\n{comments} принят.\n"
        "Менеджер свяжется с вами в ближайшее время. \n\n"
        "Для вызова меню нажмите /start",
        reply_markup=ReplyKeyboardRemove()
    )
