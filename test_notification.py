
import flet as ft
import flet_notifications as ftn


def main(page: ft.Page):
    page.title = "EatMeFirst Notification Test"

    notifications = ftn.Notifications()

    async def send_test(e):
        permission = await notifications.request_permissions()

        if not permission:
            page.show_dialog(
                ft.SnackBar("Notification permission denied!")
            )
            return

        await notifications.show(
            id=1,
            title="EatMeFirst 🥬",
            body="Don't forget to check your ingredients!"
        )

        page.show_dialog(
            ft.SnackBar("Test notification sent!")
        )

    page.add(
        ft.Text(
            "Notification Test",
            size=24,
            weight=ft.FontWeight.BOLD
        ),
        ft.Button(
            "Send Test Notification",
            on_click=send_test
        )
    )


ft.run(main)
