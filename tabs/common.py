from __future__ import annotations

import calendar
from typing import Callable, Sequence

import mplcursors
import pandas as pd
from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt, QTimer

MONTH_NAMES = {month: calendar.month_name[month] for month in range(1, 13)}
METRIC_LABELS = {
    "TMK": "Mean Temp (C)",
    "TXK": "Max Temp (C)",
    "TNK": "Min Temp (C)",
    "RSK": "Precipitation (mm)",
    "UPM": "Humidity (%)",
}
SEASON_ORDER = ["Spring", "Summer", "Autumn", "Winter"]
SEASON_MONTHS = {
    "Spring": [3, 4, 5],
    "Summer": [6, 7, 8],
    "Autumn": [9, 10, 11],
    "Winter": [12, 1, 2],
}


def season_for_month(month: int) -> str:
    if month in (3, 4, 5):
        return "Spring"
    if month in (6, 7, 8):
        return "Summer"
    if month in (9, 10, 11):
        return "Autumn"
    return "Winter"


def aggregate_name(metric: str) -> str:
    return "sum" if metric == "RSK" else "mean"


class PandasTableModel(QAbstractTableModel):
    def __init__(self, dataframe: pd.DataFrame):
        super().__init__()
        self._df = dataframe.copy()

    def set_dataframe(self, dataframe: pd.DataFrame) -> None:
        self.beginResetModel()
        self._df = dataframe.copy()
        self.endResetModel()

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:
        if parent.isValid():
            return 0
        return len(self._df)

    def columnCount(self, parent: QModelIndex = QModelIndex()) -> int:
        if parent.isValid():
            return 0
        return len(self._df.columns)

    def data(self, index: QModelIndex, role: int = Qt.DisplayRole):
        if not index.isValid() or role not in (Qt.DisplayRole, Qt.TextAlignmentRole):
            return None
        if role == Qt.TextAlignmentRole:
            return int(Qt.AlignCenter)

        value = self._df.iat[index.row(), index.column()]
        if pd.isna(value):
            return ""
        if isinstance(value, float):
            return f"{value:.2f}"
        return str(value)

    def headerData(self, section: int, orientation: Qt.Orientation, role: int = Qt.DisplayRole):
        if role != Qt.DisplayRole:
            return None
        if orientation == Qt.Horizontal:
            return str(self._df.columns[section])
        return str(section + 1)


def add_hover(artists: Sequence, formatter: Callable[[object, int], str]):
    cursor = mplcursors.cursor(artists, hover=True)
    state = {"current": None}

    def hide_selection(sel) -> None:
        if sel is None:
            return
        annotation = getattr(sel, "annotation", None)
        if annotation is not None:
            annotation.set_visible(False)
            figure = getattr(annotation, "figure", None)
            canvas = getattr(figure, "canvas", None) if figure is not None else None
            if canvas is not None:
                canvas.draw_idle()
        if state["current"] is sel:
            state["current"] = None

    @cursor.connect("add")
    def on_add(sel):
        hide_selection(state["current"])
        index = int(sel.index) if sel.index is not None else 0
        sel.annotation.set_text(formatter(sel.artist, index))
        state["current"] = sel
        QTimer.singleShot(5000, lambda: hide_selection(sel))

    return cursor
