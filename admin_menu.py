from aiogram import Router, Bot, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder

from StateFSM import AdminMenu
from db_refs import Session, Admin, User, process_referral_bonuses
from settings import MODERATION_CHANEL

admin_menu_router = Router()


@admin_menu_router.message(Command("admin_menu"))
async def admin_menu(message: Message):
    with Session() as session:
        # Получаем или создаем пользователя
        user = session.query(Admin).filter(Admin.user_id == message.from_user.id).first()

    if not user:
        await message.answer("У Вас нет доступа к меню Администратора!")
        return

    builder = InlineKeyboardBuilder()
    builder.button(text="Сообщение для Всех", callback_data="1")
    builder.button(text="🔍 Найти Покупателя 💰", callback_data="gift_ref")
    builder.button(text="🔍 Найти Пользователя 😎", callback_data="find_user")
    builder.adjust(1)

    await message.answer("МЕНЮ АДМИНИСТРАТОРА:", reply_markup=builder.as_markup())


@admin_menu_router.callback_query(F.data == "gift_ref")
async def gift_ref(callback: CallbackQuery, state: FSMContext):
    await callback.message.answer("Напишите номер телефона ПОКУПАТЕЛЯ АВТОМОБИЛЯ:\n\n"
                                  "В формате: 79018576365")
    await callback.answer()
    await state.set_state(AdminMenu.waiting_for_phone_number)

@admin_menu_router.message(AdminMenu.waiting_for_phone_number)
async def waiting_for_phone_number(message: Message, state: FSMContext):
    with Session() as session:
        user = session.query(User).filter(User.phone == message.text).first()

        if not user:
            await message.answer("Такой номер Покупателя не зарегистрирован!")
            return

    with Session() as session:
        referal = session.query(User).filter(User.user_id == user.referrer_id).first()
        if not referal:
            text = "⚠️ Покупатель подключился к Боту без реферальной ссылки"
        else:
            text = (
                f"Пригласил пользователь с ID: {referal.user_id}\n"
                f"@{referal.username or ""}\n"
                f"{referal.full_name or ""}\n"
                f"Баланс: {referal.balance:.2f} руб.\n\n\n"
            )
            await state.update_data(referal = referal.user_id)

    try:
        builder = InlineKeyboardBuilder()
        builder.button(text="💰 Начислить бонус рефералу", callback_data="add_balance")
        builder.button(text="Назад", callback_data="admin_menu")
        builder.adjust(1)
        await message.answer(f"Покупателя с ID: {user.user_id}\n"
                             f"@{user.username or ""}\n"
                             f"{user.full_name or ""}\n"
                             f"+{user.phone}\n"
                             f"Баланс: {user.balance:.2f} руб.\n\n\n"
                             f"{text}",
                             reply_markup=builder.as_markup())
        await state.update_data(user = user.user_id)
    except ValueError:
        await message.answer("Такой номер Покупателя не зарегистрирован!")

@admin_menu_router.callback_query(F.data == "add_balance")
async def add_balance(callback: CallbackQuery, state: FSMContext):
    await callback.message.answer("Напишите сумму вознаграждения:")
    await callback.message.delete_reply_markup()
    await state.set_state(AdminMenu.waiting_for_money_count)

@admin_menu_router.message(AdminMenu.waiting_for_money_count)
async def waiting_for_money_count(message: Message, state: FSMContext):
    try:
        bonus = int(message.text)
    except ValueError:
        await message.answer("Нужно указать только целое число")
        return

    data = await state.get_data()
    referal = data["referal"]

    with Session() as session:
        referal = session.query(User).filter(User.user_id == referal).first()

    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Верно", callback_data="right")
    builder.button(text="❌ Удалить", callback_data="delete_message")
    builder.button(text="⬅️ Назад", callback_data="admin_menu")
    builder.adjust(2)
    await message.answer(f"Вы хотите начислить: {bonus:.2f} руб.\n\n"
                         f"Пользователю: @{referal.username} {referal.full_name or ""}\n"
                         f"ID: {referal.user_id}\n",
                         reply_markup=builder.as_markup())
    await state.update_data(bonus = bonus)


@admin_menu_router.callback_query(F.data == "right")
async def right(callback: CallbackQuery, state: FSMContext, bot: Bot):
    data = await state.get_data()
    referal = data["referal"]
    bonus = data["bonus"]
    with Session() as session:
        target = session.query(User).filter(User.user_id == referal).first()

        target.balance += bonus
        await process_referral_bonuses(referal, bonus, session, bot)

        session.commit()

        await callback.message.answer(f"✅ Начислено {bonus:.2f} руб. пользователю {target.full_name or ""} @{target.username or ""}")
        await bot.send_message(chat_id=referal,
                               text=f"🎉🎉🎉 Поздравляем 🎉🎉🎉\n\n"
                                    f"Приглашенный Вами пользователь, купил Автомобиль в нашей компании!\n"
                                    f"И за это от команды 🏎 E-CarsBurg мы Благодарим Вас!🤝\n\n"
                                    f"💰 Вам начислено {bonus:.2f} руб. 💰\n"
                                    f"Текущий баланс: {target.balance:.2f}\n\n"
                                    f"❕ Вы можете посмотреть Ваш текущий бонусный баланс нажав кнопку 💰🤝 Партнёрская программа в ГЛАВНОМ МЕНЮ /start\n\n"
                                    f"❕ Вы можете получить Ваш бонус наличными или на карту, для получения бонуса обратитесь к:\n\n"
                                    f"@makinichalet - Степан")
        await callback.message.edit_text(text=f"{callback.message.text}\n\n"
                                              f"✅ Начислено {bonus:.2f} руб.\n"
                                              f"Начислил Администратор: {callback.from_user.first_name} {callback.from_user.last_name}")
        await callback.message.copy_to(chat_id=MODERATION_CHANEL)
        await state.clear()
        await callback.answer(f"✅ Начислено {bonus:.2f} руб.", show_alert=True)


@admin_menu_router.callback_query(F.data == "admin_menu")
async def admin_menu(callback: CallbackQuery, state: FSMContext, bot: Bot):
    builder = InlineKeyboardBuilder()
    builder.button(text="Сообщение для Всех", callback_data="1")
    builder.button(text="🔍 Найти Покупателя 💰", callback_data="gift_ref")
    builder.button(text="🔍 Найти Пользователя 😎", callback_data="find_user")
    builder.adjust(1)
    await callback.message.edit_text(text="МЕНЮ АДМИНИСТРАТОРА:", reply_markup=builder.as_markup())
    await state.clear()

@admin_menu_router.callback_query(F.data == "find_user")
async def find_user(callback: CallbackQuery):
    builder = InlineKeyboardBuilder()
    builder.button(text="📞 По номеру телефона", callback_data="find_user_phone_number")
    builder.button(text="🆔 По Telegram ID", callback_data="find_user_telegram_id")
    builder.button(text="⬅️ Назад", callback_data="admin_menu")
    builder.adjust(1)

    await callback.message.edit_reply_markup(reply_markup=builder.as_markup())

@admin_menu_router.callback_query(F.data == "find_user_phone_number")
async def find_user_phone_number(callback: CallbackQuery, state: FSMContext):
    await callback.message.answer("Напишите номер телефона Пользователя:\n\n"
                                  "В формате: 79018576365")
    await callback.answer()
    await state.set_state(AdminMenu.waiting_for_find_user_phone_number)


@admin_menu_router.message(AdminMenu.waiting_for_find_user_phone_number)
async def waiting_for_find_user_phone_number(message: Message, state: FSMContext):
    with Session() as session:
        user = session.query(User).filter(User.phone == message.text).first()

        if not user:
            await message.answer("Такой номер Пользователя не зарегистрирован!")
            return

    try:
        builder = InlineKeyboardBuilder()
        builder.button(text="📥 Начислить бонус 💰", callback_data="add_balance_user")
        builder.button(text="📤 Выдать деньги 💰", callback_data="gift_bonus_user")
        builder.button(text="Назад", callback_data="admin_menu")
        builder.adjust(1)
        await message.answer(f"Пользователь с ID: {user.user_id}\n"
                             f"@{user.username or ""}\n"
                             f"{user.full_name or ""}\n"
                             f"+{user.phone}\n"
                             f"Баланс: {user.balance:.2f} руб.\n\n\n",
                             reply_markup=builder.as_markup())
        await state.update_data(user = user.user_id)
    except ValueError:
        await message.answer("Такой номер Покупателя не зарегистрирован!")

@admin_menu_router.callback_query(F.data == "add_balance_user")
async def add_balance_user(callback: CallbackQuery, state: FSMContext):
    await callback.message.answer("Напишите сумму которую хотите добавить:")
    await callback.message.delete_reply_markup()
    await state.set_state(AdminMenu.waiting_for_add_balance_user)

@admin_menu_router.message(AdminMenu.waiting_for_add_balance_user)
async def waiting_for_add_balance_user(message: Message, state: FSMContext):
    try:
        bonus = int(message.text)
    except ValueError:
        await message.answer("Нужно указать только целое число")
        return

    data = await state.get_data()
    user = data["user"]

    with Session() as session:
        user = session.query(User).filter(User.user_id == user).first()

    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Верно", callback_data="right_1")
    builder.button(text="❌ Удалить", callback_data="delete_message")
    builder.button(text="⬅️ Назад", callback_data="admin_menu")
    builder.adjust(2)
    await message.answer(f"Вы хотите начислить: {bonus:.2f} руб.\n\n"
                         f"Пользователю: @{user.username} {user.full_name or ""}\n"
                         f"ID: {user.user_id}\n",
                         reply_markup=builder.as_markup())
    await state.update_data(bonus = bonus)

@admin_menu_router.callback_query(F.data == "right_1")
async def right_1(callback: CallbackQuery, state: FSMContext, bot: Bot):
    data = await state.get_data()
    user = data["user"]
    bonus = data["bonus"]
    with Session() as session:
        target = session.query(User).filter(User.user_id == user).first()

        target.balance += bonus

        session.commit()

        await callback.message.answer(
            f"✅ Начислено {bonus:.2f} руб. пользователю {target.full_name or ""} @{target.username or ""}")
        await bot.send_message(chat_id=user,
                               text=f"🎉🎉🎉 Поздравляем 🎉🎉🎉\n\n"
                                    f"Команда 🏎 E-CarsBurg решила Вас отблагодарить! 🤝\n\n"
                                    f"💰 Вам начислено {bonus:.2f} руб. 💰\n"
                                    f"Текущий баланс: {target.balance:.2f}\n\n"
                                    f"❕ Вы можете посмотреть Ваш текущий бонусный баланс нажав кнопку 💰🤝 Партнёрская программа в ГЛАВНОМ МЕНЮ /start\n\n"
                                    f"❕ Вы можете получить Ваш бонус наличными или на карту, для получения бонуса обратитесь к:\n\n"
                                    f"@makinichalet - Степан")
        await callback.message.edit_text(text=f"{callback.message.text}\n\n"
                                              f"✅ Начислено {bonus:.2f} руб.\n"
                                              f"Начислил Администратор: {callback.from_user.first_name} {callback.from_user.last_name}")
        await callback.message.copy_to(chat_id=MODERATION_CHANEL)
        await state.clear()
        await callback.answer(f"✅ Начислено {bonus:.2f} руб.", show_alert=True)


@admin_menu_router.callback_query(F.data == "find_user_telegram_id")
async def find_user_telegram_id(callback: CallbackQuery, state: FSMContext):
    await callback.message.answer("Напишите Telegram ID пользователя\n\n"
                                  "В формате: 1265203464")
    await callback.answer()
    await state.set_state(AdminMenu.waiting_for_find_user_telegram_id)

@admin_menu_router.message(AdminMenu.waiting_for_find_user_telegram_id)
async def waiting_for_find_user_telegram_id(message: Message, state: FSMContext):
    with Session() as session:
        user = session.query(User).filter(User.user_id == message.text).first()

        if not user:
            await message.answer("Такой номер Пользователя не зарегистрирован!")
            return

    try:
        builder = InlineKeyboardBuilder()
        builder.button(text="💰 Начислить бонус", callback_data="add_balance_user")
        builder.button(text="💰 Выдать бонус", callback_data="gift_bonus_user")
        builder.button(text="Назад", callback_data="admin_menu")
        builder.adjust(1)
        await message.answer(f"Пользователь с ID: {user.user_id}\n"
                             f"@{user.username or ""}\n"
                             f"{user.full_name or ""}\n"
                             f"+{user.phone or ""}\n"
                             f"Баланс: {user.balance:.2f} руб.\n\n\n",
                             reply_markup=builder.as_markup())
        await state.update_data(user = user.user_id)
    except ValueError:
        await message.answer("Такой номер Покупателя не зарегистрирован!")


@admin_menu_router.callback_query(F.data == "gift_bonus_user")
async def gift_bonus_user(callback: CallbackQuery, state: FSMContext):
    await callback.message.answer("Напишите сумму которую Вы выдали или отправили Пользователю:")
    await callback.message.delete_reply_markup()
    await state.set_state(AdminMenu.waiting_for_gift_bonus_user)

@admin_menu_router.message(AdminMenu.waiting_for_gift_bonus_user)
async def waiting_for_gift_bonus_user(message: Message, state: FSMContext):
    try:
        gift_bonus = int(message.text)
    except ValueError:
        await message.answer("Нужно указать только целое число")
        return

    data = await state.get_data()
    user = data["user"]

    with Session() as session:
        user = session.query(User).filter(User.user_id == user).first()

    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Верно", callback_data="right_2")
    builder.button(text="❌ Удалить", callback_data="delete_message")
    builder.button(text="⬅️ Назад", callback_data="admin_menu")
    builder.adjust(2)
    await message.answer(f"Вы хотите Выдать или Перевести: {gift_bonus:.2f} руб.\n\n"
                         f"Пользователю: @{user.username} {user.full_name or ""}\n"
                         f"ID: {user.user_id}\n",
                         reply_markup=builder.as_markup())
    await state.update_data(gift_bonus = gift_bonus)

@admin_menu_router.callback_query(F.data == "right_2")
async def right_2(callback: CallbackQuery, state: FSMContext, bot: Bot):
    data = await state.get_data()
    user = data["user"]
    gift_bonus = data["gift_bonus"]
    with Session() as session:
        target = session.query(User).filter(User.user_id == user).first()

        target.balance -= gift_bonus

        session.commit()

        await callback.message.answer(
            f"✅ Выдано или Переведено {gift_bonus:.2f} руб. пользователю {target.full_name or ""} @{target.username or ""}")
        await bot.send_message(chat_id=user,
                               text=f"Команда 🏎 E-CarsBurg Благодарит Вас 🤝 и надеется на дальнейшее взаимовыгодное сотрудничество!\n\n"
                                    f"💰 Вам Выдано {gift_bonus:.2f} руб. 💰\n"
                                    f"Текущий баланс: {target.balance:.2f}\n\n"
                                    f"❕ Вы можете посмотреть Ваш текущий бонусный баланс нажав кнопку 💰🤝 Партнёрская программа в ГЛАВНОМ МЕНЮ /start\n\n"
                                    f"❕ Продолжайте делиться своей реферальной ссылкой или QR-кодом с друзьями и знакомыми и зарабатывайте.💰💰💰")
        await callback.message.edit_text(text=f"{callback.message.text}\n\n"
                                              f"✅ Выдано или Переведено {gift_bonus:.2f} руб.\n"
                                              f"Выплатил Администратор: {callback.from_user.first_name} {callback.from_user.last_name}")
        await callback.message.copy_to(chat_id=MODERATION_CHANEL)
        await state.clear()
        await callback.answer(f"✅ Выдано {gift_bonus:.2f} руб.", show_alert=True)