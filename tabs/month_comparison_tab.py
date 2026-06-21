from __future__ import annotations

import pandas as pd
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QComboBox, QGridLayout, QGroupBox, QLabel, QSplitter, QTableView, QVBoxLayout, QWidget

from .common import METRIC_LABELS, MONTH_NAMES, PandasTableModel, add_hover, aggregate_name


class MonthComparisonTab(QWidget):
    def __init__(self, df: pd.DataFrame, years: list[int]):
        super().__init__()
        self.df = df
        self.years = years
        self._hover_cursor = None

        layout = QVBoxLayout(self)

        controls = QGroupBox("Compare Same Month Across Two Years")
        controls_layout = QGridLayout(controls)

        self.month_combo = QComboBox()
        self.year_a_combo = QComboBox()
        self.year_b_combo = QComboBox()
        self.metric_combo = QComboBox()

        for month in range(1, 13):
            month_label = f"{month:02d} - {MONTH_NAMES[month]}"
            self.month_combo.addItem(month_label, month)

        for metric, label in METRIC_LABELS.items():
            self.metric_combo.addItem(f"{metric} - {label}", metric)

        for year in self.years:
            self.year_a_combo.addItem(str(year), year)
            self.year_b_combo.addItem(str(year), year)

        for widget in [self.month_combo, self.year_a_combo, self.year_b_combo, self.metric_combo]:
            widget.currentIndexChanged.connect(self.update_view)

        controls_layout.addWidget(QLabel("Month:"), 0, 0)
        controls_layout.addWidget(self.month_combo, 0, 1)
        controls_layout.addWidget(QLabel("Year A:"), 0, 2)
        controls_layout.addWidget(self.year_a_combo, 0, 3)
        controls_layout.addWidget(QLabel("Year B:"), 0, 4)
        controls_layout.addWidget(self.year_b_combo, 0, 5)
        controls_layout.addWidget(QLabel("Metric:"), 0, 6)
        controls_layout.addWidget(self.metric_combo, 0, 7)

        layout.addWidget(controls)

        splitter = QSplitter(Qt.Vertical)

        chart_widget = QWidget()
        chart_layout = QVBoxLayout(chart_widget)
        self.figure = Figure(figsize=(10, 6), tight_layout=True)
        self.canvas = FigureCanvas(self.figure)
        chart_layout.addWidget(self.canvas)
        splitter.addWidget(chart_widget)

        table_widget = QWidget()
        table_layout = QVBoxLayout(table_widget)
        self.summary_label = QLabel()
        table_layout.addWidget(self.summary_label)

        self.table_model = PandasTableModel(pd.DataFrame())
        table = QTableView()
        table.setModel(self.table_model)
        table.horizontalHeader().setStretchLastSection(True)
        table.verticalHeader().setVisible(False)
        table_layout.addWidget(table)
        splitter.addWidget(table_widget)

        splitter.setSizes([480, 300])
        layout.addWidget(splitter)

        if self.years:
            self.year_a_combo.setCurrentText(str(self.years[-1]))
            self.year_b_combo.setCurrentText(str(self.years[0]))
            self.month_combo.setCurrentIndex(5)
            self.update_view()

    def update_view(self) -> None:
        month = self.month_combo.currentData()
        year_a = self.year_a_combo.currentData()
        year_b = self.year_b_combo.currentData()
        metric = self.metric_combo.currentData()
        if None in (month, year_a, year_b, metric):
            return

        a_df = self.df[(self.df["year"] == int(year_a)) & (self.df["month"] == int(month))].sort_values("day")
        b_df = self.df[(self.df["year"] == int(year_b)) & (self.df["month"] == int(month))].sort_values("day")

        label_a = f"{MONTH_NAMES[int(month)]} {year_a}"
        label_b = f"{MONTH_NAMES[int(month)]} {year_b}"

        if a_df.empty or b_df.empty:
            self.summary_label.setText(f"Missing data: {label_a} vs {label_b}")
            self.table_model.set_dataframe(pd.DataFrame())
            self.figure.clear()
            self.canvas.draw_idle()
            return

        merged = pd.merge(
            a_df[["day", metric]].rename(columns={metric: label_a}),
            b_df[["day", metric]].rename(columns={metric: label_b}),
            on="day",
            how="outer",
        ).sort_values("day")
        merged["Difference (A-B)"] = merged[label_a] - merged[label_b]
        merged = merged.rename(columns={"day": "Day"})
        self.table_model.set_dataframe(merged)

        a_series = a_df[metric].dropna()
        b_series = b_df[metric].dropna()
        metric_label = METRIC_LABELS[metric]
        self.summary_label.setText(
            f"Comparing {metric_label}: {label_a} vs {label_b} | "
            f"Mean difference {(a_series.mean() - b_series.mean()):.2f}"
        )

        self.figure.clear()
        ax_line = self.figure.add_subplot(211)
        ax_bar = self.figure.add_subplot(212)

        line_a = ax_line.plot(a_df["day"], a_df[metric], marker="o", linewidth=1.4, label=label_a)[0]
        line_b = ax_line.plot(b_df["day"], b_df[metric], marker="o", linewidth=1.4, label=label_b)[0]
        ax_line.set_title(f"Daily {metric_label} Comparison")
        ax_line.set_xlabel("Day of Month")
        ax_line.set_ylabel(metric_label)
        ax_line.grid(True, alpha=0.3)
        ax_line.legend(loc="best")

        agg_mode = aggregate_name(metric)
        if agg_mode == "sum":
            values = [a_series.sum(), b_series.sum()]
            bar_title = "Total Comparison"
        else:
            values = [a_series.mean(), b_series.mean()]
            bar_title = "Mean Comparison"

        bars = ax_bar.bar([label_a, label_b], values, color=["#59a14f", "#f28e2c"])
        ax_bar.set_title(bar_title)
        ax_bar.set_ylabel(metric_label)
        ax_bar.grid(True, axis="y", alpha=0.3)

        line_artists = [line_a, line_b]
        bar_artists = list(bars)

        def hover_text(artist, index: int) -> str:
            if artist in line_artists:
                x = artist.get_xdata()[index]
                y = artist.get_ydata()[index]
                return f"{artist.get_label()}\nDay {int(x)}: {y:.2f}"
            label = artist.get_x() + artist.get_width() / 2
            return f"{bar_title}\n{label_a if artist is bar_artists[0] else label_b}: {artist.get_height():.2f}"

        self._hover_cursor = add_hover([*line_artists, *bar_artists], hover_text)
        self.canvas.draw_idle()
