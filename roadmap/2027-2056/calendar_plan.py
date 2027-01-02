"""Generate UTF-8 TSV for SnowPiercer. Python 3.9+, no dependencies."""
import csv
import sys
from datetime import date, timedelta
from pathlib import Path

START = date(2027, 1, 1)
END = date(2056, 12, 31)
TEAMS = (
    ("Smart Agriculture", "Animal Welfare & Veterinary", "Food Safety"),
    ("Marketplace", "Payments & Finance", "Drone Delivery"),
    ("Energy", "Life Support", "Water Management"),
    ("Livestock Management", "Aquaculture", "Poultry Management"),
    ("TrainOS", "Security", "Integration & Operations"),
    ("Feed Production", "Food Processing", "Quality Control"),
    ("AI / Cognition", "AI Product Design", "Digital Twin"),
    ("RailSystem", "Logistics", "SnowPiercer Island"),
    ("Robotics", "Android Engineering", "Android Operating System"),
    ("Robotic Vision", "Autonomous Maintenance", "Autonomous Safety"),
    ("Smart Manufacturing", "Robotic Manufacturing", "Autonomous Construction"),
    ("Waste & Recycling", "Swarm Coordination", "Research & Development AI"),
)
AREAS = tuple(area for group in TEAMS for area in group) + (
    "HIVE Station Infrastructure", "HIVE Drone Transportation",
)


def daily_areas(index):
    start = 3 * (index - 1)
    return tuple(AREAS[i % len(AREAS)] for i in range(start, start + 3))


MONTHS = (
    "Источники и идентичность", "Жизненный цикл", "Границы доступа",
    "Свежесть наблюдений", "Повтор и конкуренция", "Отказ и восстановление",
    "Ресурсный баланс", "Качество и благополучие", "Прослеживаемость",
    "Обмен между модулями", "Нагрузка и сезонность", "Повторная приёмка",
)
PAIRS = (
    ("Зарегистрировать входные данные", "Выявлять конфликт версий"),
    ("Рассчитать состояние", "Объяснять отклонение от нормы"),
    ("Передать результат соседнему модулю", "Обрабатывать потерю сообщения"),
    ("Сохранить контрольную точку", "Восстановить без двойного эффекта"),
    ("Измерять результат", "Сопоставить результат с эталоном"),
)
FIRST = (
    "Каталог девяти версий", "Различия архивного каталога и Git",
    "Трассировка требований v107", "Разделение модели и наблюдений ОС",
    "Проверка аудита решений", "Ограничение разрешений симуляции",
    "Паспорт и срок партии", "Блокировка по благополучию животных",
    "Зона и масса доставки", "Исключительное резервирование партии",
    "Сверка тестовой оплаты", "Повторная проверка и однократная отправка",
)
NEXT = (
    "Реестр собственных площадок. Неизвестный источник блокирует партию",
    "Связать урожай с площадкой. Повторный номер не увеличивает остаток",
    "Связать отчёт с видом и площадкой. Чужой отчёт отклоняется",
    "Записать причины тревог. Пропущенный замер отличим от нарушения",
    "Отзыв партии. Заблокировать резервирование и отправку после оплаты",
    "Найти связанные заказы и исключить повторную запись об отзыве",
)


def rows():
    with Path(__file__).with_name("years.tsv").open(encoding="utf-8") as file:
        years = {int(r["year"]): r for r in csv.DictReader(file, delimiter="\t")}
    day = START
    number = 0
    while day <= END:
        index = (day - START).days
        groups = daily_areas(index) if index else (
            "Integration & Operations", "TrainOS", "Security",
            "Agro simulation", "Order simulation", "Delivery simulation")
        for slot in range(len(groups) * 2):
            number += 1
            if index < 2:
                title = (FIRST if index == 0 else NEXT)[slot]
            else:
                pair = PAIRS[((day.day - 1) // 7 + day.year - 2027) % len(PAIRS)]
                title = pair[slot % 2]
            yield (day.isoformat(), f"SP-{number:05}", groups[slot // 2], title,
                   MONTHS[day.month - 1], years[day.year]["target"],
                   f"SP-{number-1:05}" if slot % 2 else "",
                   "launch" if not index else "plan")
        day += timedelta(days=1)


if __name__ == "__main__":
    writer = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    writer.writerow(("date", "id", "area", "task", "month", "year_goal", "requires", "type"))
    writer.writerows(rows())
