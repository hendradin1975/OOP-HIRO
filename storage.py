"""storage.py - simpan dan baca daftar makanan serta pengaturan ke file JSON."""

import json
import os

from models import Fridge, food_from_dict


def _storage_dir():
    # Di Android, Flet menyediakan folder data permanen lewat variabel ini.
    # Kalau tidak ada (jalan di laptop), pakai folder kerja biasa.
    return os.getenv("FLET_APP_STORAGE_DATA") or "."


def _file_path():
    return os.path.join(_storage_dir(), "fridge.json")


def _settings_path():
    return os.path.join(_storage_dir(), "settings.json")


def save(fridge):
    data = [item.to_dict() for item in fridge.all_items()]
    with open(_file_path(), "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def load():
    path = _file_path()
    if not os.path.exists(path):
        return Fridge()
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return Fridge([food_from_dict(d) for d in data])
    except (json.JSONDecodeError, KeyError, ValueError):
        return Fridge()  # file rusak: mulai dari kosong


def save_settings(settings: dict):
    with open(_settings_path(), "w", encoding="utf-8") as f:
        json.dump(settings, f, indent=2)


def load_settings() -> dict:
    default_settings = {
        "notif_enabled": True,
        "notif_hour": 8,
        "notif_minute": 0,
    }
    path = _settings_path()
    if not os.path.exists(path):
        return default_settings
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        default_settings.update(data)
        return default_settings
    except (json.JSONDecodeError, ValueError, TypeError):
        return default_settings