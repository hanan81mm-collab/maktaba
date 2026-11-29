import json, os
import threading
import traceback
from flask import Flask
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes

TOKEN = "9275444696:AAE4uXvcQNfhj5IhO18Qc3PAqwlsM-_PeVM"
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
DATA_FILE = "books.json"

# المواد الثابتة تاع العلوم الشرعية
MATERIALS = [
    "أحكام التجويد",
    "أصول ورش",
    "العقيدة",
    "الفقه",
    "متون طالب العلم",
    "السيرة",
    "التفسير",
    "الحديث",
    "اللغة العربية",
    "الأدعية والأذكار",
    "غيرها"
]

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
        return {m: {} for m in MATERIALS}

def save_books(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

books = load_books()
# نضمن كل المواد موجودين
for m in MATERIALS:
    if m not in books:
        books[m] = {}

async def is_admin(context, chat_id, user_id, chat_type):
    if chat_type == "private":
        return user_id == ADMIN_ID
    try:
        mem = await context.bot.get_chat_member(chat_id, user_id)
        return mem.status in ("administrator", "creator")
    except:
        return False

async def maktaba(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = []
    for mat in MATERIALS:
        count = len(books.get(mat, {}))
        keyboard.append([InlineKeyboardButton(f"📚 {mat} ({count})", callback_data=f"mat:{mat}")])
    await update.message.reply_text(
        "📚 المكتبة العلمية 🌸\n\nاختاري المادة:",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def show_mat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    mat = query.data.split(":", 1)[1]
    keyboard = []
    for title, file_id in books.get(mat, {}).items():
        keyboard.append([InlineKeyboardButton(f"📖 {title}", callback_data=f"book:{mat}:{title}")])
    # أزرار الإضافة داخل المادة
    keyboard.append([InlineKeyboardButton("➕ إضافة كتاب (PDF)", callback_data=f"addbook:{mat}")])
    keyboard.append([InlineKeyboardButton("🖼️ إضافة بطاقة / صورة", callback_data=f"addimg:{mat}")])
    keyboard.append([InlineKeyboardButton("🔙 رجوع للمكتبة", callback_data="back_home")])
    await query.edit_message_text(
        f"📚 {mat}\n\nالكتب:\nاختاري كتاب أو أضيفي جديد:",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def back_home(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    keyboard = []
    for mat in MATERIALS:
        count = len(books.get(mat, {}))
        keyboard.append([InlineKeyboardButton(f"📚 {mat} ({count})", callback_data=f"mat:{mat}")])
    await query.edit_message_text(
        "📚 المكتبة العلمية 🌸\n\nاختاري المادة:",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def send_book(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    _, mat, title = query.data.split(":", 2)
    data = books[mat][title]
    # data ممكن يكون file_id تاع PDF أو صورة
    # نحاولو نبعثو كـ document
    try:
        await query.message.reply_document(document=data, caption=f"📖 {title}\n📚 {mat}")
    except:
        await query.message.reply_photo(photo=data, caption=f"📖 {title}\n📚 {mat}")
    await query.message.reply_text("تحبي كتاب آخر؟ اكتبي /maktaba")

async def ask_add_book(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    mat = query.data.split(":", 1)[1]
    # نتحقق من الأدمن
    chat_id = query.message.chat.id
    user_id = query.from_user.id
    chat_type = query.message.chat.type
    if not await is_admin(context, chat_id, user_id, chat_type):
        await query.message.reply_text("هذا الأمر للمشرفات فقط.")
        return
    context.user_data["waiting_mat"] = mat
    context.user_data["waiting_type"] = "book"
    await query.message.reply_text(f"ابعتي الـ PDF الآن لمادة: {mat}\nوفي التعليق اكتبي عنوان الكتاب فقط\nمثال: فقه الصلاة")

async def ask_add_img(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    mat = query.data.split(":", 1)[1]
    chat_id = query.message.chat.id
    user_id = query.from_user.id
    chat_type = query.message.chat.type
    if not await is_admin(context, chat_id, user_id, chat_type):
        await query.message.reply_text("هذا الأمر للمشرفات فقط.")
        return
    context.user_data["waiting_mat"] = mat
    context.user_data["waiting_type"] = "img"
    await query.message.reply_text(f"ابعتي الصورة / البطاقة الآن لمادة: {mat}\nوفي التعليق اكتبي عنوان البطاقة فقط")

async def receive_file(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    user_id = update.effective_user.id
    chat_type = update.effective_chat.type
    if not await is_admin(context, chat_id, user_id, chat_type):
        return
    mat = context.user_data.get("waiting_mat")
    typ = context.user_data.get("waiting_type")
    if not mat:
        return
    # PDF
    if update.message.document and typ == "book":
        title = (update.message.caption or "").strip()
        if not title:
            await update.message.reply_text("اكتبي في التعليق عنوان الكتاب")
            return
        if mat not in books:
            books[mat] = {}
        books[mat][title] = update.message.document.file_id
        save_books(books)
        context.user_data["waiting_mat"] = None
        await update.message.reply_text(f"تمت الإضافة ✅\n📚 {mat}\n📖 {title}\n\nاكتبي /maktaba باش تشوفيها")
    # صورة
    elif update.message.photo and typ == "img":
        title = (update.message.caption or "").strip()
        if not title:
            await update.message.reply_text("اكتبي في التعليق عنوان البطاقة")
            return
        file_id = update.message.photo[-1].file_id
        if mat not in books:
            books[mat] = {}
        books[mat][title] = file_id
        save_books(books)
        context.user_data["waiting_mat"] = None
        await update.message.reply_text(f"تمت إضافة البطاقة ✅\n📚 {mat}\n🖼️ {title}\n\nاكتبي /maktaba باش تشوفيها")

if __name__ == "__main__":
    print("Starting bot...", flush=True)
    try:
        threading.Thread(target=run_flask, daemon=True).start()
        app = ApplicationBuilder().token(TOKEN).build()
        app.add_handler(CommandHandler("maktaba", maktaba))
        app.add_handler(CallbackQueryHandler(show_mat, pattern="^mat:"))
        app.add_handler(CallbackQueryHandler(back_home, pattern="^back_home$"))
        app.add_handler(CallbackQueryHandler(send_book, pattern="^book:"))
        app.add_handler(CallbackQueryHandler(ask_add_book, pattern="^addbook:"))
        app.add_handler(CallbackQueryHandler(ask_add_img, pattern="^addimg:"))
        app.add_handler(MessageHandler(filters.Document.ALL | filters.PHOTO, receive_file))
        print("Handlers added, starting polling...", flush=True)
        app.run_polling()
    except Exception as e:
        print(f"ERROR: {e}", flush=True)
        traceback.print_exc()
