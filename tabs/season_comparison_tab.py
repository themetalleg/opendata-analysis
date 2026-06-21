from __future__ import annotations

import pandas as pd
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QComboBox, QGridLayout, QGroupBox, QLabel, QSplitter, QTableView, QVBoxLayout, QWidget

from .common import (
    METRIC_LABELS,
    PandasTableModel,
    SEASON_MONTHS,
    SEASON_ORDER,
    add_hover,
    aggregate_name,
)


class SeasonComparisonTab(QWidget):
    def __init__(self, df: pd.DataFrame, years: list[int]):
        super().__init__()
        self.df = df
        self.years = years
        self._hover_cursor = None

        layout = QVBoxLayout(self)

        controls = QGroupBox("Compare Same Season Across Two Years")
        controls_layout = QGridLayout(controls)

        self.season_combo = QComboBox()
        self.year_a_combo = QComboBox()
        self.year_b_combo = QComboBox()
        self.metric_combo = QComboBox()

        for season in SEASON_ORDER:
            self.season_combo.addItem(season, season)
        for year in self.years:
            self.year_a_combo.addItem(str(year), year)
            self.year_b_combo.addItem(str(year), year)
        for metric, label in METRIC_LABELS.items():
            self.metric_combo.addItem(f"{metric} - {label}", metric)

        self.season_combo.currentIndexChanged.connect(self.update_view)
        self.year_a_combo.currentIndexChanged.connect(self.update_view)
        self.year_b_combo.currentIndexChanged.connect(self.update_view)
        self.metric_combo.currentIndexChanged.connect(self.update_view)

        controls_layout.addWidget(QLabel("Season:"), 0, 0)
        controls_layout.addWidget(self.season_combo, 0, 1)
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

        splitter.setSizes([460, 300])
        layout.addWidget(splitter)

        if self.years:
            self.year_a_combo.setCurrentText(str(self.years[-1]))
            self.year_b_combo.setCurrentText(str(self.years[0]))
            self.update_view()

    def update_view(self) -> None:
        season = self.season_combo.currentData()
        year_a = self.year_a_combo.currentData()
        year_b = self.year_b_combo.currentData()
        metric = self.metric_combo.currentData()
        if None in (season, year_a, year_b, metric):
            return

        season_months = SEASON_MONTHS[str(season)]
        a_df = self.df[
            (self.df["year"] == int(year_a)) & (self.df["month"].isin(season_months))
        ].copy()
        b_df = self.df[
            (self.df["year"] == int(year_b)) & (self.df["month"].isin(season_months))
        ].copy()

        if a_df.empty or b_df.empty:
            self.summary_label.setText(f"Missing data for {season}: {year_a} vs {year_b}")
            self.table_model.set_dataframe(pd.DataFrame())
            self.figure.clear()
            self.canvas.draw_idle()
            return

        agg_mode = aggregate_name(metric)
        agg_func = "sum" if agg_mode == "sum" else "mean"

        a_df = a_df.sort_values(["month", "day"]).reset_index(drop=True)
        b_df = b_df.sort_values(["month", "day"]).reset_index(drop=True)
        a_df["Season Day"] = a_df.index + 1
        b_df["Season Day"] = b_df.index + 1

        label_a = f"{season} {year_a}"
        label_b = f"{season} {year_b}"

        merged = pd.merge(
            a_df[["Season Day", metric]].rename(columns={metric: label_a}),
            b_df[["Season Day", metric]].rename(columns={metric: label_b}),
            on="Season Day",
            how="outer",
        ).sort_values("Season Day")
        merged["Difference (A-B)"] = merged[label_a] - merged[label_b]
        self.table_model.set_dataframe(merged)

        a_agg = a_df[metric].agg(agg_func)
        b_agg = b_df[metric].agg(agg_func)

        self.summary_label.setText(
            f"{season} | {METRIC_LABELS[metric]} ({agg_mode}) | "
            f"{year_a}: {a_agg:.2f} | {year_b}: {b_agg:.2f} | Diff: {(a_agg - b_agg):.2f}"
        )

        self.figure.clear()
        ax_line = self.figure.add_subplot(211)
        ax_bar = self.figure.add_subplot(212)

        line_a = ax_line.plot(a_df["Season Day"], a_df[metric], marker="o", linewidth=1.4, label=label_a)[0]
        line_b = ax_line.plot(b_df["Season Day"], b_df[metric], marker="o", linewidth=1.4, label=label_b)[0]
        ax_line.set_title(f"Daily {METRIC_LABELS[metric]} in {season}")
        ax_line.set_xlabel("Day in Season")
        ax_line.set_ylabel(METRIC_LABELS[metric])
        ax_line.grid(True, alpha=0.3)
        ax_line.legend(loc="best")

        bar_title = "Total Comparison" if agg_mode == "sum" else "Mean Comparison"
        bars = ax_bar.bar([label_a, label_b], [a_agg, b_agg], color=["#4e79a7", "#e15759"])
        ax_bar.set_title(bar_title)
        ax_bar.set_ylabel(METRIC_LABELS[metric])
        ax_bar.grid(True, axis="y", alpha=0.3)

        line_artists = [line_a, line_b]
        bar_artists = list(bars)

        def hover_text(artist, index: int) -> str:
            if artist in line_artists:
                day = int(artist.get_xdata()[index])
                value = artist.get_ydata()[index]
                return f"{artist.get_label()}\nDay {day}: {value:.2f}"
            period = label_a if artist is bar_artists[0] else label_b
            return f"{bar_title}\n{period}: {artist.get_height():.2f}"

        self._hover_cursor = add_hover([*line_artists, *bar_artists], hover_text)
        self.canvas.draw_idle()
