from aiogram import Router, Bot, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder

from StateFSM import AdminMenu
from db_refs import Session, Admin, User

admin_menu_router = Router()


@admin_menu_router.message(Command("admin_menu"))
async def admin_menu(message: Message, bot: Bot):
    with Session() as session:
        # Получаем или создаем пользователя
        user = session.query(Admin).filter(Admin.user_id == message.from_user.id).first()

    if not user:
        await message.answer("У Вас нет доступа к меню Администратора!")
        return

    builder = InlineKeyboardBuilder()
    builder.button(text="Сообщение для Всех", callback_data="1")
    builder.button(text="Наградить реферала", callback_data="gift_ref")
    builder.button(text="Кнопка", callback_data="3")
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
            await message.answer("Такой номер не зарегистрирован!")
            return

    with Session() as session:
        referal = session.query(User).filter(User.user_id == user.referrer_id).first()

    builder = InlineKeyboardBuilder()
    builder.button(text="💰 Начислить бонус", callback_data="add_balance")
    builder.button(text="💸 Выдать деньги", callback_data="give_out_bonus")
    builder.button(text="Назад", callback_data="admin_menu")
    builder.adjust(1)
    await message.answer(f"Покупателя с ID: {user.user_id}\n"
                         f"@{user.username or ""}\n"
                         f"{user.full_name or ""}\n"
                         f"+{user.phone}\n"
                         f"Баланс: {user.balance:.2f} руб.\n\n\n"
                         f"Пригласил пользователь с ID: {referal.user_id}\n"
                         f"@{referal.username or ""}\n"
                         f"{referal.full_name or ""}\n"
                         f"Баланс: {referal.balance:.2f} руб.\n\n\n",
                         reply_markup=builder.as_markup())
    await state.update_data(referal = referal.user_id,
                            user = user.user_id)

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
    builder.button(text="Верно", callback_data="right")
    builder.button(text="Удалить", callback_data="delete_message")
    builder.button(text="Назад", callback_data="admin_menu")
    builder.adjust(2)
    await message.answer(f"Вы хотите начислить: {bonus:.2f} руб.\n\n"
                         f"Пользователю: @{referal.username} {referal.full_name or ""}\n"
                         f"ID: {referal.user_id}\n",
                         reply_markup=builder.as_markup())
    await state.update_data(bonus = bonus)


    # args = message.text.split()
    # target_id = int(args[1])
    # amount = float(args[2])
    #
    # with Session() as session:
    #     # Начисляем основному пользователю
    #     target = session.query(User).filter(User.user_id == target_id).first()
    #     if not target:
    #         await message.answer("❌ Пользователь не найден")
    #         return None
    #
    #     target.balance += amount
    #
    #     # Начисляем реферальные бонусы
    #     await process_referral_bonuses(target_id, amount, session)
    #
    #     session.commit()
    #
    #     await message.answer(f"✅ Начислено {amount} руб. пользователю {target_id}")
    #     await bot.send_message(chat_id=target_id,
    #                            text=f"Вам начислено {amount} руб.")