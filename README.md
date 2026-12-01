# SMKMART

Aplikasi kasir dan pengelolaan gudang sederhana untuk toko atau kantin sekolah, berjalan di terminal dengan Python.

## Mulai cepat

1. Klik dua kali **`setup.bat`** (sekali saja, butuh internet).
2. Klik dua kali **`run.bat`** untuk menjalankan aplikasi.
3. Masuk memakai akun di `User.txt`.

Jika ada masalah, jalankan **`cek.bat`**.

## Struktur folder

| Folder / berkas | Isi |
| --- | --- |
| `sistem gudang.py` | Program utama |
| `run.bat`, `setup.bat`, `cek.bat` | Penjalan, pemasang, dan pemeriksa lingkungan |
| `requirements.txt` | Daftar dependensi Python |
| `*.txt` (data, batch, kategori, user, riwayat, alur stok, keranjang) | Data aplikasi, sengaja satu folder dengan program |
| `exports/` | Laporan Excel hasil ekspor |
| `scripts/` | Skrip bantu: `cek_lingkungan.py`, `update_requirements.py` |
| `docs/` | Dokumentasi lengkap dan devlog |
| `backup/` | Cadangan berkas data (`*.bak`) |

## Dokumentasi

Panduan lengkap (fitur, format data, FIFO, laporan, dan perawatan) ada di **[`docs/README.md`](docs/README.md)**.
