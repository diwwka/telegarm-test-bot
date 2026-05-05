from datetime import datetime

class Statistics:
    """
    Клас який відстежує відповіді користувача
    та підраховує результати тесту.
    """
    def __init__(self, total_questions: int):
        self.total_questions = total_questions  # загальна кількість питань
        self.correct_answers = 0                # кількість правильних відповідей
        self.wrong_answers = 0                  # кількість неправильних відповідей
        self.answers_log = []                   # історія всіх відповідей
        self.started_at = datetime.now()        # час початку тесту
        self.finished_at = None                 # час завершення тесту

    def record_answer(self, question: str, user_answer: int, 
                      correct_answer: int, is_correct: bool):
        """
        Записує відповідь користувача.
        """
        if is_correct:
            self.correct_answers += 1
        else:
            self.wrong_answers += 1

        # Зберігаємо деталі відповіді в лог
        self.answers_log.append({
            "question": question,
            "user_answer": user_answer,
            "correct_answer": correct_answer,
            "is_correct": is_correct
        })

    def calculate_score(self) -> float:
        """
        Підраховує відсоток правильних відповідей.
        Повертає число від 0.0 до 100.0
        """
        if self.total_questions == 0:
            return 0.0
        return round((self.correct_answers / self.total_questions) * 100, 2)

    def finish(self):
        """
        Фіксує час завершення тесту.
        """
        self.finished_at = datetime.now()

    def get_duration(self) -> int:
        """
        Повертає скільки секунд тривав тест.
        """
        if self.finished_at is None:
            return 0
        delta = self.finished_at - self.started_at
        return int(delta.total_seconds())

    def generate_report(self) -> str:
        """
        Генерує текстовий звіт про результати тесту.
        """
        score = self.calculate_score()
        duration = self.get_duration()
        minutes = duration // 60
        seconds = duration % 60

        # Визначаємо оцінку словами
        if score >= 90:
            grade = "Відмінно! 🏆"
        elif score >= 75:
            grade = "Добре! 👍"
        elif score >= 50:
            grade = "Задовільно 😐"
        else:
            grade = "Потрібно більше практики 📚"

        report = (
            f"📊 Результати тесту:\n"
            f"✅ Правильних відповідей: {self.correct_answers}/{self.total_questions}\n"
            f"❌ Неправильних відповідей: {self.wrong_answers}/{self.total_questions}\n"
            f"📈 Відсоток: {score}%\n"
            f"⏱ Час: {minutes} хв {seconds} сек\n"
            f"🎯 Оцінка: {grade}"
        )
        return report