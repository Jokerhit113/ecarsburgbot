from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from StateFSM import FeedBackStates
from settings import MODERATION_CHANEL, CHANEL_ECARSBURG

callback_router_feedback = Router()


@callback_router_feedback.callback_query(F.data == "feedback")
async def feedback_callback(callback: CallbackQuery, state: FSMContext):
    await callback.answer("Отправьте 1 фото или видео и напишите Ваш отзыв", show_alert=True)
    await state.set_state(FeedBackStates.waiting_for_feedback)
    await callback.message.answer("Вы можете отправить одно фото или видео либо просто написать отзыв текстом (1 сообщением)")


@callback_router_feedback.message(FeedBackStates.waiting_for_feedback)
async def feedback_message(message: Message, state: FSMContext):
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Отправить Отзыв", callback_data="send_feedback")
    if message.photo:
        if message.caption:
            await message.answer_photo(
                photo=message.photo[-1].file_id,
                caption=f"Отзыв от {message.from_user.first_name or ""} {message.from_user.last_name or ""}\n\n"
                        f"{message.caption}",
                reply_markup=builder.as_markup()
            )
        else:
            await state.update_data(photo=message.photo[-1].file_id)
            await message.answer("Напишите Ваш отзыв текстом:")
            await state.set_state(FeedBackStates.waiting_for_feedback_text)


    elif message.video:
        if message.caption:
            await message.answer_video(
                video=message.video.file_id,
                caption=f"Отзыв от {message.from_user.first_name or ""} {message.from_user.last_name or ""}\n\n"
                        f"{message.caption}",
                reply_markup=builder.as_markup()
            )
            await state.set_state(FeedBackStates.waiting_for_feedback_text)
        else:
            await state.update_data(video=message.video.file_id)
            await message.answer_video(
                video=message.video.file_id,
                reply_markup=builder.as_markup()
            )
            await message.answer("Напишите Ваш отзыв текстом либо нажмите кнопку ОТПРАВИТЬ ВИДЕО для отправки без комментария")
            await state.set_state(FeedBackStates.waiting_for_feedback_text)


    elif message.text:
        await message.answer(text=f"Отзыв от {message.from_user.first_name or ""} {message.from_user.last_name or ""}\n\n"
                                  f"{message.text}",
                             reply_markup=builder.as_markup())
    else:
        await message.answer("Нужно отправить либо фото, либо видео, либо написать текст:")

@callback_router_feedback.message(FeedBackStates.waiting_for_feedback_text)
async def feedback_text(message: Message, state: FSMContext):
    data = await state.get_data()
    photo = data.get("photo")
    video = data.get("video")

    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Отправить Отзыв", callback_data="send_feedback")
    builder.button(text="❌ Удалить", callback_data="delete_message")
    builder.adjust(1)


    if photo:
        await message.answer_photo(
            photo=photo,
            caption=f"Отзыв от {message.from_user.first_name or ""} {message.from_user.last_name or ""}\n\n"
                    f"{message.text}",
            reply_markup=builder.as_markup()
        )
    elif video:
        await message.answer_video(
            video=video,
            caption=f"Отзыв от {message.from_user.first_name or ""} {message.from_user.last_name or ""}\n\n"
                    f"{message.text}",
            reply_markup=builder.as_markup()
        )
    else:
        await message.answer("Напишите отзыв текстом для прикрепления его к вашему фото/видео")


@callback_router_feedback.callback_query(F.data == "send_feedback")
async def send_feedback(callback: CallbackQuery, state: FSMContext):
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Опубликовать Отзыв", callback_data="send_feedback_chanel")
    builder.button(text="✔️ Прочитано", callback_data="delete_markup")
    builder.adjust(1)
    await callback.message.copy_to(
        chat_id=MODERATION_CHANEL,
        reply_markup=builder.as_markup()
    )
    await callback.message.delete_reply_markup()
    await callback.message.answer("Благодарим! Ваш отзыв отправлен на модерацию.")
    await state.clear()

@callback_router_feedback.callback_query(F.data == "delete_message")
async def delete_message(callback: CallbackQuery):
    await callback.message.delete()

@callback_router_feedback.callback_query(F.data == "delete_markup")
async def delete_markup(callback: CallbackQuery):
    await callback.message.delete_reply_markup()
    await callback.message.reply(
        text=f"Отзыв Прочитан\n\n"
             f"Прочитал: {callback.from_user.first_name or ''} {callback.from_user.last_name or ''}"
    )


@callback_router_feedback.callback_query(F.data == "send_feedback_chanel")
async def send_feedback_chanel(callback: CallbackQuery):
    await callback.message.copy_to(
        chat_id=CHANEL_ECARSBURG
    )
    await callback.message.delete_reply_markup()
    await callback.message.reply(
        text=f"Отзыв опубликован в канал!\n\n"
             f"Опубликовал: {callback.from_user.first_name or ''} {callback.from_user.last_name or ''}"
    )