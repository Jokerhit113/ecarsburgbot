import io
import logging
import qrcode
from aiogram import Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, BufferedInputFile
from aiogram import Bot
from aiogram.utils.keyboard import InlineKeyboardBuilder
from StateFSM import PhoneStates
from db_refs import Session, Referral, User, process_referral_bonuses
from logging_usrs import setup_user_logger
from settings import ADMIN_ID

command_router = Router()


@command_router.message(Command("my_qr_code"))
async def get_qr_code(message: Message, bot: Bot):
    try:
        # Получаем информацию о боте
        bot_info = await bot.get_me()
        url = f"https://t.me/{bot_info.username}?start={message.from_user.id}"

        # Создаем QR-код
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=50,
            border=2,
        )
        qr.add_data(url)
        qr.make(fit=True)

        # Генерируем изображение
        img = qr.make_image(fill_color="black", back_color="white")

        # Конвертируем в bytes
        img_bytes = io.BytesIO()
        img.save(img_bytes, format='PNG')
        img_bytes.seek(0)

        # Создаем BufferedInputFile
        photo = BufferedInputFile(img_bytes.getvalue(), filename="qrcode.png")

        # Отправляем фото
        await message.answer_photo(
            photo=photo,
            caption=f"🔗 Ваш реферальный QR-код\n\n"
                    f"Делитесь этим кодом с друзьями!\n"
                    f"Ссылка: {url}"
        )

    except Exception as e:
        logging.error(f"Ошибка при генерации QR-кода: {e}")
        await message.answer("❌ Не удалось сгенерировать QR-код. Попробуйте позже.")




# _______________Обработка запроса АВТО С ПРОБЕГОМ______________________
@command_router.message(PhoneStates.waiting_for_phone_used_car, Command("used_cars"))
async def get_info_used_car(message: Message, state: FSMContext, bot: Bot):
    user_logger = setup_user_logger(message.chat.id)
    user_logger.info(f"{message.from_user.first_name} Выбрал Авто с Пробегом")
    await state.set_state(PhoneStates.waiting_for_question_about_car)
    await bot.send_message(chat_id=message.chat.id,
        text="Давай попробуем ещё раз, мы можем подобрать для Вас автомобиль по Вашему запросу!\n\n"
             "Напишите пожалуйста Ваши пожелания по автомобилю. "
             "Например:\n\n Hyundai Elantra не старше 5 лет черного цвета в максимальной комплектации, бюджет до 2 млн.",
        reply_markup=InlineKeyboardBuilder()
        .button(text="Вернуться в меню", callback_data="back_to_menu").as_markup()
    )
