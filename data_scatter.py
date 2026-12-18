"""
Задание 2. Разработка системы первичной визуализации данных.

Модуль data_scatter.py импортирует модуль dataset (задание 1) и при прямом
запуске открывает окно приложения с точечной диаграммой по двум выбранным
счётным колонкам набора данных.

Устройство:
  * график строится библиотекой matplotlib в памяти (без отдельного окна);
  * готовый график превращается в картинку (PIL.Image);
  * картинка выводится на холст tkinter.Canvas.
Кнопки слева выбирают колонку для оси ординат (y), кнопки снизу - для оси
абсцисс (x). Кнопка «Сохранить» записывает текущий график в файл
graphЧЧ_ММ_СС.png.

Индивидуальный параметр: студ. ID 70245682,
рекурсивная сумма цифр 7+0+2+4+5+6+8+2 = 34, 3+4 = 7 -> маркер №7 «звезда» ('*').
"""

import io
import os
import tkinter as tk
from datetime import datetime

import matplotlib

matplotlib.use("Agg")  # рисуем только в память, без собственных окон matplotlib
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from PIL import Image, ImageTk

import dataset

# Стиль маркера, рассчитанный по студенческому ID (стиль №7 - звезда).
MARKER = "*"

# Разрешение графика: размер в пикселях = размер фигуры (дюймы) * FIG_DPI.
FIG_DPI = 100

# Папка, куда сохраняются картинки графиков (рядом с программой).
SAVE_DIR = os.path.dirname(os.path.abspath(__file__))


def column_title(column):
    """Возвращает русское название колонки для интерфейса."""
    return dataset.COLUMN_TITLES.get(column, column)


def format_tick(value, _position):
    """Подписи делений осей: миллионы - сокращённо, тысячи - с пробелами."""
    if abs(value) >= 1_000_000:
        return f"{value / 1_000_000:g} млн"
    if abs(value) >= 1000:
        return f"{value:,.0f}".replace(",", " ")
    return f"{value:g}"


def figure_to_image(figure):
    """Переводит фигуру matplotlib в картинку PIL и закрывает фигуру."""
    buffer = io.BytesIO()
    figure.savefig(buffer, format="png", dpi=FIG_DPI)
    plt.close(figure)  # освобождаем память, фигура больше не нужна
    buffer.seek(0)
    return Image.open(buffer).convert("RGB")


class ScatterApp:
    """Окно приложения с точечной диаграммой."""

    # Параметры внешнего вида (наследники могут их переопределить).
    FIG_SIZE = (7, 5)  # размер графика в дюймах
    LEFT_BUTTON_WIDTH = 18  # ширина кнопок слева (в символах)
    BOTTOM_BUTTON_WIDTH = 16  # ширина кнопок снизу (в символах)
    BUTTON_WRAP = 0  # перенос длинных подписей кнопок (0 - без переноса)

    def __init__(self, root, data, columns):
        self.root = root
        self.data = data
        self.columns = columns  # колонки, для которых выводятся кнопки

        # Изначально: x - первая колонка, y - вторая.
        self.x_column = columns[0]
        self.y_column = columns[1] if len(columns) > 1 else columns[0]

        self.image = None  # текущий график как картинка PIL
        self.photo = None  # та же картинка в формате tkinter (храним ссылку!)

        self.root.title("Визуализация данных о продажах")
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.build_interface()
        self.redraw()

    # ---------- интерфейс ----------

    def build_interface(self):
        """Размещает элементы окна по сетке 2 x 2 внутри рамки body."""
        width, height = self.FIG_SIZE[0] * FIG_DPI, self.FIG_SIZE[1] * FIG_DPI
        self.body = tk.Frame(self.root)
        self.body.pack()

        # Слева: кнопки выбора колонки для оси y.
        self.left_frame = tk.Frame(self.body)
        self.left_frame.grid(row=0, column=0, sticky="n", padx=4, pady=4)
        for column in self.columns:
            tk.Button(
                self.left_frame,
                text=column_title(column),
                width=self.LEFT_BUTTON_WIDTH,
                command=lambda c=column: self.select_y(c),
            ).pack(fill="x", pady=1)

        # По центру: холст, на который выводится картинка графика.
        self.canvas = tk.Canvas(
            self.body, width=width, height=height, bg="white", highlightthickness=0
        )
        self.canvas.grid(row=0, column=1, padx=4, pady=4)

        # Снизу слева: кнопка сохранения.
        self.save_button = tk.Button(self.body, text="Сохранить", command=self.save)
        self.save_button.grid(row=1, column=0, sticky="w", padx=4, pady=4)

        # Снизу: кнопки выбора колонки для оси x.
        self.bottom_frame = tk.Frame(self.body)
        self.bottom_frame.grid(row=1, column=1, sticky="w", padx=4, pady=4)
        for column in self.columns:
            tk.Button(
                self.bottom_frame,
                text=column_title(column),
                width=self.BOTTOM_BUTTON_WIDTH,
                wraplength=self.BUTTON_WRAP,
                command=lambda c=column: self.select_x(c),
            ).pack(side="left", padx=1)

        # Строка состояния: сообщает, куда сохранён график.
        self.status = tk.Label(self.body, text="", anchor="w")  # цвет текста - системный
        self.status.grid(row=2, column=0, columnspan=2, sticky="we", padx=4)

    # ---------- обработчики кнопок ----------

    def select_x(self, column):
        """Выбор колонки для оси абсцисс."""
        self.x_column = column
        self.redraw()

    def select_y(self, column):
        """Выбор колонки для оси ординат."""
        self.y_column = column
        self.redraw()

    # ---------- построение графика ----------

    def make_figure(self):
        """Строит точечную диаграмму по выбранной паре колонок."""
        figure, axes = plt.subplots(figsize=self.FIG_SIZE)
        axes.scatter(
            self.data[self.x_column], self.data[self.y_column], marker=MARKER, s=40
        )
        axes.set_xlabel(column_title(self.x_column), fontsize=12)
        axes.set_ylabel(column_title(self.y_column), fontsize=12)
        axes.xaxis.set_major_formatter(FuncFormatter(format_tick))
        axes.yaxis.set_major_formatter(FuncFormatter(format_tick))
        figure.tight_layout()
        return figure

    def redraw(self):
        """Перестраивает график и выводит его на холст."""
        self.image = figure_to_image(self.make_figure())
        self.photo = ImageTk.PhotoImage(self.image)
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, image=self.photo, anchor="nw")

    # ---------- сохранение и закрытие ----------

    def save(self):
        """Сохраняет текущий график в файл graphЧЧ_ММ_СС.png."""
        filename = datetime.now().strftime("graph%H_%M_%S.png")
        path = os.path.join(SAVE_DIR, filename)
        self.image.save(path)
        self.status.config(text=f"График сохранён: {filename}")

    def close(self):
        """Корректно закрывает окно и завершает программу."""
        plt.close("all")
        self.root.quit()
        self.root.destroy()


def main():
    root = tk.Tk()
    root.resizable(False, False)
    ScatterApp(root, dataset.df, dataset.NUMERIC_COLUMNS)
    root.mainloop()


if __name__ == "__main__":
    main()
