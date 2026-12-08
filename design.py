import flet as ft

def main(page: ft.Page):
    page.title = "Simple Quiz"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.bgcolor = ft.Colors.GREY_200
    page.padding = 30
    page.vertical_alignment = ft.MainAxisAlignment.CENTER
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER

    title = ft.Text(
        "Simple Quiz",
        size=40,
        weight=ft.FontWeight.BOLD,
        color=ft.Colors.BLACK,
        text_align=ft.TextAlign.CENTER,
    )

    main_container = ft.Container(
        content=ft.Column(
            [
                title,
                ft.Divider(color=ft.Colors.GREY_300),
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=10,
        ),
        padding=20,
        border_radius=10,
        bgcolor=ft.Colors.WHITE,
        width=500,
    )

    page.add(main_container)

ft.run(main)