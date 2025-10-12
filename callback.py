import os
from pathlib import Path

from aiogram import F, Router, Bot
from aiogram.enums import ParseMode
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InlineKeyboardButton, KeyboardButton, InputMediaPhoto, InputFile, FSInputFile, \
    Message, ReplyKeyboardRemove
from aiogram.utils.chat_action import ChatActionSender
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder
from sqlalchemy import select

from StateFSM import PhoneStates
from db_refs import Session, User, Referral
from exchange_rate import get_cbr_currency_rate
from get_phone import validate_phone, normalize_phone
from keyboard import load_fresh_data, build_keyboard
from logging_usrs import setup_user_logger
from settings import YOUR_BOT_USERNAME, up_to_CNY, VIDEO_Partners_2, VIDEO_about_company

callback_router = Router()

# Обработчик команды Частые вопросы
@callback_router.callback_query(F.data == "faq")
async def faq(callback: CallbackQuery):
    user_logger = setup_user_logger(callback.message.chat.id)
    user_logger.info(f"{callback.from_user.first_name} Вошел в Частые Вопросы")
    builder = InlineKeyboardBuilder()
    buttons = [
        ("1. Как заказать автомобиль", "how_buy_auto"),
        ("2. Гарантии", "guarantees"),
        ("3. Проверка технического состояния", "technical_condition_check"),
        ("4. Таможенное оформление", "customs_clearance"),
        ("5. Срок доставки", "delivery_time"),
        ("Главное меню", "back_to_menu")
    ]
    for text, callback_data in buttons:
        builder.button(text=text, callback_data=callback_data)

    # Все кнопки в один ряд
    builder.adjust(1)  # 1 кнопка в одном ряду

    await callback.message.edit_text(
        text="Выберите что Вас Интересует:",
        reply_markup = builder.as_markup()
    )


# Обработчик команды FAQ
@callback_router.callback_query(
    F.data.in_(["how_buy_auto", "guarantees", "technical_condition_check", "customs_clearance", "delivery_time"])
)
async def handle_faq_callback(callback: CallbackQuery):
    if callback.data == "how_buy_auto":
        text_ = "Как заказать автомобиль"
    elif callback.data == "guarantees":
        text_ = "Гарантии"
    elif callback.data == "technical_condition_check":
        text_ = "Проверка технического состояния"
    elif callback.data == "customs_clearance":
        text_ = "Таможенное оформление"
    elif callback.data == "delivery_time":
        text_ = "Срок доставки"
    user_logger = setup_user_logger(callback.message.chat.id)
    user_logger.info(f"{callback.from_user.first_name} Прочитал {text_}")

    try:
        file = Path(f"setting/{callback.data}.log")
        text = file.read_text(encoding='utf-8')

        builder = InlineKeyboardBuilder()
        builder.row(
            InlineKeyboardButton(text="НАЗАД", callback_data="faq"),
            InlineKeyboardButton(text="Связаться с Менеджером", callback_data="call_manager")
        )

        await callback.message.edit_text(
            text=text,
            reply_markup=builder.as_markup(),
            parse_mode=ParseMode.HTML
        )
    except FileNotFoundError:
        await callback.answer("Что то пошло не так... попробуйте позже", show_alert=True)
    finally:
        await callback.answer()


# Обработчик кнопки возврата в главное меню
@callback_router.callback_query(F.data == "back_to_menu")
async def show_main_menu(callback: CallbackQuery, bot: Bot):
    user_logger = setup_user_logger(callback.message.chat.id)
    user_logger.info(f"{callback.from_user.first_name} Вернулся в ГЛАВНОЕ МЕНЮ")
    builder = InlineKeyboardBuilder()

    builder.button(text="📖 О компании E-CarsBurg", callback_data="about")
    builder.button(text="🔍🚘 Подобрать Авто", callback_data="select_car")
    builder.button(text="❔ Частые вопросы", callback_data="faq")
    builder.button(text="📺 Наш канал", url="https://t.me/+QbVjoBw_lJ03ZmJi")
    builder.button(text="💰🤝 Партнёрская программа", callback_data="partners")
    builder.button(text="☎️ Связаться с Менеджером", callback_data="call_manager")
    builder.button(text="📝 Оставить Отзыв", callback_data="feedback")



    builder.adjust(1)  # Все кнопки в отдельных рядах

    await bot.edit_message_text(
        message_id=callback.message.message_id,
        chat_id=callback.message.chat.id,
        text="🚗 Добро пожаловать в E-CarsBurg!",
        reply_markup=builder.as_markup()
    )
    await  callback.answer()


# Обработчик команды подобрать авто
@callback_router.callback_query(F.data == "select_car")
async def select_car(callback: CallbackQuery):
    user_logger = setup_user_logger(callback.message.chat.id)
    user_logger.info(f"{callback.from_user.first_name} Выбрал ПОДБОР АВТО")
    await callback.message.edit_text(
        text="Уточните какие автомобили Вас Интересуют:",
        reply_markup=InlineKeyboardBuilder()
        .button(text="НОВЫЕ", callback_data="new_car")
        .button(text="С ПРОБЕГОМ", callback_data="used_car")
        .as_markup()
    )
    await callback.answer()


# Обработчик команды НОВЫЕ авто
@callback_router.callback_query(F.data == "new_car")
async def show_brands(callback: CallbackQuery, bot: Bot):
    user_logger = setup_user_logger(callback.message.chat.id)
    user_logger.info(f"{callback.from_user.first_name} Выбрал НОВЫЕ АВТО")
    data = load_fresh_data()
    brands = list(data.keys())
    keyboard = build_keyboard(brands, no_car_btn=True)
    await bot.edit_message_text(chat_id=callback.message.chat.id, message_id=callback.message.message_id, text="Выберите марку автомобиля:", reply_markup=keyboard)
    await callback.answer()


# Обработчик команды Нет нужного авто
@callback_router.callback_query(F.data == "no_car")
async def no_car_handler(callback: CallbackQuery):
    user_logger = setup_user_logger(callback.message.chat.id)
    user_logger.info(f"{callback.from_user.first_name} Не нашел нужного автомобиля")
    await callback.message.edit_text(
        "Извините, что не нашли нужный автомобиль.\n"
        "Попробуйте воспользоваться поиском позже или уточните наличие нужного Вам автомобиля у менеджера.",
        reply_markup=InlineKeyboardBuilder()
        .button(text="Вернуться в меню", callback_data="back_to_menu")
        .button(text="Связаться с Менеджером", callback_data="call_manager")
        .as_markup()
    )
    await callback.answer()


# Обработчик команды выбора марки - модели авто
@callback_router.callback_query(F.data.in_(load_fresh_data().keys()))
async def show_models(callback: CallbackQuery, state: FSMContext):
    user_logger = setup_user_logger(callback.message.chat.id)
    user_logger.info(f"{callback.from_user.first_name} Выбрал марку {callback.data}")
    data = load_fresh_data()
    brand = callback.data
    await state.update_data(brand=brand)

    if brand not in data:
        await callback.answer("Марка не найдена")
        return

    models = list(data[brand].keys())
    keyboard = build_keyboard(models, back_callback="back_to_brands")

    await callback.message.edit_text(
        f"Марка: {brand}\nВыберите модель:",
        reply_markup=keyboard
    )
    await callback.answer()


# Обработчик команды Возврат к моделям авто
@callback_router.callback_query(F.data == "back_to_brands")
async def back_to_brands_handler(callback: CallbackQuery, bot: Bot):
    user_logger = setup_user_logger(callback.message.chat.id)
    user_logger.info(f"{callback.from_user.first_name} Вернулся в меню Марки авто")
    await show_brands(callback, bot)
    await callback.answer()


# Обработчик команды О Компании
@callback_router.callback_query(F.data == "about")
async def about(callback: CallbackQuery):
    about_file = Path("setting/ABOUT.log")
    about_file_text = about_file.read_text(encoding='utf-8')
    user_logger = setup_user_logger(callback.message.chat.id)
    user_logger.info(f"{callback.from_user.first_name} Прочитал информацию О компании")
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="НАЗАД", callback_data="back_to_menu")
    )
    await callback.message.edit_text(
        text=about_file_text,
        reply_markup=builder.as_markup(),
        parse_mode=ParseMode.HTML

    )
    await callback.answer()
    await callback.message.answer_video(VIDEO_about_company)


# Обработчик команды Авто с Пробегом
@callback_router.callback_query(F.data == "used_car")
async def get_info_used_car(callback: CallbackQuery, state: FSMContext):
    user_logger = setup_user_logger(callback.message.chat.id)
    user_logger.info(f"{callback.from_user.first_name} Выбрал Авто с Пробегом")
    await state.set_state(PhoneStates.waiting_for_question_about_car)
    await callback.message.edit_text(
        text="Отлично, мы можем подобрать для Вас автомобиль по Вашему запросу!\n\n"
             "Напишите пожалуйста Ваши пожелания по автомобилю. "
             "Например:\n\n Hyundai Elantra не старше 5 лет черного цвета в максимальной комплектации, бюджет до 2 млн.",
        reply_markup=InlineKeyboardBuilder()
        .button(text="Вернуться в меню", callback_data="back_to_menu").as_markup()
    )


# Обработчик команды Партнёрская программа
@callback_router.callback_query(F.data == "partners")
async def partners_menu(callback: CallbackQuery):
    with Session() as session:
        user = session.query(User).filter(User.user_id == callback.from_user.id).first()
        if not user:
            return await callback.answer("Сначала запустите бота командой /start")

        # Получаем статистику по уровням
        level_counts = {
            1: session.query(Referral).filter(Referral.referrer_id == user.user_id, Referral.level == 1).count(),
            2: session.query(Referral).filter(Referral.referrer_id == user.user_id, Referral.level == 2).count(),
            3: session.query(Referral).filter(Referral.referrer_id == user.user_id, Referral.level == 3).count()
        }

        if not user.phone:
            btn = "Подтвердить Номер Телефона ⚠️"
        else:
            btn = "Номер телефона Подтверждён ✅"

    text = (
        "👥 Партнёрская программа\n\n"
        f"💼 Ваш баланс: {user.balance:.2f} руб.\n\n"
        "📊 Ваши Партнёры:\n"
        f"• 1 уровень: {level_counts[1]} чел.\n"
        f"• 2 уровень: {level_counts[2]} чел.\n"
        f"• 3 уровень: {level_counts[3]} чел.\n\n\n"

        f"🔗 Ваша реферальная ссылка:\n t.me/{YOUR_BOT_USERNAME}?start={callback.from_user.id}\n\n"
        f"Приглашай друзей по своей ссылке и получай бонусы с их покупок! бонусы от 500 до 50 000 рублей\n\n"
        f"Нажми /my_qr_code для получения QR-кода своей реферальной ссылки.\n\n"
        f"Для начисления Бонусов необходимо подтвердить номер телефона по кнопке ниже ⬇️"
    )

    await callback.message.edit_text(text=text,
                                     reply_markup=InlineKeyboardBuilder()
                                     .button(text=f"{btn}", callback_data="add_phone_number")
                                     .button(text="Подробнее", callback_data="partners_info")
                                     .button(text="Вернуться в меню", callback_data="back_to_menu").adjust(1).as_markup())


    return None



@callback_router.callback_query(F.data == "add_phone_number")
async def add_phone_number(callback: CallbackQuery, state: FSMContext):
    with Session() as session:
        # Получаем или создаем пользователя
        user = session.query(User).filter(User.user_id == callback.from_user.id).first()

    if user.phone:
        await callback.answer(text=f"Ваш номер телефона {user.phone} уже есть в базе", show_alert=True)
        return
    else:
        builder = ReplyKeyboardBuilder()
        builder.row(
            KeyboardButton(text="📞 Отправить автоматически", request_contact=True),
            KeyboardButton(text="✏ Ввести вручную")
        )
        builder.row(KeyboardButton(text="🚫 Отменить"))

        await callback.message.answer(
            text="Выберите удобный для Вас способ:\n\n"
                 "• Нажмите «📞 Отправить автоматически» для быстрой отправки\n"
                 "• Или «✏ Ввести вручную» если хотите указать номер самостоятельно",
            reply_markup=builder.as_markup(resize_keyboard=True, one_time_keyboard=True)
        )
        await state.set_state(PhoneStates.waiting_for_phone_number)
        await callback.answer()




@callback_router.callback_query(F.data == "partners_info")
async def partners_info_get(callback: CallbackQuery):
    partners_file = Path("setting/partners_info.log")
    about_file_text = partners_file.read_text(encoding='utf-8')
    user_logger = setup_user_logger(callback.message.chat.id)
    user_logger.info(f"{callback.from_user.first_name} Прочитал информацию О Партнёрской программе")
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="НАЗАД", callback_data="back_to_menu")
    )
    await callback.message.edit_text(
        text=about_file_text,
        reply_markup=builder.as_markup(),
        parse_mode=ParseMode.HTML

    )
    await callback.message.answer_video(VIDEO_Partners_2)
    await callback.answer()

# Запрос номера
@callback_router.callback_query(F.data == "call_manager")
async def request_phone(callback: CallbackQuery, state: FSMContext):
    user_logger = setup_user_logger(callback.message.chat.id)
    user_logger.info(f"{callback.from_user.first_name} Выбрал Связаться с менеджером")
    builder = ReplyKeyboardBuilder()
    builder.row(
        KeyboardButton(text="📞 Отправить автоматически", request_contact=True),
        KeyboardButton(text="✏ Ввести вручную")
    )
    builder.row(KeyboardButton(text="🚫 Отменить"))

    await callback.message.answer(
        text="Для связи с менеджером нам нужен ваш номер телефона:\n\n"
        "• Нажмите «📞 Отправить автоматически» для быстрой отправки\n"
        "• Или «✏ Ввести вручную» если хотите указать номер самостоятельно",
        reply_markup=builder.as_markup(resize_keyboard=True, one_time_keyboard=True)
    )
    await state.set_state(PhoneStates.waiting_for_phone)
    await callback.answer()

@callback_router.message(PhoneStates.waiting_for_phone_number, F.text == "✏ Ввести вручную")
async def get_phone_number(message: Message, state: FSMContext):
    user_logger = setup_user_logger(message.from_user.id)
    user_logger.info(f"{message.from_user.first_name} Выбрал Ввести номер телефона вручную для участия в реферальной программе")
    await state.set_state(PhoneStates.waiting_for_phone_number)
    await message.answer(
        "Введите ваш номер телефона в любом формате:\n"
        "Примеры: +79991234567, 89991234567",
        reply_markup=ReplyKeyboardRemove()
    )

@callback_router.message(PhoneStates.waiting_for_phone_number, F.contact)
async def get_contact_phone_ref(message: Message, state: FSMContext):
    user_logger = setup_user_logger(message.from_user.id)
    user_logger.info(f"{message.from_user.first_name} Отправил свои Контактные данные {message.contact.phone_number}")
    phone = message.contact.phone_number
    await state.clear()
    with Session() as session:
        # Получаем или создаем пользователя
        user = session.query(User).filter(User.user_id == message.from_user.id).first()
        user.phone = phone
        session.commit()
    await message.answer(f"Ваш номер телефона {phone} принят!",
                         reply_markup=ReplyKeyboardRemove()
                         )

@callback_router.message(PhoneStates.waiting_for_phone_number)
async def get_phone_number_normalized(message: Message, state: FSMContext):
    user_logger = setup_user_logger(message.from_user.id)
    user_logger.info(f"{message.from_user.first_name} Указал свой номер телефона {message.text}")
    if not validate_phone(message.text):
        await message.answer("❌ Неверный формат номера. Попробуйте ещё раз:")
        return

    normalized = normalize_phone(message.text)
    await state.clear()
    with Session() as session:
        # Получаем или создаем пользователя
        user = session.query(User).filter(User.user_id == message.from_user.id).first()
        user.phone = normalized
        session.commit()
    await message.answer(f"Ваш номер телефона {normalized} принят!")



@callback_router.callback_query(F.data.startswith("delete_group_"))
async def delete_media_group(callback: CallbackQuery, bot: Bot):
    message_ids = list(map(int, callback.data.split('_')[2:]))

    for msg_id in message_ids:
        try:
            await bot.delete_message(
                chat_id=callback.message.chat.id,
                message_id=msg_id
            )
        except:
            pass

    # Удаляем само сообщение с кнопкой
    await callback.message.delete()
    await callback.answer("Медиагруппа удалена")

# Обработчик пустых CallBack
@callback_router.callback_query()
async def show_trims(callback: CallbackQuery, state: FSMContext, bot: Bot):
    try:
        # Получаем курс валют и логируем действие
        rate = get_cbr_currency_rate("CNY") * up_to_CNY
        user_logger = setup_user_logger(callback.message.chat.id)
        user_logger.info(f"{callback.from_user.first_name} выбрал модель авто {callback.data}")

        # Загружаем данные и ищем выбранную модель
        data = load_fresh_data()
        current_brand = None
        selected_model = None

        for brand_item in data:
            if callback.data in data[brand_item]:
                current_brand = brand_item
                selected_model = callback.data
                break

        if not selected_model:
            await callback.answer("Модель не найдена в базе данных")
            return

        # Формируем сообщение с комплектациями
        trims = data[current_brand][selected_model]
        response = [
            f"🚗 Марка: <b>{current_brand}</b>\n"
            f"🔧 Модель: <b>{selected_model}</b>\n\n"
            f"❗ Цена может отличаться. "
            f"Стоимость авто формируется исходя из курса юаня к рублю по курсу ВТБ банка\n\n"
            f"<b>Доступные комплектации:</b>"
        ]

        for i, trim in enumerate(trims, 1):
            price = trim['price'] * rate
            formatted_price = f"{price:,.2f}".replace(',', ' ')
            response.append(
                f"{i}. <b>{trim['trim']}</b>\n"
                f"   🚘 Привод: {trim['drive']}\n"
                f"   ⚙️ Двигатель: {trim['engine']}\n"
                f"   💰 Цена: <b>{formatted_price} RUB</b>"
            )

        # Создаем клавиатуру
        builder = InlineKeyboardBuilder()
        builder.button(
            text=f"← Назад к моделям {current_brand}",
            callback_data=current_brand
        )
        builder.button(
            text="☎️ Связаться с менеджером",
            callback_data="call_manager"
        )
        builder.adjust(1)  # Располагаем кнопки вертикально

        # Редактируем сообщение с комплектациями
        await callback.message.edit_text(
            text="\n\n".join(response),
            reply_markup=builder.as_markup(),
            parse_mode=ParseMode.HTML
        )


        # Получаем данные из состояния
        data = await state.get_data()
        brand = data.get("brand")
        if not brand:
            await callback.answer("Ошибка: марка не определена!")
            return

        # Формируем путь к папке
        folder_path = f"photos/{brand}/{callback.data}/"
        print(f"Пытаемся получить фото из: {folder_path}")

        # Получаем список файлов в папке
        try:
            photo_files = sorted([
                f for f in os.listdir(folder_path)
                if f.lower().endswith(('.png', '.jpg', '.jpeg'))
            ])
        except FileNotFoundError:
            await callback.answer("Фото для этой модели не найдены!")
            return

        if not photo_files:
            await callback.answer("Нет доступных фото для этой модели!")
            return

        # Отправляем медиагруппу (если есть фото)
        if photo_files:
            media_group = []

            # Показываем индикатор "загрузки фото"
            async with ChatActionSender.upload_photo(bot=bot, chat_id=callback.message.chat.id):
                for i, photo_file in enumerate(photo_files[:10]):  # Ограничение Telegram - 10 фото в группе
                    photo_path = os.path.join(folder_path, photo_file)
                    try:
                        # Используем FSInputFile для загрузки локальных файлов
                        photo = FSInputFile(photo_path)

                        # Для первого фото добавляем подпись
                        if i == 0:
                            media_group.append(
                                InputMediaPhoto(
                                    media=photo))
                        else:
                            media_group.append(
                                InputMediaPhoto(media=photo)
                            )
                    except Exception as e:
                        print(f"Ошибка при загрузке фото {photo_file}: {e}")
                        continue

                if media_group:
                    try:

                        sent_messages = await bot.send_media_group(
                            chat_id=callback.message.chat.id,
                            media=media_group
                        )
                        # Сохраняем все message_id группы
                        message_ids = [msg.message_id for msg in sent_messages]

                        # Отправляем кнопку, передавая все ID
                        builder = InlineKeyboardBuilder()
                        builder.button(
                            text="❌ Удалить Фото",
                            callback_data=f"delete_group_{'_'.join(map(str, message_ids))}"
                        )

                        await bot.send_message(
                            chat_id=callback.message.chat.id,
                            text=f"Фото {brand} {callback.data}",
                            reply_markup=builder.as_markup()
                        )
                    except Exception as e:
                        print(f"Ошибка при отправке медиагруппы: {e}")
                        await callback.answer("Не удалось отправить фото")

    except Exception as e:
        print(f"Ошибка в show_trims: {e}")
        await callback.answer("Произошла ошибка при обработке запроса")
    finally:
        await callback.answer()


