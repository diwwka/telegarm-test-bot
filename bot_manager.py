import asyncio
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes
from item import ItemCollection
from engine import Engine
from database import init_db, get_or_create_user, get_or_create_test, save_result, get_user_results

# Шляхи до YAML файлів з тестами
TESTS = {
    "test1": "tests/test1.yaml",
    "test2": "tests/test2.yaml",
    "test3": "tests/test3.yaml"
}

# Словник активних сесій користувачів
# Ключ — chat_id користувача, значення — об'єкт Engine
active_sessions = {}

# =====================
# КОМАНДА /start
# =====================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Обробляє команду /start.
    Показує вітальне повідомлення та кнопки вибору тесту.
    """
    chat_id = str(update.effective_chat.id)
    username = update.effective_user.username or "Користувач"

    # Зберігаємо або отримуємо користувача з БД
    await get_or_create_user(chat_id, username)

    # Створюємо кнопки для вибору тесту
    keyboard = [
        [InlineKeyboardButton("🐍 Основи Python", callback_data="choose_test1")],
        [InlineKeyboardButton("🧠 Загальна ерудиція", callback_data="choose_test2")],
        [InlineKeyboardButton("💻 Комп'ютерні мережі", callback_data="choose_test3")],
        [InlineKeyboardButton("📊 Мої результати", callback_data="show_results")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(
        f"👋 Привіт, {username}!\n\n"
        f"Ласкаво просимо до бота тестування! 🎓\n"
        f"Оберіть тест який хочете пройти:",
        reply_markup=reply_markup
    )

# =====================
# КОМАНДА /choose_test
# =====================
async def choose_test(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Обробляє команду /choose_test.
    Показує список доступних тестів.
    """
    keyboard = [
        [InlineKeyboardButton("🐍 Основи Python", callback_data="choose_test1")],
        [InlineKeyboardButton("🧠 Загальна ерудиція", callback_data="choose_test2")],
        [InlineKeyboardButton("💻 Комп'ютерні мережі", callback_data="choose_test3")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(
        "📝 Оберіть тест:",
        reply_markup=reply_markup
    )

# =====================
# КОМАНДА /results
# =====================
async def results(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Обробляє команду /results.
    Показує результати користувача.
    """
    chat_id = str(update.effective_chat.id)
    await show_user_results(chat_id, update.message.reply_text)

# =====================
# ДОПОМІЖНА ФУНКЦІЯ — показ результатів
# =====================
async def show_user_results(chat_id: str, reply_func):
    """
    Отримує та відображає результати користувача.
    """
    rows = await get_user_results(chat_id)

    if not rows:
        await reply_func("📭 У вас ще немає результатів. Пройдіть тест!")
        return

    text = "📊 Ваші результати:\n\n"
    for row in rows:
        test_name, score_percent, completed_at = row
        text += (
            f"📝 {test_name}\n"
            f"✅ Результат: {score_percent}%\n"
            f"📅 Дата: {completed_at}\n\n"
        )
    await reply_func(text)

# =====================
# ОБРОБНИК КНОПОК
# =====================
async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Обробляє натискання всіх inline кнопок.
    """
    query = update.callback_query
    await query.answer()  # підтверджуємо натискання кнопки

    chat_id = str(query.message.chat_id)
    data = query.data  # дані кнопки яку натиснули

    # --- Вибір тесту ---
    if data in ("choose_test1", "choose_test2", "choose_test3"):
        if data == "choose_test1":
            test_key = "test1"
        elif data == "choose_test2":
            test_key = "test2"
        else:
            test_key = "test3"
        await start_test(chat_id, test_key, query, context)

    # --- Відповідь на питання ---
    elif data.startswith("answer_"):
        answer_index = int(data.split("_")[1])
        await process_answer(chat_id, answer_index, query, context)

    # --- Показ результатів ---
    elif data == "show_results":
        await show_user_results(chat_id, query.message.reply_text)

    # --- Повторне проходження ---
    elif data == "restart":
        keyboard = [
            [InlineKeyboardButton("🐍 Основи Python", callback_data="choose_test1")],
            [InlineKeyboardButton("🧠 Загальна ерудиція", callback_data="choose_test2")],
            [InlineKeyboardButton("💻 Комп'ютерні мережі", callback_data="choose_test3")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.message.reply_text(
            "🔄 Оберіть тест для повторного проходження:",
            reply_markup=reply_markup
        )

# =====================
# ПОЧАТОК ТЕСТУ
# =====================
async def start_test(chat_id: str, test_key: str, query, context):
    """
    Завантажує тест та починає його для користувача.
    """
    # Якщо користувач вже проходить тест — зупиняємо попередній
    if chat_id in active_sessions:
        old_engine = active_sessions[chat_id]
        old_engine.finish_test()

    # Завантажуємо питання з YAML
    collection = ItemCollection()
    collection.load_yaml(TESTS[test_key])

    # Створюємо новий Engine для цього користувача
    engine = Engine(collection)
    engine.start_test()

    # Зберігаємо сесію користувача
    active_sessions[chat_id] = engine

    # Запускаємо таймер у фоні
    engine.timeout_task = asyncio.create_task(
        engine.start_timer(timeout_callback, chat_id)
    )

    # Зберігаємо контекст для таймауту
    context.bot_data[f"bot_{chat_id}"] = context.bot

    await query.message.reply_text(
        f"🚀 Починаємо тест: {collection.test_name}\n"
        f"⏱ Час: {collection.time_limit // 60} хвилин\n"
        f"📝 Питань: {collection.total()}\n\n"
        f"Успіхів! 🍀"
    )

    # Надсилаємо перше питання
    await send_question(chat_id, query.message, engine)

# =====================
# НАДСИЛАННЯ ПИТАННЯ
# =====================
async def send_question(chat_id: str, message, engine: Engine):
    """
    Надсилає поточне питання користувачу з кнопками відповідей.
    """
    question = engine.get_current_question()

    if question is None:
        await finish_test(chat_id, message, engine)
        return

    # Перемішуємо варіанти відповідей
    import random
    options_with_index = list(enumerate(question.options))
    random.shuffle(options_with_index)

    # Зберігаємо перемішаний порядок
    engine.shuffled_options = options_with_index

    # Створюємо кнопки для варіантів відповідей
    keyboard = []
    for original_index, option_text in options_with_index:
        keyboard.append([
            InlineKeyboardButton(
                option_text,
                callback_data=f"answer_{original_index}"
            )
        ])

    reply_markup = InlineKeyboardMarkup(keyboard)
    progress = engine.get_progress()
    question_text = f"📊 {progress}\n\n❓ {question.question}"

    # Якщо є зображення — надсилаємо його разом з питанням
    if question.image:
        try:
            with open(question.image, "rb") as photo_file:
                await message.reply_photo(
                    photo=photo_file,
                    caption=question_text,
                    reply_markup=reply_markup
                )
        except Exception as e:
            print(f"⚠️ Помилка завантаження фото: {e}")
            await message.reply_text(
                question_text,
                reply_markup=reply_markup
            )
    else:
        await message.reply_text(
            question_text,
            reply_markup=reply_markup
        )

# =====================
# ОБРОБКА ВІДПОВІДІ
# =====================
async def process_answer(chat_id: str, answer_index: int, query, context):
    """
    Обробляє відповідь користувача та надсилає наступне питання.
    """
    # Перевіряємо чи є активна сесія
    if chat_id not in active_sessions:
        await query.message.reply_text(
            "⚠️ Активного тесту не знайдено. Введіть /start"
        )
        return

    engine = active_sessions[chat_id]

    # Обробляємо відповідь
    is_correct = engine.process_answer(answer_index)

    # Показуємо чи правильна відповідь
    if is_correct:
        await query.message.reply_text("✅ Правильно!")
    else:
        correct = engine.collection.get_item(engine.current_index - 1)
        correct_text = correct.options[correct.answer]
        await query.message.reply_text(
            f"❌ Неправильно!\n"
            f"✅ Правильна відповідь: {correct_text}"
        )

    # Перевіряємо чи є ще питання
    if engine.has_more_questions():
        await send_question(chat_id, query.message, engine)
    else:
        await finish_test(chat_id, query.message, engine)

# =====================
# ЗАВЕРШЕННЯ ТЕСТУ
# =====================
async def finish_test(chat_id: str, message, engine: Engine):
    """
    Завершує тест та зберігає результати.
    """
    engine.finish_test()

    # Отримуємо результати
    report = engine.statistics.generate_report()
    score = engine.statistics.calculate_score()

    # Зберігаємо результати в БД
    user_id = await get_or_create_user(chat_id, "")
    test_id = await get_or_create_test(
        engine.collection.test_name,
        engine.collection.time_limit
    )
    await save_result(user_id, test_id, score)

    # Видаляємо сесію
    if chat_id in active_sessions:
        del active_sessions[chat_id]

    # Кнопки після завершення тесту
    keyboard = [
        [InlineKeyboardButton("🔄 Пройти ще раз", callback_data="restart")],
        [InlineKeyboardButton("📊 Мої результати", callback_data="show_results")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await message.reply_text(
        f"🏁 Тест завершено!\n\n{report}",
        reply_markup=reply_markup
    )

# =====================
# ТАЙМАУТ
# =====================
async def timeout_callback(chat_id: str):
    """
    Викликається коли час тесту вичерпано.
    """
    if chat_id not in active_sessions:
        return

    engine = active_sessions[chat_id]
    score = engine.statistics.calculate_score()

    # Зберігаємо результати в БД
    user_id = await get_or_create_user(chat_id, "")
    test_id = await get_or_create_test(
        engine.collection.test_name,
        engine.collection.time_limit
    )
    await save_result(user_id, test_id, score)

    # Видаляємо сесію
    if chat_id in active_sessions:
        del active_sessions[chat_id]