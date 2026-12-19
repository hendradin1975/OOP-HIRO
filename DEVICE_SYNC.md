# Syncing with the ESP32 fridge device (Wi-Fi)

The app can sync with the EatWise ESP32 device over Wi-Fi. Both must be on the same network (a phone hotspot is easiest).

## How to use it

1. Set the hotspot name and password in the device's `main.py` (`WIFI_NAME`, `WIFI_PASSWORD`) and restart it. Its screen shows **App address: 192.168.x.x**.
2. In the app, open Settings (top-right button), type that address under **Fridge device (Wi-Fi)**, and tap **Connect and sync now**.
3. From then on the app syncs every 5 seconds, and right after you add, edit or mark an item as used.

## What a sync does

The app is the owner of the list.

1. `GET /api/items`: the device returns its list and the foods that were marked used with its button.
2. The app removes those foods from its `Fridge` and saves.
3. `POST /api/items`: the app sends its whole list (`name`, `category`, `expiry`, `remind_days`), the phone's time, and `ack` (the last used-food id it handled). The device shows exactly that list.

## Where the code is

| File | Role |
| --- | --- |
| `device_link.py` | `FridgeDevice` (HTTP client), `DeviceError` (custom exception), `item_to_device()` and `apply_used()`. No Flet, so it can be tested alone |
| `storage.py` | Saves the device address and the on/off switch in the `settings` table |
| `main.py` | The settings card, `sync_device()` and the 5-second `device_sync_loop()` |

The network call runs in a background thread (`asyncio.to_thread`) so the UI never freezes, and any network problem becomes a `DeviceError` that is shown as a status line instead of crashing the app.
