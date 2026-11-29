import os
import logging
import aiohttp

from telegram import Update
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters
)

BOT_TOKEN = os.getenv("BOT_TOKEN")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

MODEL = "gemini-2.5-flash"

logging.basicConfig(level=logging.INFO)

history = {}

SYSTEM_PROMPT = """
Ты — Умный AI, универсальный интеллектуальный помощник.
Отвечай на русском языке.
Помогай с вопросами, программированием,
учёбой, идеями и творчеством.
Отвечай понятно, дружелюбно и подробно.
"""


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 Привет! Я Умный AI.\n\n"
        "Я могу отвечать на вопросы, помогать "
        "с программированием и идеями.\n\n"
        "Напиши мне любое сообщение!"
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🤖 Команды Умный AI:\n\n"
        "/start — запуск бота\n"
        "/help — помощь\n"
        "/clear — очистить историю"
    )


async def clear(update: Update, context: ContextTypes.DEFAULT_TYPE):
    history.pop(update.effective_user.id, None)
    await update.message.reply_text("🧹 История очищена!")


async def ask_ai(user_id, message):
    if not GEMINI_API_KEY:
        return "ИИ пока не подключён. Необходимо настроить API."

    messages = history.setdefault(user_id, [])
    messages.append({"role": "user", "parts": [{"text": message}]})
    messages[:] = messages[-12:]

    url = (
        "https://generativelanguage.googleapis.com/v1beta/"
        f"models/{MODEL}:generateContent"
    )

    payload = {
        "systemInstruction": {
            "parts": [{"text": SYSTEM_PROMPT}]
        },
        "contents": messages,
        "generationConfig": {
            "temperature": 0.7,
            "maxOutputTokens": 1500
        }
    }

    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(
                url,
                params={"key": GEMINI_API_KEY},
                json=payload
            ) as response:
                data = await response.json()

                if response.status != 200:
                    return "Ошибка подключения к ИИ. Попробуй позже."

                answer = data["candidates"][0]["content"]["parts"][0]["text"]

                messages.append({
                    "role": "model",
                    "parts": [{"text": answer}]
                })

                return answer

    except Exception:
        logging.exception("AI error")
        return "Произошла ошибка. Попробуй ещё раз."


async def chat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id

    await update.message.chat.send_action("typing")

    answer = await ask_ai(user_id, update.message.text)

    for i in range(0, len(answer), 4000):
        await update.message.reply_text(answer[i:i + 4000])


def main():
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN не установлен")

    app = ApplicationBuilder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("clear", clear))
    app.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, chat)
    )

    print("Умный AI запущен!")
    app.run_polling()


if __name__ == "__main__":
    main()
