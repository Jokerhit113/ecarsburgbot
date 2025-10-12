import asyncio
import logging
from aiogram import Bot, Dispatcher, types
from aiogram.enums import ParseMode
from aiogram.filters import Command
from aiogram.utils.keyboard import InlineKeyboardBuilder

from admin_menu import admin_menu_router
from callback import callback_router
from command import command_router
from db_refs import User, Referral, create_referral_chain, Session
from feedback import callback_router_feedback
from message_text import message_router
from new_admin_menu import new_admin_menu_router
from save_DB_xlsx import download_price
from settings import BOT_TOKEN_ECARSBURG, welcome_text_start, BOT_TOKEN_JOKERTGBOT
from test_file import test_router

# Настройка логирования
logging.basicConfig(level=logging.INFO)

# Инициализация бота и диспетчера
bot = Bot(token=BOT_TOKEN_JOKERTGBOT)
dp = Dispatcher()



@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    try:
        args = message.text.split()
        referrer_id = int(args[1]) if len(args) > 1 and args[1].isdigit() else None

        with Session() as session:
            # Получаем или создаем пользователя
            user = session.query(User).filter(User.user_id == message.from_user.id).first()

            if not user:
                user = User(
                    user_id=message.from_user.id,
                    username=message.from_user.username,
                    full_name=message.from_user.first_name,
                    referrer_id=referrer_id
                )
                session.add(user)
                session.commit()

            # Всегда пытаемся добавить реферальные связи, если есть referrer_id
            if referrer_id and referrer_id != message.from_user.id:  # Защита от самоприглашения
                # Проверяем, есть ли уже такие связи
                existing = session.query(Referral).filter(
                    Referral.user_id == message.from_user.id,
                    Referral.referrer_id == referrer_id
                ).first()

                if not existing:
                    await create_referral_chain(message.from_user.id, referrer_id, session)

            # Обновляем информацию о пользователе (на случай изменения username)
            user.username = message.from_user.username
            user.full_name = message.from_user.first_name
            session.commit()

    except Exception as e:
        logging.error(f"Error in /start: {e}")

    # Показываем меню (ваш существующий код)
    builder = InlineKeyboardBuilder()
    builder.button(text="📖 О компании E-CarsBurg", callback_data="about")
    builder.button(text="🔍🚘 Подобрать Авто", callback_data="select_car")
    builder.button(text="❔ Частые вопросы", callback_data="faq")
    builder.button(text="📺 Наш канал", url="https://t.me/+QbVjoBw_lJ03ZmJi")
    builder.button(text="💰🤝 Партнёрская программа", callback_data="partners")
    builder.button(text="☎️ Связаться с Менеджером", callback_data="call_manager")
    builder.button(text="📝 Оставить Отзыв", callback_data="feedback")
    builder.adjust(1)

    await message.answer(
        f"{welcome_text_start}",
        reply_markup=builder.as_markup(),
        parse_mode=ParseMode.HTML
    )


async def hourly_task():
    while True:
        # Ваш код, например:
        await download_price()
        await asyncio.sleep(3600)  # 1 час


# Запуск бота
async def main():
    asyncio.create_task(hourly_task())

    dp.include_router(new_admin_menu_router)
    dp.include_router(callback_router_feedback)
    dp.include_router(command_router)
    dp.include_router(callback_router)
    dp.include_router(message_router)
    dp.include_router(test_router)

    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Остановлено пользователем (Ctrl+C)")
