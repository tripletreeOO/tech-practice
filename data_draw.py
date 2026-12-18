"""
Задание 4. Разработка системы модификации визуализаций данных.

Модуль data_draw.py - следующая версия приложения из задания 3
(data_visual.py). Класс DrawApp наследует окно VisualApp и добавляет
инструменты ручного рисования поверх графика:
  * кнопка «Рисование» включает и выключает режим рисования
    (во включённом состоянии кнопка вдавлена, курсор - карандаш);
  * цветной квадратик показывает текущий цвет кисти и открывает
    стандартное окно выбора цвета tkinter;
  * поле «Толщина» задаёт размер квадратика кисти в пикселях;
  * Ctrl+Z отменяет последнюю нарисованную линию;
  * нарисованное сохраняется в файл вместе с графиком.

Режим рисования выключается: повторным нажатием кнопки, правой кнопкой мыши,
выбором другой колонки кнопками слева или снизу.

Индивидуальные параметры (студ. ID 70245682):
  рекурсивная сумма цифр: 7+0+2+4+5+6+8+2 = 34, 3+4 = 7;
  толщина линии по умолчанию: 7 // 2 + 5 = 3 + 5 = 8;
  цвет кисти по умолчанию: последние 6 цифр ID 245682 ->
  R = 24, G = 56, B = 82 -> RGB(24, 56, 82) = #183852.
"""

import sys
import tkinter as tk
from tkinter import colorchooser

from PIL import ImageDraw

import dataset
from data_visual import VisualApp, plot_columns

# Значения по умолчанию, рассчитанные по студенческому ID.
DEFAULT_WIDTH = 8
DEFAULT_COLOR = (24, 56, 82)

MIN_WIDTH, MAX_WIDTH = 1, 50

# Цвета кнопки режима рисования: обычное и включённое (вдавленное) состояние.
TOGGLE_OFF_BG = "#e6e6e6"
TOGGLE_ON_BG = "#a9c4e8"


def rgb_to_hex(rgb):
    """(24, 56, 82) -> '#183852'."""
    return "#{:02x}{:02x}{:02x}".format(*rgb)


class DrawApp(VisualApp):
    """Окно приложения с режимом ручного рисования на графике."""

    def __init__(self, root, data, columns):
        self.drawing_mode = False  # включён ли режим рисования
        self.stroke_active = False  # удерживается ли сейчас кнопка мыши
        self.brush_color = DEFAULT_COLOR
        self.last_point = None  # предыдущая точка текущей линии
        self.stroke_count = 0  # номер линии (для тега на холсте)
        self.undo_tag = None  # тег последней законченной линии на холсте
        self.undo_image = None  # картинка графика до последней линии
        self.image_before_stroke = None
        super().__init__(root, data, columns)
        self.bind_events()

    # ---------- интерфейс ----------

    def build_interface(self):
        """Добавляет в верхнюю панель инструменты рисования."""
        super().build_interface()  # верхняя панель создаётся в VisualApp

        tk.Frame(self.top_frame, width=24).pack(side="left")

        # Кнопка-переключатель режима. Сделана на основе Label, потому что
        # у Label рельеф (вдавленность) и цвет фона работают на любой ОС,
        # а у системной кнопки macOS - нет.
        self.draw_button = tk.Label(
            self.top_frame,
            text="Рисование",
            relief="raised",
            borderwidth=2,
            bg=TOGGLE_OFF_BG,
            fg="black",
            padx=10,
            pady=2,
            cursor="hand2",
        )
        self.draw_button.pack(side="left")
        self.draw_button.bind("<Button-1>", lambda _event: self.toggle_drawing())

        # Кнопка выбора цвета: цветной квадратик текущего цвета кисти.
        tk.Label(self.top_frame, text="Цвет:").pack(side="left", padx=(14, 4))
        self.color_button = tk.Canvas(
            self.top_frame,
            width=22,
            height=22,
            highlightthickness=1,
            highlightbackground="gray50",
            cursor="hand2",
        )
        self.color_square = self.color_button.create_rectangle(
            2, 2, 22, 22, fill=rgb_to_hex(self.brush_color), outline=""
        )
        self.color_button.pack(side="left")
        self.color_button.bind("<Button-1>", lambda _event: self.choose_color())

        # Толщина линии (размер квадратика кисти в пикселях).
        tk.Label(self.top_frame, text="Толщина:").pack(side="left", padx=(14, 4))
        self.width_var = tk.StringVar(value=str(DEFAULT_WIDTH))
        self.width_box = tk.Spinbox(
            self.top_frame,
            from_=MIN_WIDTH,
            to=MAX_WIDTH,
            textvariable=self.width_var,
            width=4,
        )
        self.width_box.pack(side="left")

    def bind_events(self):
        """Привязывает обработчики мыши и клавиатуры."""
        # Рисование - только над холстом с графиком.
        self.canvas.bind("<ButtonPress-1>", self.on_press)
        self.canvas.bind("<B1-Motion>", self.on_motion)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)

        # Правая кнопка мыши выключает режим рисования
        # (на macOS это Button-2, в Windows и Linux - Button-3).
        right_buttons = ["<Button-2>", "<Button-3>"] if sys.platform == "darwin" else ["<Button-3>"]
        for sequence in right_buttons:
            self.root.bind(sequence, lambda _event: self.stop_drawing())

        # Отмена последней линии: Ctrl+Z (в т.ч. с Caps Lock и в русской раскладке).
        for sequence in ("<Control-z>", "<Control-Z>", "<Control-Cyrillic_ya>", "<Control-Cyrillic_YA>"):
            try:
                self.root.bind(sequence, lambda _event: self.undo())
            except tk.TclError:
                pass  # раскладка не поддерживается - пропускаем

    # ---------- режим рисования ----------

    def toggle_drawing(self):
        """Нажатие кнопки «Рисование»: включает или выключает режим."""
        if self.drawing_mode:
            self.stop_drawing()
        else:
            self.start_drawing()

    def start_drawing(self):
        """Включает режим: кнопка вдавлена, курсор над графиком - карандаш."""
        self.drawing_mode = True
        self.draw_button.config(relief="sunken", bg=TOGGLE_ON_BG)
        self.canvas.config(cursor="pencil")

    def stop_drawing(self):
        """Выключает режим и возвращает кнопку и курсор в исходное состояние."""
        if self.stroke_active:
            self.finish_stroke()
        self.drawing_mode = False
        self.draw_button.config(relief="raised", bg=TOGGLE_OFF_BG)
        self.canvas.config(cursor="")

    def select_x(self, column):
        """Смена колонки оси x также выключает режим рисования."""
        self.stop_drawing()
        super().select_x(column)

    def select_y(self, column):
        """Смена колонки оси y также выключает режим рисования."""
        self.stop_drawing()
        super().select_y(column)

    def redraw(self):
        """Новый график - нарисованное на старом отменить уже нельзя."""
        super().redraw()
        self.undo_tag = None
        self.undo_image = None

    # ---------- настройки кисти ----------

    def choose_color(self):
        """Открывает стандартное окно выбора цвета tkinter."""
        rgb, _hex = colorchooser.askcolor(
            color=rgb_to_hex(self.brush_color), title="Выбор цвета кисти", parent=self.root
        )
        if rgb is not None:  # None - пользователь нажал «Отмена»
            self.brush_color = tuple(int(value) for value in rgb)
            self.color_button.itemconfig(self.color_square, fill=rgb_to_hex(self.brush_color))

    def brush_width(self):
        """Текущая толщина кисти (некорректный ввод заменяется допустимым)."""
        try:
            width = int(self.width_var.get())
        except ValueError:
            width = DEFAULT_WIDTH
        width = max(MIN_WIDTH, min(MAX_WIDTH, width))
        self.width_var.set(str(width))
        return width

    # ---------- рисование линии ----------

    def on_press(self, event):
        """Левая кнопка нажата над графиком: начинается новая линия."""
        if not self.drawing_mode:
            return
        self.stroke_active = True
        self.stroke_count += 1
        self.stroke_tag = f"stroke{self.stroke_count}"
        self.stroke_width = self.brush_width()
        self.stroke_hex = rgb_to_hex(self.brush_color)
        self.image_before_stroke = self.image.copy()  # для отмены линии
        self.pen = ImageDraw.Draw(self.image)
        self.last_point = (event.x, event.y)
        self.draw_square(event.x, event.y)

    def on_motion(self, event):
        """Мышь движется с нажатой кнопкой: линия продолжается."""
        if not self.stroke_active:
            return
        x0, y0 = self.last_point
        x1, y1 = event.x, event.y
        # Между соседними событиями мыши рисуем промежуточные квадратики,
        # чтобы при быстром движении линия оставалась сплошной.
        distance = max(abs(x1 - x0), abs(y1 - y0))
        step = max(1, self.stroke_width // 3)
        count = max(1, distance // step)
        for i in range(1, count + 1):
            self.draw_square(x0 + (x1 - x0) * i / count, y0 + (y1 - y0) * i / count)
        self.last_point = (x1, y1)

    def on_release(self, _event):
        """Кнопка отпущена: линия закончена."""
        if self.stroke_active:
            self.finish_stroke()

    def finish_stroke(self):
        """Запоминает законченную линию как последнюю (для Ctrl+Z)."""
        self.stroke_active = False
        self.undo_tag = self.stroke_tag
        self.undo_image = self.image_before_stroke
        self.image_before_stroke = None

    def draw_square(self, x, y):
        """Рисует квадратик кисти с центром в точке (x, y) -
        на холсте (видно сразу) и на картинке графика (попадёт в файл)."""
        size = self.stroke_width
        left = int(round(x - size / 2))
        top = int(round(y - size / 2))
        self.canvas.create_rectangle(
            left, top, left + size, top + size,
            fill=self.stroke_hex, outline="", tags=self.stroke_tag,
        )
        self.pen.rectangle(
            [left, top, left + size - 1, top + size - 1], fill=self.brush_color
        )

    def undo(self):
        """Ctrl+Z: отменяет только последнюю законченную линию."""
        if self.stroke_active or self.undo_tag is None:
            return  # во время рисования линии отмена не работает
        self.canvas.delete(self.undo_tag)
        self.image = self.undo_image
        self.undo_tag = None
        self.undo_image = None


def main():
    root = tk.Tk()
    root.resizable(False, False)
    DrawApp(root, dataset.df, plot_columns())
    root.mainloop()


if __name__ == "__main__":
    main()
