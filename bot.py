
import os
import sqlite3
import threading
from flask import Flask
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
)

TOKEN = os.environ["BOT_TOKEN"]
ADMIN_ID = int(os.environ["ADMIN_ID"])

db = sqlite3.connect("users.db", check_same_thread=False)
db.execute("CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY)")
db.commit()

web = Flask(__name__)

@web.route("/")
def home():
    return "Galta26 Bot is running!"

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    db.execute("INSERT OR IGNORE INTO users VALUES (?)", (user.id,))
    db.commit()

    keyboard = [
        [InlineKeyboardButton("💬 الدردشة", callback_data="chat")],
        [InlineKeyboardButton("🛠 الأدوات", callback_data="tools")],
        [InlineKeyboardButton("🎮 الألعاب", callback_data="games")],
        [InlineKeyboardButton("ℹ️ المساعدة", callback_data="help")]
    ]

    await update.message.reply_text(
        f"أهلاً {user.first_name} 👋\nمرحباً بك في Galta26 Bot 🤖",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("⛔ غير مسموح لك.")
        return

    count = db.execute("SELECT COUNT(*) FROM users").fetchone()[0]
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

    await query.edit_message_text(messages.get(query.data, "غير معروف"))

def run_web():
    port = int(os.environ.get("PORT", 10000))
    web.run(host="0.0.0.0", port=port)

def main():
    threading.Thread(target=run_web, daemon=True).start()

    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("admin", admin))
    app.add_handler(CallbackQueryHandler(buttons))
    app.run_polling()

if __name__ == "__main__":
    main()
