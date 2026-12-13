import os
import json
import random
import asyncio
import logging
import html
import time

from telegram import Update, ReplyParameters
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

TOKEN = os.getenv("BOT_TOKEN")
SPONSOR = os.getenv("SPONSOR_USERNAME", "@MMMJJJus")
PRIZE = os.getenv("PRIZE_NAME", "Ayiqcha 🧸")

DATA_FILE = "giveaway_data.json"
INTERVAL = 24 * 60 * 60
WINNERS_COUNT = 2

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(name)

data = {}


def load_data():
    global data
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        data = {}


def save_data():
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🎁 Shadow Empire Giveaway botga xush kelibsiz!\n\n"
        "⏱ Har 24 soatda 2 nafar g'olib aniqlanadi.\n"
        "💬 Guruhda faol qatnashing va omadni sinab ko'ring!"
    )


async def collect_message(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    message = update.effective_message
    chat = update.effective_chat
    user = update.effective_user

    if not message or not chat or not user:
        return

    if chat.type not in ("group", "supergroup"):
        return

    if user.is_bot or not (message.text or message.caption):
        return

    chat_id = str(chat.id)
    user_id = str(user.id)

    if chat_id not in data:
        data[chat_id] = {
            "next_draw": time.time() + INTERVAL,
            "entries": {}
        }

    data[chat_id]["entries"][user_id] = {
        "message_id": message.message_id,
        "username": user.username or "",
        "name": user.full_name
    }

    save_data()


async def draw_loop(app: Application):
    while True:
        await asyncio.sleep(30)
        now = time.time()

        for chat_id in list(data.keys()):
            try:
                group = data[chat_id]
                entries = group.get("entries", {})

                if now < group.get("next_draw", now + INTERVAL):
                    continue

                if len(entries) < WINNERS_COUNT:
                    continue

                winners = random.sample(
                    list(entries.items()),
                    WINNERS_COUNT
                )

                for user_id, winner in winners:
                    name = html.escape(winner["name"])
                    sponsor = html.escape(SPONSOR)
                    prize = html.escape(PRIZE)

                    text = (
                        "🎉 <b>Tabriklaymiz!</b>\n\n"
                        f"🎁 Siz {sponsor} tomonidan "
                        f"{prize} yutib oldingiz!\n\n"
                        "✅ Sovg‘a amalda.\n\n"
                        "🚨 Guruhda faol bo‘ling va siz ham "
                        "shunday sovg‘alarni yutib olish "
                        "imkoniyatiga ega bo‘ling!"
                    )

                    try:
                        await app.bot.send_message(
                            chat_id=int(chat_id),
                            text=text,
                            parse_mode="HTML",
                            reply_parameters=ReplyParameters(
                                message_id=winner["message_id"]
                            )
                        )
                    except Exception as e:
                        logger.error(
                            "G'olibga xabar yuborilmadi: %s", e
                        )

                group["entries"] = {}
                group["next_draw"] = now + INTERVAL
                save_data()

            except Exception:
                logger.exception("Tanlovda xatolik yuz berdi")


async def post_init(app: Application):
    load_data()
    app.bot_data["draw_task"] = asyncio.create_task(draw_loop(app))


async def post_shutdown(app: Application):
    task = app.bot_data.get("draw_task")
    if task:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass


def main():
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN Railway Variables ichida yo'q!")

    app = (
        Application.builder()
        .token(TOKEN)
        .post_init(post_init)
        .post_shutdown(post_shutdown)
        .build()
    )

    app.add_handler(CommandHandler("start", start))
    app.add_handler(
        MessageHandler(
            filters.ALL & ~filters.COMMAND,
            collect_message
        )
    )

    print("Shadow Empire Giveaway bot ishga tushdi!")

    app.run_polling()


if name == "main":
    main()