from __future__ import annotations

import numpy as np
import pandas as pd
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QComboBox, QGridLayout, QGroupBox, QLabel, QSplitter, QTableView, QVBoxLayout, QWidget

from .common import METRIC_LABELS, MONTH_NAMES, PandasTableModel, add_hover, aggregate_name


class AllYearsTab(QWidget):
    def __init__(self, df: pd.DataFrame, years: list[int]):
        super().__init__()
        self.df = df
        self.years = years
        self._hover_cursor = None

        layout = QVBoxLayout(self)

        controls = QGroupBox("All Years Overview")
        controls_layout = QGridLayout(controls)

        self.metric_combo = QComboBox()
        self.month_combo = QComboBox()

        for metric, label in METRIC_LABELS.items():
            self.metric_combo.addItem(f"{metric} - {label}", metric)
        self.month_combo.addItem("Trend Month: 01 - January", 1)
        for month in range(2, 13):
            self.month_combo.addItem(f"Trend Month: {month:02d} - {MONTH_NAMES[month]}", month)

        self.metric_combo.currentIndexChanged.connect(self.update_view)
        self.month_combo.currentIndexChanged.connect(self.update_view)

        controls_layout.addWidget(QLabel("Metric:"), 0, 0)
        controls_layout.addWidget(self.metric_combo, 0, 1)
        controls_layout.addWidget(QLabel("Month Trend:"), 0, 2)
        controls_layout.addWidget(self.month_combo, 0, 3)
        layout.addWidget(controls)

        splitter = QSplitter(Qt.Vertical)

        chart_widget = QWidget()
        chart_layout = QVBoxLayout(chart_widget)
        self.figure = Figure(figsize=(10, 7), tight_layout=True)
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

        splitter.setSizes([500, 280])
        layout.addWidget(splitter)

        if self.years:
            self.update_view()

    def _year_color(self, year: int) -> tuple[float, float, float]:
        if len(self.years) <= 1:
            return (0.2, 0.7, 0.2)
        idx = self.years.index(year)
        t = idx / (len(self.years) - 1)
        # Earliest year green -> latest year red with smooth gradient.
        return (0.1 + 0.8 * t, 0.75 - 0.55 * t, 0.15)

    def update_view(self) -> None:
        metric = self.metric_combo.currentData()
        month_for_trend = self.month_combo.currentData()
        if None in (metric, month_for_trend):
            return

        mode = aggregate_name(metric)
        agg_func = "sum" if mode == "sum" else "mean"

        monthly = (
            self.df.groupby(["year", "month"], as_index=False)
            .agg(value=(metric, agg_func))
            .sort_values(["year", "month"])
        )

        trend = (
            monthly[monthly["month"] == int(month_for_trend)][["year", "value"]]
            .rename(columns={"value": f"{MONTH_NAMES[int(month_for_trend)]} ({mode})"})
            .sort_values("year")
        )

        display = monthly.pivot(index="year", columns="month", values="value").reset_index()
        rename_cols = {m: MONTH_NAMES[m] for m in range(1, 13)}
        display = display.rename(columns=rename_cols)
        self.table_model.set_dataframe(display)

        self.summary_label.setText(
            f"All years shown for {METRIC_LABELS[metric]} ({mode}). Earliest year is greener, latest year is redder."
        )

        self.figure.clear()
        ax_profiles = self.figure.add_subplot(211)
        ax_trend = self.figure.add_subplot(212)

        month_names = [MONTH_NAMES[m] for m in range(1, 13)]
        line_artists = []

        for year in self.years:
            y_data = []
            for month in range(1, 13):
                hit = monthly[(monthly["year"] == year) & (monthly["month"] == month)]
                y_data.append(hit["value"].iloc[0] if not hit.empty else np.nan)
            line = ax_profiles.plot(
                month_names,
                y_data,
                linewidth=1.4,
                marker="o",
                color=self._year_color(year),
                alpha=0.95,
                label=str(year),
            )[0]
            line_artists.append(line)

        ax_profiles.set_title("All Years Monthly Profiles")
        ax_profiles.set_ylabel(METRIC_LABELS[metric])
        ax_profiles.grid(True, alpha=0.2)
        ax_profiles.tick_params(axis="x", rotation=35)

        scatter_colors = [self._year_color(int(y)) for y in trend["year"]]
        line_trend = ax_trend.plot(trend["year"], trend.iloc[:, 1], color="#222222", linewidth=1.6, marker="o")[0]
        scatter = ax_trend.scatter(trend["year"], trend.iloc[:, 1], c=scatter_colors, s=45, zorder=3)
        ax_trend.set_title(f"{MONTH_NAMES[int(month_for_trend)]} Trend Across Years")
        ax_trend.set_xlabel("Year")
        ax_trend.set_ylabel(METRIC_LABELS[metric])
        ax_trend.grid(True, alpha=0.2)

        def hover_text(artist, index: int) -> str:
            if artist in line_artists:
                month = artist.get_xdata()[index]
                val = artist.get_ydata()[index]
                return f"Year {artist.get_label()}\n{month}: {val:.2f}"
            if artist is line_trend:
                x = artist.get_xdata()[index]
                y = artist.get_ydata()[index]
                return f"Year {int(x)}\n{MONTH_NAMES[int(month_for_trend)]}: {y:.2f}"
            year = int(trend["year"].iloc[index])
            value = trend.iloc[index, 1]
            return f"Year {year}\n{MONTH_NAMES[int(month_for_trend)]}: {value:.2f}"

        self._hover_cursor = add_hover([*line_artists, line_trend, scatter], hover_text)
        self.canvas.draw_idle()
