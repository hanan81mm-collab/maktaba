import json, os
import threading
import traceback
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
    print(f"Flask starting on port {port}", flush=True)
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
    if chat_type == "private":
        return user_id == ADMIN_ID
    try:
        m = await context.bot.get_chat_member(chat_id, user_id)
        return m.status in ("administrator", "creator")
    except Exception as e:
        print(f"is_admin error: {e}", flush=True)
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
    chat_id = update.effective_chat.id
    user_id = update.effective_user.id
    chat_type = update.effective_chat.type
    if not await is_admin(context, chat_id, user_id, chat_type):
        await update.message.reply_text("هذا الأمر للأدمن فقط.")
        return
    await update.message.reply_text("ابعتي الـ PDF الآن، وفي التعليق (caption) اكتبي هكذا:\n\nالقسم | عنوان الكتاب\n\nمثال:\nفقه | فقه الصلاة")
    context.user_data["waiting"] = True

async def receive_file(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    user_id = update.effective_user.id
    chat_type = update.effective_chat.type
    if not await is_admin(context, chat_id, user_id, chat_type):
        return
    if not context.user_data.get("waiting"):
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
    print("Starting bot...", flush=True)
    print(f"TOKEN length: {len(TOKEN)}", flush=True)
    print(f"ADMIN_ID: {ADMIN_ID}", flush=True)
    try:
        threading.Thread(target=run_flask, daemon=True).start()
        print("Flask started", flush=True)
        app = ApplicationBuilder().token(TOKEN).build()
        print("App built", flush=True)
        app.add_handler(CommandHandler("start", start))
        app.add_handler(CommandHandler("add", add))
        app.add_handler(CallbackQueryHandler(show_cat, pattern="^cat:"))
        app.add_handler(CallbackQueryHandler(send_book, pattern="^book:"))
        app.add_handler(CallbackQueryHandler(back, pattern="^back$"))
        app.add_handler(MessageHandler(filters.Document.ALL, receive_file))
        print("Handlers added, starting polling...", flush=True)
        app.run_polling()
    except Exception as e:
        print(f"ERROR: {e}", flush=True)
        traceback.print_exc()
