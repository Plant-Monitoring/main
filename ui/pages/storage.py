# Local JSON storage (history, plant photos) and the in-memory user accounts.
import os
import json
import datetime

from .theme import DATA_DIR

HISTORY_DB     = os.path.join(DATA_DIR, "history_data.json")
PLANTS_DB_PATH = os.path.join(DATA_DIR, "plants_data.json")

# Users (in-memory accounts for this session)
USERS = {
    "Anastasija": "plant123",
    "David":      "plant123",
    "Damjan":     "plant123",
}


def _load_json(path, default):
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return default


def _save_json(path, data, tag):
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as ex:
        print(f"[{tag}] Save error: {ex}")


def _load_history_db() -> list:
    return _load_json(HISTORY_DB, [])


def _save_history_db(data: list):
    _save_json(HISTORY_DB, data, "History")


def _prune_old_entries(entries: list, days: int = 10) -> list:
    cutoff = datetime.datetime.now() - datetime.timedelta(days=days)
    kept = []
    for e in entries:
        try:
            if datetime.datetime.fromisoformat(e["timestamp"]) >= cutoff:
                kept.append(e)
        except Exception:
            pass
    return kept


def _load_plants_db():
    return _load_json(PLANTS_DB_PATH, {})


def _save_plants_db(data):
    _save_json(PLANTS_DB_PATH, data, "Plant DB")
