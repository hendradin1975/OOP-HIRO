import flet as ft
import flet_notifications as ftn
from datetime import date, datetime, timedelta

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
    page.window.width = 360
    page.window.height = 800

    # ---------- setup notifikasi HP ----------
    notifications = ftn.Notifications()
    page.services.append(notifications)

    notif_state = {
        "granted": False,
        "last_key": None,
    }

    try:
        notif_state["granted"] = await notifications.request_permissions()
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
                                ft.IconButton(
                                    icon=ft.Icons.REMOVE,
                                    icon_color=PRIMARY,
                                    tooltip="1 day earlier",
                                    on_click=lambda e: self.step(-1),
                                ),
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

    async def notify_expiring_items(force=False):
        if not notif_state["granted"]:
            return

        items = fridge.eat_first()
        # Ambil item yang akan kedaluwarsa (0 sampai EXPIRING_WITHIN_DAYS hari)
        # atau jika tidak ada, ambil yang sudah expired sebagai fallback
        soon = [i for i in items if 0 <= i.days_left() <= EXPIRING_WITHIN_DAYS]
        expired = [i for i in items if i.days_left() < 0]

        candidates = soon if soon else expired
        if not candidates:
            return

        target = candidates[0]
        current_key = f"{target.name}|{target.category}|{target.days_left()}"
        if not force and notif_state["last_key"] == current_key:
            return

        notif_state["last_key"] = current_key
        title_text, sub_text = build_notification_copy(target)
        try:
            await notifications.show(
                id=1,
                title=f"EatMeFirst! · {title_text}",
                body=sub_text,
                payload=target.name,
            )
        except Exception as ex:
            print("Gagal menampilkan notifikasi:", ex)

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
                        spacing=4,
                        controls=[
                            badge(days_text(days), bg, fg),
                            ft.IconButton(
                                icon=ft.Icons.CHECK_CIRCLE_OUTLINE,
                                icon_color=PRIMARY,
                                tooltip="Mark as used",
                                on_click=lambda e, it=item: mark_used(it),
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
                        content=app_text(
                            "Mark as used",
                            size=16,
                            weight=ft.FontWeight.W_600,
                            color=ft.Colors.WHITE,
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

    # ---------- header, daftar, navbar ----------
    header_text = app_text("Expiring", size=24, weight=ft.FontWeight.W_700, color=TEXT)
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
                    content=header_text,
                ),
                ft.Container(
                    expand=True,
                    padding=ft.Padding.only(left=16, right=16, top=16),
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
    add_date = DateStepper(page)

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
        page.run_task(notify_expiring_items, True)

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
        add_date.set_value(date.today())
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
        page.run_task(notify_expiring_items, True)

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
        ],
    )
    page.add(ft.SafeArea(root, expand=True))
    refresh()
    page.run_task(notify_expiring_items, False)


ft.run(main, assets_dir="assets")