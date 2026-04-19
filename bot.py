import os
import random
import asyncio

from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import Message
from aiogram.exceptions import TelegramBadRequest

BOT_TOKEN = os.getenv('BOT_TOKEN', 'YOUR_TELEGRAM_BOT_TOKEN')
CHAT_LINK = os.getenv('CHAT_LINK', 'https://t.me/your_chat_link')

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

pending_captcha: dict[int, int] = {}


def make_captcha() -> tuple[str, int]:
    a = random.randint(1, 9)
    b = random.randint(1, 9)
    return f"Сколько будет {a} + {b}?", a + b


@dp.message(Command(commands=['start']))
async def cmd_start(message: Message) -> None:
    question, answer = make_captcha()
    pending_captcha[message.from_user.id] = answer
    await message.answer(
        "Привет! Прежде чем дать ссылку на чат, нужно пройти капчу.\n"
        f"{question}"
    )


@dp.message(Command(commands=['help']))
async def cmd_help(message: Message) -> None:
    await message.answer(
        "Я бот-посредник: сначала отправляю капчу, потом даю ссылку на чат.\n"
        "Напиши /start, чтобы начать."
    )


@dp.message()
async def handle_captcha_answer(message: Message) -> None:
    user_id = message.from_user.id
    if user_id not in pending_captcha:
        await message.answer(
            "Чтобы получить ссылку, отправь /start и пройди капчу."
        )
        return

    try:
        answer = int(message.text.strip())
    except ValueError:
        await message.answer("Пожалуйста, отправь число, чтобы пройти капчу.")
        return

    correct = pending_captcha[user_id]
    if answer == correct:
        pending_captcha.pop(user_id, None)
        try:
            await message.answer(
                "Капча пройдена! Вот ссылка на чат:\n"
                f"{CHAT_LINK}"
            )
        except TelegramBadRequest:
            await message.answer("Не удалось отправить ссылку. Попробуй позже.")
    else:
        await message.answer("Неверно. Попробуй ещё раз.")


async def main() -> None:
    try:
        print('Bot started...')
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


if __name__ == '__main__':
    asyncio.run(main())
