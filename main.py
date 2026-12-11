import inspect
import flet as ft
import flet_notifications as ftn
from datetime import date, datetime, time, timedelta

import storage
from models import CATEGORIES, Dairy

PRIMARY = "#526B3D"
BG = "#F5F1E6"
SURFACE = "#FFFEFA"
TEXT = "#283326"
TEXT_SECONDARY = "#727968"
CHIP_BG = "#E9E4D5"
WARNING = "#E3A04A"
FAILURE = "#C66A55"

# Tab "Expiring" menampilkan bahan dengan sisa hari <= angka ini.
EXPIRING_WITHIN_DAYS = 7
CHANNEL_ID = "eatmefirst_urgent_v3"


def days_text(days):
    if days < 0:
        n = -days
        return f"Expired {n} day{'s' if n != 1 else ''} ago"
    if days == 0:
        return "Today"
    return f"{days} day{'s' if days != 1 else ''} left"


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


def status_style(days):
    """Mengembalikan (kata status, warna latar badge, warna teks badge)."""
    if days < 0:
        return "Expired", FAILURE, ft.Colors.WHITE
    if days <= 3:
        return "Use soon", WARNING, ft.Colors.WHITE
    return "Fresh", PRIMARY, ft.Colors.WHITE


def category_icon(category, size=40):
    """Gambar kategori: logo_vegetable.png, logo_fruit.png, dst.
    Kategori yang tidak punya file memakai logo_other.png."""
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


def high_priority_notif_options():
    """Konfigurasi Android agar notifikasi memakai channel MAX/High tanpa error parameter."""
    valid_params = inspect.signature(ftn.AndroidOptions.__init__).parameters
    kwargs = {"channel": CHANNEL_ID}
    if "priority" in valid_params and hasattr(ftn, "AndroidPriority"):
        kwargs["priority"] = ftn.AndroidPriority.HIGH
    return ftn.NotificationOptions(android=ftn.AndroidOptions(**kwargs))


async def main(page: ft.Page):
    page.title = "EatMeFirst"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.bgcolor = BG
    page.padding = 0
    page.fonts = {
        "Outfit": "Outfit-Regular.ttf",
        "OutfitBold": "Outfit-Bold.ttf",
    }
    page.theme = ft.Theme(font_family="Outfit")

    if page.platform in [
        ft.PagePlatform.WINDOWS,
        ft.PagePlatform.MACOS,
        ft.PagePlatform.LINUX,
    ]:
        page.window.width = 360
        page.window.height = 800
        page.window.min_width = 360
        page.window.max_width = 420

    # ---------- setup notifikasi & pengaturan jam ----------
    notifications = ftn.Notifications()
    page.services.append(notifications)

    app_settings = storage.load_settings()
    notif_state = {
        "granted": False,
    }

    async def ensure_notif_channel():
        try:
            valid_params = inspect.signature(ftn.NotificationChannel.__init__).parameters
            kwargs = {
                "id": CHANNEL_ID,
                "name": "EatMeFirst Urgent Alerts",
                "importance": ftn.AndroidImportance.MAX,
            }
            if "description" in valid_params:
                kwargs["description"] = "Notifications for expiring fridge items"
            if "play_sound" in valid_params:
                kwargs["play_sound"] = True
            if "enable_vibration" in valid_params:
                kwargs["enable_vibration"] = True
            await notifications.create_channel(ftn.NotificationChannel(**kwargs))
        except Exception as ex:
            print("Create channel info:", ex)

    try:
        notif_state["granted"] = await notifications.request_permissions()
        await ensure_notif_channel()
    except Exception as ex:
        print("Izin notifikasi gagal diminta:", ex)
        notif_state["granted"] = False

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

    class DateStepper:
        """Pemilih tanggal: [ -  12/16/2026 (in 5 days)  + ] [kalender]."""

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

        def set_value(self, new_date):
            if self.min_date is not None:
                new_date = max(new_date, self.min_date)
            self.value = new_date
            self._render()
            self.page.update()

        def step(self, days):
            self.set_value(self.value + timedelta(days=days))

        def open_calendar(self):
            def on_pick(e):
                picked = e.control.value
                if picked is not None:
                    self.set_value(picked.date() if isinstance(picked, datetime) else picked)

            midnight = datetime.min.time()
            start_date = self.min_date or (date.today() - timedelta(days=3650))
            picker = ft.DatePicker(
                value=datetime.combine(self.value, midnight),
                first_date=datetime.combine(start_date, midnight),
                last_date=datetime.combine(date.today() + timedelta(days=3650), midnight),
                on_change=on_pick,
            )
            self.page.show_dialog(picker)

    fridge = storage.load()
    state = {
        "tab": "expiring",
        "category": None,
        "fridge_category": None,
        "editing": None,
    }

    def get_most_urgent_item():
        items = fridge.eat_first()
        soon = [i for i in items if 0 <= i.days_left() <= EXPIRING_WITHIN_DAYS]
        expired = [i for i in items if i.days_left() < 0]
        candidates = soon if soon else expired
        return candidates[0] if candidates else None

    async def sync_scheduled_notification(show_feedback=False):
        """Menjadwalkan notifikasi harian pada jam & menit yang diatur user."""
        try:
            await notifications.cancel(1)
        except Exception:
            pass

        if not app_settings.get("notif_enabled", True):
            return

        if not notif_state["granted"]:
            try:
                notif_state["granted"] = await notifications.request_permissions()
            except Exception:
                notif_state["granted"] = False
        if not notif_state["granted"]:
            if show_feedback:
                page.show_dialog(
                    ft.SnackBar(ft.Text("Izin notifikasi HP ditolak. Cek Settings HP."))
                )
            return

        await ensure_notif_channel()

        target = get_most_urgent_item()
        if target is None:
            if show_feedback:
                page.show_dialog(
                    ft.SnackBar(ft.Text("Minimal harus ada 1 bahan di kulkas."))
                )
            return

        hour = int(app_settings.get("notif_hour", 8))
        minute = int(app_settings.get("notif_minute", 0))

        now = datetime.now().astimezone()
        scheduled_dt = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
        if scheduled_dt <= now:
            scheduled_dt += timedelta(days=1)

        title_text, sub_text = build_notification_copy(target)

        sig_params = inspect.signature(notifications.schedule).parameters
        sched_kwargs = {
            "id": 1,
            "title": f"EatMeFirst! · {title_text}",
            "body": sub_text,
            "payload": target.name,
            "options": high_priority_notif_options(),
        }
        if "schedule_mode" in sig_params and hasattr(ftn, "AndroidScheduleMode"):
            sched_kwargs["schedule_mode"] = ftn.AndroidScheduleMode.EXACT_ALLOW_WHILE_IDLE

        for time_param in ("trigger_at", "when", "date_time", "schedule_time", "at", "time"):
            if time_param in sig_params:
                sched_kwargs[time_param] = scheduled_dt
                break

        try:
            await notifications.schedule(**sched_kwargs)
            if show_feedback:
                page.show_dialog(
                    ft.SnackBar(
                        ft.Text(f"Tersimpan! Notif dijadwalkan pukul {scheduled_dt.strftime('%H:%M')}")
                    )
                )
        except Exception as ex:
            if show_feedback:
                page.show_dialog(
                    ft.SnackBar(ft.Text(f"Error schedule ({list(sig_params.keys())}): {ex}"))
                )

    async def send_test_notification():
        if not notif_state["granted"]:
            try:
                notif_state["granted"] = await notifications.request_permissions()
            except Exception:
                notif_state["granted"] = False
        if not notif_state["granted"]:
            return

        await ensure_notif_channel()

        target = get_most_urgent_item()
        if target is not None:
            title_text, sub_text = build_notification_copy(target)
            title = f"EatMeFirst! · {title_text}"
            body = sub_text
        else:
            title = "EatMeFirst! · Reminder Active"
            body = f"Daily reminder set for {app_settings['notif_hour']:02d}:{app_settings['notif_minute']:02d}"

        try:
            await notifications.show(
                id=99,
                title=title,
                body=body,
                options=high_priority_notif_options(),
            )
        except Exception as ex:
            print("Gagal mengirim test notifikasi:", ex)

    # ---------- fungsi bantu ----------
    def persist():
        try:
            storage.save(fridge)
        except OSError as ex:
            print("Gagal menyimpan:", ex)

    def mark_used(item):
        fridge.remove(item)
        persist()
        refresh()
        page.run_task(sync_scheduled_notification)

    def badge(label, bg, fg):
        return ft.Container(
            bgcolor=bg,
            border_radius=12,
            padding=ft.Padding.symmetric(horizontal=10, vertical=4),
            content=app_text(label, size=12, weight=ft.FontWeight.W_500, color=fg),
        )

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

    def empty_message(text):
        return ft.Container(
            padding=24,
            alignment=ft.Alignment.CENTER,
            content=app_text(text, size=14, color=TEXT_SECONDARY),
        )

    # ---------- halaman / overlay pengaturan notifikasi ----------
    temp_settings = {
        "enabled": app_settings["notif_enabled"],
        "hour": app_settings["notif_hour"],
        "minute": app_settings["notif_minute"],
    }

    settings_time_label = app_text(
        f"{temp_settings['hour']:02d}:{temp_settings['minute']:02d}",
        size=28,
        weight=ft.FontWeight.W_700,
        color=TEXT,
    )
    settings_status_label = app_text("", size=12, color=TEXT_SECONDARY)

    def update_settings_preview():
        settings_time_label.value = f"{temp_settings['hour']:02d}:{temp_settings['minute']:02d}"
        if temp_settings["enabled"]:
            settings_status_label.value = (
                f"Daily notification at {temp_settings['hour']:02d}:{temp_settings['minute']:02d}"
            )
        else:
            settings_status_label.value = "Daily notifications are turned off"

    notif_switch = ft.Switch(
        value=temp_settings["enabled"],
        active_color=PRIMARY,
        on_change=lambda e: on_toggle_notif(e.control.value),
    )

    def on_toggle_notif(val):
        temp_settings["enabled"] = bool(val)
        update_settings_preview()
        page.update()

    def open_time_picker(e=None):
        def on_time_picked(ev):
            picked = ev.control.value
            if picked is not None:
                temp_settings["hour"] = picked.hour
                temp_settings["minute"] = picked.minute
                update_settings_preview()
                page.update()

        picker = ft.TimePicker(
            value=time(hour=temp_settings["hour"], minute=temp_settings["minute"]),
            on_change=on_time_picked,
        )
        page.show_dialog(picker)

    def open_settings():
        temp_settings["enabled"] = app_settings["notif_enabled"]
        temp_settings["hour"] = app_settings["notif_hour"]
        temp_settings["minute"] = app_settings["notif_minute"]
        notif_switch.value = temp_settings["enabled"]
        update_settings_preview()
        settings_sheet.visible = True
        page.update()

    def close_settings():
        settings_sheet.visible = False
        page.update()

    def save_settings_action():
        app_settings["notif_enabled"] = temp_settings["enabled"]
        app_settings["notif_hour"] = temp_settings["hour"]
        app_settings["notif_minute"] = temp_settings["minute"]
        storage.save_settings(app_settings)
        close_settings()
        page.run_task(sync_scheduled_notification, True)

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
                        spacing=14,
                        controls=[
                            ft.Row(
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                controls=[
                                    app_text(
                                        "Notification Settings",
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
                            ft.Container(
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
                                                app_text(
                                                    "Daily reminder",
                                                    size=16,
                                                    weight=ft.FontWeight.W_600,
                                                    color=TEXT,
                                                ),
                                                settings_status_label,
                                            ],
                                        ),
                                        notif_switch,
                                    ],
                                ),
                            ),
                            ft.Container(
                                bgcolor=SURFACE,
                                border_radius=16,
                                padding=16,
                                on_click=open_time_picker,
                                content=ft.Row(
                                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                    controls=[
                                        ft.Column(
                                            spacing=2,
                                            controls=[
                                                app_text(
                                                    "Reminder time",
                                                    size=12,
                                                    color=TEXT_SECONDARY,
                                                ),
                                                settings_time_label,
                                            ],
                                        ),
                                        ft.Container(
                                            padding=ft.Padding.symmetric(horizontal=14, vertical=10),
                                            border_radius=12,
                                            bgcolor=CHIP_BG,
                                            content=ft.Row(
                                                spacing=6,
                                                controls=[
                                                    ft.Icon(
                                                        ft.Icons.ACCESS_TIME,
                                                        size=18,
                                                        color=PRIMARY,
                                                    ),
                                                    app_text(
                                                        "Change",
                                                        size=14,
                                                        weight=ft.FontWeight.W_600,
                                                        color=PRIMARY,
                                                    ),
                                                ],
                                            ),
                                        ),
                                    ],
                                ),
                            ),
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

    # ---------- header, daftar, navbar ----------
    header_text = app_text("Expiring", size=24, weight=ft.FontWeight.W_700, color=TEXT)
    settings_button = ft.Container(
        width=40,
        height=40,
        border_radius=12,
        bgcolor=SURFACE,
        alignment=ft.Alignment.CENTER,
        tooltip="Notification settings",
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

    def switch_tab(name):
        state["tab"] = name
        if name != "fridge":
            state["fridge_category"] = None
        refresh()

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

    # ---------- form tambah bahan ----------
    chips = {}
    add_date = DateStepper(page, min_date=date.today())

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

    name_field = ft.TextField(label="Name", bgcolor=SURFACE, border_radius=12)
    error_text = app_text("", size=12, color=FAILURE)
    error_text.visible = False

    def show_error(message):
        error_text.value = message
        error_text.visible = True
        page.update()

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
        expiry = add_date.value

        cls = CATEGORIES[category]
        if cls is Dairy:
            item = Dairy(name, printed_expiry=expiry, added_on=today)
        else:
            item = cls(name, added_on=today, shelf_days=(expiry - today).days)

        fridge.add(item)
        persist()
        close_sheet()
        refresh()
        page.run_task(sync_scheduled_notification)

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

    def close_sheet():
        sheet.visible = False
        page.update()

    # ---------- form edit tanggal kedaluwarsa ----------
    edit_title = app_text("", size=22, weight=ft.FontWeight.W_600, color=TEXT)
    edit_info = app_text("", size=12, color=TEXT_SECONDARY)
    edit_date = DateStepper(page)
    edit_error = app_text("", size=12, color=FAILURE)
    edit_error.visible = False

    def show_edit_error(message):
        edit_error.value = message
        edit_error.visible = True
        page.update()

    def open_edit(item):
        state["editing"] = item
        edit_title.value = item.name
        edit_info.value = item.category
        edit_error.visible = False
        edit_date.min_date = item.added_on
        edit_date.set_value(item.expires_on())
        edit_sheet.visible = True
        page.update()

    def close_edit():
        edit_sheet.visible = False
        state["editing"] = None
        page.update()

    def on_save_edit():
        item = state["editing"]
        if item is None:
            return
        try:
            item.set_expiry(edit_date.value)
        except ValueError as ex:
            show_edit_error(str(ex))
            return
        persist()
        close_edit()
        refresh()
        page.run_task(sync_scheduled_notification)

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
                        controls=[
                            ft.Row(
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                controls=[
                                    ft.Column(
                                        spacing=2,
                                        controls=[edit_title, edit_info],
                                    ),
                                    ft.IconButton(
                                        icon=ft.Icons.CLOSE,
                                        icon_color=TEXT,
                                        on_click=lambda e: close_edit(),
                                    ),
                                ],
                            ),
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

    # ---------- menggambar ulang layar dari data ----------
    def refresh():
        items = fridge.eat_first()

        if state["tab"] == "expiring":
            list_column.controls.clear()
            header_text.value = "Expiring"
            soon = [i for i in items if 0 <= i.days_left() <= EXPIRING_WITHIN_DAYS]
            expired = [i for i in items if i.days_left() < 0]

            if not soon and not expired:
                list_column.controls.append(empty_message("Nothing is expiring soon."))
            else:
                if soon:
                    list_column.controls.append(
                        app_text("Use ASAP", size=16, weight=ft.FontWeight.W_600, color=TEXT)
                    )
                    list_column.controls.append(top_card(soon[0]))

                if expired:
                    list_column.controls.append(
                        app_text(
                            "Get out of your fridge",
                            size=16,
                            weight=ft.FontWeight.W_600,
                            color=TEXT,
                        )
                    )
                    for it in expired:
                        list_column.controls.append(item_row(it))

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
    page.run_task(sync_scheduled_notification)


ft.run(main, assets_dir="assets")