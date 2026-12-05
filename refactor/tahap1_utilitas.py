# =============================================================================
# TAHAP 1 - UTILITAS DASAR (hasil refactor gaya pemula)
#
# Bagian ini adalah pengganti baris 18-357 pada "sistem gudang.py".
# Isinya alat bantu kecil: warna terminal, cetak, password, layar,
# backup, waktu, dan format rupiah.
#
# Nama fungsi sengaja dibuat SAMA dengan aslinya, supaya sisa program
# yang memanggilnya tidak perlu diubah sama sekali.
# =============================================================================

import getpass
import hashlib
import hmac
import os
import re
import secrets
import shutil
import sys
import textwrap
import time
from datetime import datetime

try:
    import msvcrt
except ImportError:
    # Di sistem selain Windows, msvcrt tidak ada.
    # Nanti get_password akan memakai getpass sebagai gantinya.
    msvcrt = None


# -----------------------------------------------------------------------------
# Bagian 1: warna di terminal
# -----------------------------------------------------------------------------

# Simpan print bawaan Python dulu, karena nanti kita buat fungsi cetak sendiri.
_print_asli = print


class Warna:
    """Kumpulan kode warna ANSI supaya tampilan terminal lebih enak dilihat."""

    RESET = "\033[0m"
    TEBAL = "\033[1m"
    REDUP = "\033[2m"
    MERAH = "\033[91m"
    HIJAU = "\033[92m"
    KUNING = "\033[93m"
    BIRU = "\033[94m"
    UNGU = "\033[95m"
    CYAN = "\033[96m"
    PUTIH = "\033[97m"


def _warna_aktif():
    """Cek apakah terminal mendukung warna.

    Warna dimatikan kalau:
    - variabel lingkungan NO_COLOR diisi, atau
    - program tidak dijalankan di terminal asli (misalnya output ke file).
    """
    if os.environ.get("NO_COLOR") is not None:
        return False

    if not sys.stdout.isatty():
        return False

    if os.name != "nt":
        # Selain Windows (Linux/Mac) umumnya sudah mendukung ANSI.
        return True

    # Khusus Windows, kita coba aktifkan mode warna lewat ctypes.
    try:
        import ctypes

        kernel32 = ctypes.windll.kernel32
        handle = kernel32.GetStdHandle(-11)
        mode = ctypes.c_uint32()
        berhasil = kernel32.GetConsoleMode(handle, ctypes.byref(mode))
        if not berhasil:
            return False

        # 0x0004 = ENABLE_VIRTUAL_TERMINAL_PROCESSING
        mode_baru = mode.value | 0x0004
        return bool(kernel32.SetConsoleMode(handle, mode_baru))
    except (AttributeError, OSError, ValueError):
        return False


PAKAI_WARNA = _warna_aktif()


def warnai(teks, *gaya):
    """Bungkus teks dengan kode warna.

    Kalau warna tidak didukung, teks dikembalikan apa adanya.
    """
    if not PAKAI_WARNA:
        return str(teks)

    if len(gaya) == 0:
        return str(teks)

    hasil = ""
    for kode in gaya:
        hasil = hasil + kode

    hasil = hasil + str(teks) + Warna.RESET
    return hasil


def _semua_karakter_sama(teks, karakter):
    """Cek apakah semua huruf dalam teks sama, misalnya '=====' atau '-----'."""
    if len(teks) == 0:
        return False

    for huruf in teks:
        if huruf != karakter:
            return False

    return True


def _hias_otomatis(teks):
    """Beri warna ringan sesuai isi baris.

    Tujuannya supaya kita tidak perlu menaruh kode warna di setiap print.
    """
    isi = teks.strip()

    if isi == "":
        return teks

    # Baris peringatan dan error -> merah.
    if isi.startswith("[!]") or isi.startswith("[X]"):
        return Warna.MERAH + teks + Warna.RESET

    # Baris sukses -> hijau.
    if isi.startswith("[V]"):
        return Warna.HIJAU + teks + Warna.RESET

    # Baris info -> cyan.
    if isi.startswith("[i]"):
        return Warna.CYAN + teks + Warna.RESET

    # Garis pemisah panjang dari tanda '=' -> cyan.
    if len(isi) >= 10 and _semua_karakter_sama(isi, "="):
        return Warna.CYAN + teks + Warna.RESET

    # Garis pemisah panjang dari tanda '-' -> biru redup.
    if len(isi) >= 10 and _semua_karakter_sama(isi, "-"):
        return Warna.BIRU + Warna.REDUP + teks + Warna.RESET

    # Baris peringatan stok menipis / kadaluarsa -> kuning.
    if isi.startswith("-->") and "[!]" in isi:
        return Warna.KUNING + teks + Warna.RESET

    # Judul yang diapit '---' -> cyan tebal.
    if isi.startswith("---") and isi.endswith("---"):
        return Warna.CYAN + Warna.TEBAL + teks + Warna.RESET

    # Baris bernomor seperti "  12. Nama Barang" -> angkanya diberi warna.
    # Cara kerjanya: lewati spasi di depan, baca angka, lalu cek titik setelahnya.
    posisi = 0
    while posisi < len(teks) and teks[posisi].isspace():
        posisi = posisi + 1

    awal_angka = posisi
    while posisi < len(teks) and teks[posisi].isdecimal():
        posisi = posisi + 1

    ada_angka = posisi > awal_angka
    ada_titik = posisi < len(teks) and teks[posisi] == "."

    if ada_angka and ada_titik:
        angka = teks[awal_angka:posisi]
        sisa = _sisa_setelah_titik(teks[posisi + 1:])

        if sisa is not None:
            return (
                teks[:awal_angka]
                + Warna.KUNING
                + angka
                + "."
                + Warna.RESET
                + sisa
            )

    return teks


def _sisa_setelah_titik(sisa):
    """Ambil bagian setelah '12.' kalau bentuknya memang baris bernomor.

    Aturannya sama dengan pola asli: setelah titik harus ada spasi,
    dan isinya hanya satu baris (boleh diakhiri satu baris baru).
    Hasil None berarti baris ini bukan baris bernomor.
    """
    if len(sisa) == 0 or not sisa[0].isspace():
        return None

    # Cari baris baru pertama setelah karakter spasi tadi.
    posisi_baris_baru = sisa.find("\n", 1)

    if posisi_baris_baru == -1:
        # Tidak ada baris baru sama sekali.
        return sisa

    if posisi_baris_baru == len(sisa) - 1:
        # Baris baru hanya ada di paling akhir, jadi dibuang.
        return sisa[:posisi_baris_baru]

    # Ada baris baru di tengah, berarti bukan satu baris.
    return None


def cetak(*args, warna=None, **kwargs):
    """Pengganti print() yang otomatis mewarnai bagian penting saja."""
    if not PAKAI_WARNA or len(args) == 0:
        return _print_asli(*args, **kwargs)

    teks = str(args[0])

    if warna is not None:
        teks_berwarna = warnai(teks, warna)
    else:
        teks_berwarna = _hias_otomatis(teks)

    # Gabungkan lagi: teks pertama sudah diwarnai, sisanya tetap seperti asli.
    argumen_baru = (teks_berwarna,) + args[1:]
    return _print_asli(*argumen_baru, **kwargs)


def judul_kotak(teks, lebar=74):
    """Cetak judul berbingkai agar menu utama lebih mudah dikenali."""
    garis = "=" * lebar
    cetak(garis)
    cetak(teks.center(lebar), warna=Warna.TEBAL + Warna.PUTIH)
    cetak(garis)


def warna_kadaluarsa(kadaluarsa):
    """Pilih warna berdasarkan seberapa dekat tanggal kadaluarsa.

    Hasilnya None kalau tanggal kosong atau formatnya tidak valid.
    """
    if not kadaluarsa:
        return None

    try:
        tanggal = datetime.strptime(str(kadaluarsa)[:10], "%Y-%m-%d").date()
    except ValueError:
        return None

    sisa_hari = (tanggal - datetime.now().date()).days

    if sisa_hari <= 0:
        # Sudah lewat atau jatuh tempo hari ini.
        return Warna.MERAH + Warna.TEBAL

    if sisa_hari <= BATAS_PERINGATAN_KADALUARSA_HARI:
        return Warna.KUNING

    return Warna.HIJAU


def teks_kadaluarsa(kadaluarsa):
    """Tanggal kadaluarsa yang sudah diberi warna untuk ringkasan."""
    if not kadaluarsa:
        return "-"

    gaya = warna_kadaluarsa(kadaluarsa)
    if gaya is None:
        return str(kadaluarsa)

    return warnai(kadaluarsa, gaya)


# -----------------------------------------------------------------------------
# Bagian 2: lokasi berkas data
# -----------------------------------------------------------------------------

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "data.txt")
FIFO_FILE = os.path.join(BASE_DIR, "batch_stok.txt")
RIWAYAT_GUDANG_FILE = os.path.join(BASE_DIR, "riwayat_gudang.txt")
RIWAYAT_TRANSAKSI_FILE = os.path.join(BASE_DIR, "riwayat_transaksi.txt")
KATEGORI_FILE = os.path.join(BASE_DIR, "kategori.txt")
USER_FILE = os.path.join(BASE_DIR, "User.txt")
DATA_HARGA = os.path.join(BASE_DIR, "Harga asli.txt")
ALUR_STOK_FILE = os.path.join(BASE_DIR, "alur_stok.txt")
EXPORT_DIR = os.path.join(BASE_DIR, "exports")
BACKUP_DIR = os.path.join(BASE_DIR, "backup")
BATAS_BACKUP_PER_BERKAS = 20
BERKAS_DATA = [
    DATA_FILE,
    FIFO_FILE,
    RIWAYAT_GUDANG_FILE,
    RIWAYAT_TRANSAKSI_FILE,
    KATEGORI_FILE,
    USER_FILE,
    DATA_HARGA,
    ALUR_STOK_FILE,
]
BATAS_PERINGATAN_KADALUARSA_HARI = 30


# -----------------------------------------------------------------------------
# Bagian 3: data yang dipakai bersama (variabel global)
# -----------------------------------------------------------------------------

data_barang = {}
batch_stok = []
data_harga = {}
keranjang = []
kategori_by_id = {}
kategori_by_name = {}
next_kategori_id = 1
current_user = ""


# -----------------------------------------------------------------------------
# Bagian 4: password
# -----------------------------------------------------------------------------

def hash_password(password, salt=None):
    """Ubah password menjadi hash PBKDF2 (satu arah, tidak bisa dibalik)."""
    if salt is None:
        salt = secrets.token_hex(16)

    kunci = password.encode("utf-8")
    garam = bytes.fromhex(salt)
    digest = hashlib.pbkdf2_hmac("sha256", kunci, garam, 310000)

    return "pbkdf2_sha256$" + salt + "$" + digest.hex()


def verifikasi_password(password, tersimpan):
    """Cek apakah password yang diketik cocok dengan hash yang tersimpan."""
    if tersimpan.startswith("pbkdf2_sha256$"):
        bagian = tersimpan.split("$", 2)

        if len(bagian) != 3:
            return False

        salt = bagian[1]
        digest_tersimpan = bagian[2]

        try:
            hasil_hash = hash_password(password, salt)
        except (ValueError, TypeError):
            return False

        digest_baru = hasil_hash.rsplit("$", 1)[1]
        return hmac.compare_digest(digest_baru, digest_tersimpan)

    # Akun lama yang masih menyimpan password sebagai teks biasa.
    return hmac.compare_digest(
        password.encode("utf-8"),
        tersimpan.encode("utf-8"),
    )


admin_menu = False
Gudang = False
kasir = False
login = True
Kesempatan = 0


# -----------------------------------------------------------------------------
# Bagian 5: layar dan konfirmasi
# -----------------------------------------------------------------------------

def bersihkan_layar():
    """Bersihkan layar terminal."""
    if not sys.stdout.isatty():
        # Kalau bukan terminal asli, cukup beri jarak dua baris.
        cetak("\n" * 2)
        return

    if os.name == "nt":
        os.system("cls")
    else:
        os.system("clear")


def tekan_enter_kembali(pesan="\nTekan Enter untuk kembali..."):
    """Tunggu pengguna menekan Enter."""
    try:
        input(pesan)
    except (EOFError, KeyboardInterrupt):
        pass


def jalankan_fitur(func, *args, **kwargs):
    """Buka satu fitur, lalu tunggu Enter sebelum kembali ke menu."""
    bersihkan_layar()
    hasil = func(*args, **kwargs)
    tekan_enter_kembali("\nTekan Enter untuk kembali...")
    return hasil


def konfirmasi_aksi(pesan, pesan_batal="Aksi dibatalkan."):
    """Minta konfirmasi Y/N sebelum aksi penting dijalankan."""
    try:
        jawaban = input("\n" + pesan + " (Y/N): ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        jawaban = ""

    if jawaban == "y" or jawaban == "ya":
        return True

    cetak("\n[!] " + pesan_batal)
    return False


def stempel_waktu():
    """Waktu sekarang dalam format untuk nama berkas, misal 20260101_101010."""
    return datetime.now().strftime("%Y%m%d_%H%M%S")


# -----------------------------------------------------------------------------
# Bagian 6: backup berkas
# -----------------------------------------------------------------------------

def siapkan_folder_backup():
    """Buat folder backup kalau belum ada."""
    try:
        os.makedirs(BACKUP_DIR, exist_ok=True)
        return True
    except OSError as error:
        cetak("[!] Tidak bisa membuat folder backup '" + BACKUP_DIR + "': " + str(error))
        return False


def _hanya_angka(teks):
    """True kalau semua huruf adalah angka 0-9."""
    if len(teks) == 0:
        return False

    for huruf in teks:
        if huruf < "0" or huruf > "9":
            return False

    return True


def nama_asal_backup(nama_berkas):
    """Ubah 'data.txt.20260101_101010.bak' menjadi 'data.txt'.

    Kalau namanya tidak sesuai pola backup, hasilnya None.
    """
    if not nama_berkas.endswith(".bak"):
        return None

    tanpa_bak = nama_berkas[:-4]

    # Titik terakhir memisahkan nama asli dengan stempel waktu.
    posisi_titik = tanpa_bak.rfind(".")
    if posisi_titik <= 0:
        return None

    nama_asal = tanpa_bak[:posisi_titik]
    penanda = tanpa_bak[posisi_titik + 1:]

    # Penanda harus berbentuk: YYYYMMDD_HHMMSS atau YYYYMMDD_HHMMSS_angka
    bagian = penanda.split("_")
    if len(bagian) < 2 or len(bagian) > 3:
        return None

    tanggal = bagian[0]
    jam = bagian[1]

    if len(tanggal) != 8 or not _hanya_angka(tanggal):
        return None

    if len(jam) != 6 or not _hanya_angka(jam):
        return None

    if len(bagian) == 3:
        nomor = bagian[2]
        if len(nomor) == 0 or not _hanya_angka(nomor):
            return None

    return nama_asal


def daftar_backup():
    """Kembalikan daftar (waktu, lokasi) berkas backup, terbaru lebih dulu."""
    if not os.path.isdir(BACKUP_DIR):
        return []

    hasil = []

    for nama in os.listdir(BACKUP_DIR):
        lokasi = os.path.join(BACKUP_DIR, nama)

        if not nama.endswith(".bak"):
            continue
        if not os.path.isfile(lokasi):
            continue
        if nama_asal_backup(nama) is None:
            continue

        try:
            waktu = os.path.getmtime(lokasi)
        except OSError:
            continue

        hasil.append((waktu, lokasi))

    hasil.sort(reverse=True)
    return hasil


def bersihkan_backup_lama(batas=None):
    """Sisakan sejumlah backup terbaru untuk tiap berkas asal."""
    if batas is None:
        batas = BATAS_BACKUP_PER_BERKAS

    # Kelompokkan lokasi backup berdasarkan nama berkas asalnya.
    per_asal = {}

    for waktu, lokasi in daftar_backup():
        asal = nama_asal_backup(os.path.basename(lokasi))

        if asal in per_asal:
            per_asal[asal].append(lokasi)
        else:
            per_asal[asal] = [lokasi]

    # Hapus backup yang melewati batas (daftar sudah urut terbaru dulu).
    for asal in per_asal:
        daftar_lokasi = per_asal[asal]
        for lokasi in daftar_lokasi[batas:]:
            try:
                os.remove(lokasi)
            except OSError:
                pass


def buat_backup(berkas=None, alasan="", tampilkan=True):
    """Salin berkas data ke folder backup."""
    if not siapkan_folder_backup():
        return []

    if berkas is None:
        daftar = BERKAS_DATA
    else:
        daftar = [berkas]

    stempel = stempel_waktu()
    dibuat = []

    for lokasi in daftar:
        if not os.path.isfile(lokasi):
            continue

        nama = os.path.basename(lokasi)
        tujuan = os.path.join(BACKUP_DIR, nama + "." + stempel + ".bak")
        nomor = 2

        # Kalau nama sudah dipakai, tambahkan _2, _3, dan seterusnya.
        while os.path.exists(tujuan):
            tujuan = os.path.join(BACKUP_DIR, nama + "." + stempel + "_" + str(nomor) + ".bak")
            nomor = nomor + 1

        try:
            shutil.copy2(lokasi, tujuan)
            # Waktu backup dibuat = sekarang, bukan waktu berkas asli.
            os.utime(tujuan, None)
            dibuat.append(tujuan)
        except OSError as error:
            cetak("[!] Gagal membackup " + nama + ": " + str(error))

    if len(dibuat) > 0:
        bersihkan_backup_lama()

        if tampilkan:
            catatan = ""
            if alasan:
                catatan = " (" + alasan + ")"
            cetak(
                "[V] Backup dibuat: "
                + str(len(dibuat))
                + " berkas"
                + catatan
                + " -> "
                + BACKUP_DIR
            )

    return dibuat


def backup_harian():
    """Buat satu backup otomatis per hari, dijalankan saat aplikasi dibuka."""
    hari_ini = datetime.now().strftime("%Y-%m-%d")

    for waktu, lokasi in daftar_backup():
        tanggal_backup = datetime.fromtimestamp(waktu).strftime("%Y-%m-%d")
        if tanggal_backup == hari_ini:
            # Hari ini sudah pernah backup, jadi tidak perlu lagi.
            return

    buat_backup(alasan="otomatis harian", tampilkan=False)


def pulihkan_backup(lokasi_backup):
    """Kembalikan isi backup ke berkas aslinya, lalu muat ulang data."""
    asal = nama_asal_backup(os.path.basename(lokasi_backup))

    if asal is None:
        cetak("\n[!] Nama berkas backup tidak dikenali.")
        return False

    tujuan = os.path.join(BASE_DIR, asal)

    try:
        shutil.copy2(lokasi_backup, tujuan)
    except OSError as error:
        cetak("\n[!] Gagal memulihkan " + asal + ": " + str(error))
        return False

    muat_data()
    cetak("\n[V] Berkas '" + asal + "' berhasil dipulihkan dari backup.")
    return True


# -----------------------------------------------------------------------------
# Bagian 7: waktu dan uang
# -----------------------------------------------------------------------------

def waktu_sekarang():
    """Waktu sekarang dalam format 'YYYY-MM-DD HH:MM:SS'."""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def format_rupiah(nilai):
    """Ubah angka menjadi 'Rp17.500'. Kalau None, hasilnya '-'."""
    if nilai is None:
        return "-"

    teks = "{:,.0f}".format(nilai)
    teks = teks.replace(",", ".")
    return "Rp" + teks
