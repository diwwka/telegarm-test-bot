import asyncio
from telegram.ext import Application, CommandHandler, CallbackQueryHandler
from bot_manager import start, choose_test, results, button_handler
from database import init_db

# Вставте сюди свій токен від BotFather
BOT_TOKEN = "8542667175:AAGMm6JjW7A6aLkn2nDqKi4jefQiorw5q1s"

async def main():
    """
    Головна функція — ініціалізує та запускає бота.
    """
    # Ініціалізуємо базу даних
    print("🗄 Ініціалізація бази даних...")
    await init_db()
    print("✅ База даних готова!")

    # Створюємо додаток бота
    print("🤖 Запуск бота...")
    app = Application.builder().token(BOT_TOKEN).build()

    # Реєструємо обробники команд
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("choose_test", choose_test))
    app.add_handler(CommandHandler("results", results))

    # Реєструємо обробник кнопок
    app.add_handler(CallbackQueryHandler(button_handler))

    print("✅ Бот запущений! Натисніть Ctrl+C для зупинки.")

    # Ініціалізуємо та запускаємо бота
    async with app:
        await app.start()
        await app.updater.start_polling()
        print("📡 Очікування повідомлень...")
        await asyncio.Event().wait()
        await app.updater.stop()
        await app.stop()

if __name__ == "__main__":
    asyncio.run(main())