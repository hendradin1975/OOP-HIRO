# Import standard utilities, Flet UI, and notification plugin
import asyncio
from datetime import date, datetime, time, timedelta
import flet as ft
import flet_notifications as ftn
import storage
from device_link import DeviceError, FridgeDevice, apply_used, item_to_device
from models import CATEGORIES, Dairy

# Define app identity, color palette, alert window, and notification channel ID
APP_NAME = "EatWise"

PRIMARY = "#22A06B"
BG = "#E0E9E3"
SURFACE = "#FFFFFF"
TEXT = "#17332A"
TEXT_SECONDARY = "#4F6359"
CHIP_BG = "#D3E3D9"
WARNING = "#F59E0B"
FAILURE = "#E5484D"

EXPIRING_WITHIN_DAYS = 7
# The ESP32 beeps on door open only when the top food has this many days left or
# fewer. Kept shorter than the 7-day Expiring tab so the buzzer stays rare and
# meaningful (avoids alarm fatigue); the tab, LED and phone still warn earlier.
BUZZER_REMIND_DAYS = 2
CHANNEL_ID = "eatwise_urgent_v1"
DEVICE_SYNC_SECONDS = 5  # how often the app talks to the ESP32 fridge device

# Format remaining days into a short readable label
def days_text(days):
    if days < 0:
        n = -days
        return f"Expired {n} day{'s' if n != 1 else ''} ago"
    if days == 0:
        return "Today"
    return f"{days} day{'s' if days != 1 else ''} left"


# Build notification title and message based on the item's expiry date
def build_notification_copy(item):
    days = item.days_left()
    name = item.name.lower()
    if days < 0:
        d = -days
        unit = "day" if d == 1 else "days"
        return (
            f"Your {name} expired {d} {unit} ago",
            "Check the back of the fridge before it goes bad",
        )
    if days == 0:
        return (
            f"Your {name} expires today",
            "Don't let it hide in the back of the fridge",
        )
    unit = "day" if days == 1 else "days"
    return (
        f"Your {name} will expire in {days} {unit}",
        "Don't let it hide in the back of the fridge",
    )

# Pick status label and badge colors from remaining days
def status_style(days):
    if days < 0:
        return "Expired", FAILURE, ft.Colors.WHITE
    if days <= 3:
        return "Use soon", WARNING, TEXT
    return "Fresh", PRIMARY, ft.Colors.WHITE

# Load category icon image with fallback to "other"
def category_icon(category, size=40):
    known = {"vegetable", "fruit", "spice", "dairy", "meat", "other"}
    key = category.lower() if category.lower() in known else "other"
    return ft.Container(
        width=size,
        height=size,
        content=ft.Image(
            src=f"logo_{key}.png",
            width=size,
            height=size,
        ),
    )

# Build high-priority Android notification options safely
def high_priority_notif_options():
    return ftn.NotificationOptions(
        android=ftn.AndroidOptions(
            channel=CHANNEL_ID,
            priority=ftn.AndroidPriority.HIGH,
        )
    )

# Build the appropriate FoodItem subclass instance from category, name, dates, and expiry
def _build_item(category_name, name, added_on, expiry_date):
    cls = CATEGORIES[category_name]
    safe_expiry = max(expiry_date, added_on)
    if cls is Dairy:
        return Dairy(name, printed_expiry=safe_expiry, added_on=added_on)
    return cls(name, added_on=added_on, shelf_days=(safe_expiry - added_on).days)

# Main mobile app entry point
async def main(page: ft.Page):
    # Set basic page theme, background, and custom fonts
    page.title = APP_NAME
    page.theme_mode = ft.ThemeMode.LIGHT
    page.bgcolor = BG
    page.padding = 0
    page.fonts = {
        "Outfit": "Outfit-Regular.ttf",
        "OutfitBold": "Outfit-Bold.ttf",
    }
    page.theme = ft.Theme(font_family="Outfit")

    # Register local notification service and load saved settings
    notifications = ftn.Notifications()
    page.services.append(notifications)

    app_settings = storage.load_settings()
    notif_state = {
        "granted": False,
        "permission_checked": False,
    }

    # Create high-importance Android notification channel
    async def ensure_notif_channel():
        try:
            await notifications.create_channel(
                ftn.NotificationChannel(
                    id=CHANNEL_ID,
                    name=f"{APP_NAME} Urgent Alerts",
                    description="Notifications for expiring fridge items",
                    importance=ftn.AndroidImportance.MAX,
                    play_sound=True,
                    enable_vibration=True,
                )
            )
        except Exception as ex:
            print("Create channel info:", ex)

    # Ask for notification permission once without spamming dialogs
    async def ensure_permission(prompt_if_unchecked=False):
        if notif_state["granted"]:
            return True
        if not notif_state["permission_checked"] or prompt_if_unchecked:
            notif_state["permission_checked"] = True
            try:
                notif_state["granted"] = bool(await notifications.request_permissions())
            except Exception as ex:
                print("Notification permission request failed:", ex)
                notif_state["granted"] = False
        return notif_state["granted"]

    # Create styled text using regular or bold Outfit font
    def app_text(
        value,
        size=14,
        weight=ft.FontWeight.NORMAL,
        color=TEXT,
        text_align=None,
        max_lines=None,
        overflow=None,
    ):
        bold_weights = {
            ft.FontWeight.W_600,
            ft.FontWeight.W_700,
            ft.FontWeight.W_800,
            ft.FontWeight.W_900,
            ft.FontWeight.BOLD,
        }
        return ft.Text(
            value,
            size=size,
            weight=weight,
            color=color,
            text_align=text_align,
            max_lines=max_lines,
            overflow=overflow,
            font_family="OutfitBold" if weight in bold_weights else "Outfit",
        )

    # Reusable date picker control with minus/plus buttons and minimum date limit
    class DateStepper:
        def __init__(self, target_page, min_date=None):
            self.page = target_page
            self.min_date = min_date
            self.value = self.min_date or date.today()
            self.label = app_text(
                "",
                size=14,
                weight=ft.FontWeight.W_600,
                color=TEXT,
                text_align=ft.TextAlign.CENTER,
            )
            self.minus_btn = ft.IconButton(
                icon=ft.Icons.REMOVE,
                icon_color=PRIMARY,
                tooltip="1 day earlier",
                on_click=lambda e: self.step(-1),
            )
            self._render()
            self.control = ft.Row(
                spacing=8,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Container(
                        expand=True,
                        height=48,
                        bgcolor=SURFACE,
                        border_radius=12,
                        content=ft.Row(
                            spacing=0,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            controls=[
                                self.minus_btn,
                                ft.Container(expand=True, alignment=ft.Alignment.CENTER, content=self.label),
                                ft.IconButton(
                                    icon=ft.Icons.ADD,
                                    icon_color=PRIMARY,
                                    tooltip="1 day later",
                                    on_click=lambda e: self.step(1),
                                ),
                            ],
                        ),
                    ),
                    ft.Container(
                        width=48,
                        height=48,
                        border_radius=12,
                        bgcolor=PRIMARY,
                        alignment=ft.Alignment.CENTER,
                        on_click=lambda e: self.open_calendar(),
                        content=ft.Icon(ft.Icons.CALENDAR_MONTH, color=ft.Colors.WHITE),
                    ),
                ],
            )

        # Update date label and disable minus button when reaching min_date
        def _render(self):
            diff = (self.value - date.today()).days
            if diff == 0:
                when = "today"
            elif diff == 1:
                when = "in 1 day"
            elif diff > 1:
                when = f"in {diff} days"
            elif diff == -1:
                when = "1 day ago"
            else:
                when = f"{-diff} days ago"
            self.label.value = f"{self.value.strftime('%m/%d/%Y')} ({when})"

            at_min = self.min_date is not None and self.value <= self.min_date
            self.minus_btn.disabled = at_min
            self.minus_btn.icon_color = TEXT_SECONDARY if at_min else PRIMARY

        # Clamp selected date so it never goes earlier than min_date
        def set_value(self, new_date):
            if self.min_date is not None:
                new_date = max(new_date, self.min_date)
            self.value = new_date
            self._render()
            self.page.update()

        # Move selected date backward or forward by a number of days
        def step(self, days):
            self.set_value(self.value + timedelta(days=days))

        # Open native calendar dialog starting from min_date
        def open_calendar(self):
            def on_pick(e):
                picked = e.control.value
                if picked is not None:
                    self.set_value(picked.date() if isinstance(picked, datetime) else picked)

            midnight = datetime.min.time()
            start_date = self.min_date or date.today()
            picker = ft.DatePicker(
                value=datetime.combine(self.value, midnight),
                first_date=datetime.combine(start_date, midnight),
                last_date=datetime.combine(date.today() + timedelta(days=3650), midnight),
                on_change=on_pick,
            )
            self.page.show_dialog(picker)

    # Load fridge data and initialize UI state
    fridge = storage.load()
    state = {
        "tab": "expiring",
        "category": None,
        "fridge_category": None,
        "editing": None,
        "expired_open": False,
    }

    # Pick the most urgent item matching the Expiring tab order (expired first, then soon)
    def get_most_urgent_item():
        items = fridge.eat_first()
        expired = [i for i in items if i.days_left() < 0]
        soon = [i for i in items if 0 <= i.days_left() <= EXPIRING_WITHIN_DAYS]
        candidates = expired if expired else soon
        return candidates[0] if candidates else None

    # Pick exact timing when Android allows it, otherwise fall back to inexact timing.
    # Exact alarms need the SCHEDULE_EXACT_ALARM permission, which Android 14+ keeps
    # OFF until the user enables it; scheduling in an exact mode without it fails,
    # so before this fix no reminder was ever scheduled. Inexact mode needs no
    # special access and may only arrive a few minutes late.
    async def pick_schedule_mode(ask_user=False):
        try:
            allowed = await notifications.can_schedule_exact_alarms()
            if not allowed and ask_user:
                allowed = await notifications.request_exact_alarm_permission()
        except Exception as ex:
            print("Exact alarm check failed:", ex)
            allowed = False
        if allowed:
            return ftn.AndroidScheduleMode.EXACT_ALLOW_WHILE_IDLE
        return ftn.AndroidScheduleMode.INEXACT_ALLOW_WHILE_IDLE

    # Helper to schedule a single DAILY reminder slot (notif_id: 1 or 2)
    async def _schedule_single_slot(notif_id, hour, minute, target, schedule_mode):
        now = datetime.now().astimezone()
        scheduled_dt = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
        if scheduled_dt <= now:
            scheduled_dt += timedelta(days=1)

        title_text, sub_text = build_notification_copy(target)
        
        await notifications.schedule(
            notif_id,
            when=scheduled_dt,
            title=f"{APP_NAME} · {title_text}",
            body=sub_text,
            payload=target.name,
            options=high_priority_notif_options(),
            match_components=ftn.DateTimeComponents.TIME,
            schedule_mode=schedule_mode,
        )
        return scheduled_dt

    # Schedule or cancel both daily notifications (IDs 1 and 2) for the most urgent item
    async def sync_scheduled_notification(show_feedback=False):
        for notif_id in (1, 2):
            try:
                await notifications.cancel(notif_id)
            except Exception:
                pass

        enabled_1 = bool(app_settings.get("notif_enabled_1", True))
        enabled_2 = bool(app_settings.get("notif_enabled_2", True))
        if not enabled_1 and not enabled_2:
            return

        granted = await ensure_permission(prompt_if_unchecked=False)
        if not granted:
            if show_feedback:
                page.show_dialog(
                    ft.SnackBar(
                        ft.Text("Notification permission was denied. Check your phone's Settings.")
                    )
                )
            return

        await ensure_notif_channel()

        target = get_most_urgent_item()
        if target is None:
            if show_feedback:
                page.show_dialog(
                    ft.SnackBar(
                        ft.Text("Nothing is expiring soon, so no reminder was scheduled.")
                    )
                )
            return

        scheduled_times = []
        # Only open the exact-alarm settings screen when the user saves settings
        schedule_mode = await pick_schedule_mode(ask_user=show_feedback)

        try:
            if enabled_1:
                dt1 = await _schedule_single_slot(
                    1,
                    int(app_settings.get("notif_hour_1", 8)),
                    int(app_settings.get("notif_minute_1", 0)),
                    target,
                    schedule_mode,
                )
                scheduled_times.append(dt1.strftime("%H:%M"))

            if enabled_2:
                dt2 = await _schedule_single_slot(
                    2,
                    int(app_settings.get("notif_hour_2", 18)),
                    int(app_settings.get("notif_minute_2", 0)),
                    target,
                    schedule_mode,
                )
                scheduled_times.append(dt2.strftime("%H:%M"))

            if show_feedback:
                joined = ", ".join(scheduled_times)
                page.show_dialog(
                    ft.SnackBar(ft.Text(f"Saved! Reminders scheduled for {joined}"))
                )
        except Exception as ex:
            print("Schedule failed:", ex)
            if show_feedback:
                page.show_dialog(
                    ft.SnackBar(ft.Text(f"Could not schedule the reminder: {ex}"))
                )

    # Send an immediate test notification
    async def send_test_notification():
        granted = await ensure_permission(prompt_if_unchecked=False)
        if not granted:
            page.show_dialog(
                ft.SnackBar(
                    ft.Text("Notification permission is off. Enable it in your phone's Settings.")
                )
            )
            return

        await ensure_notif_channel()
        pending = await notifications.get_pending()
        page.show_dialog(ft.SnackBar(ft.Text(f"Scheduled reminders: {len(pending)}")))

        target = get_most_urgent_item()
        t1 = f"{int(app_settings.get('notif_hour_1', 8)):02d}:{int(app_settings.get('notif_minute_1', 0)):02d}"
        t2 = f"{int(app_settings.get('notif_hour_2', 18)):02d}:{int(app_settings.get('notif_minute_2', 0)):02d}"
        if target is not None:
            title_text, sub_text = build_notification_copy(target)
            title = f"{APP_NAME} · {title_text}"
            body = sub_text
        else:
            title = f"{APP_NAME} · Reminders Active"
            body = f"Daily reminders set for {t1} and {t2}"

        try:
            await notifications.show(
                id=99,
                title=title,
                body=body,
                options=high_priority_notif_options(),
            )
        except Exception as ex:
            print("Failed to send test notification:", ex)
            page.show_dialog(
                ft.SnackBar(ft.Text(f"Test notification error: {ex}"))
            )

    # Save fridge data to local storage
    def persist():
        try:
            storage.save(fridge)
        except OSError as ex:
            print("Failed to save:", ex)

    # Remove an item when used or thrown away, then refresh UI and notification
    def mark_used(item):
        fridge.remove(item)
        persist()
        refresh()
        page.run_task(sync_scheduled_notification)
        page.run_task(sync_device)

    # ---- ESP32 fridge device over Wi-Fi (logic lives in device_link.py) ----
    device_state = {"busy": False, "status": "Not connected", "ok": False}

    def set_device_status(text, ok):
        device_state["status"] = text
        device_state["ok"] = ok
        device_status_label.value = text
        device_status_label.color = PRIMARY if ok else TEXT_SECONDARY
        device_dot.bgcolor = PRIMARY if ok else FAILURE

    # Two-way sync: foods marked used on the device leave the app, then the
    # app sends its whole list so the device shows the same foods.
    async def sync_device(show_feedback=False):
        host = app_settings.get("device_host", "")
        if not app_settings.get("device_enabled") or not host:
            return
        if device_state["busy"]:
            return
        device_state["busy"] = True
        link = FridgeDevice(host)
        try:
            remote = await asyncio.to_thread(link.fetch_state)
            removed, ack = apply_used(fridge, remote.get("used", []))
            if removed:
                persist()
                refresh()
                page.run_task(sync_scheduled_notification)
            payload = [
                item_to_device(i, BUZZER_REMIND_DAYS) for i in fridge.all_items()
            ]
            await asyncio.to_thread(link.push_items, payload, ack)
            now_text = datetime.now().strftime("%H:%M:%S")
            set_device_status(f"Connected to {link.host} (synced {now_text})", True)
            if removed:
                names = ", ".join(i.name for i in removed)
                page.show_dialog(ft.SnackBar(ft.Text(f"Used on the fridge device: {names}")))
            elif show_feedback:
                page.show_dialog(ft.SnackBar(ft.Text("Fridge device synced.")))
        except DeviceError as ex:
            set_device_status(str(ex), False)
            if show_feedback:
                page.show_dialog(ft.SnackBar(ft.Text(f"Fridge device: {ex}")))
        finally:
            device_state["busy"] = False
        page.update()

    async def device_sync_loop():
        while True:
            await sync_device()
            await asyncio.sleep(DEVICE_SYNC_SECONDS)

    # Build a small pill badge for item status or days remaining
    def badge(label, bg, fg):
        return ft.Container(
            bgcolor=bg,
            border_radius=12,
            padding=ft.Padding.symmetric(horizontal=10, vertical=4),
            content=app_text(label, size=12, weight=ft.FontWeight.W_500, color=fg),
        )

    # Build a compact list row for a single ingredient
    def item_row(item):
        days = item.days_left()
        _, bg, fg = status_style(days)
        return ft.Container(
            bgcolor=SURFACE,
            border_radius=16,
            padding=ft.Padding.symmetric(horizontal=16, vertical=10),
            on_click=lambda e, it=item: open_edit(it),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Row(
                        expand=True,
                        spacing=12,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            category_icon(item.category, 40),
                            ft.Column(
                                expand=True,
                                spacing=2,
                                controls=[
                                    app_text(
                                        item.name,
                                        size=16,
                                        weight=ft.FontWeight.W_600,
                                        color=TEXT,
                                        max_lines=1,
                                        overflow=ft.TextOverflow.ELLIPSIS,
                                    ),
                                    app_text(item.category, size=12, color=TEXT_SECONDARY),
                                ],
                            ),
                        ],
                    ),
                    ft.Row(
                        spacing=8,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            badge(days_text(days), bg, fg),
                            ft.Container(
                                width=36,
                                height=36,
                                border_radius=10,
                                alignment=ft.Alignment.CENTER,
                                tooltip="Mark as used",
                                on_click=lambda e, it=item: mark_used(it),
                                content=ft.Image(
                                    src="logo_trash.png",
                                    width=22,
                                    height=22,
                                    fit=ft.BoxFit.CONTAIN,
                                ),
                            ),
                        ],
                    ),
                ],
            ),
        )

    # Build the featured card for the top "Use ASAP" item
    def top_card(item):
        days = item.days_left()
        word, bg, fg = status_style(days)
        return ft.Container(
            bgcolor=SURFACE,
            border_radius=20,
            padding=20,
            on_click=lambda e, it=item: open_edit(it),
            content=ft.Column(
                spacing=6,
                controls=[
                    ft.Row(controls=[badge(word, bg, fg)]),
                    ft.Row(
                        wrap=True,
                        spacing=8,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            app_text(
                                item.name,
                                size=22,
                                weight=ft.FontWeight.W_600,
                                color=TEXT,
                            ),
                            category_icon(item.category, 32),
                        ],
                    ),
                    app_text(days_text(days), size=34, weight=ft.FontWeight.W_700, color=TEXT),
                    app_text(
                        f"{item.category} · expires {item.expires_on().strftime('%d %b %Y')}",
                        size=12,
                        color=TEXT_SECONDARY,
                    ),
                    ft.Container(
                        height=48,
                        border_radius=14,
                        bgcolor=PRIMARY,
                        alignment=ft.Alignment.CENTER,
                        on_click=lambda e, it=item: mark_used(it),
                        content=ft.Row(
                            alignment=ft.MainAxisAlignment.CENTER,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            spacing=8,
                            controls=[
                                ft.Image(
                                    src="logo_trash.png",
                                    width=20,
                                    height=20,
                                    fit=ft.BoxFit.CONTAIN,
                                    color=ft.Colors.WHITE,
                                ),
                                app_text(
                                    "Mark as used",
                                    size=16,
                                    weight=ft.FontWeight.W_600,
                                    color=ft.Colors.WHITE,
                                ),
                            ],
                        ),
                    ),
                ],
            ),
        )

    # Display a centered placeholder message when a list is empty
    def empty_message(text):
        return ft.Container(
            padding=24,
            alignment=ft.Alignment.CENTER,
            content=app_text(text, size=14, color=TEXT_SECONDARY),
        )

    # Expand or collapse the expired items summary card
    def toggle_expired():
        state["expired_open"] = not state["expired_open"]
        refresh()

    # Group multiple expired items into a collapsible card so "Use ASAP" stays visible
    def expired_summary_card(expired_items):
        n = len(expired_items)
        is_open = state["expired_open"]
        controls = [
            ft.Row(
                spacing=8,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Icon(ft.Icons.WARNING_AMBER_ROUNDED, color=FAILURE, size=22),
                    app_text(
                        f"{n} items expired!",
                        size=18,
                        weight=ft.FontWeight.W_700,
                        color=TEXT,
                    ),
                ],
            ),
            app_text(
                "Throw them out before they affect the other items.",
                size=14,
                color=TEXT_SECONDARY,
            ),
            ft.Container(
                height=44,
                border_radius=14,
                bgcolor=SURFACE,
                border=ft.Border.all(1, FAILURE),
                alignment=ft.Alignment.CENTER,
                on_click=lambda e: toggle_expired(),
                content=ft.Row(
                    alignment=ft.MainAxisAlignment.CENTER,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=6,
                    controls=[
                        app_text(
                            "Hide details" if is_open else "See details",
                            size=14,
                            weight=ft.FontWeight.W_600,
                            color=TEXT,
                        ),
                        ft.Icon(
                            ft.Icons.KEYBOARD_ARROW_UP if is_open else ft.Icons.KEYBOARD_ARROW_DOWN,
                            color=FAILURE,
                            size=20,
                        ),
                    ],
                ),
            ),
        ]
        if is_open:
            controls.extend(item_row(it) for it in expired_items)
        return ft.Container(
            bgcolor="#F8E6E1",
            border_radius=20,
            padding=16,
            content=ft.Column(spacing=10, controls=controls),
        )

    # Temporary values and controls for 2 daily reminder slots
    temp_settings = {
        "enabled_1": app_settings.get("notif_enabled_1", True),
        "hour_1": app_settings.get("notif_hour_1", 8),
        "minute_1": app_settings.get("notif_minute_1", 0),
        "enabled_2": app_settings.get("notif_enabled_2", True),
        "hour_2": app_settings.get("notif_hour_2", 18),
        "minute_2": app_settings.get("notif_minute_2", 0),
    }

    time_label_1 = app_text(
        f"{temp_settings['hour_1']:02d}:{temp_settings['minute_1']:02d}",
        size=22,
        weight=ft.FontWeight.W_700,
        color=TEXT,
    )
    time_label_2 = app_text(
        f"{temp_settings['hour_2']:02d}:{temp_settings['minute_2']:02d}",
        size=22,
        weight=ft.FontWeight.W_700,
        color=TEXT,
    )
    settings_status_label = app_text("", size=12, color=TEXT_SECONDARY)

    device_host_field = ft.TextField(
        label="Device address (shown on its screen)",
        hint_text="e.g. 192.168.43.50",
        value=app_settings.get("device_host", ""),
        bgcolor=SURFACE,
        border=ft.OutlineInputBorder(border_radius=12),
        dense=True,
        keyboard_type=ft.KeyboardType.URL,
    )
    device_switch = ft.Switch(
        value=app_settings.get("device_enabled", False),
        active_color=PRIMARY,
    )
    device_status_label = app_text("Not connected", size=12, color=TEXT_SECONDARY)
    device_dot = ft.Container(width=10, height=10, border_radius=5, bgcolor=FAILURE)

    # Save the device address right away and try one sync, so the user sees the result
    def connect_device_now():
        host = (device_host_field.value or "").strip()
        if not host:
            # sync_device() skips an empty address, so "Connecting..." would never clear
            set_device_status("Type the address shown on the device's screen first.", False)
            page.update()
            return
        app_settings["device_host"] = host
        app_settings["device_enabled"] = True
        device_switch.value = True
        storage.save_settings(app_settings)
        set_device_status("Connecting...", False)
        page.update()
        page.run_task(sync_device, True)

    def _device_card():
        return ft.Container(
            bgcolor=SURFACE,
            border_radius=16,
            padding=ft.Padding.symmetric(horizontal=16, vertical=12),
            content=ft.Column(
                spacing=8,
                controls=[
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            app_text("Fridge device (Wi-Fi)", size=14, weight=ft.FontWeight.W_600, color=TEXT),
                            device_switch,
                        ],
                    ),
                    device_host_field,
                    ft.Row(
                        spacing=8,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[device_dot, ft.Container(expand=True, content=device_status_label)],
                    ),
                    ft.Container(
                        height=40,
                        border_radius=12,
                        bgcolor=CHIP_BG,
                        alignment=ft.Alignment.CENTER,
                        on_click=lambda e: connect_device_now(),
                        content=app_text("Connect and sync now", size=13, weight=ft.FontWeight.W_600, color=PRIMARY),
                    ),
                ],
            ),
        )

    def update_settings_preview():
        time_label_1.value = f"{temp_settings['hour_1']:02d}:{temp_settings['minute_1']:02d}"
        time_label_2.value = f"{temp_settings['hour_2']:02d}:{temp_settings['minute_2']:02d}"
        active = []
        if temp_settings["enabled_1"]:
            active.append(time_label_1.value)
        if temp_settings["enabled_2"]:
            active.append(time_label_2.value)
        if active:
            settings_status_label.value = f"Active reminders: {', '.join(active)}"
        else:
            settings_status_label.value = "Both daily reminders are turned off"

    switch_1 = ft.Switch(
        value=temp_settings["enabled_1"],
        active_color=PRIMARY,
        on_change=lambda e: _toggle_slot(1, e.control.value),
    )
    switch_2 = ft.Switch(
        value=temp_settings["enabled_2"],
        active_color=PRIMARY,
        on_change=lambda e: _toggle_slot(2, e.control.value),
    )

    def _toggle_slot(slot_num, val):
        temp_settings[f"enabled_{slot_num}"] = bool(val)
        update_settings_preview()
        page.update()

    def open_time_picker(slot_num):
        def on_time_picked(ev):
            picked = ev.control.value
            if picked is not None:
                temp_settings[f"hour_{slot_num}"] = picked.hour
                temp_settings[f"minute_{slot_num}"] = picked.minute
                update_settings_preview()
                page.update()

        picker = ft.TimePicker(
            value=time(
                hour=temp_settings[f"hour_{slot_num}"],
                minute=temp_settings[f"minute_{slot_num}"],
            ),
            on_change=on_time_picked,
        )
        page.show_dialog(picker)

    def _reminder_slot_card(label_title, time_lbl, sw_ctrl, slot_num):
        return ft.Container(
            bgcolor=SURFACE,
            border_radius=16,
            padding=ft.Padding.symmetric(horizontal=16, vertical=12),
            content=ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Column(
                        spacing=2,
                        controls=[
                            app_text(label_title, size=14, weight=ft.FontWeight.W_600, color=TEXT),
                            time_lbl,
                        ],
                    ),
                    ft.Row(
                        spacing=8,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Container(
                                padding=ft.Padding.symmetric(horizontal=12, vertical=8),
                                border_radius=12,
                                bgcolor=CHIP_BG,
                                on_click=lambda e, s=slot_num: open_time_picker(s),
                                content=ft.Row(
                                    spacing=4,
                                    controls=[
                                        ft.Icon(ft.Icons.ACCESS_TIME, size=16, color=PRIMARY),
                                        app_text("Time", size=13, weight=ft.FontWeight.W_600, color=PRIMARY),
                                    ],
                                ),
                            ),
                            sw_ctrl,
                        ],
                    ),
                ],
            ),
        )

    def open_settings():
        temp_settings["enabled_1"] = app_settings.get("notif_enabled_1", True)
        temp_settings["hour_1"] = app_settings.get("notif_hour_1", 8)
        temp_settings["minute_1"] = app_settings.get("notif_minute_1", 0)
        temp_settings["enabled_2"] = app_settings.get("notif_enabled_2", True)
        temp_settings["hour_2"] = app_settings.get("notif_hour_2", 18)
        temp_settings["minute_2"] = app_settings.get("notif_minute_2", 0)
        switch_1.value = temp_settings["enabled_1"]
        switch_2.value = temp_settings["enabled_2"]
        device_host_field.value = app_settings.get("device_host", "")
        device_switch.value = app_settings.get("device_enabled", False)
        update_settings_preview()
        settings_sheet.visible = True
        page.update()

    def close_settings():
        settings_sheet.visible = False
        page.update()

    def save_settings_action():
        app_settings.update(
            {
                "notif_enabled_1": temp_settings["enabled_1"],
                "notif_hour_1": temp_settings["hour_1"],
                "notif_minute_1": temp_settings["minute_1"],
                "notif_enabled_2": temp_settings["enabled_2"],
                "notif_hour_2": temp_settings["hour_2"],
                "notif_minute_2": temp_settings["minute_2"],
                "device_host": (device_host_field.value or "").strip(),
                "device_enabled": bool(device_switch.value),
            }
        )
        storage.save_settings(app_settings)
        close_settings()
        page.run_task(sync_scheduled_notification, True)
        page.run_task(sync_device)

    settings_sheet = ft.Container(
        visible=False,
        left=0,
        right=0,
        top=0,
        bottom=0,
        bgcolor="#80283326",
        content=ft.Column(
            expand=True,
            alignment=ft.MainAxisAlignment.END,
            controls=[
                ft.Container(
                    bgcolor=BG,
                    border_radius=24,
                    padding=20,
                    content=ft.Column(
                        tight=True,
                        spacing=12,
                        scroll=ft.ScrollMode.AUTO,
                        controls=[
                            ft.Row(
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                controls=[
                                    app_text(
                                        "Settings",
                                        size=22,
                                        weight=ft.FontWeight.W_600,
                                        color=TEXT,
                                    ),
                                    ft.IconButton(
                                        icon=ft.Icons.CLOSE,
                                        icon_color=TEXT,
                                        on_click=lambda e: close_settings(),
                                    ),
                                ],
                            ),
                            settings_status_label,
                            _reminder_slot_card("Reminder 1", time_label_1, switch_1, 1),
                            _reminder_slot_card("Reminder 2", time_label_2, switch_2, 2),
                            _device_card(),
                            ft.Container(
                                height=44,
                                border_radius=14,
                                bgcolor=CHIP_BG,
                                alignment=ft.Alignment.CENTER,
                                on_click=lambda e: page.run_task(send_test_notification),
                                content=app_text(
                                    "Test notification now",
                                    size=14,
                                    weight=ft.FontWeight.W_600,
                                    color=TEXT,
                                ),
                            ),
                            ft.Container(
                                height=48,
                                border_radius=14,
                                bgcolor=PRIMARY,
                                alignment=ft.Alignment.CENTER,
                                on_click=lambda e: save_settings_action(),
                                content=app_text(
                                    "Save settings",
                                    size=16,
                                    weight=ft.FontWeight.W_600,
                                    color=ft.Colors.WHITE,
                                ),
                            ),
                        ],
                    ),
                )
            ],
        ),
    )

    # Build top header, scrollable list area, category filter chips, and floating navbar
    header_text = app_text("Expiring", size=24, weight=ft.FontWeight.W_700, color=TEXT)
    settings_button = ft.Container(
        width=40,
        height=40,
        border_radius=12,
        bgcolor=SURFACE,
        alignment=ft.Alignment.CENTER,
        tooltip="Settings",
        on_click=lambda e: open_settings(),
        content=ft.Image(
            src="logo_settings.png",
            width=22,
            height=22,
            fit=ft.BoxFit.CONTAIN,
        ),
    )

    list_column = ft.Column(
        spacing=12,
        scroll=ft.ScrollMode.AUTO,
        expand=True,
    )

    expiring_label = app_text("Expiring", size=16, weight=ft.FontWeight.W_600, color=ft.Colors.WHITE)
    fridge_label = app_text("My Fridge", size=16, weight=ft.FontWeight.W_600, color=TEXT)

    # Switch between Expiring and My Fridge tabs
    def switch_tab(name):
        state["tab"] = name
        if name != "fridge":
            state["fridge_category"] = None
        refresh()

    # Filter My Fridge items by selected category
    def toggle_fridge_category(cat_name):
        state["fridge_category"] = cat_name
        refresh()

    filter_chips = {}
    filter_row = ft.Row(scroll=ft.ScrollMode.AUTO, spacing=8)

    for opt in [None] + list(CATEGORIES.keys()):
        label = "All" if opt is None else opt
        txt = app_text(label, size=14, weight=ft.FontWeight.W_500, color=TEXT)
        chip = ft.Container(
            bgcolor=CHIP_BG,
            border_radius=18,
            padding=ft.Padding.symmetric(horizontal=14, vertical=8),
            on_click=lambda e, c=opt: toggle_fridge_category(c),
            content=txt,
        )
        filter_chips[opt] = (chip, txt)
        filter_row.controls.append(chip)

    # Highlight the active category filter chip
    def sync_filter_chips():
        selected = state["fridge_category"]
        for opt, (chip, txt) in filter_chips.items():
            active = selected == opt
            chip.bgcolor = PRIMARY if active else CHIP_BG
            txt.color = ft.Colors.WHITE if active else TEXT

    tab_expiring = ft.Container(
        expand=True,
        height=44,
        border_radius=22,
        bgcolor=PRIMARY,
        alignment=ft.Alignment.CENTER,
        content=expiring_label,
        on_click=lambda e: switch_tab("expiring"),
    )
    tab_fridge = ft.Container(
        expand=True,
        height=44,
        border_radius=22,
        alignment=ft.Alignment.CENTER,
        content=fridge_label,
        on_click=lambda e: switch_tab("fridge"),
    )

    kapsul_navbar = ft.Container(
        expand=True,
        height=60,
        bgcolor="#C9FFFEFA",
        blur=ft.Blur(14, 14),
        border=ft.Border.all(1, "#BFFFFFFF"),
        border_radius=30,
        padding=8,
        content=ft.Row(controls=[tab_expiring, tab_fridge], spacing=0),
    )

    tombol_plus = ft.Container(
        width=48,
        height=48,
        border_radius=24,
        bgcolor=PRIMARY,
        alignment=ft.Alignment.CENTER,
        content=ft.Icon(ft.Icons.ADD, color=ft.Colors.WHITE, size=24),
        on_click=lambda e: open_sheet(),
    )

    navbar = ft.Container(
        padding=ft.Padding.symmetric(horizontal=16, vertical=12),
        content=ft.Row(
            controls=[kapsul_navbar, tombol_plus],
            spacing=24,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
    )

    scroll_area = ft.Container(
        left=0,
        right=0,
        top=0,
        bottom=0,
        content=ft.Column(
            expand=True,
            spacing=0,
            controls=[
                ft.Container(
                    padding=ft.Padding.symmetric(horizontal=16, vertical=12),
                    content=ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            header_text,
                            settings_button,
                        ],
                    ),
                ),
                ft.Container(
                    expand=True,
                    padding=ft.Padding.only(left=16, right=16, top=8),
                    content=list_column,
                ),
            ],
        ),
    )

    floating_navbar = ft.Container(
        left=0,
        right=0,
        bottom=0,
        content=navbar,
    )

    # Add ingredient form controls with dates before today disabled
    chips = {}
    add_date = DateStepper(page, min_date=date.today())

    # Select category and prefill default shelf-life expiry date
    def select_category(name):
        state["category"] = name
        for n, chip in chips.items():
            chosen = n == name
            chip.bgcolor = PRIMARY if chosen else CHIP_BG
            chip.content.color = ft.Colors.WHITE if chosen else TEXT
        add_date.set_value(
            date.today() + timedelta(days=CATEGORIES[name].DEFAULT_SHELF_DAYS)
        )

    for cat_name in CATEGORIES:
        chips[cat_name] = ft.Container(
            bgcolor=CHIP_BG,
            border_radius=18,
            padding=ft.Padding.symmetric(horizontal=14, vertical=8),
            on_click=lambda e, n=cat_name: select_category(n),
            content=app_text(cat_name, size=14, weight=ft.FontWeight.W_500, color=TEXT),
        )

    name_field = ft.TextField(
        label="Name", bgcolor=SURFACE, border=ft.OutlineInputBorder(border_radius=12)
    )
    error_text = app_text("", size=12, color=FAILURE)
    error_text.visible = False

    # Show validation error inside the add ingredient form
    def show_error(message):
        error_text.value = message
        error_text.visible = True
        page.update()

    # Validate inputs, create item, save to storage, and refresh UI
    def on_add():
        name = (name_field.value or "").strip()
        category = state["category"]
        if not name:
            show_error("Please enter a name.")
            return
        if category is None:
            show_error("Please choose a category.")
            return

        today = date.today()
        expiry = max(add_date.value, today)
        item = _build_item(category, name, today, expiry)

        fridge.add(item)
        persist()
        close_sheet()
        refresh()
        page.run_task(sync_scheduled_notification)
        page.run_task(sync_device)

    sheet = ft.Container(
        visible=False,
        left=0,
        right=0,
        top=0,
        bottom=0,
        bgcolor="#80283326",
        content=ft.Column(
            expand=True,
            alignment=ft.MainAxisAlignment.END,
            controls=[
                ft.Container(
                    bgcolor=BG,
                    border_radius=24,
                    padding=20,
                    content=ft.Column(
                        tight=True,
                        spacing=12,
                        scroll=ft.ScrollMode.AUTO,
                        controls=[
                            ft.Row(
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                controls=[
                                    app_text(
                                        "Add ingredient",
                                        size=22,
                                        weight=ft.FontWeight.W_600,
                                        color=TEXT,
                                    ),
                                    ft.IconButton(
                                        icon=ft.Icons.CLOSE,
                                        icon_color=TEXT,
                                        on_click=lambda e: close_sheet(),
                                    ),
                                ],
                            ),
                            app_text("Category", size=12, color=TEXT_SECONDARY),
                            ft.Row(
                                controls=list(chips.values()),
                                wrap=True,
                                spacing=8,
                                run_spacing=8,
                            ),
                            name_field,
                            app_text("Expiry date", size=12, color=TEXT_SECONDARY),
                            add_date.control,
                            error_text,
                            ft.Container(
                                height=48,
                                border_radius=14,
                                bgcolor=PRIMARY,
                                alignment=ft.Alignment.CENTER,
                                on_click=lambda e: on_add(),
                                content=app_text(
                                    "Add",
                                    size=16,
                                    weight=ft.FontWeight.W_600,
                                    color=ft.Colors.WHITE,
                                ),
                            ),
                        ],
                    ),
                )
            ],
        ),
    )

    # Reset and open the add ingredient sheet with today as the earliest allowed date
    def open_sheet():
        name_field.value = ""
        error_text.visible = False
        state["category"] = None
        for chip in chips.values():
            chip.bgcolor = CHIP_BG
            chip.content.color = TEXT
        today = date.today()
        add_date.min_date = today
        add_date.set_value(today)
        sheet.visible = True
        page.update()

    # Hide the add ingredient sheet
    def close_sheet():
        sheet.visible = False
        page.update()

    # Edit ingredient form controls: category chips, name field, and expiry date stepper
    edit_state = {"category": None}
    edit_chips = {}
    edit_name_field = ft.TextField(
        label="Name", bgcolor=SURFACE, border=ft.OutlineInputBorder(border_radius=12)
    )
    edit_date = DateStepper(page, min_date=date.today())
    edit_error = app_text("", size=12, color=FAILURE)
    edit_error.visible = False

    def select_edit_category(name):
        edit_state["category"] = name
        for n, chip in edit_chips.items():
            chosen = n == name
            chip.bgcolor = PRIMARY if chosen else CHIP_BG
            chip.content.color = ft.Colors.WHITE if chosen else TEXT
        page.update()

    for cat_name in CATEGORIES:
        edit_chips[cat_name] = ft.Container(
            bgcolor=CHIP_BG,
            border_radius=18,
            padding=ft.Padding.symmetric(horizontal=14, vertical=8),
            on_click=lambda e, n=cat_name: select_edit_category(n),
            content=app_text(cat_name, size=14, weight=ft.FontWeight.W_500, color=TEXT),
        )

    # Show validation error inside the edit sheet
    def show_edit_error(message):
        edit_error.value = message
        edit_error.visible = True
        page.update()

    # Open the edit sheet for the tapped ingredient
    def open_edit(item):
        state["editing"] = item
        edit_name_field.value = item.name
        edit_error.visible = False
        edit_date.min_date = item.added_on
        edit_date.set_value(item.expires_on())
        edit_state["category"] = item.category
        for n, chip in edit_chips.items():
            chosen = n == item.category
            chip.bgcolor = PRIMARY if chosen else CHIP_BG
            chip.content.color = ft.Colors.WHITE if chosen else TEXT
        edit_sheet.visible = True
        page.update()

    # Hide the edit sheet and clear active item
    def close_edit():
        edit_sheet.visible = False
        state["editing"] = None
        page.update()

    # Save updated category, name, and expiry date, then reschedule notification
    def on_save_edit():
        item = state["editing"]
        if item is None:
            return
        new_name = (edit_name_field.value or "").strip()
        new_category = edit_state["category"]
        if not new_name:
            show_edit_error("Please enter a name.")
            return
        if new_category is None:
            show_edit_error("Please choose a category.")
            return
        if edit_date.value < item.added_on:
            show_edit_error("Expiry date cannot be before the date added.")
            return

        try:
            if new_category == item.category:
                item.rename(new_name)
                item.set_expiry(edit_date.value)
            else:
                replacement = _build_item(
                    new_category,
                    new_name,
                    item.added_on,
                    edit_date.value,
                )
                fridge.remove(item)
                fridge.add(replacement)
        except ValueError as ex:
            show_edit_error(str(ex))
            return

        persist()
        close_edit()
        refresh()
        page.run_task(sync_scheduled_notification)
        page.run_task(sync_device)

    edit_sheet = ft.Container(
        visible=False,
        left=0,
        right=0,
        top=0,
        bottom=0,
        bgcolor="#80283326",
        content=ft.Column(
            expand=True,
            alignment=ft.MainAxisAlignment.END,
            controls=[
                ft.Container(
                    bgcolor=BG,
                    border_radius=24,
                    padding=20,
                    content=ft.Column(
                        tight=True,
                        spacing=12,
                        scroll=ft.ScrollMode.AUTO,
                        controls=[
                            ft.Row(
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                controls=[
                                    app_text(
                                        "Edit ingredient",
                                        size=22,
                                        weight=ft.FontWeight.W_600,
                                        color=TEXT,
                                    ),
                                    ft.IconButton(
                                        icon=ft.Icons.CLOSE,
                                        icon_color=TEXT,
                                        on_click=lambda e: close_edit(),
                                    ),
                                ],
                            ),
                            app_text("Category", size=12, color=TEXT_SECONDARY),
                            ft.Row(
                                controls=list(edit_chips.values()),
                                wrap=True,
                                spacing=8,
                                run_spacing=8,
                            ),
                            edit_name_field,
                            app_text("Expiry date", size=12, color=TEXT_SECONDARY),
                            edit_date.control,
                            edit_error,
                            ft.Container(
                                height=48,
                                border_radius=14,
                                bgcolor=PRIMARY,
                                alignment=ft.Alignment.CENTER,
                                on_click=lambda e: on_save_edit(),
                                content=app_text(
                                    "Save",
                                    size=16,
                                    weight=ft.FontWeight.W_600,
                                    color=ft.Colors.WHITE,
                                ),
                            ),
                        ],
                    ),
                )
            ],
        ),
    )

    # Redraw the active tab content from current fridge items
    def refresh():
        items = fridge.eat_first()

        if state["tab"] == "expiring":
            list_column.controls.clear()
            header_text.value = "Expiring"
            soon = [i for i in items if 0 <= i.days_left() <= EXPIRING_WITHIN_DAYS]
            expired = [i for i in items if i.days_left() < 0]
            if len(expired) < 2:
                state["expired_open"] = False

            if not soon and not expired:
                list_column.controls.append(empty_message("Nothing is expiring soon."))
            else:
                if expired:
                    list_column.controls.append(
                        app_text(
                            "Get out of your fridge",
                            size=16,
                            weight=ft.FontWeight.W_600,
                            color=TEXT,
                        )
                    )
                    if len(expired) == 1:
                        list_column.controls.append(item_row(expired[0]))
                    else:
                        list_column.controls.append(expired_summary_card(expired))

                if soon:
                    list_column.controls.append(
                        app_text("Use ASAP", size=16, weight=ft.FontWeight.W_600, color=TEXT)
                    )
                    list_column.controls.append(top_card(soon[0]))

                if len(soon) > 1:
                    list_column.controls.append(
                        app_text(
                            "Also expiring",
                            size=16,
                            weight=ft.FontWeight.W_600,
                            color=TEXT,
                        )
                    )
                    for it in soon[1:]:
                        list_column.controls.append(item_row(it))
        else:
            header_text.value = "My Fridge"
            sync_filter_chips()
            if not list_column.controls or list_column.controls[0] is not filter_row:
                list_column.controls.clear()
                list_column.controls.append(filter_row)
            else:
                del list_column.controls[1:]

            selected_cat = state["fridge_category"]
            filtered = (
                items
                if selected_cat is None
                else [i for i in items if i.category == selected_cat]
            )
            if not filtered:
                msg = (
                    "Your fridge is empty. Tap + to add an ingredient."
                    if not items
                    else f"No {selected_cat.lower()} items in your fridge."
                )
                list_column.controls.append(empty_message(msg))
            else:
                for it in filtered:
                    list_column.controls.append(item_row(it))

        list_column.controls.append(
            ft.Container(height=96, bgcolor=ft.Colors.TRANSPARENT)
        )

        on_expiring = state["tab"] == "expiring"
        tab_expiring.bgcolor = PRIMARY if on_expiring else None
        expiring_label.color = ft.Colors.WHITE if on_expiring else TEXT
        tab_fridge.bgcolor = None if on_expiring else PRIMARY
        fridge_label.color = TEXT if on_expiring else ft.Colors.WHITE
        page.update()

    # Stack main scroll view, floating navbar, and modal sheets inside SafeArea
    root = ft.Stack(
        expand=True,
        controls=[
            scroll_area,
            floating_navbar,
            sheet,
            edit_sheet,
            settings_sheet,
        ],
    )
    page.add(ft.SafeArea(root, expand=True))
    refresh()

    # Ask permission only after the UI is visible, so the screen is not blank
    if await ensure_permission(prompt_if_unchecked=True):
        await ensure_notif_channel()
    page.run_task(sync_scheduled_notification)
    page.run_task(device_sync_loop)


# Run the Flet app with local assets directory
ft.run(main, assets_dir="assets")