# Data Science: Toko Emas Cahaya Alam

Repositori Tim Data Science untuk capstone Asah 2026 (Tim A26-CS040). Berisi notebook analisis, dataset sintetis, dan dokumentasi untuk tim AI Engineer dan Fullstack.

**Dataset bersifat sintetis (dummy), bukan data operasional nyata Toko Emas Cahaya Alam.** Pola musimannya merupakan asumsi tim, struktur kolom mengacu pada surat emas toko, dan sebagian tanggal (setelah 25 November 2026) belum terjadi.

## Isi Repositori

| File | Isi | Dipakai oleh |
|------|-----|--------------|
| UMKM_toko_emas.ipynb | Notebook Data Wrangling, EDA, dan Data Preparation | Data Science, AI Engineer (rujukan proses) |
| dummy_transaksi_toko_emas_2026_setahun.xlsx | Dataset sintetis mentah (sebelum cleaning), sumber yang dibaca notebook | Data Science |
| transaksi_bersih.csv | 4.597 transaksi hasil cleaning, 10 kolom | Fullstack (impor database), AI Engineer (bahan ringkasan laporan) |
| harian_agregat.csv | 365 hari, agregasi harian beserta fitur | Fullstack (dashboard), AI Engineer |
| fitur_harian_train.csv | 285 hari (8 Jan sampai 19 Okt 2026), data latih | AI Engineer |
| fitur_harian_test.csv | 73 hari (20 Okt sampai 31 Des 2026), data uji | AI Engineer |

## Cara Menjalankan Notebook

1. Buka `UMKM_toko_emas.ipynb` di Google Colab.
2. Unggah `dummy_transaksi_toko_emas_2026_setahun.xlsx` ke folder `/content` di Colab.
3. Jalankan seluruh sel dari atas (Run all). Notebook menghasilkan keempat file CSV pada bagian Data Preparation.

## Target dan Fitur (untuk forecasting)

- **Target:** total_pendapatan, jumlah_transaksi, total_berat (harian)
- **Fitur (22 kolom):** hari_dalam_minggu, is_akhir_pekan, bulan, hari_dalam_bulan, minggu_ke, is_awal_tahun, is_ramadan, is_pra_lebaran, is_hari_lebaran, is_panen, is_tahun_ajaran_baru, is_akhir_tahun, harga_emas_lag1, serta lag1, lag7, dan rata7 untuk total_pendapatan, jumlah_transaksi, dan total_berat

## Catatan Penggunaan

1. Gunakan pembagian berurutan waktu, jangan diacak.
2. Baseline acuan (rata-rata per hari dalam seminggu), WAPE pada data uji: pendapatan 20,3%, jumlah transaksi 16,3%, total berat 20,3%.
3. Sarankan tidak memakai bulan, minggu_ke, dan harga_emas_lag1 (nilai di data uji berada di luar rentang data latih).
4. Penanda periode khusus (Ramadan, Lebaran, panen, tahun ajaran baru, akhir tahun) berasal dari asumsi tim dan hanya muncul satu kali. is_akhir_tahun tidak pernah bernilai 1 pada data latih.
5. total_harga_emas dan total_bayar tidak dipakai bersamaan sebagai fitur dan target.
6. kategori_terlaris dan kode_barang bukan fitur. kategori_terlaris disediakan untuk ringkasan laporan.
7. Kolom kode_barang terbaca sebagai angka, tetapi berfungsi sebagai kode (kategori).
