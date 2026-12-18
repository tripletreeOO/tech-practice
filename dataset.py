"""
Задание 1. Подготовка данных к работе.

Модуль dataset.py при импорте загружает файл dataset.csv (вариант 12,
продажи офисных товаров) в глобальную переменную df.
При прямом запуске модуль выводит сводную информацию о наборе данных
в консоль и дублирует её в файл report.txt (кодировка utf-8).
"""

import io
import os

import pandas as pd

# Папка, в которой лежит этот модуль: dataset.csv ищется рядом с ним,
# поэтому программа работает при запуске из любой текущей директории.
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATASET_PATH = os.path.join(BASE_DIR, "dataset.csv")
REPORT_PATH = os.path.join(BASE_DIR, "report.txt")

# Счётные колонки: для них имеет смысл сложение и средние значения.
NUMERIC_COLUMNS = ["order_quantity", "sales", "discount", "discount_value"]

# Категориальные колонки: значение выбирается из заранее заданного набора,
# сложение значений смысла не имеет.
CATEGORICAL_COLUMNS = ["order_status", "product_category", "product_sub_category"]

# Русские подписи колонок для интерфейса (используются в заданиях 2-4).
COLUMN_TITLES = {
    "order_status": "Статус заказа",
    "customer": "Покупатель",
    "order_date": "Дата заказа",
    "order_quantity": "Количество",
    "sales": "Сумма продажи",
    "discount": "Скидка",
    "discount_value": "Сумма скидки",
    "product_category": "Категория товара",
    "product_sub_category": "Подкатегория товара",
}

# Русские названия значений категориальных колонок (для подписей на графиках).
VALUE_TITLES = {
    # order_status - статус заказа
    "Order Finished": "Выполнен",
    "Order Returned": "Возвращён",
    "Order Cancelled": "Отменён",
    # product_category - категория товара
    "Office Supplies": "Канцтовары",
    "Technology": "Техника",
    "Furniture": "Мебель",
    # product_sub_category - подкатегория товара
    "Paper": "Бумага",
    "Binders & Binder Accessories": "Папки и скоросшиватели",
    "Computer Peripherals": "Компьютерная периферия",
    "Office Furnishings": "Офисный интерьер",
    "Telephones & Communication": "Телефоны и связь",
    "Appliances": "Бытовая техника",
    "Pens & Art Supplies": "Ручки и принадлежности",
    "Chairs & Chairmats": "Кресла и коврики",
    "Storage & Organization": "Хранение и органайзеры",
    "Labels": "Этикетки",
    "Office Machines": "Оргтехника",
    "Tables": "Столы",
    "Envelopes": "Конверты",
    "Bookcases": "Книжные шкафы",
    "Rubber Bands": "Резинки",
    "Scissors, Rulers & Trimmers": "Ножницы и линейки",
    "Copiers & Fax": "Копиры и факсы",
}


def load_dataset(path=DATASET_PATH):
    """Загружает CSV-файл в DataFrame.

    Безымянная первая колонка (служебный индекс из исходной выгрузки)
    используется как индекс таблицы и не считается колонкой данных.
    """
    data = pd.read_csv(path)
    first = data.columns[0]
    if str(first).startswith("Unnamed"):
        data = data.set_index(first)
        data.index.name = None
    return data


# Глобальное значение с исходным набором данных.
df = load_dataset()


def build_report(data):
    """Формирует список текстовых блоков отчёта о наборе данных."""
    blocks = []

    # 1. Количество строк и колонок.
    blocks.append(str(data.shape))

    # 2. Типы данных в колонках (стандартная распечатка pandas).
    buffer = io.StringIO()
    data.info(buf=buffer)
    blocks.append(buffer.getvalue().rstrip())

    # 3. Количество незаполненных ячеек в каждой колонке (даже если 0).
    blocks.append(data.isna().sum().to_string())

    # 4. Базовая статистика по счётным колонкам.
    lines = ["Колонка>\tсреднее\tмедиана\tотклонение"]
    for column in NUMERIC_COLUMNS:
        values = data[column]
        lines.append(
            f"{column}>\t{values.mean():.2f};\t{values.median():.2f};\t{values.std():.2f}"
        )
    blocks.append("\n".join(lines))

    # 5. Уникальные значения и их частота в категориальных колонках.
    for column in CATEGORICAL_COLUMNS:
        blocks.append(str(data[column].value_counts()))

    return blocks


def main():
    """Выводит отчёт в консоль и сохраняет его копию в report.txt."""
    report = "\n\n".join(build_report(df)) + "\n"
    print(report)
    with open(REPORT_PATH, "w", encoding="utf-8") as file:
        file.write(report)


# Распечатки выполняются только при прямом запуске модуля,
# при импорте (import dataset) ничего не выводится.
if __name__ == "__main__":
    main()
