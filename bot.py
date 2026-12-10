
import os
import sqlite3
import asyncio
import threading

from flask import Flask, request, abort
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
)

TOKEN = os.environ["BOT_TOKEN"]
ADMIN_ID = int(os.environ["ADMIN_ID"])
WEBHOOK_SECRET = os.environ["WEBHOOK_SECRET"]
BASE_URL = os.environ["RENDER_EXTERNAL_URL"].rstrip("/")

db = sqlite3.connect("users.db", check_same_thread=False)
db.execute(
    "CREATE TABLE IF NOT EXISTS users "
    "(user_id INTEGER PRIMARY KEY)"
)
db.commit()

web = Flask(__name__)

application = Application.builder().token(TOKEN).build()
loop = asyncio.new_event_loop()


@web.route("/")
def home():
    return "Galta26 Bot is running!"


@web.route("/webhook", methods=["POST"])
def webhook():
    secret = request.headers.get(
        "X-Telegram-Bot-Api-Secret-Token"
    )

    if secret != WEBHOOK_SECRET:
        abort(403)

    data = request.get_json(silent=True)

    if not data:
        abort(400)

    update = Update.de_json(data, application.bot)

    asyncio.run_coroutine_threadsafe(
        application.process_update(update), loop
    )

    return "OK"


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user

    db.execute(
        "INSERT OR IGNORE INTO users VALUES (?)",
        (user.id,)
    )
    db.commit()

    keyboard = [
        [InlineKeyboardButton("💬 الدردشة", callback_data="chat")],
        [InlineKeyboardButton("🛠 الأدوات", callback_data="tools")],
        [InlineKeyboardButton("🎮 الألعاب", callback_data="games")],
        [InlineKeyboardButton("ℹ️ المساعدة", callback_data="help")]
    ]

    await update.message.reply_text(
        f"أهلاً {user.first_name} 👋\n"
        "مرحباً بك في Galta26 Bot 🤖",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("⛔ غير مسموح لك.")
        return

    count = db.execute(
        "SELECT COUNT(*) FROM users"
    ).fetchone()[0]

    await update.message.reply_text(
        f"👑 لوحة المدير\n👥 عدد المستخدمين: {count}"
    )


async def buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    messages = {
        "chat": "💬 خدمة الدردشة قيد التطوير.",
        "tools": "🛠 الأدوات قيد التطوير.",
        "games": "🎮 الألعاب ستضاف قريباً.",
        "help": "ℹ️ تواصل مع مدير البوت للمساعدة."
    }

    await query.edit_message_text(
        messages.get(query.data, "غير معروف")
    )


application.add_handler(CommandHandler("start", start))
application.add_handler(CommandHandler("admin", admin))
application.add_handler(CallbackQueryHandler(buttons))


async def setup_bot():
    await application.initialize()
    await application.start()

    await application.bot.set_webhook(
        url=f"{BASE_URL}/webhook",
        secret_token=WEBHOOK_SECRET
    )


def run_loop():
    asyncio.set_event_loop(loop)
    loop.run_forever()


if __name__ == "__main__":
    thread = threading.Thread(target=run_loop, daemon=True)
    thread.start()

    asyncio.run_coroutine_threadsafe(
        setup_bot(), loop
    ).result(timeout=60)

    port = int(os.environ.get("PORT", 10000))
    web.run(host="0.0.0.0", port=port)
