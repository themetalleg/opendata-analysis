from __future__ import annotations

import pandas as pd
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QComboBox, QGridLayout, QGroupBox, QLabel, QSplitter, QTableView, QVBoxLayout, QWidget

from .common import METRIC_LABELS, MONTH_NAMES, PandasTableModel, add_hover, aggregate_name


class YearComparisonTab(QWidget):
    def __init__(self, df: pd.DataFrame, years: list[int]):
        super().__init__()
        self.df = df
        self.years = years
        self._hover_cursor = None

        layout = QVBoxLayout(self)

        controls = QGroupBox("Compare Two Years")
        controls_layout = QGridLayout(controls)

        self.year_a_combo = QComboBox()
        self.year_b_combo = QComboBox()
        self.metric_combo = QComboBox()

        for year in self.years:
            self.year_a_combo.addItem(str(year), year)
            self.year_b_combo.addItem(str(year), year)
        for metric, label in METRIC_LABELS.items():
            self.metric_combo.addItem(f"{metric} - {label}", metric)

        for widget in [self.year_a_combo, self.year_b_combo, self.metric_combo]:
            widget.currentIndexChanged.connect(self.update_view)

        controls_layout.addWidget(QLabel("Year A:"), 0, 0)
        controls_layout.addWidget(self.year_a_combo, 0, 1)
        controls_layout.addWidget(QLabel("Year B:"), 0, 2)
        controls_layout.addWidget(self.year_b_combo, 0, 3)
        controls_layout.addWidget(QLabel("Metric:"), 0, 4)
        controls_layout.addWidget(self.metric_combo, 0, 5)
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

        splitter.setSizes([470, 300])
        layout.addWidget(splitter)

        if self.years:
            self.year_a_combo.setCurrentText(str(self.years[-1]))
            self.year_b_combo.setCurrentText(str(self.years[0]))
            self.update_view()

    def update_view(self) -> None:
        year_a = self.year_a_combo.currentData()
        year_b = self.year_b_combo.currentData()
        metric = self.metric_combo.currentData()
        if None in (year_a, year_b, metric):
            return

        mode = aggregate_name(metric)
        agg_func = "sum" if mode == "sum" else "mean"

        a_monthly = (
            self.df[self.df["year"] == int(year_a)]
            .groupby("month", as_index=False)
            .agg(value=(metric, agg_func))
            .sort_values("month")
        )
        b_monthly = (
            self.df[self.df["year"] == int(year_b)]
            .groupby("month", as_index=False)
            .agg(value=(metric, agg_func))
            .sort_values("month")
        )

        if a_monthly.empty or b_monthly.empty:
            self.summary_label.setText(f"Missing data for year comparison: {year_a} vs {year_b}")
            self.table_model.set_dataframe(pd.DataFrame())
            self.figure.clear()
            self.canvas.draw_idle()
            return

        merged = pd.merge(
            a_monthly.rename(columns={"value": str(year_a)}),
            b_monthly.rename(columns={"value": str(year_b)}),
            on="month",
            how="outer",
        ).sort_values("month")
        merged["Month"] = merged["month"].map(MONTH_NAMES)
        merged["Difference (A-B)"] = merged[str(year_a)] - merged[str(year_b)]
        self.table_model.set_dataframe(merged[["Month", str(year_a), str(year_b), "Difference (A-B)"]])

        annual_a = self.df[self.df["year"] == int(year_a)][metric].sum() if mode == "sum" else self.df[self.df["year"] == int(year_a)][metric].mean()
        annual_b = self.df[self.df["year"] == int(year_b)][metric].sum() if mode == "sum" else self.df[self.df["year"] == int(year_b)][metric].mean()

        self.summary_label.setText(
            f"{METRIC_LABELS[metric]} ({mode}) comparison: {year_a}={annual_a:.2f}, {year_b}={annual_b:.2f}, diff={(annual_a - annual_b):.2f}"
        )

        self.figure.clear()
        ax_line = self.figure.add_subplot(211)
        ax_bar = self.figure.add_subplot(212)

        line_a = ax_line.plot(merged["Month"], merged[str(year_a)], marker="o", linewidth=1.5, label=str(year_a))[0]
        line_b = ax_line.plot(merged["Month"], merged[str(year_b)], marker="o", linewidth=1.5, label=str(year_b))[0]
        ax_line.set_title(f"Monthly Profile Comparison ({mode})")
        ax_line.set_ylabel(METRIC_LABELS[metric])
        ax_line.grid(True, alpha=0.3)
        ax_line.legend(loc="best")
        ax_line.tick_params(axis="x", rotation=35)

        bars = ax_bar.bar([str(year_a), str(year_b)], [annual_a, annual_b], color=["#76b7b2", "#e15759"])
        ax_bar.set_title("Annual Aggregate")
        ax_bar.set_ylabel(METRIC_LABELS[metric])
        ax_bar.grid(True, axis="y", alpha=0.3)

        line_artists = [line_a, line_b]
        bar_artists = list(bars)

        def hover_text(artist, index: int) -> str:
            if artist in line_artists:
                month = artist.get_xdata()[index]
                val = artist.get_ydata()[index]
                return f"Year {artist.get_label()}\n{month}: {val:.2f}"
            year_label = str(year_a) if artist is bar_artists[0] else str(year_b)
            return f"Year {year_label}\nAggregate: {artist.get_height():.2f}"

        self._hover_cursor = add_hover([*line_artists, *bar_artists], hover_text)
        self.canvas.draw_idle()
