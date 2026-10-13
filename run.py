"""Cross-platform one-command setup and launcher for the local API."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
VENV = ROOT / ".venv"
PYTHON = VENV / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")


def run(command):
    subprocess.check_call(command, cwd=ROOT)


if not PYTHON.exists():
    print("Creating project virtual environment...")
    run([sys.executable, "-m", "venv", str(VENV)])

print("Installing project requirements...")
run([str(PYTHON), "-m", "pip", "install", "-r", str(ROOT / "requirements.txt")])
print("Cleaning supplied CSV files...")
run([str(PYTHON), str(ROOT / "clean_data.py")])
print("Starting Bruviti AI API on http://127.0.0.1:8000 ...")
run([str(PYTHON), "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"])
