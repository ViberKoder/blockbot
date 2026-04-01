"""
Telegram bot: April 1 "BLOCKED" prank — inline mode + onboarding flow.
Run: python bot.py
Env: BOT_TOKEN. Optional: BOT_USERNAME (without @); if omitted, taken from Telegram.
CHANNEL_USERNAME (optional, default blocked_community).
"""

from __future__ import annotations

import asyncio
import logging
import os
import uuid
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread

from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    InlineQuery,
    InlineQueryResultArticle,
    InputTextMessageContent,
    Message,
)

logging.basicConfig(level=logging.INFO)
log = logging.getLogger(__name__)

BOT_TOKEN = os.environ["BOT_TOKEN"]
CHANNEL_USERNAME = os.environ.get("CHANNEL_USERNAME", "blocked_community").lstrip("@")
CHANNEL_URL = f"https://t.me/{CHANNEL_USERNAME}"

# Custom emoji in message bodies (HTML).
CE_CROSS = '<tg-emoji emoji-id="5465665476971471368">❌</tg-emoji>'
CE_DOG = '<tg-emoji emoji-id="5364052602357044385">🐶</tg-emoji>'
# Button icons (Telegram: icon before label; needs Premium bot owner or Fragment rules).
CE_BTN_STRONG = "5471883477219549006"
CE_BTN_PRAY = "5472189549473963781"

BLOCKED_INLINE_TEXT = (
    f"{CE_CROSS}You ARE BLOCKED{CE_CROSS}\n\n"
    "As of today, you are blocked, for some reason. But you can unblock!"
)

INTRO_TEXT = (
    f"You have been blocked.{CE_CROSS}\n\n"
    "For ignoring the Digital Resistance movement. You have almost lost your "
    "digital freedom online. But you can still fix everything if you complete "
    f"our assignment.{CE_DOG}\n\n"
    "Are you ready?"
)

FINAL_TEXT = (
    "Today, April 1st, is April Fool's Day, the day of laughter. We're far from "
    "laughing. On this day, there is an attempt on Internet freedom again. "
    f"And we must defend it more than ever.{CE_DOG}"
)


class Flow(StatesGroup):
    intro = State()
    pressing = State()
    subscribe = State()
    quiz = State()
    share = State()
    done = State()


def kb_intro() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="IM READY",
                    callback_data="ready",
                    icon_custom_emoji_id=CE_BTN_STRONG,
                )
            ]
        ]
    )


def kb_press() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="Press", callback_data="press")]]
    )


def kb_subscribe() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="BLOCKED Community",
                    url=CHANNEL_URL,
                )
            ],
            [
                InlineKeyboardButton(
                    text="I subscribed ✅",
                    callback_data="check_sub",
                )
            ],
        ]
    )


def kb_quiz() -> InlineKeyboardMarkup:
    opts = [
        ("McDonald's Mascot", "q:wrong1"),
        ("Something from Epstein's files", "q:wrong2"),
        ("Symbol of Digital Resistance", "q:right"),
        ("KFC Mascot", "q:wrong3"),
    ]
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text=t, callback_data=c)] for t, c in opts]
    )


def kb_share() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="Send BLOCKED via inline",
                    switch_inline_query="blocked",
                )
            ],
            [
                InlineKeyboardButton(
                    text="Done — I pranked someone",
                    callback_data="share_done",
                )
            ],
        ]
    )


async def send_intro(message: Message, state: FSMContext) -> None:
    await state.set_state(Flow.intro)
    await message.answer(INTRO_TEXT, reply_markup=kb_intro())


def start_health_server() -> None:
    port = int(os.environ.get("PORT", "8080"))

    class _H(BaseHTTPRequestHandler):
        def log_message(self, *_args) -> None:
            pass

        def do_GET(self) -> None:
            self.send_response(200)
            self.send_header("Content-Type", "text/plain")
            self.end_headers()
            self.wfile.write(b"ok")

    httpd = HTTPServer(("0.0.0.0", port), _H)
    Thread(target=httpd.serve_forever, daemon=True).start()
    log.info("Health on 0.0.0.0:%s", port)


async def main() -> None:
    if os.environ.get("PORT"):
        start_health_server()

    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    env_username = os.getenv("BOT_USERNAME", "").strip().lstrip("@")
    me = await bot.get_me()
    bot_username = env_username or (me.username or "")
    if not bot_username:
        raise RuntimeError("Could not resolve bot username (set BOT_USERNAME or fix token)")

    dp = Dispatcher(storage=MemoryStorage())

    @dp.inline_query()
    async def inline_any(iq: InlineQuery) -> None:
        url = f"https://t.me/{bot_username}?start=unblock"
        article = InlineQueryResultArticle(
            id=str(uuid.uuid4()),
            title="You are BLOCKED",
            description="Prank a friend",
            input_message_content=InputTextMessageContent(
                message_text=BLOCKED_INLINE_TEXT,
                parse_mode=ParseMode.HTML,
            ),
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[
                    [
                        InlineKeyboardButton(
                            text="UNBLOCK ME",
                            url=url,
                            icon_custom_emoji_id=CE_BTN_PRAY,
                        )
                    ]
                ]
            ),
        )
        await iq.answer([article], cache_time=0, is_personal=True)

    @dp.message(CommandStart())
    async def cmd_start(message: Message, state: FSMContext, command: CommandStart) -> None:
        await state.clear()
        await send_intro(message, state)

    @dp.callback_query(F.data == "ready", Flow.intro)
    async def on_ready(cb: CallbackQuery, state: FSMContext) -> None:
        await state.set_state(Flow.pressing)
        await state.update_data(press_count=0)
        await cb.message.edit_text(
            "Press this button 5 times",
            reply_markup=kb_press(),
        )
        await cb.answer()

    @dp.callback_query(F.data == "press", Flow.pressing)
    async def on_press(cb: CallbackQuery, state: FSMContext) -> None:
        data = await state.get_data()
        n = int(data.get("press_count", 0)) + 1
        await state.update_data(press_count=n)
        if n >= 5:
            await state.set_state(Flow.subscribe)
            await cb.message.edit_text(
                "Great, the first stage is over. Now subscribe to the BLOCKED Community",
                reply_markup=kb_subscribe(),
            )
        else:
            await cb.message.edit_text(
                f"Press this button 5 times ({n}/5)",
                reply_markup=kb_press(),
            )
        await cb.answer()

    async def _is_subscribed(user_id: int) -> bool:
        try:
            m = await bot.get_chat_member(f"@{CHANNEL_USERNAME}", user_id)
            return m.status in ("creator", "administrator", "member", "restricted")
        except Exception as e:
            log.warning("get_chat_member: %s", e)
            return False

    @dp.callback_query(F.data == "check_sub", Flow.subscribe)
    async def on_check_sub(cb: CallbackQuery, state: FSMContext) -> None:
        if not await _is_subscribed(cb.from_user.id):
            await cb.answer(
                "Subscribe to the channel first, then tap again.",
                show_alert=True,
            )
            return
        await state.set_state(Flow.quiz)
        await cb.message.edit_text(
            "Who is the Resistance Dog?",
            reply_markup=kb_quiz(),
        )
        await cb.answer()

    @dp.callback_query(F.data.startswith("q:"), Flow.quiz)
    async def on_quiz(cb: CallbackQuery, state: FSMContext) -> None:
        if cb.data != "q:right":
            await cb.answer("Not quite — try another option.", show_alert=True)
            return
        await state.set_state(Flow.share)
        await cb.message.edit_text(
            "Last task: spread this bot. Open any chat, type <code>@{u}</code> "
            "and pick <b>You are BLOCKED</b>, then send it so someone gets the "
            "prank. (You can use the button below to open inline mode.)".format(
                u=bot_username
            ),
            reply_markup=kb_share(),
        )
        await cb.answer()

    @dp.callback_query(F.data == "share_done", Flow.share)
    async def on_share_done(cb: CallbackQuery, state: FSMContext) -> None:
        await state.set_state(Flow.done)
        await cb.message.edit_text(FINAL_TEXT, reply_markup=None)
        await cb.answer()

    @dp.message(Command("help"))
    async def cmd_help(message: Message) -> None:
        await message.answer(
            "Inline: type <code>@{u}</code> in any chat and send the BLOCKED card.".format(
                u=bot_username
            )
        )

    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
