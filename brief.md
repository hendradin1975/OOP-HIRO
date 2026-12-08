1. Identitas & Batas Teknis Proyek
   _Nama Aplikasi_: EatMeFirst (proyek PBO / OOP)Tim: 4 orang (desain UI/layout dipegang sendiri agar tidak bentrok di bagian visual; sisanya berbagi modul logika/data, alur interaktif, dan dokumentasi/pengujian)

_Stack & Lingkungan_: Python 3.12.10 + Flet 1.1.4 (ft.run(main), ft.Colors, ft.Icons, ft.Padding, ft.Alignment, ft.BoxFit)

_Acuan Viewport_: 360 x 800 dp (rasio 20:9 logis ala Redmi Note 10S)

_Aturan Folder & Git_: /assets untuk aset gambar (dipanggil lewat nama file saja di ft.Image(src=...) dan ikut di-commit); .venv/, build/, serta **pycache**/ masuk .gitignore; selalu git pull sebelum mengedit dan hindari menyentuh baris UI di main.py tanpa kesepakatan.

2. Struktur Halaman & Navigasi Utama
   _2 Halaman Utama:_
   _Expiring Soon_: menampilkan semua item yang ada di daftar (termasuk Fresh, days left, maupun Expired), diurutkan dari tanggal kedaluwarsa paling dekat ke paling jauh. Item teratas pada urutan tersebut dirender sebagai kartu besar Use ASAP (dengan tombol Mark as used), sementara item sisanya dirender sebagai kartu ringkas di bawah Also expiring. Jika list kosong, tampilkan "No Item".
   _My Fridge_: menampilkan daftar bahan dari sumber data yang sama, dilengkapi search bar (cari berdasarkan nama bahan) dan filter/sorting kategori memakai chip horizontal (All, Vegetable, Fruit, Spice, Meat, Dairy, Other) dengan scroll horizontal (ft.ScrollMode.AUTO) agar tidak terpotong di lebar 360 dp.

_Bottom Navbar & Tombol_ +: berada di posisi bawah (fixed terhadap area konten) di kedua halaman, memuat tab Expiring Soon dan My Fridge serta tombol + di sisi kanan.

3. Kategori, Auto-Fill Masa Simpan & Form Tambah (+)
   _6 Kategori Baku_: Vegetable, Fruit, Spice, Meat, Dairy, Other.

_Pop-up / Bottom Sheet Tambah Bahan (Add Ingredient)_: muncul saat tombol + diklik, berisi field Name, Category (dropdown 6 kategori), Expiry date, stepper - / + Remind me (rentang hari sebelum kedaluwarsa), dan tombol Add.

_Saran Masa Simpan Default per Kategori_: memilih kategori di dropdown bisa mengisi nilai awal Expiry date dan Remind me secara otomatis (misalnya masa simpan singkat untuk daging segar/olahan), namun field Expiry date dan Remind me tetap tampil dan bisa diedit manual oleh user sebelum submit agar tidak membatasi kondisi penyimpanan asli.

4. Status Badge, Aksi Item & Notifikasi
   _Aturan Badge Status (berdasarkan selisih hari ke Expiry Date)_:
   _<= 0 hari (sudah lewat / hari H kedaluwarsa)_: badge merah Expired.
   _1 sampai 7 hari tersisa_: badge oranye [hari tersisa] days left.
   _> 7 hari tersisa_: badge hijau Fresh.

_Aksi Item (Dipisahkan Agar Tidak Bentrok)_:
_Klik tombol Mark as used pada kartu_: menandai bahan sudah dipakai dan menghapusnya dari list, lalu memperbarui tampilan.
_Klik area kartu bahan_: membuka form/modal Edit untuk mengubah Expiry date dan Remind me (bukan digabung dengan aksi hapus/mark as used).

_Notifikasi Jam 08:00 Pagi_: logika penentuan item yang jatuh tempo sesuai rentang remind me dijadwalkan untuk dicek/dikirim pada pukul 08:00 pagi; pisahkan logika evaluasi pengingat di modul data/logika dari integrasi notifikasi sistem operasi/APK agar mudah diuji di desktop maupun perangkat.