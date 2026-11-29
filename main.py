import json, os
import threading
from flask import Flask
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes

TOKEN = "9275444696:AAErYMnM7qGzzr6J38Vvy2qsW1IdQfEjuWM"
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
    _, cat, title = query.data.split(":", 2)
    file_id = books[cat][title]
    await query.message.reply_document(document=file_id, caption=f"📖 {title}\nقسم: {cat}")
    await query.message.reply_text("تحبي كتاب آخر؟ اكتبي /start")

async def back(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    keyboard = [[InlineKeyboardButton(f"📚 {cat}", callback_data=f"cat:{cat}")] for cat in books.keys()]
    await query.edit_message_text("اختاري القسم:", reply_markup=InlineKeyboardMarkup(keyboard))

async def add(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("هذا الأمر للأدمن فقط.")
        return
    await update.message.reply_text("ابعتي الـ PDF الآن، وفي التعليق (caption) اكتبي هكذا:\n\nالقسم | عنوان الكتاب\n\nمثال:\nفقه | فقه الصلاة")
    context.user_data["waiting"] = True

async def receive_file(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID or not context.user_data.get("waiting"):
        return
    if not update.message.document:
        await update.message.reply_text("ابعتي ملف PDF")
        return
    caption = update.message.caption or ""
    if "|" not in caption:
        await update.message.reply_text("اكتبي في التعليق: القسم | العنوان")
        return
    cat, title = [x.strip() for x in caption.split("|", 1)]
    if cat not in books:
        books[cat] = {}
    books[cat][title] = update.message.document.file_id
    save_books(books)
    context.user_data["waiting"] = False
    await update.message.reply_text(f"تمت الإضافة ✅\n📚 {cat}\n📖 {title}")

if __name__ == "__main__":
    threading.Thread(target=run_flask, daemon=True).start()
    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("add", add))
    app.add_handler(CallbackQueryHandler(show_cat, pattern="^cat:"))
    app.add_handler(CallbackQueryHandler(send_book, pattern="^book:"))
    app.add_handler(CallbackQueryHandler(back, pattern="^back$"))
    app.add_handler(MessageHandler(filters.Document.ALL, receive_file))
    app.run_polling()
