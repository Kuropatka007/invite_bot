import asyncio
import logging
import os
import random
import time

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, CallbackQuery, Message
from aiogram.exceptions import TelegramBadRequest
from aiogram.utils.keyboard import InlineKeyboardBuilder


from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s %(levelname)s %(name)s: %(message)s',
)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.getenv('BOT_TOKEN')
CHAT_ID = os.getenv('CHAT_ID')

if not BOT_TOKEN or not CHAT_ID:
    logger.error('you need be set Bot_token')
    raise SystemExit('Dude you forgat BOT_TOKEN or CHAT_ID')

try:
    CHAT_ID = int(CHAT_ID)
except ValueError:
    logger.info('using a string chat')

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

captcha_state: dict[int, str] = {}
last_start_at: dict[int, float] = {}

EMOJIS = [
    '😀', '🐱', '🚀', '🌟', '🍕', '🎲', '🐶', '🌈', '🎯', '🍓', '🧩', '🔥', '🍀', '🎵', '⚽',
]


def generate_captcha():
    correct_emoji = random.choice(EMOJIS)
    wrong_emojis = random.sample([e for e in EMOJIS if e != correct_emoji], 5)
    options = wrong_emojis + [correct_emoji]
    random.shuffle(options)
    builder = InlineKeyboardBuilder()
    for emoj in options:
        builder.button(text=(emoj), callback_data=f"captcha:{emoj}")

    builder.adjust(3)
    keyboard = builder.as_markup()
    text = f'Выбери правильную эмодзи, чтобы получить ссылку на чат:{correct_emoji}:'
    return text, correct_emoji, keyboard


@dp.message(Command(commands=['start']))
async def cmd_start(message: Message):
    user_id = message.from_user.id
    now = time.monotonic()
    last = last_start_at.get(user_id)
    if last is not None and now - last < 5.0:
        await message.answer('Подожди 5 секунд перед следующей попыткой.')
        return

    last_start_at[user_id] = now
    text, correct_emoji, keyboard = generate_captcha()
    captcha_state[user_id] = correct_emoji

    logger.info('Sent captcha to user %s, correct=%s', user_id, correct_emoji)
    await message.answer(text, reply_markup=keyboard)


@dp.message(Command(commands=['help']))
async def cmd_help(message: Message):
    await message.answer(
        'бот с emoji-капчей.\n'
        'Отправь /start, выбери правильную эмодзи и получи одноразовую ссылку в чат.'
    )


@dp.callback_query(F.data.startswith('captcha:'))
async def handle_captcha(callback: CallbackQuery):
    user_id = callback.from_user.id
    selected = callback.data.split(':', 1)[1]
    correct = captcha_state.get(user_id)

    await callback.answer()

    if correct is None:
        await callback.message.answer('Капча завершена или не найдена. Отправь /start, чтобы начать заново.')
        return

    if selected != correct:
        captcha_state.pop(user_id, None)
        await callback.message.answer('Wrong captcha. Try again /start')
        logger.info('User %s failed captcha, selected=%s correct=%s', user_id, selected, correct)
        return

    captcha_state.pop(user_id, None)
    logger.info('User %s passed captcha, creating invite link', user_id)

    try:
        invite_link = await bot.create_chat_invite_link(
            chat_id=CHAT_ID,
            expire_date=int(time.time()) + 30,
            member_limit=1,
        )
    except TelegramBadRequest as exc:
        logger.error('Failed to create invite link: %s', exc)
        await callback.message.answer('Не удалось создать ссылку. Попробуй позже.')
        return

    await callback.message.answer(
        'Your link is valid for 30 seconds\n'
        f'{invite_link.invite_link}'
    )


async def main():
    try:
        logger.info('Bot starting')
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


if __name__ == '__main__':
    asyncio.run(main())
