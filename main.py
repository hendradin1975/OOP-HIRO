import flet as ft


def build_layout_navbar() -> ft.Column:
    left_tab = ft.Container(
        expand=True,
        height=44,
        border_radius=22,
        bgcolor="#4F772D",
        alignment=ft.Alignment.CENTER,
        content=ft.Text("Expiring", size=16, weight=ft.FontWeight.W_600, color=ft.Colors.WHITE),
    )

    right_tab= ft.Container(
        expand=True,
        height=44,
        border_radius=22,
        alignment=ft.Alignment.CENTER,
        content=ft.Text("My Fridge", size=16, weight=ft.FontWeight.W_600, color="#222222"),
    )

    kapsul_navbar = ft.Container(
        expand=True,
        bgcolor=ft.Colors.WHITE,
        border_radius=30,
        padding=8,
        content=ft.Row(
            controls=[left_tab, right_tab],
            spacing=0,
        ),
    )

    tombol_plus = ft.Container(
        width=48,
        height=48,
        border_radius=24,
        bgcolor="#4F772D",
        alignment=ft.Alignment.CENTER,
        content=ft.Icon(ft.Icons.ADD, color=ft.Colors.WHITE, size=24),
    )

    # Baris bawah: kapsul di kiri + tombol '+' di kanan
    navbar = ft.Container(
        padding=ft.Padding.symmetric(horizontal=16, vertical=12),
        content=ft.Row(
            controls=[kapsul_navbar, tombol_plus],
            spacing=24,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
    )

    title_page = ft.Container(
        content=ft.Text("Expiring", size=24, color="#444444"),
    )
    
    # Area konten utama di atas baris bawah
    area_konten = ft.Container(
        expand=True,
        padding=16,
        content=ft.Text("Area konten halaman (360 x 800 dp)", size=14, color="#444444"),
    )

    return ft.Column(
        controls=[ title_page, area_konten, navbar],
        expand=True,
        spacing=0,
    )


def main(page: ft.Page):
    page.title = "EatMeFirst"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.bgcolor = "#F3EFE0"
    page.padding = 0
    page.window.width = 360
    page.window.height = 800

    page.add(ft.SafeArea(build_layout_navbar(), expand=True))

ft.run(main)