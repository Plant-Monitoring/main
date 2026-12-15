import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

API_URL = os.environ.get("PLANT_API_URL", "http://localhost:5000")
SERIAL_PORT = os.environ.get("PLANT_SERIAL_PORT", "")
SERIAL_BAUD = int(os.environ.get("PLANT_SERIAL_BAUD", "115200"))
DATA_DIR = Path(os.environ.get("PLANT_DATA_DIR", ROOT / "web" / "data"))
HOST = os.environ.get("PLANT_WEB_HOST", "0.0.0.0")
PORT = int(os.environ.get("PLANT_WEB_PORT", "8080"))
STORAGE_SECRET = os.environ.get("PLANT_WEB_SECRET", "plant-monitor-dev-secret")
