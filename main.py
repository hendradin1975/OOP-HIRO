from datetime import date, timedelta

import flet as ft

import storage
from models import CATEGORIES, Dairy, Other

# Nilai dari desain Figma bisa dipindah ke sini
WARNA_MERAH = "#412C2E"
WARNA_KUNING = "#413E36"
WARNA_HIJAU = "#132F14"


def warna_untuk(days_left):
    if days_left <= 2:
        return WARNA_MERAH
    if days_left <= 5:
        return WARNA_KUNING
    return WARNA_HIJAU


def main(page: ft.Page):
    page.title = "Eat-Me-First"
    page.padding = 16

    fridge = storage.load()
    daftar = ft.ListView(spacing=8, expand=True)

    # ---------- helper ----------
    def notif(teks):
        page.show_dialog(ft.SnackBar(ft.Text(teks)))

    def refresh():
        daftar.controls.clear()
        items = fridge.eat_first()
        if not items:
            daftar.controls.append(ft.Text("Kulkas kosong. Tekan + untuk menambah."))
        for item in items:
            daftar.controls.append(kartu(item))
        page.update()

    def simpan_dan_refresh():
        storage.save(fridge)
        refresh()

    # ---------- kartu makanan ----------
    def kartu(item):
        sisa = item.days_left()
        teks_sisa = f"{sisa} hari" if sisa >= 0 else "Sudah basi"
        return ft.Container(
            content=ft.Row(
                [
                    ft.Column(
                        [
                            ft.Text(item.name, size=18, weight=ft.FontWeight.BOLD),
                            ft.Text(item.category, size=12),
                        ],
                        expand=True,
                    ),
                    ft.Text(teks_sisa, size=16),
                ]
            ),
            bgcolor=warna_untuk(sisa),
            padding=12,
            border_radius=10,
            on_click=lambda e, it=item: buka_aksi(it),
        )

    # ---------- dialog aksi (diketuk dari kartu) ----------
    def buka_aksi(item):
        def tutup(e=None):
            page.pop_dialog()

        def buka_kemasan(e):
            item.open()
            tutup()
            simpan_dan_refresh()

        def atur_masa(e):
            tutup()
            dialog_masa_simpan(item)

        def sudah_dimakan(e):
            fridge.remove(item)
            tutup()
            simpan_dan_refresh()

        # "Buka kemasan" hanya aktif untuk Dairy yang belum dibuka
        bisa_dibuka = isinstance(item, Dairy) and not item.is_opened
        page.show_dialog(
            ft.AlertDialog(
                title=ft.Text(item.name),
                content=ft.Column(
                    [
                        ft.Button(
                            "Buka kemasan",
                            on_click=buka_kemasan,
                            disabled=not bisa_dibuka,
                        ),
                        ft.Button("Atur masa simpan", on_click=atur_masa),
                        ft.Button("Sudah dimakan", on_click=sudah_dimakan),
                    ],
                    tight=True,
                ),
                actions=[ft.TextButton("Tutup", on_click=tutup)],
            )
        )

    # ---------- dialog atur masa simpan ----------
    def dialog_masa_simpan(item):
        isian = ft.TextField(
            label="Masa simpan (hari)",
            value=str(item.shelf_days),
            keyboard_type=ft.KeyboardType.NUMBER,
        )

        def simpan(e):
            try:
                item.set_shelf_days(int(isian.value))
            except ValueError:
                isian.error_text = "Isi angka bulat minimal 1"
                page.update()
                return
            page.pop_dialog()
            simpan_dan_refresh()

        page.show_dialog(
            ft.AlertDialog(
                title=ft.Text("Atur masa simpan"),
                content=isian,
                actions=[
                    ft.TextButton("Batal", on_click=lambda e: page.pop_dialog()),
                    ft.Button("Simpan", on_click=simpan),
                ],
            )
        )

    # ---------- dialog tambah item ----------
    def dialog_tambah(e=None):
        nama = ft.TextField(label="Nama makanan")
        kategori = ft.Dropdown(
            label="Kategori",
            options=[ft.DropdownOption(k) for k in CATEGORIES],
        )
        tgl_kemasan = ft.TextField(
            label="Kedaluwarsa kemasan (YYYY-MM-DD)", visible=False
        )
        hari_simpan = ft.TextField(
            label="Masa simpan (hari)",
            visible=False,
            keyboard_type=ft.KeyboardType.NUMBER,
        )

        def kategori_berubah(e):
            tgl_kemasan.visible = kategori.value == "Dairy"
            hari_simpan.visible = kategori.value == "Other"
            page.update()

        kategori.on_select = kategori_berubah

        def simpan(e):
            if not nama.value or not kategori.value:
                notif("Nama dan kategori wajib diisi")
                return
            try:
                kelas = CATEGORIES[kategori.value]
                if kelas is Dairy:
                    item = Dairy(
                        nama.value, printed_expiry=date.fromisoformat(tgl_kemasan.value)
                    )
                elif kelas is Other:
                    item = Other(nama.value, shelf_days=int(hari_simpan.value))
                else:
                    item = kelas(nama.value)
            except ValueError:
                notif("Cek lagi format tanggal atau angka")
                return
            fridge.add(item)
            page.pop_dialog()
            simpan_dan_refresh()

        page.show_dialog(
            ft.AlertDialog(
                title=ft.Text("Tambah makanan"),
                content=ft.Column(
                    [nama, kategori, tgl_kemasan, hari_simpan], tight=True
                ),
                actions=[
                    ft.TextButton("Batal", on_click=lambda e: page.pop_dialog()),
                    ft.Button("Simpan", on_click=simpan),
                ],
            )
        )

    # ---------- susun layar utama ----------
    page.add(
        ft.Text("Makan dulu yang ini", size=22, weight=ft.FontWeight.BOLD),
        daftar,
    )
    page.floating_action_button = ft.FloatingActionButton(
        icon=ft.Icons.ADD, on_click=dialog_tambah
    )
    refresh()


ft.run(main)
