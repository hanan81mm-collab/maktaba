import json, os
import threading
from flask import Flask
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes

TOKEN = "9275444696:AAE4uXvcQNfhj5IhO18Qc3PAqwlsM-_PeVM"
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
DATA_FILE = "books.json"

app_flask = Flask(__name__)
@app_flask.route("/")
def home():
    return "Library bot is running!"
def run_flask():
    port = int(os.environ.get("PORT", 10000))
    app_flask.run(host="0.0.0.0", port=port)

def load_books():
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return {}

def save_books(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

books = load_books()

async def is_admin(context, chat_id, user_id, chat_type):
    # في الخاص: نقبل ADMIN_ID برك
    if chat_type == "private":
        return user_id == ADMIN_ID
    # في المجموعة / القناة: نقبل أي أدمن
    try:
        m = await context.bot.get_chat_member(chat_id, user_id)
        return m.status in ("administrator", "creator")
    except:
        return False

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = []
    for cat in books.keys():
        keyboard.append([InlineKeyboardButton(f"📚 {cat}", callback_data=f"cat:{cat}")])
    if not keyboard:
        await update.message.reply_text("المكتبة مازال فارغة، انتظري إضافة الكتب 📖")
        return
    await update.message.reply_text("أهلا بك في المكتبة العلمية 🌸\nاختاري القسم:", reply_markup=InlineKeyboardMarkup(keyboard))

async def show_cat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    cat = query.data.split(":", 1)[1]
    keyboard = []
    for title, file_id in books.get(cat, {}).items():
        keyboard.append([InlineKeyboardButton(f"📖 {title}", callback_data=f"book:{cat}:{title}")])
    keyboard.append([InlineKeyboardButton("🔙 رجوع", callback_data="back")])
    await query.edit_message_text(f"قسم: {cat}\nاختاري الكتاب:", reply_markup=InlineKeyboardMarkup(keyboard))

async def send_book(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    _, cat, title = query.data.split
