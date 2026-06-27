# Garmin Run Plotter

This Python script parses Garmin TCX activity files, extracts heart rate and pace, applies a 5-point moving average to the pace, and generates a high-resolution, print-ready monochrome plot.

## Setup

This project uses [`uv`](https://github.com/astral-sh/uv) for fast dependency management. A virtual environment is set up in the `.venv` directory.

### Quick Run with `uv`
Because the script uses PEP 723 inline metadata, you can run it directly without manually installing dependencies:
```bash
uv run plot_run.py
```

### Traditional Setup
If you prefer a standard virtual environment approach:
```bash
# Activate the virtual environment
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

## Usage

1. Place your Garmin `.tcx` files in the `files/` directory.
2. (Optional) Customize the `hr_zones.csv` with your personal heart rate zone starting thresholds.
3. Run the script:
   ```bash
   uv run plot_run.py
   ```
4. The script will present an interactive menu of the 10 most recent activities found in the `files/` directory.
5. Select an activity by typing its number.
6. A high-resolution (300 DPI) print-ready PNG (e.g., `2026-06-27-run.png`) will be saved in the project root.
