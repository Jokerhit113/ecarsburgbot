from aiogram import Router
from aiogram.types import Message

test_router = Router()

@test_router.message()
async def get_id_video(message: Message):
    await message.answer(text=f"{message.video.file_id}")