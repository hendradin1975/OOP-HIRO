# Eat Me First: Brief Proyek UAS OOP

Dokumen acuan tim, disusun 8 Desember 2026. Ditulis dengan bahasa pemula.

## 0. Cara memakai dokumen ini

- Dokumen ini dibuat supaya siapa pun di tim, bahkan yang baru belajar Python, bisa memahami proyek dari awal sampai akhir.
- Bagian 15 (Kamus pemula) menjelaskan istilah seperti *parameter*, *fungsi*, dan *class* dengan analogi sehari-hari. Baca bagian itu lebih dulu kalau ada istilah yang belum paham.
- Dokumen ini juga bisa ditempel ke AI assistant sebagai konteks. Bagian 16 berisi instruksi yang sebaiknya ikut ditempel.
- Tanda **\[CEK\]** berarti itu asumsi atau hal yang belum pasti. Cocokkan dengan kode asli, atau tanyakan ke dosen, sebelum dianggap benar.

## 1. Ringkasan proyek

**Eat Me First** adalah aplikasi pengingat bahan makanan yang hampir kedaluwarsa. Pengguna mencatat bahan yang disimpan di kulkas atau tempat penyimpanan (nama, kategori, tanggal kedaluwarsa, dan berapa hari sebelumnya ingin diingatkan). Aplikasi menghitung sisa hari, mengurutkan bahan dari yang paling dekat kedaluwarsa sampai yang paling jauh, dan menonjolkan bahan yang paling mendesak supaya dipakai lebih dulu. Nantinya aplikasi mengirim notifikasi pengingat.

Proyek ini adalah tugas **UAS mata kuliah Object-Oriented Programming (OOP)**. Tujuan akademiknya bukan membuat aplikasi yang canggih, tetapi **mendemonstrasikan konsep OOP** (encapsulation, inheritance, polymorphism, abstraction, composition, dan exception handling) lewat satu studi kasus yang jelas.

Ide awal tim adalah aplikasi sorting foto galeri dengan swipe keep/delete. Ide itu diganti dengan aplikasi pengingat kedaluwarsa ini, dan ide yang baru sudah disetujui dosen.

## 2. Latar belakang masalah

Orang sering membeli bahan makanan, menyimpannya, lalu lupa. Akibatnya bahan membusuk dan terbuang, atau baru ketahuan busuk saat sudah dimasak. Tidak ada yang mengingatkan.

Catatan penting untuk laporan: jangan menulis klaim besar seperti "pemborosan makanan adalah krisis global" tanpa sumber. Kalau ingin memakai data, cari satu sumber resmi dan kutip. Kalau tidak, cukup tulis masalahnya dengan sederhana: orang lupa bahan di kulkas.

## 3. Tujuan

1. Membuat aplikasi yang mencatat bahan makanan beserta tanggal kedaluwarsanya.
2. Menampilkan bahan terurut dari yang paling dekat kedaluwarsa.
3. Mengingatkan pengguna sebelum bahan kedaluwarsa (tahap akhir).
4. Menerapkan konsep OOP dengan desain kelas yang jelas dan bisa dijelaskan.
5. Menghasilkan laporan, kode di GitHub, dan video penjelasan sesuai ketentuan dosen.

## 4. Konsep aplikasi dan alur pengguna

### Alur utama

1. Pengguna menekan tombol **+**.
2. Pengguna memilih **kategori** bahan (satu dari enam).
3. Pengguna mengetik **nama** bahan, misalnya "daging ayam".
4. Pengguna memilih **tanggal kedaluwarsa**, misalnya 1 Januari.
5. Pengguna mengatur **berapa hari sebelumnya** ingin diingatkan, misalnya 7 hari.
6. Pengguna menekan **Add**. Bahan tersimpan.
7. Di halaman **Home**, bahan yang paling dekat kedaluwarsa tampil sebagai kartu "Use soon" dengan sisa waktunya.
8. Di halaman **My Fridge**, pengguna melihat semua bahan, terurut dari yang terdekat.
9. Saat bahan sudah dipakai, pengguna menekan **Mark as used**.

### Dua halaman utama

- **Home (Eat Me First):** hanya yang mendesak. Satu kartu besar untuk bahan paling dekat kedaluwarsa, plus beberapa baris ringkas untuk bahan berikutnya.
- **My Fridge:** inventaris lengkap semua bahan, dengan filter kategori.

Tidak ada halaman Settings. Keputusan ini sudah diambil tim: pengingat diatur per bahan saat menambahkannya.

## 5. Daftar fitur

| Fitur | Prioritas | Keterangan |
| --- | --- | --- |
| Tambah bahan (kategori, nama, tanggal kedaluwarsa, hari pengingat) | Wajib | Inti aplikasi |
| Validasi input | Wajib | Nama tidak boleh kosong, tanggal kedaluwarsa tidak boleh sebelum tanggal beli |
| Simpan dan muat data (file JSON) | Wajib | Data tetap ada setelah aplikasi ditutup |
| Daftar terurut dari terdekat ke terjauh | Wajib | **Fokus pengerjaan saat ini** |
| Kartu "Use soon" di Home | Wajib | Bahan terdekat plus sisa waktu |
| Halaman My Fridge dengan filter kategori | Penting | Semua bahan |
| Mark as used dan hapus bahan | Penting | Tanpa ini bahan tidak bisa dibersihkan |
| Pengingat atau notifikasi | Nanti | Dikerjakan setelah fungsi simpan dan tampil selesai |
| Edit bahan | Opsional | Kalau waktu cukup |
| Pencarian | Opsional | Kalau waktu cukup |

**Sengaja tidak dikerjakan:** login atau akun, sinkronisasi cloud, scan barcode, dark mode, halaman Settings. Tulis ini di laporan bagian Scope and Limitations supaya jelas bahwa itu keputusan, bukan kelalaian.

## 6. Aturan bisnis (aturan cara aplikasi berpikir)

### Menghitung sisa hari

`sisa hari = tanggal kedaluwarsa dikurangi tanggal hari ini`. Hasil negatif berarti sudah lewat.

### Status bahan

| Kondisi | Status | Warna dan teks |
| --- | --- | --- |
| Sisa hari kurang dari 0 | Expired | Merah, "Expired 1 day ago" |
| Sisa hari 0 sampai batas pengingat | Use soon | Oranye, "2 days left" atau "Today" |
| Sisa hari lebih dari batas pengingat | Fresh | Hijau, "Fresh" |

Status selalu ditampilkan dengan **ikon dan teks**, tidak hanya warna, karena sebagian orang sulit membedakan merah dan hijau.

### Urutan

Bahan diurutkan dari **sisa hari terkecil ke terbesar**. Bahan yang sudah kedaluwarsa tampil paling atas.

### Nilai awal hari pengingat per kategori

| Kategori | Hari pengingat awal |
| --- | --- |
| Vegetable | 2 |
| Fruit | 3 |
| Dry Goods | 14 |
| Dairy | 3 |
| Meat | 2 |
| Other | 3 |

**\[CEK\] Angka-angka ini adalah asumsi tim, bukan standar keamanan pangan.** Tulis di laporan bahwa itu nilai awal yang bisa diubah pengguna per bahan. Jangan menulis kalimat seperti "masih aman dimakan setelah kedaluwarsa" di aplikasi.

## 7. Kategori dan kelas

Ada enam kategori. Tiap kategori adalah satu kelas turunan dari `FoodItem`.

| Kelas | Isi | Catatan |
| --- | --- | --- |
| `Vegetable` | Sayur | Cepat layu |
| `Fruit` | Buah |  |
| `DryGoods` | Rempah, tepung, beras, gula | **\[CEK\]** Di kode saat ini namanya `Spice`. Samakan nama di kode, Figma, dan laporan |
| `Dairy` | Susu dan olahannya | Punya `opened_on` (tanggal dibuka) di kode saat ini **\[CEK\]** |
| `Meat` | Daging, ikan | Seafood digabung ke sini |
| `Other` | Semua yang tidak masuk | Wajib ada sebagai cadangan |

**Aturan emas inheritance:** subclass hanya layak ada kalau **perilakunya berbeda**, bukan sekadar namanya. Tiap subclass sebaiknya meng-override minimal satu method (misalnya hari pengingat awal atau tip penyimpanan). Kalau tidak, dosen bisa bertanya kenapa tidak pakai satu kelas dengan daftar pilihan saja.

## 8. Konsep OOP dan pemetaannya

| Konsep | Di mana | Apa yang terjadi |
| --- | --- | --- |
| **Encapsulation** | `FoodItem` di `models.py` | Data seperti `_name` dan `_expiry_date` dilindungi. Perubahan hanya lewat `@property` dan setter yang memvalidasi, dan melempar exception buatan sendiri kalau salah |
| **Inheritance** | `Vegetable`, `Fruit`, `DryGoods`, `Dairy`, `Meat`, `Other` mewarisi `FoodItem` | Semua kategori memakai atribut dan method umum dari induk, lalu menambah atau mengganti sesuai kategori |
| **Polymorphism** | Method yang di-override, dipanggil lewat `Fridge` | `Fridge` memperlakukan semua bahan sebagai `FoodItem` dan memanggil method yang sama. Tiap objek merespons sesuai kelasnya, tanpa `if category == ...` |
| **Abstraction** | `FoodItem` sebagai abstract class | `FoodItem` tidak bisa dibuat langsung. Ia mendefinisikan apa yang wajib dimiliki bahan, subclass menentukan caranya |
| **Composition** | `Fridge` berisi list `FoodItem` | Hubungan "memiliki": kulkas memiliki bahan-bahan |
| **Exception handling** | `InvalidExpiryDateError` dan sejenisnya | Input salah ditolak dengan pesan jelas, aplikasi tidak crash |
| **Separation of concerns** | `models.py`, `storage.py`, `main.py` | Logika, penyimpanan, dan tampilan dipisah |

**Python tidak punya private yang sungguh-sungguh.** Encapsulation di Python memakai konvensi awalan `_` dan `@property`. Sebutkan ini dengan jujur kalau ditanya dosen.

## 9. Arsitektur dan struktur direktori

### Tiga lapisan

```
main.py     (tampilan Flet)  -->  models.py (kelas dan logika)  -->  storage.py (baca/tulis fridge.json)
```

| File | Tanggung jawab | Larangan |
| --- | --- | --- |
| `models.py` | Kelas `FoodItem` dan turunannya, `Fridge`, exception, hitung sisa hari, status, pengurutan | Tidak boleh `import flet` |
| `storage.py` | Menyimpan dan memuat data ke `fridge.json`, membangun kembali objek yang tepat dari data | Tidak boleh berisi aturan bisnis, tidak boleh `import flet` |
| `main.py` | Tampilan Flet dan alur aplikasi. Hanya memanggil method dari `models.py` dan menampilkan hasilnya | Tidak boleh menghitung tanggal atau mengurutkan sendiri |

Kalau ditanya dosen "kenapa tiga file": karena tiap file punya satu urusan. Mengganti cara penyimpanan atau tampilan tidak memaksa mengubah kelas model, dan anggota tim bisa mengerjakan file berbeda tanpa bentrok di Git.

### Struktur folder

```
EatMeFirst/
  main.py
  models.py
  storage.py
  fridge.json          (dibuat otomatis, data aplikasi)
  latihan/             (file latihan belajar, mis. langkah1.py)
  .gitignore           (daftar yang tidak ikut ke GitHub)
  requirements.txt     (daftar library) [CEK: belum ada]
  .venv/               (lingkungan Python, tidak ikut ke GitHub)
  __pycache__/         (otomatis, tidak ikut ke GitHub)
  build/               (hasil build, tidak ikut ke GitHub)
```

Lokasi di laptop salah satu anggota: `C:\Mes documents\Universitas\SEMSETER 3\PBO\EatMeFirst`. Path ini mengandung spasi. Biasanya aman untuk menjalankan kode, tapi beberapa tool build bisa bermasalah. Kalau ada error aneh saat membuat APK, coba pindahkan proyek ke path pendek tanpa spasi.

`.gitignore` sebaiknya berisi:

```
.venv/
__pycache__/
build/
fridge.json
```

## 10. Teknologi yang dipakai

| Kebutuhan | Pilihan | Catatan |
| --- | --- | --- |
| Bahasa | **Python 3.12** | Terlihat di VS Code tim |
| Antarmuka | **Flet** | Library untuk membuat tampilan aplikasi dengan Python. Dipasang dengan `pip install flet` |
| Editor | **VS Code** |  |
| Lingkungan | **venv** (`.venv`) | Tempat library proyek dipasang, terpisah dari Python utama |
| Penyimpanan | **File JSON** | Lewat modul bawaan `json` |
| Library bawaan Python | `datetime`, `abc`, `json` | Tidak perlu dipasang |
| Desain | **Figma** | Iphone 14 (390 x 844), light mode saja |
| Kolaborasi | **Git dan GitHub** |  |
| Laporan | Word atau Overleaf (LaTeX) | Belum diputuskan **\[CEK\]** |

**Kenapa JSON, bukan database:** data kecil, tanpa server, tanpa instalasi, mudah dibaca, dan fokus tugas adalah OOP. Penyimpanan dipisah di `storage.py`, jadi kalau nanti pindah ke SQLite hanya file itu yang berubah. Kelemahannya: seluruh file ditulis ulang tiap kali, tidak aman untuk akses bersamaan, dan tidak cocok untuk data besar. (DBeaver bukan database; DBeaver adalah aplikasi untuk melihat dan mengelola database.)

**Notifikasi:** Flet tidak punya dukungan notifikasi terjadwal bawaan. Ada paket komunitas yang menjembataninya ke Android, tetapi itu pihak ketiga, bergantung pada versi Flet, dan butuh pengaturan izin tambahan **\[CEK\]**. Karena itu notifikasi dikerjakan paling akhir. Abstraksi `Notifier` di desain supaya logika pengingat tidak berubah ketika cara pengirimannya diganti.

**Android Studio** tidak diperlukan untuk aplikasi Flet. Pembuatan APK dilakukan dengan perintah build Flet **\[CEK\]**.

## 11. Desain tampilan

### Layar

1. **Home** (Eat Me First): kartu "Use soon" dan daftar "Also expiring".
2. **My Fridge**: pencarian, filter kategori, daftar semua bahan dengan badge status.
3. **Add ingredient**: bottom sheet dengan field Category, Name, Expiry date, Remind me.
4. **Notifikasi**: contoh tampilan di lock screen Android.

Tab bawah: Home, tombol + di tengah, My Fridge.

### Warna (palet Citrus Bloom)

| Token | Hex | Dipakai untuk |
| --- | --- | --- |
| Primary | `#4C7B3C` | Tombol utama, tab aktif |
| Secondary | `#A5B845` | Aksen (teks gelap di atasnya) |
| Warning | `#F29C38` | Badge "Use soon" |
| Failure | `#B94A33` | Expired (turunan, kontras dengan teks putih lebih baik) |
| Background | `#FFF7E8` | Latar halaman |
| Surface | `#FFFFFF` | Kartu |
| Primary-Text | `#24301F` | Teks utama |
| Text-Secondary | `#5C6652` | Teks pendukung |
| Border | `#E6DCC3` | Garis kartu dan field |

**\[CEK\]** Verifikasi kontras teks di Figma dengan plugin kontras (target 4,5 banding 1). Hex turunan di atas adalah usulan.

### Teks

Satu font (Inter disarankan). Heading1 28/36 Bold, Heading2 22/28 SemiBold, Heading3 18/24 SemiBold, Body-Large 16/24, Body-Regular 14/20, Label-Button 16/20 SemiBold, Caption 12/16 Medium. Angka sisa hari di kartu utama memakai ukuran lebih besar (40/44 Bold).

### Aturan desain

- Teks sisa waktu harus berbunyi "2 days left", bukan "Expired in 2 days" (itu artinya sudah kedaluwarsa).
- Area sentuh minimal 44 x 44 px.
- Status memakai ikon dan teks, bukan hanya warna.
- Form memakai label tetap di atas field, bukan placeholder saja.
- Tombol Add nonaktif sampai nama dan tanggal terisi.
- Siapkan state kosong ("Everything is still fresh") dan pesan error.

## 12. Alur data (apa yang terjadi di balik layar)

1. Pengguna mengisi form di `main.py`.
2. `main.py` membuat objek bahan sesuai kategori, misalnya `Vegetable(...)`. Saat itu setter memvalidasi tanggal. Kalau salah, exception dilempar dan pesan ditampilkan.
3. Objek dimasukkan ke `Fridge` dengan `add()`.
4. `Fridge` mengurutkan bahan berdasarkan sisa hari.
5. `storage.py` menyimpan semua bahan ke `fridge.json` (objek diubah dulu menjadi dictionary).
6. Saat aplikasi dibuka lagi, `storage.py` membaca `fridge.json` dan membangun kembali objek yang tepat dari dictionary.
7. `main.py` menampilkan daftar terurut.

Kalau `fridge.json` belum ada atau rusak, aplikasi tidak boleh crash. `load()` harus mengembalikan daftar kosong dan menangani error dengan jelas.

## 13. Tim

Dosen pengampu: Dr. Ir. I Nyoman Tri Anindia Putra, S.Kom., M.Cs.

| No | Nama | NIM | Peran |
| --- | --- | --- | --- |
| 1 | Komang Hendra Dinata | 2515091044 | \[ISI\] |
| 2 | I Putu Rama Pratama | 2515091074 | Team Lead |
| 3 | Putu Bagus Oki Bramastana | 2515091107 | \[ISI\] |
| 4 | Made Indra Kusuma Yudha | 2515091123 | \[ISI\] |

**Usulan pembagian modul** (sesuaikan): (1) `FoodItem` dan validasi, (2) subclass kategori, (3) `Fridge` dan pengurutan, (4) `storage.py`, main, dan tampilan. Aturannya: semua orang harus bisa menjelaskan alur lengkap saat demo, bukan hanya bagiannya sendiri.

## 14. Rencana membangun (urutan belajar sekaligus urutan kerja)

Prinsipnya: **dari bawah ke atas**. Logika dulu, tampilan terakhir. Tiap langkah harus jalan di console sebelum lanjut. Latihan ditulis di folder `latihan/`, bukan di file proyek, supaya kode tim tidak rusak.

| Langkah | Membuat | Selesai kalau |
| --- | --- | --- |
| 1 | Fungsi `days_remaining(expiry, today)` | Besok memberi 1, hari ini 0, kemarin -1 |
| 2 | Mengurutkan list tanggal dengan `sorted(key=...)` | Yang sudah lewat paling atas |
| 3 | Satu class `FoodItem` dengan method sisa hari | Tiga objek bisa dibuat dan dipanggil |
| 4 | Encapsulation dan exception | Tanggal salah ditolak dengan pesan jelas |
| 5 | Abstract class dan dua subclass | `FoodItem(...)` langsung error, subclass memberi hasil berbeda |
| 6 | Class `Fridge` | Campuran jenis bahan terurut lewat satu loop tanpa `if` jenis |
| 7 | Simpan dan muat JSON | Data tetap ada setelah aplikasi ditutup |
| 8 | Tampilan Flet | Form tambah dan daftar terurut jalan |

**Status saat ini:** langkah 1 sedang dikerjakan.

## 15. Kamus pemula

Baca bagian ini pelan-pelan. Tidak ada istilah yang bodoh untuk ditanyakan.

### Variabel

Kotak bernama untuk menyimpan sesuatu. Contoh:

```python
nama = "Bayam"
```

Sekarang kotak bernama `nama` berisi tulisan Bayam.

### Fungsi

Sekumpulan perintah yang diberi nama, supaya bisa dipakai berulang. Bayangkan **mesin pembuat jus**: kamu memasukkan buah, mesin bekerja, jus keluar. Fungsi juga begitu: ada masukan, ada proses, ada hasil.

```python
def days_remaining(expiry, today):
    sisa = expiry - today
    return sisa.days
```

`def` artinya "buat fungsi baru". `days_remaining` adalah nama fungsinya.

### Parameter

Parameter adalah **kolom kosong yang disediakan fungsi untuk diisi dari luar**. Bayangkan formulir dengan kolom "Nama: \_\_\_\_". Kolom itu belum berisi apa-apa, tapi sudah punya nama.

Di fungsi tadi, `expiry` dan `today` adalah parameter: dua kolom kosong yang menunggu diisi. Pada mesin jus, parameter adalah lubang tempat memasukkan buah.

### Argumen

Argumen adalah **isi yang kamu masukkan ke kolom itu** saat fungsi dipakai.

```python
days_remaining(date(2026, 12, 11), date(2026, 12, 10))
```

Di sini `date(2026, 12, 11)` dan `date(2026, 12, 10)` adalah argumen. Jadi: **parameter = kolom di formulir, argumen = tulisan yang kamu isikan.** Dalam percakapan sehari-hari orang sering menyamakan keduanya, jadi jangan bingung kalau mendengar salah satu istilah dipakai untuk yang lain.

### Return

`return` adalah hasil yang **dikeluarkan** fungsi. Pada mesin jus, return adalah jus yang keluar dari mesin. Fungsi `days_remaining` mengembalikan angka sisa hari.

Perbedaan penting: `return` mengeluarkan hasil untuk dipakai bagian lain program, sedangkan `print` hanya menampilkan tulisan di layar. Fungsi yang menghitung sebaiknya memakai `return`, bukan `print`.

### Tipe data

Jenis isi variabel. `"Bayam"` adalah teks (`str`), `5` adalah bilangan bulat (`int`), `True` adalah benar/salah (`bool`). Tanggal punya tipe sendiri, `date`. Selisih dua tanggal punya tipe `timedelta`, bukan angka biasa, itu sebabnya kita perlu `.days` untuk mengambil angka harinya.

### List

Daftar yang berurutan. `["Bayam", "Susu", "Apel"]`. Cocok untuk menyimpan banyak bahan.

### Dictionary

Kumpulan pasangan nama dan isi, seperti kartu data: `{"nama": "Bayam", "kategori": "Vegetable"}`. Dictionary dipakai untuk mengubah objek menjadi sesuatu yang bisa disimpan ke JSON.

### Class dan objek

**Class** adalah cetakan atau resep. **Objek** adalah hasil cetakannya. Class `FoodItem` adalah cetakan "bahan makanan"; satu bayam tertentu dengan tanggal kedaluwarsa tertentu adalah satu objek.

### Atribut dan method

**Atribut** adalah data yang dimiliki objek (nama, tanggal kedaluwarsa). **Method** adalah fungsi yang menempel pada objek (menghitung sisa hari dirinya sendiri).

### `self` dan `__init__`

`__init__` adalah method yang otomatis jalan saat objek dibuat; tugasnya mengisi data awal. `self` adalah cara objek menyebut **dirinya sendiri** di dalam class.

### Inheritance (pewarisan)

Subclass mewarisi isi class induk, seperti anak mewarisi sifat orang tua, lalu boleh punya sifat tambahan. `Vegetable` adalah sejenis `FoodItem`.

### Polymorphism

Perintah yang sama, hasilnya berbeda tergantung objeknya. Kalau kamu bilang "hitung hari pengingat" ke sayur dan ke rempah, keduanya menjawab dengan angka yang berbeda.

### Abstract class

Class yang hanya jadi kerangka dan tidak boleh dibuat langsung. `FoodItem` terlalu umum untuk dibuat sendiri; yang dibuat adalah `Vegetable`, `Dairy`, dan seterusnya.

### Encapsulation

Melindungi data di dalam objek supaya tidak sembarangan diubah. Awalan `_` pada nama atribut berarti "jangan diubah dari luar". `@property` dan setter adalah pintu resmi untuk membaca dan mengubahnya, dan di pintu itulah validasi dilakukan.

### Exception

Kejadian error yang bisa ditangani. `raise` untuk melemparkannya, `try` dan `except` untuk menangkapnya, sehingga program tidak langsung mati.

### `import`

Memanggil alat dari tempat lain. `from datetime import date` artinya "ambil alat bernama date dari modul datetime".

### `assert`

Pernyataan tes: "saya yakin ini benar". Kalau benar, tidak terjadi apa-apa. Kalau salah, program berhenti dengan `AssertionError`.

### Virtual environment (`.venv`)

Ruangan terpisah khusus proyek ini tempat library dipasang. Tanda `(.venv)` di awal baris terminal berarti ruangan itu sedang aktif. Itu normal dan benar.

### JSON

Format teks untuk menyimpan data terstruktur. File `fridge.json` adalah tempat aplikasi menyimpan daftar bahan.

### Git, commit, push

Git mencatat riwayat perubahan kode. **Commit** adalah menyimpan satu titik riwayat dengan catatan. **Push** adalah mengirimnya ke GitHub supaya teman satu tim bisa melihat.

### Cara membaca error

Baca pesan error dari **baris paling bawah**. Baris itu menyebut jenis kesalahan dan penyebabnya. Baris di atasnya menunjukkan di file dan baris mana kesalahan terjadi.

## 16. Aturan kejujuran akademik dan cara memakai AI

Dosen sangat menjunjung kejujuran. Tim memakai AI sebagai **asisten belajar**, bukan penulis pengganti.

- Minta penjelasan konsep dan arti error, bukan kode jadi.
- Tulis kodenya sendiri dulu, lalu minta ulasan. Kalau macet lebih dari 20 sampai 30 menit, tunjukkan kode dan pesan error lengkapnya.
- Setelah tiap langkah, jelaskan kodenya ke teman tanpa melihat layar. Kalau tidak bisa, berarti belum paham.
- Catat jujur bagian mana yang dibantu AI (misalnya penjelasan konsep, saran desain UI, ulasan kode, draf teori di laporan) dan bagian mana yang ditulis sendiri.
- Cek aturan dosen soal penggunaan AI, dan tulis pernyataan di laporan kalau diminta.
- Semua anggota harus bisa menjelaskan kode yang dikumpulkan, termasuk bagian yang awalnya dibantu AI.

### Instruksi kalau dokumen ini ditempel ke AI assistant

> Saya mahasiswa pemula Python. Jelaskan seperti kepada pemula, dengan analogi sehari-hari dan langkah kecil. Jangan langsung memberi kode lengkap untuk tugas saya. Beri petunjuk, kata kunci, dan contoh kecil, lalu minta saya menulis sendiri dan memeriksa hasilnya. Kalau saya menempelkan kode atau error, jelaskan penyebabnya dan arahkan perbaikannya. Pegang aturan arsitektur dokumen ini: `models.py` tidak boleh mengimpor flet, dan perhitungan tanggal serta pengurutan tidak boleh ada di `main.py`. Tandai asumsi yang tidak pasti, dan jangan mengarang fitur atau library yang tidak ada.

## 17. Batasan, risiko, dan hal yang belum selesai

- **Notifikasi belum selesai.** Hanya disimulasikan atau ditunda. Jangan klaim sudah berfungsi kalau belum diuji di HP asli saat aplikasi ditutup.
- **Nama kategori tidak konsisten:** `Spice` di kode versus `DryGoods` di rancangan. Samakan.
- **Penyimpanan JSON** terbatas untuk data kecil dan tidak aman untuk akses bersamaan.
- **Perangkat uji terbatas.** Tulis perangkat dan versi Android yang dipakai kalau ada.
- **Angka hari pengingat per kategori** adalah asumsi, bukan standar keamanan pangan.
- **Risiko nilai:** dosen bisa menilai proyek ini sederhana. Kedalaman harus terlihat dari desain kelas (hierarki dengan perilaku berbeda, exception, pemisahan tiga lapisan), bukan dari banyaknya fitur.
- **Risiko Git:** jangan commit `.venv`, `__pycache__`, `build`, atau data pribadi di `fridge.json`.
- **Risiko waktu:** jangan memoles tampilan sebelum fungsi inti (tambah, simpan, tampil terurut) selesai.

## 18. Daftar deliverable

**\[CEK\]** Konfirmasi ke dosen bentuk dan format yang diminta.

- [ ] Kode di GitHub (tiga file, `.gitignore`, `requirements.txt`, README singkat)
- [ ] Aplikasi yang bisa didemokan (dan APK kalau diminta)
- [ ] Diagram kelas (UML)
- [ ] Laporan berbahasa Inggris (Bab I sampai VI, referensi, lampiran)
- [ ] Lembar konsultasi bertanda tangan di tiap pertemuan
- [ ] Video singkat (skenario: Indra membeli telur, lupa, telurnya busuk, lalu aplikasi hadir sebagai solusi)
- [ ] Pernyataan penggunaan AI, kalau dosen memintanya

## 19. Pertanyaan untuk dosen

1. Apakah pemisahan tiga file dan hierarki kelas sudah cukup dalam, atau ada konsep yang wajib ditambah?
2. Apakah notifikasi wajib berfungsi di HP, atau simulasi diterima?
3. Apa bentuk deliverable akhir dan formatnya?
4. Bagaimana bobot penilaian desain OOP, demo, dan laporan?
5. Aturan apa yang diharapkan soal pernyataan penggunaan AI?
6. Berapa durasi dan format video yang diminta?
