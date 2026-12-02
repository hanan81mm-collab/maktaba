import os, json, threading
from flask import Flask
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler, ContextTypes, MessageHandler, filters

TOKEN = "9275444696:AAE4uXvcQNfhj5IhO18Qc3PAqwlsM-_PeVM"
DATA_FILE = "maktaba.json"

# تحميل البيانات
def load_data():
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return {"global_books": [], "groups": {}}

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

data = load_data()

# نحصل على مكتبة المجموعة
def get_group(chat_id):
    chat_id = str(chat_id)
    if chat_id not in data["groups"]:
        data["groups"][chat_id] = {"gray": [], "colorful_own": []}
    return data["groups"][chat_id]

async def is_admin(context, chat_id, user_id):
    try:
        mem = await context.bot.get_chat_member(chat_id, user_id)
        return mem.status in ("administrator", "creator")
    except:
        return False

# الملونة: كتبك انتي (عالمية) + كتب المجموعة برك
def get_colorful_for_group(chat_id):
    group = get_group(chat_id)
    # كتبك انتي تظهر لكل المجموعات
    all_books = data["global_books"] + group["colorful_own"]
    return all_books

def colorful_keyboard(chat_id):
    books = get_colorful_for_group(chat_id)
    keyboard = []
    for i, b in enumerate(books):
        keyboard.append([InlineKeyboardButton(f"📖 {b['title']}", callback_data=f"open_color:{i}")])
    keyboard.append([InlineKeyboardButton("➕ أضف كتاب (للمالكة فقط)", callback_data=f"add_color:{chat_id}")])
    keyboard.append([InlineKeyboardButton("📚 المكتبة الرمادية", callback_data=f"show_gray:{chat_id}")])
    keyboard.append([InlineKeyboardButton("❓ كيف تستعمليني أختي الغالية", callback_data="help")])
    return InlineKeyboardMarkup(keyboard)

def gray_keyboard(chat_id):
    group = get_group(chat_id)
    keyboard = []
    for i, b in enumerate(group["gray"]):
        keyboard.append([InlineKeyboardButton(f"📖 {b['title']}", callback_data=f"open_gray:{i}")])
    keyboard.append([InlineKeyboardButton("➕ أضف كتاب للرمادية (مشرفات فقط)", callback_data=f"add_gray:{chat_id}")])
    keyboard.append([InlineKeyboardButton("🌈 المكتبة الملونة", callback_data=f"show_color:{chat_id}")])
    keyboard.append([InlineKeyboardButton("❓ كيف تستعمليني أختي الغالية", callback_data="help")])
    return InlineKeyboardMarkup(keyboard)

async def maktaba_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    # الملونة تظهر لكل المجموعات: كتبك + كتبهم برك
    await update.message.reply_text(
        "🌈 المكتبة العلمية - الملونة\n\nكتبي + كتب مجموعتكم",
        reply_markup=colorful_keyboard(chat_id)
    )

async def all_books_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # انتي برك تشوفي كتب كامل المجموعات
    # نتحقق إذا انتي المالكة - حطي آيدي تاعك هنا
    OWNER_ID =  8664669702
    if update.effective_user.id != OWNER_ID:
        await update.message.reply_text("هذا الأمر للمالكة فقط.")
        return
    text = "📚 كتب كامل المجموعات:\n\n"
    for gid, g in data["groups"].items():
        text += f"--- المجموعة {gid} ---\n"
        for b in g["gray"] + g["colorful_own"]:
            text += f"• {b['title']}\n"
        text += "\n"
    text += f"--- كتبي (عالمية) ---\n"
    for b in data["global_books"]:
        text += f"• {b['title']}\n"
    await update.message.reply_text(text)

async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = query.from_user.id
    chat_id = query.message.chat_id
    await query.answer()
    action = query.data

    if action == "help":
        await query.message.reply_text("كيف تستعمليني أختي الغالية 🌸\n\n- الملونة: تشوفي فيها كتبي + كتب مجموعتك\n- الرمادية: المشرفات يحطو فيها الكتب، تروح تلقائيا للملونة تاع مجموعتكم برك\n- الطالبات يشوفو برك، ما يقدروش يضيفو\n- كل مجموعة تشوف كتبها برك، ما تشوفش كتب المجموعات الأخرى")
        return

    if action.startswith("show_color:"):
        await query.edit_message_text("🌈 المكتبة العلمية - الملونة\n\nكتبي + كتب مجموعتكم", reply_markup=colorful_keyboard(chat_id))
        return

    if action.startswith("show_gray:"):
        await query.edit_message_text("📚 المكتبة الرمادية\n\nكتب مجموعتكم برك", reply_markup=gray_keyboard(chat_id))
        return

    if action.startswith("add_color:"):
        # الملونة: انتي برك
        # نتحقق إذا هو المالك - لازم تحطي آيدي تاعك
        OWNER_ID =  8664669702
        if user_id != OWNER_ID and not await is_admin(context, chat_id, user_id):
            # للتسهيل: الملونة للمالكة فقط، نطلب منك تحطي آيدي تاعك
            await query.message.reply_text("الملونة تضيف فيها المالكة فقط 🌸")
            return
        await query.message.reply_text("ابعتي الكتاب (كتاب / PDF / صورة) باش نضيفو للملونة - راح يبان لكل المجموعات")
        context.user_data["adding_to"] = "global"
        return

    if action.startswith("add_gray:"):
        # الرمادية: المشرفات فقط، الطالبات والأعضاء العاديين ميقدروش
        if not await is_admin(context, chat_id, user_id):
            await query.answer("الرمادية للمشرفات فقط 🌸", show_alert=True)
            return
        await query.message.reply_text("ابعتي الكتاب باش نضيفو للرمادية - راح يروح تلقائيا للملونة تاع مجموعتكم برك")
        context.user_data["adding_to"] = "gray"
        return

async def handle_file(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    adding_to = context.user_data.get("adding_to")
    if not adding_to:
        return
    # اسم الكتاب من الكابشن ولا اسم الملف
    title = update.message.caption or "كتاب بدون عنوان"
    if update.message.document:
        file_id = update.message.document.file_id
    elif update.message.photo:
        file_id = update.message.photo[-1].file_id
    else:
        file_id = ""
    book = {"title": title, "file_id": file_id}

    if adding_to == "global":
        # كتبك انتي - تظهر لكل المجموعات
        data["global_books"].append(book)
    elif adding_to == "gray":
        group = get_group(chat_id)
        group["gray"].append(book)
        # ينتقل تلقائيا للملونة تاع نفس المجموعة برك
        group["colorful_own"].append(book)
    save_data(data)
    context.user_data["adding_to"] = None
    await update.message.reply_text(f"تم إضافة {title} ✅")

if __name__ == "__main__":
    import traceback
    print("Starting maktaba...", flush=True)
    try:
        app_flask = Flask(__name__)
        @app_flask.route("/")
        def home():
            return "Maktaba bot is running!"
        def run_flask():
            port = int(os.environ.get("PORT", 10000))
            app_flask.run(host="0.0.0.0", port=port)
        threading.Thread(target=run_flask, daemon=True).start()

        app = ApplicationBuilder().token(TOKEN).build()
        app.add_handler(CommandHandler("maktaba", maktaba_command))
        app.add_handler(CommandHandler("all_books", all_books_command))
        app.add_handler(CallbackQueryHandler(handle_callback))
        app.add_handler(MessageHandler(filters.Document.ALL | filters.PHOTO | filters.Caption([""]), handle_file))
        print("Handlers added", flush=True)
        app.run_polling()
    except Exception as e:
        print(f"ERROR: {e}", flush=True)
        traceback.print_exc()
