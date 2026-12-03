"""storage.py - simpan dan baca daftar makanan ke file JSON."""

import json
import os

from models import Fridge, food_from_dict


def _file_path():
    # Di Android, Flet menyediakan folder data permanen lewat variabel ini.
    # Kalau tidak ada (jalan di laptop), pakai folder kerja biasa.
    folder = os.getenv("FLET_APP_STORAGE_DATA") or "."
    return os.path.join(folder, "fridge.json")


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
