# Data Science: Toko Emas Cahaya Alam

Repositori Tim Data Science untuk capstone Asah 2026 (Tim A26-CS040). Berisi notebook analisis, dataset sintetis, dan dokumentasi untuk tim AI Engineer dan Fullstack.

**Dataset bersifat sintetis (dummy), bukan data operasional nyata Toko Emas Cahaya Alam.** Dataset dibuat tim dengan struktur kolom mengacu pada surat emas toko, pola musimannya merupakan asumsi tim, dan sebagian tanggal pada akhir periode (Desember 2026) belum terjadi.

## Ringkasan Dataset

| Aspek | Keterangan |
|-------|------------|
| Periode | 1 Januari 2024 sampai 31 Desember 2026 (1.096 hari) |
| Data awal | 8.362 transaksi, 10 kolom |
| Setelah cleaning | 8.339 transaksi (23 baris duplikat dihapus), 10 kolom |
| Rata-rata transaksi per hari | 7,6 |
| Barang | 21 nama barang dalam 5 kategori (cincin, gelang, kalung, anting, liontin) |
| Jenis emas | 6.223 transaksi barang lama dan 2.116 transaksi barang baru |
| Pembagian data | Latih 724 hari (8 Jan 2024 sampai 31 Des 2025), uji 365 hari (1 Jan sampai 31 Des 2026) |

## Isi Repositori

| File | Isi | Dipakai oleh |
|------|-----|--------------|
| `(DS)_UMKM_toko_emas.ipynb` | Notebook Data Wrangling, EDA, dan Data Preparation | Data Science, AI Engineer (rujukan proses) |
| `dummy_transaksi_toko_emas_2024-2026_musiman_5-12_harian.xlsx` | Dataset sintetis mentah (8.362 transaksi, sheet `Data Transaksi`), sumber yang dibaca notebook | Data Science |
| `transaksi_bersih.csv` | 8.339 transaksi hasil cleaning, 10 kolom | Fullstack (impor database), AI Engineer (bahan ringkasan laporan) |
| `harian_agregat.csv` | 1.096 hari, agregasi harian beserta fitur kalender dan fitur historis | Fullstack (dashboard), AI Engineer |
| `fitur_harian_train.csv` | 724 hari (8 Jan 2024 sampai 31 Des 2025), data latih | AI Engineer |
| `fitur_harian_test.csv` | 365 hari (1 Jan sampai 31 Des 2026), data uji | AI Engineer |

## Cara Menjalankan Notebook

1. Buka notebook di Google Colab.
2. Unggah file `dummy_transaksi_toko_emas_2024-2026_musiman_5-12_harian.xlsx` ke folder `/content` di Colab.
3. Jalankan sel dari atas sampai akhir bagian 4 (Data Preparation). Bagian ini menghasilkan keempat file CSV.

## Kolom `transaksi_bersih.csv`

| Kolom | Tipe | Deskripsi |
|-------|------|-----------|
| `tanggal` | tanggal | Tanggal transaksi |
| `nama_barang` | teks | Nama perhiasan (21 nama barang) |
| `kategori_barang` | teks | `cincin`, `gelang`, `kalung`, `anting`, atau `liontin` |
| `jenis_emas` | teks | `barang lama` atau `barang baru` |
| `ongkos_bikin` | integer | Ongkos pembuatan **per gram** dalam Rupiah. Bernilai 0 untuk barang lama dan lebih dari 0 untuk barang baru |
| `berat_emas` | desimal | Berat emas dalam gram |
| `harga_emas` | integer | Harga emas per gram dalam Rupiah |
| `kode_barang` | teks | Kode barang (7 kode berbeda), berfungsi sebagai kode, bukan ukuran numerik |
| `total_harga_emas` | integer | `berat_emas × harga_emas` (dibulatkan) |
| `total_bayar` | integer | `total_harga_emas + (berat_emas × ongkos_bikin)` (dibulatkan) |

Penjelasan lengkap ada di bagian 2 (Data Dictionary) pada notebook.

## Target dan Fitur (untuk forecasting)

- **Target (harian):** `total_pendapatan`, `jumlah_transaksi`, `total_berat`
- **Fitur (19 kolom):**
  - Kalender: `hari_dalam_minggu`, `is_akhir_pekan`, `bulan`, `hari_dalam_bulan`, `minggu_ke`
  - Penanda periode: `is_ramadan`, `is_pra_lebaran`, `is_hari_lebaran`, `is_akhir_tahun` (November dan Desember)
  - Harga emas: `harga_emas_lag1`
  - Historis: `lag1`, `lag7`, dan `rata7` (rata-rata 7 hari sebelumnya) untuk `total_pendapatan`, `jumlah_transaksi`, dan `total_berat`
- **Kolom lain pada `harian_agregat.csv` yang bukan fitur:** `harga_emas` (harga hari yang sama), `jumlah_barang_baru`, `total_ongkos`, dan `kategori_terlaris` (untuk ringkasan laporan)

## Baseline Acuan (data uji 2026)

Nilai WAPE (%), lebih kecil lebih baik. Metode terbaik berbeda pada setiap target.

| Target | Rata-rata data latih | Rata-rata 7 hari terakhir | Rata-rata per hari dalam seminggu |
|--------|----------------------|---------------------------|-----------------------------------|
| `total_pendapatan` | **25,99** | 26,33 | 26,67 |
| `jumlah_transaksi` | 16,25 | **15,64** | 16,30 |
| `total_berat` | **24,91** | 26,28 | 25,63 |

## Catatan Penggunaan

1. Gunakan pembagian berurutan waktu, jangan diacak.
2. `total_harga_emas` dan `total_bayar` adalah hasil perhitungan dari kolom lain. Jangan dipakai sebagai fitur, dan jangan dipakai bersamaan sebagai fitur dan target.
3. `kategori_terlaris` dan `kode_barang` bukan fitur. `kategori_terlaris` disediakan untuk ringkasan laporan.
4. Fitur historis (`harga_emas_lag1`, `lag1`, `lag7`, `rata7`) hanya memakai informasi dari hari-hari sebelumnya, bukan nilai pada hari yang diprediksi.
5. Penanda periode khusus (Ramadan, pra-Lebaran, hari Lebaran, dan akhir tahun) dibuat berdasarkan asumsi pada dataset sintetis dan mencakup tahun 2024 sampai 2026.
6. Harga emas naik dari waktu ke waktu (sekitar Rp1,60 juta pada awal 2024 menjadi sekitar Rp1,99 juta pada akhir 2026), sehingga nilai harga pada data uji dapat berada di luar rentang data latih.
7. Kolom `kode_barang` terbaca sebagai angka saat CSV dibuka dengan pandas, tetapi berfungsi sebagai kode (kategori).
8. Dataset bersifat sintetis sehingga hasil pemodelan menggambarkan kemampuan sistem dalam mengolah data simulasi, bukan kondisi transaksi aktual Toko Emas Cahaya Alam.
