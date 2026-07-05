from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, ContextTypes, filters
from datetime import datetime
import json
import os

TOKEN = "8767676730:AAH5dSLmMGfG52bUtLu7LvFsnSxccXVoRf0"
DATA_FILE = "notes.json"

buttons = [
    ["💼 Работа", "📞 Совещание"],
    ["📱 Телефон", "📺 Телевизор"],
    ["🛋 Диван", "🚶 Прогулка"],
    ["🍔 Еда", "🚽 Туалет"],
    ["👧 Ребенок", "👨‍👩‍👦 Родители"],
    ["❤️ Жена", "👥 Друзья"],
    ["🏠 Дом", "🚗 Дорога"],
    ["🏋️ Спорт", "😴 Сон"],
    ["📚 Книга", "💰 Бизнес"],
    ["🤔 Прошлое", "🔮 Будущее"],
    ["➕ Другое"],
    ["📋 Отчет", "⏱ Время"],
    ["🗑 Очистить"],
]

keyboard = ReplyKeyboardMarkup(buttons, resize_keyboard=True)
waiting_for_custom = set()


def load_notes():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def save_notes(notes):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(notes, f, ensure_ascii=False, indent=2)


def add_note(text):
    notes = load_notes()
    notes.append({
        "time": datetime.now().strftime("%d.%m.%Y %H:%M"),
        "text": text,
    })
    save_notes(notes)


def format_minutes(minutes):
    hours = minutes // 60
    mins = minutes % 60

    if hours and mins:
        return f"{hours} ч {mins} мин"
    if hours:
        return f"{hours} ч"
    return f"{mins} мин"


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 Привет! Выбирай действие кнопками.",
        reply_markup=keyboard,
    )


async def summary(update: Update, context: ContextTypes.DEFAULT_TYPE):
    notes = load_notes()

    if not notes:
        await update.message.reply_text("Записей пока нет.", reply_markup=keyboard)
        return

    text = "📋 Записи:\n\n"
    for i, note in enumerate(notes, start=1):
        text += f"{i}. {note['time']} — {note['text']}\n"

    await update.message.reply_text(text, reply_markup=keyboard)


async def time_report(update: Update, context: ContextTypes.DEFAULT_TYPE):
    notes = load_notes()

    if len(notes) < 2:
        await update.message.reply_text(
            "Пока мало записей. Нужно минимум 2 события.",
            reply_markup=keyboard,
        )
        return

    totals = {}

    for i in range(len(notes) - 1):
        current = notes[i]
        next_note = notes[i + 1]

        t1 = datetime.strptime(current["time"], "%d.%m.%Y %H:%M")
        t2 = datetime.strptime(next_note["time"], "%d.%m.%Y %H:%M")

        minutes = int((t2 - t1).total_seconds() // 60)

        if minutes < 0:
            continue

        activity = current["text"]
        totals[activity] = totals.get(activity, 0) + minutes

    if not totals:
        await update.message.reply_text("Не удалось посчитать время.", reply_markup=keyboard)
        return

    text = "⏱ Распределение времени:\n\n"

    sorted_totals = sorted(totals.items(), key=lambda x: x[1], reverse=True)

    for activity, minutes in sorted_totals:
        text += f"{activity} — {format_minutes(minutes)}\n"

    await update.message.reply_text(text, reply_markup=keyboard)


async def clear(update: Update, context: ContextTypes.DEFAULT_TYPE):
    save_notes([])
    await update.message.reply_text("🗑 Все записи удалены.", reply_markup=keyboard)


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    text = update.message.text

    if text == "📋 Отчет":
        await summary(update, context)
        return

    if text == "⏱ Время":
        await time_report(update, context)
        return

    if text == "🗑 Очистить":
        await clear(update, context)
        return

    if text == "➕ Другое":
        waiting_for_custom.add(user_id)
        await update.message.reply_text("✍️ Напиши, чем занимаешься.", reply_markup=keyboard)
        return

    if user_id in waiting_for_custom:
        waiting_for_custom.remove(user_id)

    add_note(text)

    await update.message.reply_text(
        f"✅ Записал: {text}",
        reply_markup=keyboard,
    )


app = ApplicationBuilder().token(TOKEN).build()

app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("summary", summary))
app.add_handler(CommandHandler("clear", clear))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

print("🤖 Бот запущен...")
app.run_polling()