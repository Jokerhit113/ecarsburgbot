from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from StateFSM import FeedBackStates

callback_router_feedback = Router()


@callback_router_feedback.callback_query(F.data == "feedback")
async def feedback_callback(callback: CallbackQuery, state: FSMContext):
    await callback.answer("Отправьте 1 фото или видео и напишите Ваш отзыв", show_alert=True)
    await state.set_state(FeedBackStates.waiting_for_feedback)
    await callback.message.answer("Вы можете отправить одно фото или видео либо просто написать отзыв текстом (1 сообщением)")


@callback_router_feedback.message(FeedBackStates.waiting_for_feedback)
async def feedback_message(message: Message, state: FSMContext):
    builder = InlineKeyboardBuilder()
    builder.button(text="Отправить Отзыв", callback_data="send_feedback")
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
    print(photo, video)
    builder = InlineKeyboardBuilder()
    builder.button(text="Отправить Отзыв", callback_data="send_feedback")
    builder.button(text="Удалить", callback_data="delete_message")
    builder.adjust(1)


    if photo:
        await message.answer_photo(
            photo=photo,
            caption=f"Отзыв от {message.from_user.first_name or ""} {message.from_user.last_name or ""}\n\n"
                    f"{message.caption}",
            reply_markup=builder.as_markup()
        )
    elif video:
        await message.answer_video(
            video=video,
            caption=f"Отзыв от {message.from_user.first_name or ""} {message.from_user.last_name or ""}\n\n"
                    f"{message.caption}",
            reply_markup=builder.as_markup()
        )
    else:
        await message.answer("Напишите отзыв текстом для прикрепления его к вашему фото/видео")