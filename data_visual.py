"""
Задание 3. Разработка системы улучшенной визуализации данных.

Модуль data_visual.py - новая версия приложения из задания 2 (data_scatter.py).
Класс VisualApp наследует окно ScatterApp и добавляет:
  * кнопки для категориальных колонок (слева и снизу);
  * автоматический выбор типа графика по выбранной паре колонок;
  * выпадающий список из 29 цветовых схем matplotlib, которая применяется
    ко всем типам графиков.

Правила выбора типа графика (x - ось абсцисс, y - ось ординат):
  x и y - одна и та же счётная колонка          -> гистограмма (10 интервалов);
  x и y - одна и та же категориальная колонка   -> круговая диаграмма;
  x - категориальная, y - любая другая          -> столбчатая диаграмма;
  x - счётная, y - категориальная               -> коробочная диаграмма;
  в остальных случаях (две разные счётные)      -> точечная диаграмма.

Индивидуальный параметр: первая буква фамилии «М» -> цветовая схема 'YlOrRd'.
"""

import tkinter as tk
from tkinter import ttk

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import FuncFormatter

import dataset
from data_scatter import MARKER, ScatterApp, column_title, format_tick

# 29 цветовых схем matplotlib, доступных для выбора.
COLORMAPS = [
    "viridis", "plasma", "inferno", "magma", "cividis",
    "Greys", "Purples", "Blues", "Greens", "Oranges", "Reds",
    "YlOrBr", "YlOrRd", "OrRd", "PuRd", "RdPu", "BuPu",
    "GnBu", "PuBu", "YlGnBu", "PuBuGn", "BuGn", "YlGn",
    "binary", "gist_yarg", "spring", "summer", "autumn", "winter",
]

# Схема по умолчанию: фамилия начинается на «М».
DEFAULT_COLORMAP = "YlOrRd"

# Используемая часть шкалы цветов: самые светлые оттенки многих схем
# почти белые и не видны на белом фоне, поэтому начало шкалы пропускается.
COLOR_START, COLOR_END = 0.25, 0.95

# Подписи типов графиков (выводятся в заголовке графика).
CHART_TITLES = {
    "hist": "Гистограмма",
    "pie": "Круговая диаграмма",
    "bar": "Столбчатая диаграмма",
    "box": "Коробочная диаграмма",
    "scatter": "Точечная диаграмма",
}


def value_title(value):
    """Возвращает русское название значения категории."""
    return dataset.VALUE_TITLES.get(value, str(value))


def is_categorical(column):
    """Проверяет, является ли колонка категориальной."""
    return column in dataset.CATEGORICAL_COLUMNS


def chart_kind(x_column, y_column):
    """Определяет тип графика по паре выбранных колонок."""
    x_cat, y_cat = is_categorical(x_column), is_categorical(y_column)
    if x_column == y_column:
        return "pie" if x_cat else "hist"
    if x_cat:
        return "bar"
    if y_cat:
        return "box"
    return "scatter"


class VisualApp(ScatterApp):
    """Окно приложения с несколькими типами графиков и выбором цветовой схемы."""

    FIG_SIZE = (9, 5.5)
    LEFT_BUTTON_WIDTH = 20
    BOTTOM_BUTTON_WIDTH = 12
    BUTTON_WRAP = 110

    def build_interface(self):
        """Добавляет сверху выбор цветовой схемы, остальное - как в задании 2."""
        self.top_frame = tk.Frame(self.root)
        self.top_frame.pack(anchor="w", padx=4, pady=(6, 0))
        tk.Label(self.top_frame, text="Цветовая схема:").pack(side="left")

        self.cmap_var = tk.StringVar(value=DEFAULT_COLORMAP)
        self.cmap_box = ttk.Combobox(
            self.top_frame,
            textvariable=self.cmap_var,
            values=COLORMAPS,
            state="readonly",
            width=14,
        )
        self.cmap_box.pack(side="left", padx=6)
        self.cmap_box.bind("<<ComboboxSelected>>", lambda _event: self.redraw())

        super().build_interface()

    # ---------- цвета ----------

    def colors(self, count):
        """Возвращает count цветов, равномерно взятых из выбранной схемы."""
        cmap = plt.get_cmap(self.cmap_var.get())
        return cmap(np.linspace(COLOR_START, COLOR_END, count))

    def colors_for(self, fractions):
        """Цвета для значений от 0 до 1 (используется для точек)."""
        cmap = plt.get_cmap(self.cmap_var.get())
        return cmap(COLOR_START + (COLOR_END - COLOR_START) * np.asarray(fractions))

    # ---------- построение графиков ----------

    def make_figure(self):
        """Строит график нужного типа для выбранной пары колонок."""
        kind = chart_kind(self.x_column, self.y_column)
        figure, axes = plt.subplots(figsize=self.FIG_SIZE)
        draw = {
            "hist": self.draw_hist,
            "pie": self.draw_pie,
            "bar": self.draw_bar,
            "box": self.draw_box,
            "scatter": self.draw_scatter,
        }[kind]
        draw(axes)
        axes.set_title(CHART_TITLES[kind], fontsize=12)
        figure.tight_layout()
        return figure

    def draw_scatter(self, axes):
        """Точечная диаграмма. Цвет точки зависит от того, насколько велико
        её значение по оси y относительно остальных (процентиль)."""
        x = self.data[self.x_column]
        y = self.data[self.y_column]
        axes.scatter(x, y, marker=MARKER, s=40, color=self.colors_for(y.rank(pct=True)))
        axes.set_xlabel(column_title(self.x_column), fontsize=12)
        axes.set_ylabel(column_title(self.y_column), fontsize=12)
        axes.xaxis.set_major_formatter(FuncFormatter(format_tick))
        axes.yaxis.set_major_formatter(FuncFormatter(format_tick))

    def draw_hist(self, axes):
        """Гистограмма: диапазон значений делится на 10 равных интервалов."""
        _counts, _edges, patches = axes.hist(
            self.data[self.x_column], bins=10, edgecolor="white"
        )
        for patch, color in zip(patches, self.colors(len(patches))):
            patch.set_facecolor(color)
        axes.set_xlabel(column_title(self.x_column), fontsize=12)
        axes.set_ylabel("Число записей", fontsize=12)
        axes.xaxis.set_major_formatter(FuncFormatter(format_tick))

    def draw_pie(self, axes):
        """Круговая диаграмма: доля записей в каждой категории."""
        counts = self.data[self.x_column].value_counts()
        labels = [value_title(value) for value in counts.index]
        wedges, _texts, _autotexts = axes.pie(
            counts.values,
            colors=self.colors(len(counts)),
            autopct=lambda pct: f"{pct:.1f}%" if pct >= 3 else "",
            startangle=90,
            counterclock=False,
            wedgeprops={"edgecolor": "white"},
            pctdistance=0.75,
        )
        # Подписи категорий выводятся в легенде, чтобы не накладывались.
        axes.legend(
            wedges,
            [f"{label} ({count})" for label, count in zip(labels, counts.values)],
            title=column_title(self.x_column),
            loc="center left",
            bbox_to_anchor=(1, 0.5),
            fontsize=9,
        )
        axes.axis("equal")

    def draw_bar(self, axes):
        """Столбчатая диаграмма: сколько записей в каждой категории оси x."""
        counts = self.data[self.x_column].value_counts()
        labels = [value_title(value) for value in counts.index]
        bars = axes.bar(labels, counts.values, color=self.colors(len(counts)))
        axes.bar_label(bars, fontsize=8)
        axes.set_xlabel(column_title(self.x_column), fontsize=12)
        axes.set_ylabel("Число записей", fontsize=12)
        if len(labels) > 4:
            axes.tick_params(axis="x", labelrotation=45, labelsize=8)
            for label in axes.get_xticklabels():
                label.set_horizontalalignment("right")

    def draw_box(self, axes):
        """Коробочная диаграмма: распределение значений колонки x
        (по квартилям) отдельно для каждой категории колонки y."""
        categories = self.data[self.y_column].value_counts().index
        groups = [
            self.data.loc[self.data[self.y_column] == category, self.x_column]
            for category in categories
        ]
        try:  # новые версии matplotlib
            boxes = axes.boxplot(groups, orientation="horizontal", patch_artist=True)
        except TypeError:  # старые версии matplotlib
            boxes = axes.boxplot(groups, vert=False, patch_artist=True)
        for box, color in zip(boxes["boxes"], self.colors(len(groups))):
            box.set_facecolor(color)
        for median in boxes["medians"]:
            median.set_color("black")  # медиана видна при любой схеме
        axes.set_yticks(
            range(1, len(categories) + 1),
            [value_title(category) for category in categories],
            fontsize=8 if len(categories) > 6 else 10,
        )
        axes.set_xlabel(column_title(self.x_column), fontsize=12)
        axes.set_ylabel(column_title(self.y_column), fontsize=12)
        axes.xaxis.set_major_formatter(FuncFormatter(format_tick))


def plot_columns():
    """Колонки для кнопок: счётные и категориальные, в порядке датасета."""
    allowed = dataset.NUMERIC_COLUMNS + dataset.CATEGORICAL_COLUMNS
    return [column for column in dataset.df.columns if column in allowed]


def main():
    root = tk.Tk()
    root.resizable(False, False)
    VisualApp(root, dataset.df, plot_columns())
    root.mainloop()


if __name__ == "__main__":
    main()
