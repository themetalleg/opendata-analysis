from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
from PySide6.QtWidgets import QApplication, QLabel, QMainWindow, QMessageBox, QTabWidget, QVBoxLayout, QWidget

from tabs import AllYearsTab, MonthComparisonTab, SeasonComparisonTab, YearAnalysisTab, YearComparisonTab


DATA_FILE = Path(__file__).with_name("produkt_klima_tag_19360518_20251231_03426.txt")


class ClimateAnalyzerWindow(QMainWindow):
	def __init__(self, dataframe: pd.DataFrame):
		super().__init__()
		self.df = dataframe
		self.years = sorted(self.df["year"].dropna().unique().astype(int).tolist())

		self.setWindowTitle("Climate Data Analyzer")
		self._build_ui()

	def _build_ui(self) -> None:
		root = QWidget()
		self.setCentralWidget(root)
		main_layout = QVBoxLayout(root)

		tabs = QTabWidget()
		tabs.addTab(YearAnalysisTab(self.df, self.years), "Year Analysis")
		tabs.addTab(MonthComparisonTab(self.df, self.years), "Month Comparison")
		tabs.addTab(SeasonComparisonTab(self.df, self.years), "Season Comparison")
		tabs.addTab(YearComparisonTab(self.df, self.years), "Year Comparison")
		tabs.addTab(AllYearsTab(self.df, self.years), "All Years")
		main_layout.addWidget(tabs)

		footer = QLabel("Tip: Hover over any point in any diagram to inspect exact values")
		footer.setStyleSheet("font-size: 12px; color: #666;")
		main_layout.addWidget(footer)


def load_climate_data(path: Path) -> pd.DataFrame:
	if not path.exists():
		raise FileNotFoundError(f"Data file not found: {path}")

	df = pd.read_csv(path, sep=";", dtype=str)
	df.columns = [col.strip() for col in df.columns]
	if "eor" in df.columns:
		df = df.drop(columns=["eor"])

	for column in df.columns:
		if column not in {"MESS_DATUM"}:
			df[column] = pd.to_numeric(df[column].astype(str).str.strip(), errors="coerce")

	df["MESS_DATUM"] = pd.to_datetime(df["MESS_DATUM"].astype(str).str.strip(), format="%Y%m%d")
	df = df.replace(-999, pd.NA)

	df["year"] = df["MESS_DATUM"].dt.year
	df["month"] = df["MESS_DATUM"].dt.month
	df["day"] = df["MESS_DATUM"].dt.day

	needed_columns = ["TMK", "TXK", "TNK", "RSK", "UPM"]
	for col in needed_columns:
		if col not in df.columns:
			df[col] = pd.NA

	return df


def main() -> None:
	app = QApplication(sys.argv)
	try:
		dataframe = load_climate_data(DATA_FILE)
	except Exception as exc:
		QMessageBox.critical(None, "Data Load Error", str(exc))
		raise

	window = ClimateAnalyzerWindow(dataframe)
	window.showMaximized()
	sys.exit(app.exec())


if __name__ == "__main__":
	main()
