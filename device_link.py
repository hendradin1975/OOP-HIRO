"""Talks to the EatWise ESP32 fridge device over Wi-Fi (HTTP + JSON).

Like models.py and storage.py, this file has no Flet code, so it can be
tested on its own. main.py only calls it and shows the result.

How a sync works (the app is the "boss" of the list):
  1. fetch_state()  GET  /api/items  -> the device's list and the foods that
                                         were marked "used" with its button
  2. apply_used()   removes those foods from the app's Fridge
  3. push_items()   POST /api/items  -> the app's whole list goes to the device,
                                         and "ack" tells it which used foods we saw
"""

import json
import urllib.error
import urllib.request
from datetime import datetime


class DeviceError(Exception):
    """The device could not be reached or gave a bad answer."""


class FridgeDevice:
    """One ESP32 on the network, found by its IP address (shown on its screen)."""

    def __init__(self, host, timeout=4):
        host = (host or "").strip()
        for prefix in ("http://", "https://"):
            if host.startswith(prefix):
                host = host[len(prefix):]
        self._host = host.rstrip("/")
        self._timeout = timeout

    @property
    def host(self):
        return self._host

    def _request(self, method, path, payload=None):
        if not self._host:
            raise DeviceError("No device address set.")
        data = None
        headers = {}
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(
            f"http://{self._host}{path}", data=data, headers=headers, method=method
        )
        try:
            with urllib.request.urlopen(req, timeout=self._timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as ex:
            raise DeviceError(f"Device answered {ex.code}.") from ex
        except (urllib.error.URLError, OSError) as ex:
            raise DeviceError(f"Can't reach {self._host}.") from ex
        except ValueError as ex:
            raise DeviceError("Device sent something that isn't JSON.") from ex

    def fetch_state(self):
        """Returns {"today": ..., "items": [...], "used": [...]}."""
        return self._request("GET", "/api/items")

    def push_items(self, items, ack):
        """Send the whole list. ack = the highest used-food id the app has handled."""
        payload = {
            "now": datetime.now().replace(microsecond=0).isoformat(),
            "ack": ack,
            "items": items,
        }
        return self._request("POST", "/api/items", payload)


def item_to_device(item, remind_days):
    """FoodItem (models.py) -> the small dict the device understands."""
    return {
        "name": item.name,
        "category": item.category,
        "expiry": item.expires_on().isoformat(),
        "remind_days": remind_days,
    }


def apply_used(fridge, used_records):
    """Remove from the app's fridge every food that was marked used on the device.

    Returns (removed_items, ack). A record matches a food when name, category
    and expiry date are the same; each record removes at most one food.
    """
    removed = []
    ack = 0
    for record in used_records:
        ack = max(ack, int(record.get("id", 0)))
        for item in fridge.all_items():
            if (
                item.name == record.get("name")
                and item.category == record.get("category")
                and item.expires_on().isoformat() == record.get("expiry")
            ):
                fridge.remove(item)
                removed.append(item)
                break
    return removed, ack
