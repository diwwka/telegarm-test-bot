import asyncio
from item import ItemCollection, Item
from statistics import Statistics

class Engine:
    """
    Клас який керує процесом проведення тесту.
    Відповідає за надсилання питань та обробку відповідей.
    """
    def __init__(self, collection: ItemCollection):
        self.collection = collection                          # колекція питань
        self.statistics = Statistics(collection.total())     # статистика
        self.current_index = 0                               # індекс поточного питання
        self.is_running = False                              # чи йде тест зараз
        self.is_finished = False                             # чи завершений тест
        self.timeout_task = None                             # задача таймауту

    def start_test(self):
        """
        Починає тест — перемішує питання та встановлює стан.
        """
        self.collection.shuffle()
        self.current_index = 0
        self.is_running = True
        self.is_finished = False

    def get_current_question(self) -> Item | None:
        """
        Повертає поточне питання або None якщо тест завершено.
        """
        if self.current_index < self.collection.total():
            return self.collection.get_item(self.current_index)
        return None

    def process_answer(self, user_answer: int) -> bool:
        """
        Обробляє відповідь користувача на поточне питання.
        Повертає True якщо відповідь правильна.
        """
        question = self.get_current_question()
        if question is None:
            return False

        is_correct = question.is_correct(user_answer)

        # Записуємо відповідь в статистику
        self.statistics.record_answer(
            question=question.question,
            user_answer=user_answer,
            correct_answer=question.answer,
            is_correct=is_correct
        )

        # Переходимо до наступного питання
        self.current_index += 1
        return is_correct

    def next_question(self) -> Item | None:
        """
        Повертає наступне питання.
        Якщо питань більше немає — завершує тест.
        """
        question = self.get_current_question()
        if question is None:
            self.finish_test()
        return question

    def finish_test(self):
        """
        Завершує тест та фіксує час.
        """
        self.is_running = False
        self.is_finished = True
        self.statistics.finish()

        # Скасовуємо таймер якщо він ще працює
        if self.timeout_task and not self.timeout_task.done():
            self.timeout_task.cancel()

    def has_more_questions(self) -> bool:
        """
        Перевіряє чи є ще питання.
        """
        return self.current_index < self.collection.total()

    def get_progress(self) -> str:
        """
        Повертає рядок з прогресом тесту.
        Наприклад: 'Питання 3/20'
        """
        return f"Питання {self.current_index + 1}/{self.collection.total()}"

    async def start_timer(self, callback, chat_id):
        """
        Асинхронний таймер — автоматично завершує тест
        після закінчення часу.
        callback — функція яка викликається після тайм-ауту
        chat_id — ID користувача в Telegram
        """
        try:
            await asyncio.sleep(self.collection.time_limit)
            if self.is_running:
                self.finish_test()
                await callback(chat_id)
        except asyncio.CancelledError:
            # Таймер скасовано — тест завершено вчасно
            pass