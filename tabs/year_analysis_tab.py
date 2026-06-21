from __future__ import annotations

import pandas as pd
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QComboBox, QGroupBox, QHBoxLayout, QLabel, QSplitter, QTableView, QVBoxLayout, QWidget

from .common import MONTH_NAMES, PandasTableModel, add_hover


class YearAnalysisTab(QWidget):
    def __init__(self, df: pd.DataFrame, years: list[int]):
        super().__init__()
        self.df = df
        self.years = years
        self._hover_cursor = None

        layout = QVBoxLayout(self)

        controls = QGroupBox("Year Selection")
        controls_layout = QHBoxLayout(controls)
        self.year_combo = QComboBox()
        self.year_combo.currentIndexChanged.connect(self.update_view)
        controls_layout.addWidget(QLabel("Year:"))
        controls_layout.addWidget(self.year_combo)
        controls_layout.addStretch()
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

        for year in self.years:
            self.year_combo.addItem(str(year), year)
        if self.years:
            self.year_combo.setCurrentText(str(self.years[-1]))
            self.update_view()

    def update_view(self) -> None:
        year = self.year_combo.currentData()
        if year is None:
            return

        year_df = self.df[self.df["year"] == int(year)].copy()
        monthly = (
            year_df.groupby("month", as_index=False)
            .agg(TMK=("TMK", "mean"), TXK=("TXK", "mean"), TNK=("TNK", "mean"), RSK=("RSK", "sum"))
            .sort_values("month")
        )
        if monthly.empty:
            self.summary_label.setText(f"No data for year {year}")
            self.table_model.set_dataframe(pd.DataFrame())
            self.figure.clear()
            self.canvas.draw_idle()
            return

        monthly["Month"] = monthly["month"].map(MONTH_NAMES)
        display = monthly[["Month", "TMK", "TXK", "TNK", "RSK"]].rename(
            columns={
                "TMK": "Mean Temp (C)",
                "TXK": "Avg Max Temp (C)",
                "TNK": "Avg Min Temp (C)",
                "RSK": "Precip Sum (mm)",
            }
        )
        self.table_model.set_dataframe(display)

        self.summary_label.setText(
            f"Year {year}: Mean TMK {year_df['TMK'].mean():.2f} C | "
            f"Warmest Day {year_df['TXK'].max():.2f} C | "
            f"Coldest Day {year_df['TNK'].min():.2f} C | "
            f"Annual Precip {year_df['RSK'].sum():.2f} mm"
        )

        self.figure.clear()
        ax_temp = self.figure.add_subplot(211)
        ax_rain = self.figure.add_subplot(212)

        months = monthly["Month"].tolist()
        line_tmk = ax_temp.plot(months, monthly["TMK"], marker="o", label="Mean Temp")[0]
        line_txk = ax_temp.plot(months, monthly["TXK"], marker="^", label="Avg Max Temp")[0]
        line_tnk = ax_temp.plot(months, monthly["TNK"], marker="v", label="Avg Min Temp")[0]
        bars = ax_rain.bar(months, monthly["RSK"], color="#4e79a7")

        ax_temp.set_title(f"Monthly Temperatures - {year}")
        ax_temp.set_ylabel("Temperature (C)")
        ax_temp.grid(True, alpha=0.3)
        ax_temp.legend(loc="best")

        ax_rain.set_title(f"Monthly Precipitation - {year}")
        ax_rain.set_ylabel("Precipitation (mm)")
        ax_rain.grid(True, axis="y", alpha=0.3)

        ax_temp.tick_params(axis="x", rotation=35)
        ax_rain.tick_params(axis="x", rotation=35)

        temp_lines = [line_tmk, line_txk, line_tnk]
        rain_bars = list(bars)

        def hover_text(artist, index: int) -> str:
            if artist in temp_lines:
                y = artist.get_ydata()[index]
                x = artist.get_xdata()[index]
                return f"{artist.get_label()}\n{x}: {y:.2f}"
            bar_index = rain_bars.index(artist)
            month_label = months[bar_index]
            return f"Precipitation\n{month_label}: {artist.get_height():.2f} mm"

        self._hover_cursor = add_hover([*temp_lines, *rain_bars], hover_text)
        self.canvas.draw_idle()
