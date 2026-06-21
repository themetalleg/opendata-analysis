# Climate Data Analyzer (PySide6)

Desktop application for exploring daily climate observations from Germany.

The app is built with PySide6 + Matplotlib and provides multiple analysis tabs for comparing years, months, and seasons.

## Data Source

This project uses open climate data from Deutscher Wetterdienst (DWD):

- https://opendata.dwd.de/climate_environment/CDC/observations_germany/climate/daily/kl/historical/

Included sample file in this repository:

- `produkt_klima_tag_19360518_20251231_03426.txt`

## Features

- Maximized desktop window on startup
- Interactive diagrams with hover tooltips for data points
- Tab-based analysis structure

Tabs:

1. **Year Analysis**
   - Analyze one selected year
   - Monthly table and charts for temperature and precipitation

2. **Month Comparison**
   - Compare the same month between two different years
   - Daily line comparison + aggregate comparison

3. **Season Comparison**
   - Compare the same season between two different years
   - Daily season profile + aggregate comparison

4. **Year Comparison**
   - Compare two full years by monthly profile

5. **All Years**
   - Display all years together in one chart
   - Color gradient from green (earliest year) to red (latest year)

## Project Structure

```text
.
├── main.py
├── requirements.txt
├── produkt_klima_tag_19360518_20251231_03426.txt
├── tabs/
│   ├── __init__.py
│   ├── common.py
│   ├── year_analysis_tab.py
│   ├── month_comparison_tab.py
│   ├── season_comparison_tab.py
│   ├── year_comparison_tab.py
│   └── all_years_tab.py
└── .vscode/
    └── tasks.json
```

## Requirements

- Python 3.11+
- Windows, Linux, or macOS

Python packages are listed in `requirements.txt`.

## Setup

### 1. Create and activate a virtual environment

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

## Run

### Option A: Run directly

```bash
python main.py
```

### Option B: Run from VS Code Task

Use the task:

- **Run Climate App (No Cache)**

in:

- `Terminal -> Run Task`

## Data Notes

- The loader expects DWD daily climate format with `;` separator.
- Missing values such as `-999` are converted to empty values.
- Date column (`MESS_DATUM`) is parsed as `YYYYMMDD`.

## License and Data Usage

- Code license: add a LICENSE file matching your preferred license (for example MIT).
- Data license/terms: follow the DWD Open Data terms for redistribution and attribution.

## Acknowledgement

Climate data provided by DWD Open Data:

- https://opendata.dwd.de/
