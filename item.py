import yaml
import random

class Item:
    """
    Клас який представляє одне питання тесту.
    """
    def __init__(self, id, question, options, answer, image=None, audio=None, video=None):
        self.id = id                  # номер питання
        self.question = question      # текст питання
        self.options = options        # список варіантів відповіді
        self.answer = answer          # індекс правильної відповіді
        self.image = image            # (опціонально) зображення
        self.audio = audio            # (опціонально) аудіо
        self.video = video            # (опціонально) відео

    def is_correct(self, user_answer: int) -> bool:
        """
        Перевіряє чи правильна відповідь користувача.
        user_answer — індекс обраного варіанту (0, 1, 2, 3)
        """
        return self.answer == user_answer

    def __repr__(self):
        return f"Item(id={self.id}, question='{self.question}')"
    
class ItemCollection:
    """
    Клас який завантажує питання з YAML файлу
    і керує колекцією питань.
    """
    def __init__(self):
        self.items = []          # список питань
        self.test_name = ""      # назва тесту
        self.time_limit = 0      # ліміт часу в секундах

    def load_yaml(self, filepath: str):
        """
        Завантажує питання з YAML файлу.
        filepath — шлях до файлу наприклад 'tests/test1.yaml'
        """
        with open(filepath, "r", encoding="utf-8") as file:
            data = yaml.safe_load(file)

        self.test_name = data["test_name"]
        self.time_limit = data["time_limit"]

        # Перетворюємо кожне питання зі словника в об'єкт Item
        self.items = []
        for q in data["questions"]:
            item = Item(
                id=q["id"],
                question=q["question"],
                options=q["options"],
                answer=q["answer"],
                image=q.get("image"),    # якщо немає — буде None
                audio=q.get("audio"),
                video=q.get("video")
            )
            self.items.append(item)

    def shuffle(self):
        """
        Перемішує питання у випадковому порядку.
        """
        random.shuffle(self.items)

    def get_item(self, index: int) -> Item:
        """
        Повертає питання за індексом.
        """
        return self.items[index]

    def total(self) -> int:
        """
        Повертає загальну кількість питань.
        """
        return len(self.items)