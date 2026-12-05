# =============================================================================
# SISTEM PENGELOLAAN GUDANG SMKMART - VERSI REFACTOR GAYA DASAR
# Hasil penulisan ulang dari 'sistem gudang.py'.
# Perilaku, logika, dan output sama dengan aslinya.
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
    msvcrt = None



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


# =============================================================================
# TAHAP 2 - RIWAYAT GUDANG & ALUR STOK
# Pengganti baris 359-463 pada "sistem gudang.py".
# Butuh fungsi dari Tahap 1: waktu_sekarang(), cetak().
# =============================================================================



# -----------------------------------------------------------------------------
# Fitur: bersihkan teks alur stok
# -----------------------------------------------------------------------------

def bersihkan_teks_alur(teks):
    """Hilangkan koma supaya aman disimpan di berkas berformat koma."""
    if teks is None:
        teks = ""

    return str(teks).replace(",", ";").strip()


# -----------------------------------------------------------------------------
# Fitur: catat riwayat gudang
# -----------------------------------------------------------------------------

def catat_riwayat_gudang(jenis, pesan):
    """Tulis riwayat gudang: TANGGAL | JENIS | KETERANGAN."""
    pesan = str(pesan).replace("\r", " ").replace("\n", " ").strip()

    with open(RIWAYAT_GUDANG_FILE, "a", encoding="utf-8") as r_file:
        r_file.write(waktu_sekarang() + " | " + str(jenis) + " | " + pesan + "\n")


# -----------------------------------------------------------------------------
# Fitur: baca riwayat gudang
# -----------------------------------------------------------------------------

def _format_waktu_valid(teks):
    """Cek apakah teks berbentuk 'YYYY-MM-DD HH:MM:SS'."""
    if len(teks) != 19:
        return False

    for posisi in range(19):
        huruf = teks[posisi]

        if posisi == 4 or posisi == 7:
            if huruf != "-":
                return False
        elif posisi == 10:
            if huruf != " ":
                return False
        elif posisi == 13 or posisi == 16:
            if huruf != ":":
                return False
        else:
            if not huruf.isdecimal():
                return False

    return True


def _pecah_kurung(teks):
    """Ambil isi '[ ... ]' paling depan.

    Hasil: (isi_dalam, sisa_setelah_kurung) atau None kalau tidak ada.
    """
    if not teks.startswith("["):
        return None

    posisi_tutup = teks.find("]")
    if posisi_tutup == -1:
        return None

    isi_dalam = teks[1:posisi_tutup]
    sisa = teks[posisi_tutup + 1:]
    return isi_dalam, sisa


def _urai_satu_baris(teks):
    """Ubah satu baris riwayat menjadi (waktu, jenis, pesan).

    Mendukung format baru 'waktu | jenis | pesan' dan format lama
    '[waktu] [jenis] pesan'.
    """
    waktu = ""
    jenis = ""
    pesan = teks

    bagian = teks.split(" | ", 2)
    awal = bagian[0].strip()

    # Format baru: waktu | jenis | pesan
    if len(bagian) == 3:
        if awal == "-" or _format_waktu_valid(awal):
            if awal == "-":
                waktu = ""
            else:
                waktu = awal

            jenis = bagian[1].strip()
            pesan = bagian[2].strip()
            return waktu, jenis, pesan

    # Format lama: [waktu] [jenis] pesan
    hasil_pertama = _pecah_kurung(teks)

    if hasil_pertama is not None:
        isi_pertama = hasil_pertama[0]
        sisa_pertama = hasil_pertama[1]

        if _format_waktu_valid(isi_pertama):
            sisa_rapi = sisa_pertama.lstrip()
            hasil_kedua = _pecah_kurung(sisa_rapi)

            if hasil_kedua is not None:
                isi_kedua = hasil_kedua[0]
                sisa_kedua = hasil_kedua[1]

                if len(isi_kedua) > 0:
                    return isi_pertama, isi_kedua, sisa_kedua.lstrip()

        # Format lama tanpa waktu: [jenis] pesan
        if len(isi_pertama) > 0:
            return "", isi_pertama, sisa_pertama.lstrip()

    # Tidak dikenali, anggap info biasa.
    return "", "INFO", teks


def muat_riwayat_gudang():
    """Baca riwayat gudang dari berkas."""
    hasil = []

    if not os.path.exists(RIWAYAT_GUDANG_FILE):
        return hasil

    with open(RIWAYAT_GUDANG_FILE, "r", encoding="utf-8") as file:
        for line in file:
            teks = line.strip()

            if teks == "":
                continue

            waktu, jenis, pesan = _urai_satu_baris(teks)
            hasil.append({"waktu": waktu, "jenis": jenis, "pesan": pesan})

    return hasil


# -----------------------------------------------------------------------------
# Fitur: catat alur stok
# -----------------------------------------------------------------------------

def catat_alur_stok(id_barang, jenis, jumlah, stok_sebelum, stok_sesudah, alasan, keterangan=""):
    """Simpan satu pergerakan stok."""
    with open(ALUR_STOK_FILE, "a", encoding="utf-8") as file:
        file.write(
            str(id_barang)
            + ","
            + waktu_sekarang()
            + ","
            + str(jenis)
            + ","
            + str(jumlah)
            + ","
            + str(stok_sebelum)
            + ","
            + str(stok_sesudah)
            + ","
            + bersihkan_teks_alur(alasan)
            + ","
            + bersihkan_teks_alur(keterangan)
            + "\n"
        )


# -----------------------------------------------------------------------------
# Fitur: baca alur stok
# -----------------------------------------------------------------------------

def muat_alur_stok():
    """Baca seluruh alur stok menjadi daftar dict."""
    hasil = []

    if not os.path.exists(ALUR_STOK_FILE):
        return hasil

    with open(ALUR_STOK_FILE, "r", encoding="utf-8") as file:
        for line in file:
            if line.strip() == "":
                continue

            parts = line.rstrip("\n").split(",", 7)

            while len(parts) < 8:
                parts.append("")

            try:
                baris = {
                    "id": int(parts[0]),
                    "tanggal": parts[1].strip(),
                    "jenis": parts[2].strip(),
                    "jumlah": int(parts[3]),
                    "sebelum": int(parts[4]),
                    "sesudah": int(parts[5]),
                    "alasan": parts[6].strip(),
                    "keterangan": parts[7].strip(),
                }
            except ValueError:
                continue

            hasil.append(baris)

    return hasil


# -----------------------------------------------------------------------------
# Fitur: saldo awal alur stok
# -----------------------------------------------------------------------------

def _ambil_id(detail):
    """Ambil id dari satu detail barang (untuk pengurutan)."""
    return detail["id"]


def siapkan_alur_stok_awal():
    """Buat saldo awal untuk barang yang belum punya catatan alur."""
    sudah = set()

    for baris in muat_alur_stok():
        sudah.add(baris["id"])

    baru = []

    for detail in data_barang.values():
        if detail["id"] not in sudah:
            baru.append(detail)

    if len(baru) == 0:
        return

    waktu = waktu_sekarang()

    with open(ALUR_STOK_FILE, "a", encoding="utf-8") as file:
        for detail in sorted(baru, key=_ambil_id):
            file.write(
                str(detail["id"])
                + ","
                + waktu
                + ",SALDO_AWAL,"
                + str(detail["stok"])
                + ",0,"
                + str(detail["stok"])
                + ",Saldo Awal,Stok tercatat saat alur stok mulai\n"
            )


# -----------------------------------------------------------------------------
# Fitur: stok pada tanggal tertentu
# -----------------------------------------------------------------------------

def stok_pada_tanggal(id_barang, batas_tanggal, daftar=None):
    """Stok barang pada akhir tanggal tertentu berdasarkan alur stok."""
    stok = None

    if daftar is None:
        daftar = muat_alur_stok()

    for baris in daftar:
        if baris["id"] != id_barang:
            continue

        if baris["tanggal"][:10] <= batas_tanggal:
            stok = baris["sesudah"]

    return stok


# =============================================================================
# TAHAP 3 - NAVIGASI HALAMAN, SORTING, KATEGORI
# Pengganti baris 466-712 pada "sistem gudang.py".
# =============================================================================


# Fitur: Baca tombol navigasi
def baca_tombol_navigasi(prompt_teks="[n] Next | [p] Prev | [s/0/Enter] Lanjut: "):
    """Membaca 1 tombol lewat msvcrt (dengan fallback input() jika non-TTY)."""
    cetak(prompt_teks, end="", flush=True)
    try:
        if msvcrt is None or not sys.stdin.isatty():
            return input().strip().lower()
        ch = msvcrt.getwch()
        if ch in ("\x00", "\xe0"):
            msvcrt.getwch()
            return ""
        if ch.isprintable():
            cetak(ch)
        else:
            cetak("")
        return ch.lower()
    except (OSError, AttributeError):
        return input().strip().lower()


# Fitur: Tampilkan halaman daftar barang
def tampilkan_halaman_items(items, judul="DAFTAR BARANG", ukuran_halaman=10):
    """Menampilkan daftar (nama, detail) per halaman dengan navigasi n/p."""
    total_item = len(items)
    total_halaman = max(1, (total_item + ukuran_halaman - 1) // ukuran_halaman)
    halaman = 0

    while True:
        awal = halaman * ukuran_halaman
        akhir = awal + ukuran_halaman
        potongan = items[awal:akhir]

        bersihkan_layar()
        cetak("\n==========================================================================")
        cetak(" " + judul + " (Halaman " + str(halaman + 1) + "/" + str(total_halaman) + " | Total: " + str(total_item) + " item)")
        cetak("==========================================================================")
        cetak("{:<6}".format("ID") + " " + "{:<30}".format("Nama Barang") + " " + "{:<16}".format("Kategori") + " " + "{:<6}".format("Stok") + " " + "{:<12}".format("Harga"))
        cetak("--------------------------------------------------------------------------")

        for nama, detail in potongan:
            harga_fmt = ("Rp" + "{:,.0f}".format(detail["harga"])).replace(",", ".")
            kat_nama = get_nama_kategori(id_ke_kategori(detail["id"]))[:16]
            cetak("{:<6}".format(detail["id"]) + " " + "{:<30}".format(nama) + " " + "{:<16}".format(kat_nama) + " " + "{:<6}".format(detail["stok"]) + " " + "{:<12}".format(harga_fmt))
            batas_restock = detail.get("batas_restock", 5)
            if detail["stok"] < batas_restock:
                cetak(
                    "     --> [!] Stok menipis (batas restock: " + str(batas_restock) + ")",
                    warna=Warna.KUNING,
                )
            info_kadaluarsa = info_kadaluarsa_barang(detail["id"])
            if info_kadaluarsa:
                peringatan_kadaluarsa = teks_peringatan_kadaluarsa(info_kadaluarsa)
            else:
                peringatan_kadaluarsa = None
            if peringatan_kadaluarsa:
                # Peringatan kadaluarsa selalu diletakkan di bawah peringatan stok.
                cetak(
                    "     --> " + peringatan_kadaluarsa,
                    warna=warna_peringatan_kadaluarsa(info_kadaluarsa),
                )

        cetak("--------------------------------------------------------------------------")
        if total_halaman == 1:
            break

        tombol = baca_tombol_navigasi("[n] Halaman Berikutnya  |  [p] Halaman Sebelumnya  |  [s/0/Enter] Lanjut: ")
        if tombol == "n":
            halaman = (halaman + 1) % total_halaman
        elif tombol == "p":
            halaman = (halaman - 1) % total_halaman
        elif tombol in ("s", "0", "\r", "\n", ""):
            break


# Fitur: Insertion sort
def insertion_sort(arr, left, right, key_func, reverse=False):
    for i in range(left + 1, right + 1):
        temp = arr[i]
        j = i - 1
        while j >= left:
            if reverse:
                cond = key_func(arr[j]) < key_func(temp)
            else:
                cond = key_func(arr[j]) > key_func(temp)
            if cond:
                arr[j + 1] = arr[j]
                j -= 1
            else:
                break
        arr[j + 1] = temp


# Fitur: Merge sort
def merge(arr, l, m, r, key_func, reverse=False):
    len1 = m - l + 1
    len2 = r - m
    left = arr[l:m + 1]
    right = arr[m + 1:r + 1]
    i = 0
    j = 0
    k = l
    while i < len1 and j < len2:
        if reverse:
            cond = key_func(left[i]) >= key_func(right[j])
        else:
            cond = key_func(left[i]) <= key_func(right[j])
        if cond:
            arr[k] = left[i]
            i += 1
        else:
            arr[k] = right[j]
            j += 1
        k += 1
    while i < len1:
        arr[k] = left[i]
        i += 1
        k += 1
    while j < len2:
        arr[k] = right[j]
        j += 1
        k += 1


# Fitur: Kunci bawaan tim sort
def kunci_elemen_pertama(x):
    return x[0]


# Fitur: Tim sort
def tim_sort(arr, key_func=kunci_elemen_pertama, reverse=False):
    RUN = 32
    n = len(arr)
    for i in range(0, n, RUN):
        insertion_sort(arr, i, min((i + RUN - 1), (n - 1)), key_func, reverse)
    size = RUN
    while size < n:
        for left in range(0, n, 2 * size):
            mid = min((left + size - 1), (n - 1))
            right = min((left + 2 * size - 1), (n - 1))
            if mid < right:
                merge(arr, left, mid, right, key_func, reverse)
        size = 2 * size
    return arr


# Fitur: Muat kategori
def muat_kategori():
    global next_kategori_id
    kategori_by_id.clear()
    kategori_by_name.clear()
    max_id = 0
    if os.path.exists(KATEGORI_FILE):
        with open(KATEGORI_FILE, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    parts = line.strip().split(",")
                    if len(parts) == 2:
                        try:
                            kid = int(parts[0].strip())
                        except ValueError:
                            cetak("[!] Baris kategori dilewati karena ID tidak valid: " + line.strip())
                            continue
                        nama = parts[1].strip()
                        if kid <= 0 or not nama or nama == "0":
                            cetak("[!] Baris kategori dilewati karena datanya kosong/tidak valid: " + line.strip())
                            continue
                        kategori_by_id[kid] = nama
                        kategori_by_name[nama.lower()] = kid
                        max_id = max(max_id, kid)
    next_kategori_id = max_id + 1


# Fitur: Simpan kategori
def simpan_kategori():
    with open(KATEGORI_FILE, "w", encoding="utf-8") as f:
        baris_kategori = []
        for kid in sorted(kategori_by_id):
            baris_kategori.append(str(kid) + "," + kategori_by_id[kid] + "\n")
        f.writelines(baris_kategori)


# Fitur: Tambah kategori
def tambah_kategori(nama):
    global next_kategori_id
    nama = nama.strip()
    if not nama or "," in nama:
        return None
    if nama.lower() in kategori_by_name:
        return kategori_by_name[nama.lower()]
    kid = next_kategori_id
    kategori_by_id[kid] = nama
    kategori_by_name[nama.lower()] = kid
    next_kategori_id += 1
    simpan_kategori()
    return kid


# Fitur: Ambil nama kategori
def get_nama_kategori(kid):
    return kategori_by_id.get(kid, "Tanpa Kategori")


# Fitur: Konversi ID ke kategori
def id_ke_kategori(id_barang):
    return id_barang // 100


# Fitur: Kumpulkan ID yang pernah dipakai
def id_yang_pernah_dipakai():
    """Kumpulkan semua ID yang pernah dipakai agar ID tidak didaur ulang."""
    daftar = set()
    for detail in data_barang.values():
        daftar.add(detail["id"])
    for id_barang in data_harga:
        daftar.add(id_barang)
    for batch in batch_stok:
        daftar.add(batch["id_barang"])
    sumber = (
        (RIWAYAT_GUDANG_FILE, r"ID:\s*(\d+)"),
        (RIWAYAT_TRANSAKSI_FILE, r"\[(\d+)\]"),
    )
    for berkas, pola in sumber:
        if not os.path.exists(berkas):
            continue
        with open(berkas, "r", encoding="utf-8") as file:
            for baris in file:
                for cocok in re.findall(pola, baris):
                    daftar.add(int(cocok))
    return daftar


# Fitur: Generate ID barang
def generate_id(id_kategori):
    base = id_kategori * 100
    max_seq = 0
    for id_barang in id_yang_pernah_dipakai():
        if id_ke_kategori(id_barang) == id_kategori:
            seq = id_barang - base
            max_seq = max(max_seq, seq)
    if max_seq >= 99:
        return None
    return base + max_seq + 1


# Fitur: Hitung transaksi hari ini
def hitung_transaksi_hari_ini():
    if not os.path.exists(RIWAYAT_TRANSAKSI_FILE) or os.path.getsize(RIWAYAT_TRANSAKSI_FILE) == 0:
        return 0
    hari_ini = datetime.now().strftime("%Y-%m-%d")
    jumlah = 0
    with open(RIWAYAT_TRANSAKSI_FILE, "r", encoding="utf-8") as f:
        for line in f:
            m = re.match(r"Tanggal\s*:\s*(\d{4}-\d{2}-\d{2})", line.strip())
            if m and m.group(1) == hari_ini:
                jumlah += 1
    return jumlah


# Fitur: Pisahkan kolom tujuh format lama
def pisahkan_kolom_tujuh(kolom_tambahan, harga):
    """Format lama 7 kolom: kolom terakhir bisa harga beli atau barcode."""
    if not kolom_tambahan.isdigit():
        return "", kolom_tambahan
    if len(kolom_tambahan) in {8, 12, 13, 14}:
        return "", kolom_tambahan
    try:
        nilai = int(kolom_tambahan)
        harga_jual = int(harga)
    except ValueError:
        return "", kolom_tambahan
    if len(kolom_tambahan) <= 6 or (harga_jual > 0 and nilai <= harga_jual):
        return kolom_tambahan, ""
    return "", kolom_tambahan


# =============================================================================
# TAHAP 4 - DATA BARANG, BATCH STOK, KADALUARSA
# Pengganti baris 714-1050 pada "sistem gudang.py".
# =============================================================================


# Fitur: Muat data
def muat_data():
    data_barang.clear()
    data_harga.clear()
    muat_kategori()
    if os.path.exists(DATA_HARGA):
        with open(DATA_HARGA, "r", encoding="utf-8") as file:
            for line in file:
                if line.strip():
                    bagian = line.strip().split(",")
                    parts = []
                    for potongan in bagian:
                        parts.append(potongan.strip())
                    if len(parts) != 3:
                        cetak("[!] Baris riwayat harga dilewati karena formatnya salah: " + line.strip())
                        continue
                    try:
                        id_barang, urutan, harga_asli = map(int, parts)
                    except ValueError:
                        cetak("[!] Baris riwayat harga dilewati karena berisi nilai bukan angka: " + line.strip())
                        continue
                    if id_barang <= 0 or urutan <= 0 or harga_asli < 0:
                        cetak("[!] Baris riwayat harga dilewati karena nilainya tidak valid: " + line.strip())
                        continue
                    data_harga.setdefault(id_barang, []).append({
                        "urutan": urutan,
                        "harga": harga_asli,
                    })

    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    parts = line.strip().split(",")
                    if len(parts) == 8:
                        id_barang = parts[0].strip()
                        nama = parts[1].strip()
                        stok = parts[2].strip()
                        harga = parts[3].strip()
                        status = parts[4].strip()
                        batas_restock = parts[5].strip()
                        harga_beli = parts[6].strip()
                        barcode = parts[7].strip()
                    elif len(parts) == 7:
                        id_barang = parts[0].strip()
                        nama = parts[1].strip()
                        stok = parts[2].strip()
                        harga = parts[3].strip()
                        status = parts[4].strip()
                        batas_restock = parts[5].strip()
                        kolom_tambahan = parts[6].strip()
                        harga_beli, barcode = pisahkan_kolom_tujuh(kolom_tambahan, harga)
                    elif len(parts) == 6:
                        id_barang = parts[0].strip()
                        nama = parts[1].strip()
                        stok = parts[2].strip()
                        harga = parts[3].strip()
                        status = parts[4].strip()
                        batas_restock = parts[5].strip()
                        barcode = ""
                        harga_beli = ""
                    elif len(parts) == 5:
                        id_barang = parts[0].strip()
                        nama = parts[1].strip()
                        stok = parts[2].strip()
                        harga = parts[3].strip()
                        status = parts[4].strip()
                        batas_restock = 5
                        barcode = ""
                        harga_beli = ""
                    elif len(parts) == 4:
                        id_barang = parts[0].strip()
                        nama = parts[1].strip()
                        stok = parts[2].strip()
                        harga = parts[3].strip()
                        status = "aktif"
                        batas_restock = 5
                        barcode = ""
                        harga_beli = ""
                    else:
                        continue
                    try:
                        data_barang[nama] = {
                            "id": int(id_barang),
                            "stok": int(stok),
                            "harga": int(harga),
                            "status": status,
                            "batas_restock": int(batas_restock),
                            "barcode": barcode or "0",
                            "hargaBeli": int(harga_beli) if harga_beli else None,
                        }
                    except ValueError:
                        cetak("[!] Baris data barang dilewati karena format angka tidak valid: " + line.strip())
    muat_batch_stok(laporkan_ketidaksesuaian=False)


# Fitur: Simpan data barang
def simpan_data():
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        for nama, detail in data_barang.items():
            harga_beli = detail.get("hargaBeli")
            barcode = str(detail.get("barcode") or "0").strip()
            baris = str(detail["id"]) + "," + nama + "," + str(detail["stok"]) + "," + str(detail["harga"]) + ","
            baris = baris + str(detail["status"]) + "," + str(detail.get("batas_restock", 5)) + ","
            if harga_beli is not None:
                teks_harga_beli = str(harga_beli)
            else:
                teks_harga_beli = ""
            baris = baris + teks_harga_beli + ","
            baris = baris + barcode + "\n"
            f.write(baris)


# Fitur: Simpan riwayat harga
def _kunci_urutan(data):
    return data["urutan"]


def simpan_data_harga():
    with open(DATA_HARGA, "w", encoding="utf-8") as file:
        for id_barang in sorted(data_harga):
            daftar_item = sorted(data_harga[id_barang], key=_kunci_urutan)
            for item in daftar_item:
                file.write(str(id_barang) + "," + str(item["urutan"]) + "," + str(item["harga"]) + "\n")


# Fitur: Simpan batch stok
def simpan_batch_stok():
    with open(FIFO_FILE, "w", encoding="utf-8") as file:
        for batch in batch_stok:
            if batch["harga_modal"] is None:
                modal = ""
            else:
                modal = batch["harga_modal"]
            kadaluarsa = batch.get("kadaluarsa") or ""
            baris = str(batch["id_barang"]) + "," + str(batch["urutan"]) + "," + str(batch["tanggal"])
            baris = baris + "," + str(batch["sisa"]) + "," + str(modal) + "," + str(kadaluarsa) + "\n"
            file.write(baris)


# Fitur: Muat batch stok
def muat_batch_stok(laporkan_ketidaksesuaian=True):
    batch_stok.clear()
    if os.path.exists(FIFO_FILE):
        with open(FIFO_FILE, "r", encoding="utf-8") as file:
            for line in file:
                if not line.strip():
                    continue
                bagian = line.strip().split(",")
                parts = []
                for potongan in bagian:
                    parts.append(potongan.strip())
                if len(parts) not in (5, 6):
                    cetak("[!] Baris batch FIFO dilewati karena formatnya salah: " + line.strip())
                    continue
                try:
                    id_barang = int(parts[0])
                    urutan = int(parts[1])
                    tanggal = parts[2]
                    sisa = int(parts[3])
                    if parts[4]:
                        harga_modal = int(parts[4])
                    else:
                        harga_modal = None
                except ValueError:
                    cetak("[!] Baris batch FIFO dilewati karena berisi nilai tidak valid: " + line.strip())
                    continue
                if id_barang <= 0 or urutan <= 0 or sisa <= 0 or (harga_modal is not None and harga_modal < 0):
                    cetak("[!] Baris batch FIFO dilewati karena nilainya tidak valid: " + line.strip())
                    continue
                if len(parts) == 6 and parts[5]:
                    kadaluarsa = parts[5]
                else:
                    kadaluarsa = None
                if kadaluarsa is not None:
                    try:
                        datetime.strptime(kadaluarsa, "%Y-%m-%d")
                    except ValueError:
                        cetak(
                            "[!] Tanggal kadaluarsa pada batch dilewati karena tidak valid: " + line.strip()
                        )
                        kadaluarsa = None
                batch_stok.append({
                    "id_barang": id_barang,
                    "urutan": urutan,
                    "tanggal": tanggal,
                    "sisa": sisa,
                    "harga_modal": harga_modal,
                    "kadaluarsa": kadaluarsa,
                })
        if laporkan_ketidaksesuaian:
            ketidaksesuaian = []
            for nama, detail in data_barang.items():
                stok_batch = jumlah_stok_batch(detail["id"])
                if stok_batch != detail["stok"]:
                    ketidaksesuaian.append(
                        "ID " + str(detail["id"]) + " (" + nama + "): stok FIFO " + str(stok_batch) + ", stok barang " + str(detail["stok"])
                    )
            if ketidaksesuaian:
                cetak("[!] Ditemukan ketidaksesuaian stok FIFO:")
                for masalah in ketidaksesuaian:
                    cetak("    - " + masalah)
                cetak("    Periksa data batch sebelum restok, mengubah stok, atau checkout.")
        return

    for detail in data_barang.values():
        stok = detail["stok"]
        if stok <= 0:
            continue
        id_barang = detail["id"]
        riwayat = data_harga.get(id_barang, [])
        urutan = 0
        ada_riwayat = False
        for item in riwayat:
            if not ada_riwayat or item["urutan"] > urutan:
                urutan = item["urutan"]
                ada_riwayat = True
        urutan = urutan + 1
        batch_stok.append({
            "id_barang": id_barang,
            "urutan": urutan,
            "tanggal": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "sisa": stok,
            "harga_modal": detail.get("hargaBeli"),
            "kadaluarsa": None,
        })
    simpan_batch_stok()


# Fitur: Jumlah stok batch
def jumlah_stok_batch(id_barang):
    total = 0
    for batch in batch_stok:
        if batch["id_barang"] == id_barang:
            total = total + batch["sisa"]
    return total


# Fitur: Rencana FIFO
def _kunci_urutan_tanggal(item):
    return (item[1]["urutan"], item[1]["tanggal"])


def rencana_fifo(id_barang, jumlah):
    sisa_diminta = jumlah
    rencana = []
    modal = 0
    modal_lengkap = True
    kandidat = []
    for index, batch in enumerate(batch_stok):
        if batch["id_barang"] == id_barang:
            kandidat.append((index, batch))
    batch_tertua = sorted(kandidat, key=_kunci_urutan_tanggal)
    for index, batch in batch_tertua:
        ambil = min(sisa_diminta, batch["sisa"])
        if ambil <= 0:
            continue
        rencana.append((index, ambil))
        if batch["harga_modal"] is None:
            modal_lengkap = False
        elif modal_lengkap:
            modal += ambil * batch["harga_modal"]
        sisa_diminta -= ambil
        if sisa_diminta == 0:
            break
    if sisa_diminta:
        return None, None
    if modal_lengkap:
        return rencana, modal
    return rencana, None


# Fitur: Terapkan rencana FIFO
def terapkan_rencana_fifo(rencana):
    for index, jumlah in rencana:
        batch_stok[index]["sisa"] -= jumlah
    sisa_batch = []
    for batch in batch_stok:
        if batch["sisa"] > 0:
            sisa_batch.append(batch)
    batch_stok[:] = sisa_batch


def terapkan_banyak_rencana_fifo(daftar_rencana):
    for rencana in daftar_rencana:
        for index, jumlah in rencana:
            batch_stok[index]["sisa"] -= jumlah
    sisa_batch = []
    for batch in batch_stok:
        if batch["sisa"] > 0:
            sisa_batch.append(batch)
    batch_stok[:] = sisa_batch


# Fitur: Tambah batch stok
def tambah_batch_stok(id_barang, jumlah, harga_modal, kadaluarsa=None):
    riwayat = data_harga.get(id_barang, [])
    urutan_riwayat = 0
    ada_riwayat = False
    for item in riwayat:
        if not ada_riwayat or item["urutan"] > urutan_riwayat:
            urutan_riwayat = item["urutan"]
            ada_riwayat = True
    urutan_batch = 0
    ada_batch = False
    for batch in batch_stok:
        if batch["id_barang"] != id_barang:
            continue
        if not ada_batch or batch["urutan"] > urutan_batch:
            urutan_batch = batch["urutan"]
            ada_batch = True
    urutan = max(urutan_riwayat, urutan_batch) + 1
    tanggal = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    if jumlah > 0:
        batch_stok.append({
            "id_barang": id_barang,
            "urutan": urutan,
            "tanggal": tanggal,
            "sisa": jumlah,
            "harga_modal": harga_modal,
            "kadaluarsa": kadaluarsa,
        })
        if harga_modal is not None:
            with open(DATA_HARGA, "a", encoding="utf-8") as file:
                file.write(str(id_barang) + "," + str(urutan) + "," + str(harga_modal) + "\n")
            data_harga.setdefault(id_barang, []).append({"urutan": urutan, "harga": harga_modal})


# Fitur: Baca tanggal kadaluarsa
def baca_tanggal_kadaluarsa(prompt="Tanggal kadaluarsa (YYYY-MM-DD, kosongkan jika tidak ada): "):
    """Baca tanggal kadaluarsa; None berarti tidak ada, ValueError jika format salah."""
    teks = input(warnai(prompt, Warna.CYAN)).strip()
    if not teks:
        return None
    return datetime.strptime(teks, "%Y-%m-%d").strftime("%Y-%m-%d")


# Fitur: Info kadaluarsa barang
def info_kadaluarsa_barang(id_barang):
    """Cari batch tersisa dengan tanggal kadaluarsa paling dekat untuk satu barang."""
    hari_ini = datetime.now().date()
    terdekat = None
    for batch in batch_stok:
        if batch["id_barang"] != id_barang or batch.get("sisa", 0) <= 0:
            continue
        kadaluarsa = batch.get("kadaluarsa")
        if not kadaluarsa:
            continue
        try:
            tanggal_kadaluarsa = datetime.strptime(kadaluarsa, "%Y-%m-%d").date()
        except ValueError:
            continue
        sisa_hari = (tanggal_kadaluarsa - hari_ini).days
        if terdekat is None or tanggal_kadaluarsa < terdekat["tanggal_kadaluarsa"]:
            terdekat = {
                "tanggal_masuk": batch["tanggal"],
                "tanggal_kadaluarsa": tanggal_kadaluarsa,
                "sisa_hari": sisa_hari,
                "urutan": batch["urutan"],
                "sisa": batch["sisa"],
            }
    return terdekat


# Fitur: Teks peringatan kadaluarsa
def teks_peringatan_kadaluarsa(info):
    """Susun teks peringatan dari hasil info_kadaluarsa_barang()."""
    masuk = info["tanggal_masuk"][:10]
    kadaluarsa = info["tanggal_kadaluarsa"].strftime("%Y-%m-%d")
    rincian = "batch " + str(info["urutan"]) + ", masuk " + masuk + ", sisa " + str(info["sisa"])
    if info["sisa_hari"] < 0:
        return "[!] KADALUARSA sejak " + kadaluarsa + " (" + rincian + ")"
    if info["sisa_hari"] == 0:
        return "[!] Kadaluarsa HARI INI (" + kadaluarsa + ", " + rincian + ")"
    if info["sisa_hari"] <= BATAS_PERINGATAN_KADALUARSA_HARI:
        return (
            "[!] Hampir kadaluarsa: " + str(info["sisa_hari"]) + " hari lagi "
            "(" + kadaluarsa + ", " + rincian + ")"
        )
    return None


# Fitur: Warna peringatan kadaluarsa
def warna_peringatan_kadaluarsa(info):
    """Warna peringatan: merah untuk lewat/hari ini, kuning untuk mendekati."""
    if info is None:
        return None
    if info["sisa_hari"] <= 0:
        return Warna.MERAH + Warna.TEBAL
    return Warna.KUNING


# Fitur: Peringatan kadaluarsa barang
def peringatan_kadaluarsa_barang(id_barang):
    """Teks peringatan kadaluarsa, atau None jika semua batch masih aman."""
    info = info_kadaluarsa_barang(id_barang)
    if info is None:
        return None
    return teks_peringatan_kadaluarsa(info)


# Fitur: Cek barcode sudah dipakai
def barcode_sudah_dipakai(barcode, kecuali_id=None):
    barcode = str(barcode or "").strip()
    if barcode in {"", "0"}:
        return False
    for detail in data_barang.values():
        barcode_detail = str(detail.get("barcode", "0") or "0").strip()
        if barcode_detail == barcode and detail["id"] != kecuali_id:
            return True
    return False


# Fitur: Daftar item datar
def _kunci_id(item):
    return item[1]["id"]


def get_flat_items():
    items = []
    for kid in sorted(kategori_by_id.keys()):
        kat_items = []
        for nama, detail in data_barang.items():
            if id_ke_kategori(detail["id"]) == kid and detail.get("status", "aktif") == "aktif":
                kat_items.append((nama, detail))
        kat_items.sort(key=_kunci_id)
        items.extend(kat_items)
    # Barang yang kategorinya tidak terdaftar tetap ditampilkan agar bisa dikelola.
    tanpa_kategori = []
    for nama, detail in data_barang.items():
        if id_ke_kategori(detail["id"]) not in kategori_by_id and detail.get("status", "aktif") == "aktif":
            tanpa_kategori.append((nama, detail))
    tanpa_kategori.sort(key=_kunci_id)
    items.extend(tanpa_kategori)
    return items


# =============================================================================
# TAHAP 5 - TABEL BARANG, PENCARIAN, RIWAYAT TRANSAKSI, RINGKASAN PENJUALAN
# Pengganti baris 1051-1427 pada "sistem gudang.py".
# =============================================================================


# Fitur: tampilkan tabel barang (grouped)
def tampilkan_tabel_grouped(items=None, judul="DAFTAR BARANG", ukuran_halaman=10):
    """Tampilkan daftar barang aktif dalam tabel berhalaman."""
    muat_data()
    if items is None:
        items = get_flat_items()
    else:
        barang_aktif = []
        for nama, detail in items:
            if detail.get("status", "aktif") == "aktif":
                barang_aktif.append((nama, detail))
        items = barang_aktif
    if not items:
        cetak("\n[!] Data barang masih kosong atau tidak ada barang aktif.")
        return
    tampilkan_halaman_items(items, judul=judul, ukuran_halaman=ukuran_halaman)


# Fitur: pencarian barang (linear search)
def cari_barang_linear(data_barang):
    """Cari barang berdasarkan ID, nama, atau ID kategori."""
    muat_data()
    if not data_barang:
        cetak("\n[!] Data barang masih kosong.")
        return
    cetak("\n==========================================================================")
    cetak("                         PENCARIAN BARANG (LINEAR SEARCH)                 ")
    cetak("==========================================================================")
    cetak("1. Cari berdasarkan ID barang")
    cetak("2. Cari berdasarkan nama barang")
    cetak("3. Cari berdasarkan ID kategori")
    cetak("0. Kembali ke Menu Utama")
    cetak("==========================================================================")
    pilih = input("Masukkan pilihan pencarian (0-3): ").strip()
    if pilih == "0":
        return
    hasil = []
    if pilih == "1":
        try:
            id_cari = int(input("Masukkan ID barang yang dicari: "))
        except ValueError:
            cetak("\n[!] ID barang harus berupa angka!")
            return
        for nama, detail in data_barang.items():
            if detail.get("status", "aktif") == "aktif" and detail["id"] == id_cari:
                hasil.append((nama, detail))
                break
    elif pilih == "2":
        kata_kunci = input("Masukkan nama barang yang dicari: ").strip().lower()
        if not kata_kunci:
            cetak("\n[!] Nama barang tidak boleh kosong!")
            return
        for nama, detail in data_barang.items():
            if detail.get("status", "aktif") == "aktif" and kata_kunci in nama.lower():
                hasil.append((nama, detail))
    elif pilih == "3":
        try:
            kid = int(input("Masukkan ID kategori yang dicari: "))
        except ValueError:
            cetak("\n[!] ID kategori harus berupa angka!")
            return
        if kid not in kategori_by_id:
            cetak("\n[!] Kategori dengan ID " + str(kid) + " tidak ditemukan.")
            return
        for nama, detail in data_barang.items():
            if detail.get("status", "aktif") == "aktif" and id_ke_kategori(detail["id"]) == kid:
                hasil.append((nama, detail))
    else:
        cetak("\n[!] Pilihan tidak valid.")
        return
    if not hasil:
        cetak("\n[!] Barang tidak ditemukan.")
        return
    cetak("\n==========================================================================")
    cetak("                             HASIL PENCARIAN                              ")
    cetak("==========================================================================")
    cetak("{:<6} {:<20} {:<30} {:<8} {:<12}".format("ID", "Kategori", "Nama Barang", "Stok", "Harga"))
    cetak("==========================================================================")
    for nama, detail in hasil:
        harga_fmt = "Rp{:,.0f}".format(detail["harga"]).replace(",", ".")
        kat_nama = get_nama_kategori(id_ke_kategori(detail["id"]))
        cetak("{:<6} {:<20} {:<30} {:<8} {:<12}".format(
            detail["id"], kat_nama, nama, detail["stok"], harga_fmt
        ))
    cetak("==========================================================================")


# Fitur: kartu transaksi
def format_kartu_transaksi(trx, nomor, total, judul):
    """Susun satu transaksi menjadi kartu teks yang rapi dan mudah dibaca."""
    garis = "=" * 74
    tipis = "-" * 74
    baris = [
        garis,
        " " + str(judul) + "  (" + str(nomor) + "/" + str(total) + ")",
        garis,
        " ID Transaksi : " + str(trx["id"] or "-"),
        " Tanggal      : " + "{:%Y-%m-%d %H:%M}".format(trx["waktu"]),
        " Kasir        : " + str(trx["kasir"] or "-"),
        " Metode       : " + str(trx["metode"] or "-"),
    ]
    if trx.get("bank"):
        baris.append(" Bank Debit   : " + str(trx["bank"]))
    if trx.get("kartu"):
        baris.append(" Kartu Debit  : " + str(trx["kartu"]))
    baris.extend([
        tipis,
        " {:<5} {:<34} {:>4} {:>10} {:>12}".format("ID", "Nama Barang", "Qty", "Harga", "Subtotal"),
        tipis,
    ])
    if trx["items"]:
        for item in trx["items"]:
            if item["id"] is not None:
                id_tampil = "[" + str(item["id"]) + "]"
            else:
                id_tampil = "[-]"
            if item["qty"]:
                harga = item["subtotal"] // item["qty"]
            else:
                harga = 0
            baris.append(
                " {:<5} {:<34} {:>4} ".format(id_tampil, item["nama"][:34], item["qty"])
                + "{:>10} {:>12}".format(format_rupiah(harga), format_rupiah(item["subtotal"]))
            )
    else:
        baris.append(" (rincian item tidak tersedia pada data lama)")
    baris.append(tipis)
    baris.append(" Total        : " + str(format_rupiah(trx["total"])))
    if trx.get("dibayar") is not None:
        baris.append(" Dibayar      : " + str(format_rupiah(trx["dibayar"])))
    if trx.get("kembalian") is not None:
        baris.append(" Kembalian    : " + str(format_rupiah(trx["kembalian"])))
    baris.append(" Modal FIFO   : " + str(format_rupiah(trx.get("modal"))))
    baris.append(" Laba         : " + str(format_rupiah(trx.get("laba"))))
    baris.append(garis)
    return "\n".join(baris)


# Fitur: daftar transaksi berhalaman
def tampilkan_daftar_transaksi(daftar, judul):
    """Tampilkan transaksi satu per halaman dengan tombol navigasi."""
    total = len(daftar)
    total_nilai = 0
    for trx in daftar:
        total_nilai += trx["total"]
    halaman = 0

    while True:
        bersihkan_layar()
        cetak("\n" + format_kartu_transaksi(daftar[halaman], halaman + 1, total, judul))
        cetak(" Total " + str(total) + " transaksi: " + str(format_rupiah(total_nilai)))
        if total == 1:
            break
        tombol = baca_tombol_navigasi("[n] Berikutnya  |  [p] Sebelumnya  |  [s/0/Enter] Selesai: ")
        if tombol == "n":
            halaman = (halaman + 1) % total
        elif tombol == "p":
            halaman = (halaman - 1) % total
        elif tombol in ("s", "0", "\r", "\n", ""):
            break


# Fitur: riwayat transaksi
def riwayat_transaksi():
    """Tampilkan riwayat transaksi berdasarkan filter tanggal."""
    bersihkan_layar()
    semua_transaksi = baca_transaksi_untuk_ekspor()
    if not semua_transaksi:
        cetak("\n[!] Belum ada riwayat transaksi.")
        tekan_enter_kembali("\nTekan Enter untuk kembali...")
        return

    while True:
        bersihkan_layar()
        cetak("\n==========================================================================")
        cetak("                         FILTER RIWAYAT TRANSAKSI                         ")
        cetak("==========================================================================")
        cetak("1. Tampilkan berdasarkan rentang tanggal")
        cetak("0. Kembali ke Menu Utama")
        cetak("==========================================================================")
        pilihan = input("Pilih filter (0-1): ").strip()

        if pilihan == "0":
            return
        if pilihan == "1":
            try:
                mulai = datetime.strptime(input("Tanggal mulai (YYYY-MM-DD): ").strip(), "%Y-%m-%d").date()
                selesai = datetime.strptime(input("Tanggal selesai (YYYY-MM-DD): ").strip(), "%Y-%m-%d").date()
            except ValueError:
                cetak("\n[!] Format tanggal tidak valid. Gunakan YYYY-MM-DD.")
                tekan_enter_kembali("\nTekan Enter untuk kembali...")
                continue
            if mulai > selesai:
                cetak("\n[!] Tanggal mulai tidak boleh setelah tanggal selesai.")
                tekan_enter_kembali("\nTekan Enter untuk kembali...")
                continue
            hasil = []
            for trx in semua_transaksi:
                if mulai <= trx["waktu"].date() <= selesai:
                    hasil.append(trx)
            label = "{:%Y-%m-%d} s/d {:%Y-%m-%d}".format(mulai, selesai)
        else:
            cetak("\n[!] Pilihan tidak valid.")
            tekan_enter_kembali("\nTekan Enter untuk kembali...")
            continue

        if not hasil:
            bersihkan_layar()
            cetak("\n[!] Tidak ada transaksi pada periode " + str(label) + ".")
            tekan_enter_kembali("\nTekan Enter untuk kembali...")
            continue

        tampilkan_daftar_transaksi(hasil, "RIWAYAT TRANSAKSI " + str(label))
        tekan_enter_kembali("\nTekan Enter untuk kembali...")


# Fitur: kunci urutan qty (pengganti lambda)
def kunci_urut_qty(pasangan):
    return pasangan[1]["qty"]


# Fitur: ringkasan penjualan
def summary_penjualan():
    """Tampilkan ringkasan penjualan dan item terjual."""
    bersihkan_layar()
    if not os.path.exists(RIWAYAT_TRANSAKSI_FILE) or os.path.getsize(RIWAYAT_TRANSAKSI_FILE) == 0:
        cetak("\n[!] Belum ada riwayat transaksi.")
        tekan_enter_kembali("\nTekan Enter untuk kembali...")
        return

    with open(RIWAYAT_TRANSAKSI_FILE, "r", encoding="utf-8") as file:
        isi = file.read()

    transaksi = re.split(r"=== TRANSAKSI(?: BARU)? ===", isi)
    semua_transaksi = []

    for data in transaksi:
        if not data.strip():
            continue
        tanggal_match = re.search(r"Tanggal\s*:\s*(\d{4}-\d{2}-\d{2})", data)
        total_match = re.search(r"TOTAL\s*:\s*Rp([\d.]+)", data)
        laba_match = re.search(r"^Laba\s*:\s*Rp(-?[\d.]+)\s*$", data, re.MULTILINE)
        if tanggal_match and total_match:
            try:
                dt_obj = datetime.strptime(tanggal_match.group(1), "%Y-%m-%d")
                total = int(total_match.group(1).replace(".", ""))
            except ValueError:
                continue

            items_terjual = []
            baris_data = data.split("\n")
            for baris in baris_data:
                item_match = re.search(r"-\s*\[(\d+)\]\s*(.*?)\s*x(\d+)\s*=\s*Rp([\d.]+)", baris)
                if item_match:
                    id_brg = int(item_match.group(1))
                    nama_brg = item_match.group(2).strip()
                    qty = int(item_match.group(3))
                    subtotal = int(item_match.group(4).replace(".", ""))
                    items_terjual.append({
                        "id": id_brg,
                        "nama": nama_brg,
                        "qty": qty,
                        "subtotal": subtotal
                    })
                    continue
                # Format lama belum memakai ID barang: "- Nama xQty = Rp..."
                if baris.strip().startswith("- ID "):
                    continue
                item_lama = re.match(r"^-\s*(.+?)\s*x(\d+)\s*=\s*Rp([\d.]+)\s*$", baris.strip())
                if item_lama:
                    items_terjual.append({
                        "id": None,
                        "nama": item_lama.group(1).strip(),
                        "qty": int(item_lama.group(2)),
                        "subtotal": int(item_lama.group(3).replace(".", ""))
                    })

            if laba_match:
                laba_nilai = int(laba_match.group(1).replace(".", ""))
            else:
                laba_nilai = None
            semua_transaksi.append({
                "tanggal": dt_obj,
                "total": total,
                "laba": laba_nilai,
                "items": items_terjual
            })

    if not semua_transaksi:
        cetak("\n[!] Tidak ada data transaksi yang dapat dibaca.")
        tekan_enter_kembali("\nTekan Enter untuk kembali...")
        return

    while True:
        bersihkan_layar()
        cetak("\n==========================================================================")
        cetak("                         SUMMARY PENJUALAN & ITEM TERJUAL                 ")
        cetak("==========================================================================")
        cetak("1. Lihat Summary Berdasarkan Rentang Tanggal")
        cetak("0. Kembali ke Menu Utama")
        cetak("==========================================================================")
        pilihan = input("Masukkan pilihan (0-1): ").strip()

        if pilihan == "0":
            return

        start_date = None
        end_date = datetime.now()

        if pilihan == "1":
            cetak("\nFormat tanggal: YYYY-MM-DD (Contoh: 2026-01-01)")
            tgl_mulai_str = input("Masukkan Tanggal Mulai: ").strip()
            tgl_selesai_str = input("Masukkan Tanggal Selesai: ").strip()
            try:
                start_date = datetime.strptime(tgl_mulai_str, "%Y-%m-%d")
                end_date = datetime.strptime(tgl_selesai_str, "%Y-%m-%d")
            except ValueError:
                cetak("\n[!] Format tanggal salah! Gunakan format YYYY-MM-DD.")
                tekan_enter_kembali("\nTekan Enter untuk kembali...")
                continue
        else:
            cetak("\n[!] Pilihan tidak valid.")
            tekan_enter_kembali("\nTekan Enter untuk kembali...")
            continue

        if start_date > end_date:
            cetak("\n[!] Tanggal mulai tidak boleh lebih besar dari tanggal selesai.")
            tekan_enter_kembali("\nTekan Enter untuk kembali...")
            continue

        rekap_harian = {}
        akumulasi_barang = {}
        grand_total = 0
        total_trx_count = 0
        laba_total = 0
        laba_count = 0

        for trx in semua_transaksi:
            dt_obj = trx["tanggal"]
            if start_date.date() <= dt_obj.date() <= end_date.date():
                tgl_key = dt_obj.strftime("%Y-%m-%d")

                if tgl_key not in rekap_harian:
                    rekap_harian[tgl_key] = {"total": 0, "count": 0, "laba": 0, "transaksi_bermodal": 0}
                rekap_harian[tgl_key]["total"] += trx["total"]
                rekap_harian[tgl_key]["count"] += 1
                if trx["laba"] is not None:
                    rekap_harian[tgl_key]["laba"] += trx["laba"]
                    rekap_harian[tgl_key]["transaksi_bermodal"] += 1
                    laba_total += trx["laba"]
                    laba_count += 1

                grand_total += trx["total"]
                total_trx_count += 1

                for item in trx["items"]:
                    nama = item["nama"]
                    if nama not in akumulasi_barang:
                        akumulasi_barang[nama] = {"id": item["id"], "qty": 0, "subtotal": 0}
                    akumulasi_barang[nama]["qty"] += item["qty"]
                    akumulasi_barang[nama]["subtotal"] += item["subtotal"]

        bersihkan_layar()
        cetak("\n==========================================================================")
        cetak("       LAPORAN PENJUALAN: " + start_date.strftime("%Y-%m-%d") + " s/d " + end_date.strftime("%Y-%m-%d"))
        cetak("==========================================================================")
        cetak(" {:<12} {:>4} {:>18} {:>18}".format("Tanggal", "Trx", "Penjualan", "Laba FIFO"))
        cetak("--------------------------------------------------------------------------")

        if not rekap_harian:
            cetak("                Tidak ada transaksi pada rentang tanggal ini.             ")
        else:
            for tgl in sorted(rekap_harian.keys()):
                t_val = rekap_harian[tgl]["total"]
                c_val = rekap_harian[tgl]["count"]
                t_fmt = format_rupiah(t_val)
                laba_harian = rekap_harian[tgl]["laba"]
                transaksi_bermodal = rekap_harian[tgl]["transaksi_bermodal"]
                if transaksi_bermodal:
                    laba_fmt_harian = format_rupiah(laba_harian)
                else:
                    laba_fmt_harian = "Belum lengkap"
                if 0 < transaksi_bermodal < c_val:
                    laba_fmt_harian += "*"
                cetak(" {:<12} {:>4} {:>18} {:>18}".format(tgl, c_val, t_fmt, laba_fmt_harian))

            cetak("--------------------------------------------------------------------------")
            cetak("\n RINCIAN BARANG YANG TERJUAL")
            cetak("--------------------------------------------------------------------------")
            cetak(" {:<5} {:<34} {:>8} {:>14}".format("ID", "Nama Barang", "Terjual", "Pendapatan"))
            cetak("--------------------------------------------------------------------------")

            sorted_items = sorted(akumulasi_barang.items(), key=kunci_urut_qty, reverse=True)
            for nama, detail in sorted_items:
                if detail["id"] is not None:
                    id_tampil = "[" + str(detail["id"]) + "]"
                else:
                    id_tampil = "[-]"
                cetak(
                    " {:<5} {:<34} {:>8} ".format(id_tampil, nama[:34], detail["qty"])
                    + "{:>14}".format(format_rupiah(detail["subtotal"]))
                )

        cetak("--------------------------------------------------------------------------")
        cetak(" TOTAL KESELURUHAN (" + str(total_trx_count) + " transaksi): "
              + "{:>24}".format(format_rupiah(grand_total)))
        cetak(" TOTAL LABA FIFO (" + str(laba_count) + "/" + str(total_trx_count)
              + " transaksi bermodal lengkap): " + str(format_rupiah(laba_total)))
        cetak(" * Laba harian belum mencakup transaksi yang belum memiliki catatan modal FIFO.")
        cetak("==========================================================================")
        tekan_enter_kembali("\nTekan Enter untuk kembali...")


# =============================================================================
# TAHAP 6 - TAMBAH BARANG, RESTOK, UBAH STOK, ALUR STOK (UI)
# Pengganti baris 1428-1995 pada "sistem gudang.py".
# =============================================================================


# Fitur: Tambah Barang
def tambah_barang():
    muat_data()
    nama_barang = input("Masukkan nama barang: ").strip()
    if not nama_barang or "," in nama_barang:
        cetak("\n[!] Nama barang wajib diisi dan tidak boleh mengandung koma!")
        return
    nama_ada = None
    for nama in data_barang:
        if nama.casefold() == nama_barang.casefold():
            nama_ada = nama
            break
    if nama_ada is not None:
        status = data_barang[nama_ada].get("status", "aktif")
        if status == "aktif":
            cetak("\n[!] Barang '" + str(nama_ada) + "' sudah ada. Gunakan menu Restok untuk menambah stok.")
        else:
            cetak("\n[!] Barang '" + str(nama_ada) + "' sudah ada namun berstatus terhapus. Silakan cek Recycle Bin untuk restore atau hapus permanen.")
        return
    if not kategori_by_id:
        cetak("\n[!] Belum ada kategori. Silakan tambah kategori baru.")
        kat_baru = input("Masukkan nama kategori baru: ").strip()
        if not kat_baru or "," in kat_baru:
            cetak("\n[!] Nama kategori wajib diisi dan tidak boleh mengandung koma!")
            return
        id_kat = tambah_kategori(kat_baru)
    else:
        cetak("\nPilih Kategori:")
        daftar_id_kat = sorted(kategori_by_id.keys())
        for kid in daftar_id_kat:
            cetak(str(kid) + ". " + str(kategori_by_id[kid]) + " (Range ID: " + str(kid * 100 + 1) + "-" + str(kid * 100 + 99) + ")")
        cetak("0. Tambah Kategori Baru")
        pilih_kat = input("Masukkan pilihan kategori: ").strip()
        if pilih_kat == "0":
            kat_baru = input("Masukkan nama kategori baru: ").strip()
            if not kat_baru or "," in kat_baru:
                cetak("\n[!] Nama kategori wajib diisi dan tidak boleh mengandung koma!")
                return
            if kat_baru.lower() in kategori_by_name:
                cetak("\n[!] Kategori '" + str(kat_baru) + "' sudah ada dengan ID " + str(kategori_by_name[kat_baru.lower()]) + ".")
                return
            id_kat = tambah_kategori(kat_baru)
        else:
            try:
                id_kat = int(pilih_kat)
                if id_kat not in kategori_by_id:
                    cetak("\n[!] Pilihan kategori tidak valid.")
                    return
            except ValueError:
                cetak("\n[!] Masukkan angka yang valid.")
                return
    try:
        jumlah_barang = int(input("Masukkan jumlah barang: "))
        harga_barang = int(input("Masukkan harga barang: "))
        batas_restock = int(input("Masukkan batas minimum stok untuk peringatan restock: "))
    except ValueError:
        cetak("\n[!] Error: Jumlah, harga, dan batas restock harus berupa angka!")
        return
    if jumlah_barang < 0 or harga_barang < 0:
        cetak("\n[!] Stok dan harga tidak boleh negatif!")
        return
    if batas_restock < 0:
        cetak("\n[!] Batas restock tidak boleh negatif!")
        return
    harga_beli_input = input("Masukkan harga beli/modal per unit, angka tanpa titik (kosongkan jika stok 0): ").strip()
    try:
        if harga_beli_input:
            harga_beli = int(harga_beli_input)
        else:
            harga_beli = None
    except ValueError:
        cetak("\n[!] Harga beli harus berupa angka tanpa pemisah ribuan.")
        return
    if harga_beli is not None and harga_beli < 0:
        cetak("\n[!] Harga beli tidak boleh negatif.")
        return
    if jumlah_barang > 0 and harga_beli is None:
        cetak("\n[!] Harga beli wajib diisi jika stok awal lebih dari 0.")
        return
    try:
        kadaluarsa = baca_tanggal_kadaluarsa(
            "Tanggal kadaluarsa stok awal (YYYY-MM-DD, kosongkan jika tidak ada): "
        )
    except ValueError:
        cetak("\n[!] Format tanggal kadaluarsa tidak valid. Gunakan YYYY-MM-DD.")
        return
    cetak("\nPengaturan barcode barang:")
    cetak("1. Pakai barcode")
    cetak("2. Tanpa barcode")
    pilihan_barcode = input("Pilih (1-2): ").strip()
    if pilihan_barcode == "1":
        barcode = input("Masukkan barcode produk: ").strip()
        if not barcode or barcode == "0":
            cetak("\n[!] Barcode wajib diisi dan tidak boleh 0. Pilih opsi tanpa barcode jika tidak menggunakannya.")
            return
        if barcode_sudah_dipakai(barcode):
            cetak("\n[!] Barcode tersebut sudah digunakan oleh barang lain!")
            return
    elif pilihan_barcode == "2":
        barcode = "0"
    else:
        cetak("\n[!] Pilihan barcode tidak valid. Pilih 1 atau 2.")
        return
    id_barang = generate_id(id_kat)
    if id_barang is None:
        cetak("\n[!] Range ID kategori " + str(kategori_by_id[id_kat]) + " sudah penuh (maks 99 barang per kategori).")
        return
    cetak("\nRingkasan barang baru:")
    cetak("  Nama      : " + str(nama_barang))
    cetak("  ID        : " + str(id_barang))
    cetak("  Kategori  : " + str(kategori_by_id[id_kat]))
    cetak("  Stok awal : " + str(jumlah_barang))
    cetak("  Harga jual: " + str(format_rupiah(harga_barang)))
    cetak("  Harga beli: " + str(format_rupiah(harga_beli)))
    cetak("  Kadaluarsa: " + str(teks_kadaluarsa(kadaluarsa)))
    cetak("  Barcode   : " + str(barcode))
    if not konfirmasi_aksi("Simpan barang baru ini?"):
        return
    data_barang[nama_barang] = {
        "id": id_barang,
        "stok": jumlah_barang,
        "harga": harga_barang,
        "status": "aktif",
        "batas_restock": batas_restock,
        "hargaBeli": harga_beli,
        "barcode": barcode,
    }
    tambah_batch_stok(id_barang, jumlah_barang, harga_beli, kadaluarsa)
    simpan_batch_stok()
    simpan_data()
    catat_alur_stok(
        id_barang, "MASUK", jumlah_barang, 0, jumlah_barang,
        "Barang Baru", str(nama_barang) + " ditambahkan",
    )
    if harga_beli is not None:
        modal_fmt = "Rp{:,.0f}".format(harga_beli).replace(",", ".")
    else:
        modal_fmt = "belum ditetapkan"
    teks_riwayat = "Barang Baru: " + str(nama_barang) + " | ID: " + str(id_barang) + " | Kategori: " + str(kategori_by_id[id_kat]) + " (ID: " + str(id_kat) + ") | " + "Jumlah: " + str(jumlah_barang) + " | Harga jual: Rp{:,.0f}".format(harga_barang) + " | Harga beli/unit: " + str(modal_fmt)
    catat_riwayat_gudang(
        "TAMBAH",
        teks_riwayat.replace(",", "."),
    )
    cetak("\n[V] Barang '" + str(nama_barang) + "' berhasil ditambahkan dengan ID " + str(id_barang) + "!")


# Fitur: Restok Barang
def restok_barang():
    muat_data()
    if not data_barang:
        cetak("\n[!] Data barang masih kosong. Silakan tambah barang baru.")
        tambah_barang()
        return
    active_items = []
    for nama, detail in data_barang.items():
        if detail.get("status", "aktif") == "aktif":
            active_items.append((nama, detail))
    if not active_items:
        cetak("\n[!] Tidak ada barang aktif. Silakan tambah barang baru.")
        tambah_barang()
        return

    nama_target = None
    while True:
        bersihkan_layar()
        tampilkan_tabel_grouped(judul="PILIH BARANG UNTUK RESTOK")
        cetak("0. Tambah Barang Baru | b. Batal")
        id_raw = input("\nMasukkan ID barang yang ingin di-restock (0 untuk tambah baru, b untuk batal): ").strip()
        if id_raw.lower() == "b":
            return
        if id_raw == "0":
            tambah_barang()
            return
        try:
            id_input = int(id_raw)
        except ValueError:
            cetak("\n[!] Error: Masukkan angka yang valid!")
            tekan_enter_kembali("\nTekan Enter untuk coba lagi...")
            continue

        for nama, detail in data_barang.items():
            if detail.get("status", "aktif") == "aktif" and detail["id"] == id_input:
                nama_target = nama
                break

        if nama_target is not None:
            break

        cetak("\n[!] ID barang tidak ditemukan atau barang sudah terhapus.")
        tekan_enter_kembali("\nTekan Enter untuk coba lagi...")

    detail = data_barang[nama_target]
    if jumlah_stok_batch(detail["id"]) != detail["stok"]:
        cetak("\n[!] Stok batch FIFO berbeda dari stok barang; restok dibatalkan.")
        return
    try:
        jumlah_restock = int(input("Masukkan jumlah stok tambahan untuk '" + str(nama_target) + "': "))
        if jumlah_restock <= 0:
            cetak("\n[!] Jumlah restock harus lebih dari 0.")
            return
        harga_modal = int(input("Masukkan harga beli/modal per unit untuk restok ini (angka tanpa titik): ").strip())
        if harga_modal < 0:
            cetak("\n[!] Harga beli tidak boleh negatif.")
            return
        try:
            kadaluarsa = baca_tanggal_kadaluarsa(
                "Tanggal kadaluarsa restok ini (YYYY-MM-DD, kosongkan jika tidak ada): "
            )
        except ValueError:
            cetak("\n[!] Format tanggal kadaluarsa tidak valid. Gunakan YYYY-MM-DD.")
            return
        cetak("\nRingkasan restok:")
        cetak("  Barang    : " + str(nama_target) + " (ID: " + str(detail['id']) + ")")
        cetak("  Stok      : " + str(detail['stok']) + " -> " + str(detail['stok'] + jumlah_restock))
        cetak("  Tambahan  : +" + str(jumlah_restock))
        cetak("  Modal/unit: " + str(format_rupiah(harga_modal)))
        cetak("  Kadaluarsa: " + str(teks_kadaluarsa(kadaluarsa)))
        if not konfirmasi_aksi("Simpan restok ini?"):
            return
        buat_backup(alasan="sebelum restok", tampilkan=False)
        stok_sebelum = detail["stok"]
        tambah_batch_stok(detail["id"], jumlah_restock, harga_modal, kadaluarsa)
        detail["hargaBeli"] = harga_modal
        detail["stok"] = jumlah_stok_batch(detail["id"])
        simpan_batch_stok()
        simpan_data()
        catat_alur_stok(
            detail["id"], "MASUK", jumlah_restock, stok_sebelum, detail["stok"],
            "Restok", "Modal Rp{:,.0f}/unit".format(harga_modal).replace(",", "."),
        )
        catat_riwayat_gudang(
            "RESTOK",
            (str(nama_target) + " +" + str(jumlah_restock) + " @ Rp{:,.0f}".format(harga_modal) + " (Total Stok: " + str(detail['stok']) + ")").replace(",", "."),
        )
        cetak("\n[V] Restock berhasil! Stok " + str(nama_target) + " sekarang: " + str(data_barang[nama_target]['stok']))
    except ValueError:
        cetak("\n[!] Error: Masukkan angka yang valid!")


# Fitur: Pilih Barang Aktif
def pilih_barang_aktif(judul, aksi="dipilih"):
    """Minta ID barang aktif; kembalikan (nama, detail) atau None jika batal."""
    muat_data()
    while True:
        bersihkan_layar()
        tampilkan_tabel_grouped(judul=judul)
        cetak("0. Batal")
        id_raw = input("\nMasukkan ID barang yang ingin " + str(aksi) + ": ").strip()
        if id_raw == "0":
            return None
        try:
            id_input = int(id_raw)
        except ValueError:
            cetak("\n[!] Error: Masukkan angka yang valid!")
            tekan_enter_kembali("\nTekan Enter untuk coba lagi...")
            continue
        for nama, detail in data_barang.items():
            if detail.get("status", "aktif") == "aktif" and detail["id"] == id_input:
                return nama, detail
        cetak("\n[!] ID barang tidak ditemukan atau barang sudah terhapus.")
        tekan_enter_kembali("\nTekan Enter untuk coba lagi...")


# Fitur: Tambah Stok Barang
def tambah_stok_barang():
    muat_data()
    target = pilih_barang_aktif("PILIH BARANG UNTUK TAMBAH STOK", "ditambah stoknya")
    if target is None:
        return
    nama, detail = target
    if jumlah_stok_batch(detail["id"]) != detail["stok"]:
        cetak("\n[!] Stok batch FIFO berbeda dari stok barang; tambah stok dibatalkan.")
        return

    cetak("\nStok '" + str(nama) + "' saat ini: " + str(detail['stok']))
    try:
        jumlah = int(input("Masukkan jumlah stok yang ditambahkan: "))
    except ValueError:
        cetak("\n[!] Jumlah harus berupa angka.")
        return
    if jumlah <= 0:
        cetak("\n[!] Jumlah tambahan harus lebih dari 0.")
        return

    cetak("\nAlasan penambahan stok:")
    cetak("1. Pembelian / Restok")
    cetak("2. Retur dari pembeli")
    cetak("3. Koreksi stok (hasil hitung ulang)")
    cetak("4. Lainnya (isi sendiri)")
    pilih = input("Pilih alasan (1-4): ").strip()
    alasan = {"1": "Restok", "2": "Retur", "3": "Koreksi"}.get(pilih)
    if pilih == "4":
        alasan = input("Masukkan alasan penambahan stok: ").strip()
        if not alasan:
            cetak("\n[!] Alasan wajib diisi.")
            return
    elif alasan is None:
        cetak("\n[!] Pilihan alasan tidak valid.")
        return

    keterangan = input("Keterangan tambahan (opsional): ").strip()
    modal_input = input("Harga beli/modal per unit (kosongkan jika tidak diketahui): ").strip()
    try:
        if modal_input:
            modal = int(modal_input)
        else:
            modal = None
    except ValueError:
        cetak("\n[!] Modal harus berupa angka tanpa pemisah ribuan.")
        return
    if modal is not None and modal < 0:
        cetak("\n[!] Modal tidak boleh negatif.")
        return
    try:
        kadaluarsa = baca_tanggal_kadaluarsa(
            "Tanggal kadaluarsa stok tambahan (YYYY-MM-DD, kosongkan jika tidak ada): "
        )
    except ValueError:
        cetak("\n[!] Format tanggal kadaluarsa tidak valid. Gunakan YYYY-MM-DD.")
        return

    cetak("\nRingkasan tambah stok:")
    cetak("  Barang     : " + str(nama) + " (ID: " + str(detail['id']) + ")")
    cetak("  Stok       : " + str(detail['stok']) + " -> " + str(detail['stok'] + jumlah))
    cetak("  Tambahan   : +" + str(jumlah))
    cetak("  Alasan     : " + str(alasan))
    if keterangan:
        cetak("  Keterangan : " + str(keterangan))
    else:
        cetak("  Keterangan : -")
    cetak("  Modal/unit : " + str(format_rupiah(modal)))
    cetak("  Kadaluarsa : " + str(teks_kadaluarsa(kadaluarsa)))
    if not konfirmasi_aksi("Simpan penambahan stok ini?"):
        return

    buat_backup(alasan="sebelum tambah stok", tampilkan=False)
    stok_sebelum = detail["stok"]
    tambah_batch_stok(detail["id"], jumlah, modal, kadaluarsa)
    if modal is not None:
        detail["hargaBeli"] = modal
    detail["stok"] = jumlah_stok_batch(detail["id"])
    simpan_batch_stok()
    simpan_data()
    catat_alur_stok(detail["id"], "MASUK", jumlah, stok_sebelum, detail["stok"], alasan, keterangan)
    catat_riwayat_gudang(
        "TAMBAH STOK",
        str(nama) + " +" + str(jumlah) + " (" + str(alasan) + ") | Stok: " + str(stok_sebelum) + " -> " + str(detail['stok']),
    )
    cetak("\n[V] Stok '" + str(nama) + "' bertambah. Stok sekarang: " + str(detail['stok']))


# Fitur: Kurangi Stok Barang
def kurangi_stok_barang():
    muat_data()
    target = pilih_barang_aktif("PILIH BARANG UNTUK KURANGI STOK", "dikurangi stoknya")
    if target is None:
        return
    nama, detail = target
    if detail["stok"] <= 0:
        cetak("\n[!] Stok '" + str(nama) + "' sudah 0, tidak bisa dikurangi.")
        return
    if jumlah_stok_batch(detail["id"]) != detail["stok"]:
        cetak("\n[!] Stok batch FIFO berbeda dari stok barang; pengurangan dibatalkan.")
        return

    cetak("\nStok '" + str(nama) + "' saat ini: " + str(detail['stok']))
    try:
        jumlah = int(input("Masukkan jumlah stok yang dikurangi: "))
    except ValueError:
        cetak("\n[!] Jumlah harus berupa angka.")
        return
    if jumlah <= 0:
        cetak("\n[!] Jumlah pengurangan harus lebih dari 0.")
        return
    if jumlah > detail["stok"]:
        cetak("\n[!] Jumlah pengurangan melebihi stok tersedia (" + str(detail['stok']) + ").")
        return

    cetak("\nAlasan pengurangan stok:")
    cetak("1. Kadaluarsa")
    cetak("2. Hilang")
    cetak("3. Rusak")
    cetak("4. Lainnya (isi sendiri)")
    pilih = input("Pilih alasan (1-4): ").strip()
    alasan = {"1": "Kadaluarsa", "2": "Hilang", "3": "Rusak"}.get(pilih)
    if pilih == "4":
        alasan = input("Masukkan alasan pengurangan stok: ").strip()
        if not alasan:
            cetak("\n[!] Alasan wajib diisi.")
            return
    elif alasan is None:
        cetak("\n[!] Pilihan alasan tidak valid.")
        return

    keterangan = input("Keterangan tambahan (opsional): ").strip()
    rencana, _ = rencana_fifo(detail["id"], jumlah)
    if rencana is None:
        cetak("\n[!] Batch FIFO tidak cukup untuk pengurangan ini. Periksa data batch terlebih dahulu.")
        return

    cetak("\nRingkasan kurangi stok:")
    cetak("  Barang     : " + str(nama) + " (ID: " + str(detail['id']) + ")")
    cetak("  Stok       : " + str(detail['stok']) + " -> " + str(detail['stok'] - jumlah))
    cetak("  Pengurangan: -" + str(jumlah))
    cetak("  Alasan     : " + str(alasan))
    if keterangan:
        cetak("  Keterangan : " + str(keterangan))
    else:
        cetak("  Keterangan : -")
    if not konfirmasi_aksi("Simpan pengurangan stok ini?"):
        return

    buat_backup(alasan="sebelum kurangi stok", tampilkan=False)
    stok_sebelum = detail["stok"]
    terapkan_rencana_fifo(rencana)
    detail["stok"] = jumlah_stok_batch(detail["id"])
    simpan_batch_stok()
    simpan_data()
    catat_alur_stok(detail["id"], "KELUAR", jumlah, stok_sebelum, detail["stok"], alasan, keterangan)
    catat_riwayat_gudang(
        "KURANGI STOK",
        str(nama) + " -" + str(jumlah) + " (" + str(alasan) + ") | Stok: " + str(stok_sebelum) + " -> " + str(detail['stok']),
    )
    cetak("\n[V] Stok '" + str(nama) + "' berkurang. Stok sekarang: " + str(detail['stok']))


# Fitur: Menu Ubah Stok
def menu_ubah_stok():
    while True:
        bersihkan_layar()
        cetak("\n==========================================================================")
        cetak("                        UBAH STOK BARANG                                  ")
        cetak("==========================================================================")
        cetak("1. Tambah Stok")
        cetak("2. Kurangi Stok")
        cetak("0. Kembali")
        cetak("==========================================================================")
        pilihan = input("Masukkan pilihan (0-2): ").strip()
        if pilihan == "0":
            return
        if pilihan == "1":
            jalankan_fitur(tambah_stok_barang)
        elif pilihan == "2":
            jalankan_fitur(kurangi_stok_barang)
        else:
            cetak("\n[!] Pilihan tidak valid.")
            tekan_enter_kembali("\nTekan Enter untuk kembali...")


# Fitur: Nama Barang dari ID
def nama_barang_dari_id(id_barang):
    for nama, detail in data_barang.items():
        if detail["id"] == id_barang:
            return nama
    return "(barang tidak aktif)"


# Fitur: Tampilkan Alur Stok
def tampilkan_alur_stok(daftar, judul="ALUR STOK BARANG", ukuran_halaman=15):
    if not daftar:
        cetak("\n[!] Tidak ada catatan alur stok untuk ditampilkan.")
        return
    total_item = len(daftar)
    total_halaman = max(1, (total_item + ukuran_halaman - 1) // ukuran_halaman)
    halaman = 0

    while True:
        awal = halaman * ukuran_halaman
        potongan = daftar[awal:awal + ukuran_halaman]
        bersihkan_layar()
        cetak("\n==========================================================================")
        cetak(" " + str(judul) + " (Halaman " + str(halaman + 1) + "/" + str(total_halaman) + " | Total: " + str(total_item) + " catatan)")
        cetak("==========================================================================")
        cetak(" " + "{:<19}".format("Tanggal") + " " + "{:>4}".format("ID") + " " + "{:<24}".format("Nama Barang") + " " + "{:<12}".format("Jenis") + " " + "{:>4}".format("Jml") + " " + "{:>9}".format("Stok") + " " + "{:<14}".format("Alasan") + " Keterangan")
        cetak("--------------------------------------------------------------------------")
        for baris in potongan:
            nama = nama_barang_dari_id(baris["id"])[:24]
            stok_fmt = str(baris['sebelum']) + "->" + str(baris['sesudah'])
            cetak(
                " " + "{:<19}".format(baris['tanggal']) + " " + "{:>4}".format(baris['id']) + " " + "{:<24}".format(nama) + " " + "{:<12}".format(baris['jenis'][:12]) + " "
                + "{:>4}".format(baris['jumlah']) + " " + "{:>9}".format(stok_fmt) + " " + "{:<14}".format(baris['alasan'][:14]) + " " + str(baris['keterangan'])
            )
        cetak("--------------------------------------------------------------------------")

        if total_halaman == 1:
            break
        tombol = baca_tombol_navigasi("[n] Halaman Berikutnya  |  [p] Halaman Sebelumnya  |  [s/0/Enter] Lanjut: ")
        if tombol == "n":
            halaman = (halaman + 1) % total_halaman
        elif tombol == "p":
            halaman = (halaman - 1) % total_halaman
        elif tombol in ("s", "0", "\r", "\n", ""):
            break


# Fitur: Kunci Urut Alur Stok
def kunci_tanggal_alur(baris):
    return baris["tanggal"]


# Fitur: Kunci Urut Item Barang
def kunci_id_item(item):
    return item[1]["id"]


# Fitur: Menu Alur Stok
def menu_alur_stok():
    muat_data()
    siapkan_alur_stok_awal()
    while True:
        bersihkan_layar()
        cetak("\n==========================================================================")
        cetak("                   ALUR STOK BARANG (RIWAYAT PERGERAKAN)                  ")
        cetak("==========================================================================")
        cetak("1. Tampilkan semua alur stok")
        cetak("2. Tampilkan alur stok per barang")
        cetak("3. Tampilkan alur stok pada rentang tanggal")
        cetak("4. Cek stok satu barang pada tanggal tertentu")
        cetak("5. Cek stok semua barang pada tanggal tertentu")
        cetak("0. Kembali")
        cetak("==========================================================================")
        pilihan = input("Masukkan pilihan (0-5): ").strip()

        if pilihan == "0":
            return
        semua = muat_alur_stok()
        semua.sort(key=kunci_tanggal_alur)

        if pilihan == "1":
            tampilkan_alur_stok(semua, "SEMUA ALUR STOK")
            tekan_enter_kembali("\nTekan Enter untuk kembali...")
        elif pilihan == "2":
            target = pilih_barang_aktif("PILIH BARANG UNTUK MELIHAT ALUR STOK", "dilihat alurnya")
            if target is None:
                continue
            nama, detail = target
            daftar = []
            for baris in semua:
                if baris["id"] == detail["id"]:
                    daftar.append(baris)
            tampilkan_alur_stok(daftar, "ALUR STOK: " + str(nama))
            tekan_enter_kembali("\nTekan Enter untuk kembali...")
        elif pilihan == "3":
            try:
                mulai = datetime.strptime(input("Tanggal mulai (YYYY-MM-DD): ").strip(), "%Y-%m-%d").date()
                selesai = datetime.strptime(input("Tanggal selesai (YYYY-MM-DD): ").strip(), "%Y-%m-%d").date()
            except ValueError:
                cetak("\n[!] Format tanggal tidak valid. Gunakan YYYY-MM-DD.")
                tekan_enter_kembali("\nTekan Enter untuk kembali...")
                continue
            if mulai > selesai:
                cetak("\n[!] Tanggal mulai tidak boleh setelah tanggal selesai.")
                tekan_enter_kembali("\nTekan Enter untuk kembali...")
                continue
            daftar = []
            for baris in semua:
                tanggal_baris = datetime.strptime(baris["tanggal"][:10], "%Y-%m-%d").date()
                if mulai <= tanggal_baris <= selesai:
                    daftar.append(baris)
            tampilkan_alur_stok(daftar, "ALUR STOK " + mulai.strftime("%Y-%m-%d") + " s/d " + selesai.strftime("%Y-%m-%d"))
            tekan_enter_kembali("\nTekan Enter untuk kembali...")
        elif pilihan == "4":
            target = pilih_barang_aktif("PILIH BARANG UNTUK CEK STOK", "dicek stoknya")
            if target is None:
                continue
            nama, detail = target
            try:
                tanggal = datetime.strptime(input("Cek stok pada tanggal (YYYY-MM-DD): ").strip(), "%Y-%m-%d").date()
            except ValueError:
                cetak("\n[!] Format tanggal tidak valid. Gunakan YYYY-MM-DD.")
                tekan_enter_kembali("\nTekan Enter untuk kembali...")
                continue
            stok_lalu = stok_pada_tanggal(detail["id"], tanggal.strftime("%Y-%m-%d"))
            bersihkan_layar()
            cetak("\n==========================================================================")
            cetak(" STOK '" + str(nama) + "' PADA " + tanggal.strftime("%Y-%m-%d"))
            cetak("==========================================================================")
            if stok_lalu is None:
                cetak(" Belum ada catatan alur stok sebelum tanggal tersebut.")
            else:
                cetak(" Stok pada " + tanggal.strftime("%Y-%m-%d") + " : " + str(stok_lalu))
            cetak(" Stok saat ini         : " + str(detail['stok']))
            cetak("==========================================================================")
            tekan_enter_kembali("\nTekan Enter untuk kembali...")
        elif pilihan == "5":
            try:
                tanggal = datetime.strptime(input("Cek stok semua barang pada tanggal (YYYY-MM-DD): ").strip(), "%Y-%m-%d").date()
            except ValueError:
                cetak("\n[!] Format tanggal tidak valid. Gunakan YYYY-MM-DD.")
                tekan_enter_kembali("\nTekan Enter untuk kembali...")
                continue
            batas = tanggal.strftime("%Y-%m-%d")
            baris_tabel = []
            item_urut = sorted(data_barang.items(), key=kunci_id_item)
            for nama, detail in item_urut:
                if detail.get("status", "aktif") != "aktif":
                    continue
                stok_lalu = stok_pada_tanggal(detail["id"], batas, semua)
                baris_tabel.append((detail["id"], nama, stok_lalu, detail["stok"]))
            bersihkan_layar()
            cetak("\n==========================================================================")
            cetak(" STOK SEMUA BARANG PADA " + tanggal.strftime("%Y-%m-%d"))
            cetak("==========================================================================")
            cetak("{:<6}".format("ID") + " " + "{:<32}".format("Nama Barang") + " " + "{:<14}".format("Stok Saat Itu") + " " + "{:<14}".format("Stok Sekarang"))
            cetak("--------------------------------------------------------------------------")
            for id_barang, nama, stok_lalu, stok_kini in baris_tabel:
                if stok_lalu is not None:
                    tampil_lalu = str(stok_lalu)
                else:
                    tampil_lalu = "-"
                cetak("{:<6}".format(id_barang) + " " + "{:<32}".format(nama[:32]) + " " + "{:<14}".format(tampil_lalu) + " " + "{:<14}".format(stok_kini))
            cetak("==========================================================================")
            tekan_enter_kembali("\nTekan Enter untuk kembali...")
        else:
            cetak("\n[!] Pilihan tidak valid.")
            tekan_enter_kembali("\nTekan Enter untuk kembali...")


# =============================================================================
# TAHAP 7 - UBAH/HAPUS BARANG, RECYCLE BIN, BARCODE, KELOLA PENGGUNA
# Pengganti baris 1996-2648 pada "sistem gudang.py".
# =============================================================================


# Fitur: ubah barang
def ubah_barang():
    muat_data()
    if not data_barang:
        cetak("\n[!] Data barang masih kosong.")
        return
    active_items = []
    for nama, detail in data_barang.items():
        if detail.get("status", "aktif") == "aktif":
            active_items.append((nama, detail))
    if not active_items:
        cetak("\n[!] Tidak ada barang aktif.")
        return

    nama_lama = None
    while True:
        bersihkan_layar()
        tampilkan_tabel_grouped(judul="PILIH BARANG UNTUK DIUBAH")
        cetak("0. Batal")
        id_raw = input("\nMasukkan ID barang yang ingin diubah: ").strip()
        if id_raw == "0":
            return
        try:
            id_input = int(id_raw)
        except ValueError:
            cetak("\n[!] Error: Masukkan angka yang valid!")
            tekan_enter_kembali("\nTekan Enter untuk coba lagi...")
            continue

        for nama, detail in data_barang.items():
            if detail.get("status", "aktif") == "aktif" and detail["id"] == id_input:
                nama_lama = nama
                break

        if nama_lama is not None:
            break

        cetak("\n[!] ID barang tidak ditemukan atau barang sudah terhapus.")
        tekan_enter_kembali("\nTekan Enter untuk coba lagi...")

    detail_lama = data_barang[nama_lama]
    if jumlah_stok_batch(detail_lama["id"]) != detail_lama["stok"]:
        cetak("\n[!] Stok batch FIFO berbeda dari data barang. Periksa batch sebelum mengubah stok.")
        return
    id_kat_lama = id_ke_kategori(detail_lama["id"])
    nama_baru = input("Masukkan nama barang baru (kosongkan jika tetap '" + str(nama_lama) + "'): ").strip()
    if not nama_baru:
        nama_baru = nama_lama
    elif "," in nama_baru:
        cetak("\n[!] Nama barang tidak boleh mengandung koma!")
        return
    cetak("\nPilih Kategori:")
    for kid in sorted(kategori_by_id.keys()):
        cetak(str(kid) + ". " + str(kategori_by_id[kid]))
    cetak("0. Tambah Kategori Baru")
    pilih_kat = input("Pilihan kategori (kosongkan jika tetap '" + str(get_nama_kategori(id_kat_lama)) + "'): ").strip()
    if not pilih_kat:
        id_kat = id_kat_lama
    elif pilih_kat == "0":
        kat_baru = input("Masukkan nama kategori baru: ").strip()
        if not kat_baru or "," in kat_baru:
            cetak("\n[!] Nama kategori wajib diisi dan tidak boleh mengandung koma!")
            return
        if kat_baru.lower() in kategori_by_name:
            id_kat = kategori_by_name[kat_baru.lower()]
        else:
            id_kat = tambah_kategori(kat_baru)
    else:
        try:
            id_kat = int(pilih_kat)
            if id_kat not in kategori_by_id:
                cetak("\n[!] Pilihan kategori tidak valid.")
                return
        except ValueError:
            cetak("\n[!] Masukkan angka yang valid.")
            return
    cetak("\nStok saat ini: " + str(detail_lama['stok']) + " unit.")
    cetak("Perubahan jumlah stok dilakukan lewat menu 'Ubah Stok (Tambah/Kurangi)'.")
    try:
        harga_baru = int(input("Masukkan harga barang baru: "))
        batas_restock_input = input(
            "Masukkan batas minimum stok untuk peringatan restock "
            + "(kosongkan untuk tetap " + str(detail_lama.get('batas_restock', 5)) + "): "
        ).strip()
        if batas_restock_input:
            batas_restock = int(batas_restock_input)
        else:
            batas_restock = detail_lama.get("batas_restock", 5)
    except ValueError:
        cetak("\n[!] Error: Masukkan input angka yang valid!")
        return
    if harga_baru < 0:
        cetak("\n[!] Harga tidak boleh negatif!")
        return
    if batas_restock < 0:
        cetak("\n[!] Batas restock tidak boleh negatif!")
        return
    barcode_lama = str(detail_lama.get("barcode") or "0").strip()
    cetak("\nPengaturan barcode barang:")
    cetak("1. Pakai barcode baru")
    cetak("2. Tanpa barcode")
    cetak("0. Pertahankan barcode saat ini")
    pilihan_barcode = input("Pilih barcode (0-2): ").strip()
    if pilihan_barcode == "1":
        barcode_baru = input("Masukkan barcode baru: ").strip()
        if not barcode_baru or barcode_baru == "0":
            cetak("\n[!] Barcode wajib diisi dan tidak boleh 0.")
            return
    elif pilihan_barcode == "2":
        barcode_baru = "0"
    elif pilihan_barcode == "0":
        barcode_baru = barcode_lama
    else:
        cetak("\n[!] Pilihan barcode tidak valid. Pilih 0, 1, atau 2.")
        return
    if barcode_sudah_dipakai(barcode_baru, kecuali_id=detail_lama["id"]):
        cetak("\n[!] Barcode tersebut sudah digunakan oleh barang lain!")
        return
    if nama_baru != nama_lama:
        nama_sudah_dipakai = False
        for nama in data_barang:
            if nama.casefold() == nama_baru.casefold() and nama != nama_lama:
                nama_sudah_dipakai = True
                break
        if nama_sudah_dipakai:
            cetak("\n[!] Nama barang baru sudah ada.")
            return
    if id_kat != id_kat_lama:
        id_barang_baru = generate_id(id_kat)
        if id_barang_baru is None:
            cetak("\n[!] Range ID kategori " + str(kategori_by_id[id_kat]) + " sudah penuh.")
            return
    else:
        id_barang_baru = detail_lama["id"]

    cetak("\nRingkasan perubahan barang:")
    cetak("  Nama      : " + str(nama_lama) + " -> " + str(nama_baru))
    cetak("  Kategori  : " + str(get_nama_kategori(id_kat_lama)) + " -> " + str(kategori_by_id[id_kat]))
    cetak("  ID        : " + str(detail_lama['id']) + " -> " + str(id_barang_baru))
    cetak("  Stok      : " + str(detail_lama['stok']) + " (tidak berubah)")
    cetak("  Harga jual: " + str(format_rupiah(detail_lama['harga'])) + " -> " + str(format_rupiah(harga_baru)))
    cetak("  Batas stok: " + str(detail_lama.get('batas_restock', 5)) + " -> " + str(batas_restock))
    cetak("  Barcode   : " + str(barcode_lama) + " -> " + str(barcode_baru))
    if not konfirmasi_aksi("Simpan perubahan barang ini?"):
        return

    if nama_baru != nama_lama:
        del data_barang[nama_lama]

    buat_backup(alasan="sebelum ubah barang", tampilkan=False)
    if id_barang_baru != detail_lama["id"]:
        for batch in batch_stok:
            if batch["id_barang"] == detail_lama["id"]:
                batch["id_barang"] = id_barang_baru
        riwayat_harga_lama = data_harga.pop(detail_lama["id"], None)
        if riwayat_harga_lama:
            data_harga.setdefault(id_barang_baru, []).extend(riwayat_harga_lama)
            simpan_data_harga()
    data_barang[nama_baru] = {
        "id": id_barang_baru,
        "stok": detail_lama["stok"],
        "harga": harga_baru,
        "status": "aktif",
        "batas_restock": batas_restock,
        "hargaBeli": detail_lama.get("hargaBeli"),
        "barcode": barcode_baru,
    }
    simpan_batch_stok()
    simpan_data()
    pesan_riwayat = (
        str(nama_lama) + " -> " + str(nama_baru) + " | ID: " + str(detail_lama['id']) + " -> " + str(id_barang_baru) + " | "
        + "Stok: " + str(detail_lama['stok']) + " (tetap) | "
        + "Harga jual: Rp" + "{:,}".format(detail_lama['harga']) + " -> Rp" + "{:,}".format(harga_baru) + " | "
        + "Barcode: " + str(barcode_lama) + " -> " + str(barcode_baru)
    ).replace(",", ".")
    catat_riwayat_gudang("UBAH", pesan_riwayat)
    cetak("\n[V] Data barang berhasil diperbarui.")


# Fitur: hapus barang (soft delete)
def hapus_barang():
    muat_data()
    if not data_barang:
        cetak("\n[!] Data barang masih kosong.")
        return
    active_items = []
    for nama, detail in data_barang.items():
        if detail.get("status", "aktif") == "aktif":
            active_items.append((nama, detail))
    if not active_items:
        cetak("\n[!] Tidak ada barang aktif yang bisa dihapus.")
        return

    while True:
        bersihkan_layar()
        tampilkan_tabel_grouped(judul="PILIH BARANG UNTUK DIHAPUS")
        cetak("0. Batal")
        id_raw = input("\nMasukkan ID barang yang ingin dihapus: ").strip()
        if id_raw == "0":
            return
        try:
            id_input = int(id_raw)
        except ValueError:
            cetak("\n[!] Error: Masukkan angka yang valid!")
            tekan_enter_kembali("\nTekan Enter untuk coba lagi...")
            continue

        nama_target = None
        for nama, detail in data_barang.items():
            if detail.get("status", "aktif") == "aktif" and detail["id"] == id_input:
                nama_target = nama
                break

        if nama_target is not None:
            if not konfirmasi_aksi("Pindahkan '" + str(nama_target) + "' (ID: " + str(id_input) + ") ke Recycle Bin?"):
                return
            data_barang[nama_target]["status"] = "terhapus"
            simpan_data()
            catat_riwayat_gudang("HAPUS", str(nama_target) + " (ID: " + str(id_input) + ") dipindahkan ke Recycle Bin")
            cetak("\n[V] Barang '" + str(nama_target) + "' berhasil dipindahkan ke Recycle Bin.")
            return

        cetak("\n[!] ID barang tidak ditemukan atau barang sudah terhapus.")
        tekan_enter_kembali("\nTekan Enter untuk coba lagi...")


# Fitur: tampilkan barang terhapus
def tampilkan_barang_terhapus():
    muat_data()
    deleted_items = []
    for nama, detail in data_barang.items():
        if detail.get("status") == "terhapus":
            deleted_items.append((nama, detail))
    if not deleted_items:
        cetak("\n[!] Tidak ada barang di Recycle Bin.")
        return
    cetak("\n==========================================================================")
    cetak("                         RECYCLE BIN (BARANG TERHAPUS)                    ")
    cetak("==========================================================================")
    cetak("{:<6} {:<30} {:<8} {:<12}".format("ID", "Nama Barang", "Stok", "Harga"))
    cetak("--------------------------------------------------------------------------")
    for nama, detail in deleted_items:
        harga_fmt = ("Rp" + "{:,.0f}".format(detail['harga'])).replace(",", ".")
        cetak("{:<6} {:<30} {:<8} {:<12}".format(detail['id'], nama, detail['stok'], harga_fmt))
    cetak("==========================================================================")


# Fitur: restore barang
def restore_barang():
    muat_data()
    deleted_items = []
    for nama, detail in data_barang.items():
        if detail.get("status") == "terhapus":
            deleted_items.append((nama, detail))
    if not deleted_items:
        cetak("\n[!] Tidak ada barang di Recycle Bin.")
        return

    while True:
        bersihkan_layar()
        tampilkan_barang_terhapus()
        cetak("0. Batal")
        id_raw = input("\nMasukkan ID barang yang ingin di-restore: ").strip()
        if id_raw == "0":
            return
        try:
            id_input = int(id_raw)
        except ValueError:
            cetak("\n[!] Error: Masukkan angka yang valid!")
            tekan_enter_kembali("\nTekan Enter untuk coba lagi...")
            continue

        nama_target = None
        for nama, detail in data_barang.items():
            if detail.get("status") == "terhapus" and detail["id"] == id_input:
                nama_target = nama
                break

        if nama_target is not None:
            if not konfirmasi_aksi("Kembalikan '" + str(nama_target) + "' (ID: " + str(id_input) + ") dari Recycle Bin?"):
                return
            data_barang[nama_target]["status"] = "aktif"
            simpan_data()
            catat_riwayat_gudang("RESTORE", str(nama_target) + " (ID: " + str(id_input) + ") dikembalikan dari Recycle Bin")
            cetak("\n[V] Barang '" + str(nama_target) + "' berhasil di-restore.")
            return

        cetak("\n[!] ID barang tidak ditemukan di Recycle Bin.")
        tekan_enter_kembali("\nTekan Enter untuk coba lagi...")


# Fitur: hapus permanen barang
def hapus_permanen_barang():
    muat_data()
    deleted_items = []
    for nama, detail in data_barang.items():
        if detail.get("status") == "terhapus":
            deleted_items.append((nama, detail))
    if not deleted_items:
        cetak("\n[!] Tidak ada barang di Recycle Bin.")
        return

    while True:
        bersihkan_layar()
        tampilkan_barang_terhapus()
        cetak("0. Batal")
        id_raw = input("\nMasukkan ID barang yang ingin dihapus permanen: ").strip()
        if id_raw == "0":
            return
        try:
            id_input = int(id_raw)
        except ValueError:
            cetak("\n[!] Error: Masukkan angka yang valid!")
            tekan_enter_kembali("\nTekan Enter untuk coba lagi...")
            continue

        nama_target = None
        for nama, detail in data_barang.items():
            if detail.get("status") == "terhapus" and detail["id"] == id_input:
                nama_target = nama
                break

        if nama_target is not None:
            if konfirmasi_aksi(
                "Hapus permanen '" + str(nama_target) + "' (ID: " + str(id_input) + ")? Data tidak bisa dikembalikan",
                "Penghapusan permanen dibatalkan.",
            ):
                buat_backup(alasan="sebelum hapus permanen", tampilkan=False)
                id_barang = data_barang[nama_target]["id"]
                stok_akhir = data_barang[nama_target]["stok"]
                del data_barang[nama_target]
                batch_tersisa = []
                for batch in batch_stok:
                    if batch["id_barang"] != id_barang:
                        batch_tersisa.append(batch)
                batch_stok[:] = batch_tersisa
                if id_barang in data_harga:
                    del data_harga[id_barang]
                    simpan_data_harga()
                simpan_batch_stok()
                simpan_data()
                if stok_akhir > 0:
                    catat_alur_stok(
                        id_barang, "KELUAR", stok_akhir, stok_akhir, 0,
                        "Hapus Permanen", str(nama_target) + " dihapus dari sistem",
                    )
                catat_riwayat_gudang("HAPUS PERMANEN", str(nama_target) + " (ID: " + str(id_input) + ") dihapus permanen")
                cetak("\n[V] Barang '" + str(nama_target) + "' berhasil dihapus permanen.")
            return

        cetak("\n[!] ID barang tidak ditemukan di Recycle Bin.")
        tekan_enter_kembali("\nTekan Enter untuk coba lagi...")


# Fitur: menu recycle bin
def menu_recycle_bin():
    while True:
        bersihkan_layar()
        cetak("\n==========================================================================")
        cetak("                               RECYCLE BIN                                ")
        cetak("==========================================================================")
        cetak("1. Lihat Barang Terhapus")
        cetak("2. Restore Barang")
        cetak("3. Hapus Permanen")
        cetak("0. Kembali ke Menu Utama")
        cetak("==========================================================================")
        pilihan = input("Masukkan pilihan (0-3): ").strip()
        if pilihan == "1":
            bersihkan_layar()
            tampilkan_barang_terhapus()
            tekan_enter_kembali("\nTekan Enter untuk kembali...")
        elif pilihan == "2":
            restore_barang()
            tekan_enter_kembali("\nTekan Enter untuk kembali...")
        elif pilihan == "3":
            hapus_permanen_barang()
            tekan_enter_kembali("\nTekan Enter untuk kembali...")
        elif pilihan == "0":
            return
        else:
            cetak("\n[!] Pilihan tidak valid.")
            tekan_enter_kembali("\nTekan Enter untuk kembali...")


# Fitur: kelola barcode
def kelola_barcode():
    def kunci_id_barang(item):
        return item[1]["id"]

    muat_data()
    barang_aktif = []
    for nama, detail in data_barang.items():
        if detail.get("status", "aktif") == "aktif":
            barang_aktif.append((nama, detail))
    if not barang_aktif:
        cetak("\n[!] Belum ada barang aktif untuk dikelola.")
        return

    while True:
        bersihkan_layar()
        muat_data()
        barang_aktif = []
        for nama, detail in data_barang.items():
            if detail.get("status", "aktif") == "aktif":
                barang_aktif.append((nama, detail))
        if not barang_aktif:
            cetak("\n[!] Belum ada barang aktif untuk dikelola.")
            return
        cetak("\nDAFTAR BARANG DAN BARCODE")
        for nama, detail in sorted(barang_aktif, key=kunci_id_barang):
            cetak("ID " + str(detail['id']) + ": " + str(nama) + " | Barcode: " + str(detail.get('barcode') or '(belum diatur)'))
        cetak("0. Batal")
        id_raw = input("Masukkan ID barang: ").strip()
        if id_raw == "0":
            return
        try:
            id_barang = int(id_raw)
        except ValueError:
            cetak("\n[!] ID harus berupa angka.")
            tekan_enter_kembali("\nTekan Enter untuk coba lagi...")
            continue

        target = None
        for nama_item, detail_item in barang_aktif:
            if detail_item["id"] == id_barang:
                target = (nama_item, detail_item)
                break
        if target is not None:
            break

        cetak("\n[!] Barang aktif dengan ID tersebut tidak ditemukan.")
        tekan_enter_kembali("\nTekan Enter untuk coba lagi...")

    nama, detail = target
    barcode = input("Barcode baru (ketik 0 untuk menghapus barcode): ").strip()
    if not barcode:
        cetak("\n[!] Barcode tidak boleh kosong. Ketik 0 jika ingin menghapus barcode.")
        return
    if barcode_sudah_dipakai(barcode, kecuali_id=id_barang):
        cetak("\n[!] Barcode tersebut sudah digunakan oleh barang lain!")
        return
    if not konfirmasi_aksi(
        "Ubah barcode '" + str(nama) + "' dari " + str(detail.get('barcode') or '(belum diatur)') + " menjadi " + str(barcode) + "?"
    ):
        return
    detail["barcode"] = barcode
    simpan_data()
    cetak("\n[V] Barcode barang '" + str(nama) + "' berhasil diperbarui.")


# Fitur: tabel pengguna
def tampilkan_tabel_pengguna(users_list, judul="DAFTAR PENGGUNA SISTEM"):
    cetak("\n==========================================================================")
    cetak("                         " + str(judul))
    cetak("==========================================================================")
    cetak("{:<4} {:<25} {:<18} {:<12}".format("No", "Username", "Role", "Status"))
    cetak("--------------------------------------------------------------------------")
    for idx, item in enumerate(users_list, start=1):
        u, r, st = item[0], item[2], item[3]
        cetak("{:<4} {:<25} {:<18} {:<12}".format(idx, u, r, st))
    cetak("==========================================================================")


# Fitur: tulis file pengguna
def tulis_file_pengguna(users_list):
    """Tulis ulang User.txt tanpa menghilangkan baris pengaturan seperti Kunci=."""
    baris_pengaturan = []
    if os.path.exists(USER_FILE):
        with open(USER_FILE, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip().startswith("Kunci="):
                    baris_pengaturan.append(line.strip() + "\n")
    with open(USER_FILE, "w", encoding="utf-8") as f:
        f.writelines(baris_pengaturan)
        for u, p, r, st in users_list:
            f.write(str(u) + "," + str(p) + "," + str(r) + "," + str(st) + "\n")


# Fitur: buka kunci admin-only
def buka_kunci_admin_only():
    if not os.path.exists(USER_FILE):
        cetak("\n[!] File User.txt tidak ditemukan.")
        return

    with open(USER_FILE, "r", encoding="utf-8") as f:
        baris_data = f.readlines()

    kunci_aktif = False
    for line in baris_data:
        if line.strip() == "Kunci=1":
            kunci_aktif = True
            break
    if not kunci_aktif:
        cetak("\n[!] Mode admin-only tidak sedang aktif.")
        return

    if not konfirmasi_aksi("Buka kunci admin-only?", "Pembukaan kunci dibatalkan."):
        return

    for i, line in enumerate(baris_data):
        if line.strip().startswith("Kunci="):
            baris_data[i] = "Kunci=0\n"
            break

    with open(USER_FILE, "w", encoding="utf-8") as f:
        f.writelines(baris_data)
    cetak("\n[V] Mode admin-only berhasil dibuka. Semua role dapat login kembali.")


# Fitur: kelola pengguna
def kelola_pengguna():
    while True:
        bersihkan_layar()
        kunci_aktif = False
        if os.path.exists(USER_FILE):
            with open(USER_FILE, "r", encoding="utf-8") as f:
                for line in f:
                    if line.strip() == "Kunci=1":
                        kunci_aktif = True
                        break

        cetak("\n==========================================================================")
        cetak("                             KELOLA PENGGUNA                              ")
        cetak("==========================================================================")
        cetak("1. Lihat Daftar Pengguna")
        cetak("2. Tambah Pengguna Baru")
        cetak("3. Ubah Status Akun ")
        cetak("4. Restore Akun (Aktifkan Kembali)")
        cetak("5. Hapus Permanen Pengguna")
        if kunci_aktif:
            cetak("6. Buka Kunci (Admin Only)")
        cetak("0. Kembali ke Menu Utama")
        cetak("==========================================================================")
        if kunci_aktif:
            batas_menu = 6
        else:
            batas_menu = 5
        pilih = input("Pilih menu (0-" + str(batas_menu) + "): ").strip()

        if pilih == "0":
            return

        if pilih == "6" and kunci_aktif:
            bersihkan_layar()
            buka_kunci_admin_only()
            tekan_enter_kembali("\nTekan Enter untuk kembali...")
            continue

        users_list = []
        if os.path.exists(USER_FILE):
            with open(USER_FILE, "r", encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        p = []
                        for x in line.strip().split(","):
                            p.append(x.strip())
                        if len(p) >= 3:
                            st = p[3] if len(p) > 3 else "aktif"
                            users_list.append([p[0], p[1], p[2], st])

        if pilih == "1":
            bersihkan_layar()
            if not users_list:
                cetak("\n[!] File User.txt belum ada atau masih kosong.")
            else:
                tampilkan_tabel_pengguna(users_list, "DAFTAR PENGGUNA SISTEM")
            tekan_enter_kembali("\nTekan Enter untuk kembali...")
        elif pilih == "2":
            bersihkan_layar()
            new_user = input("Masukkan username baru: ").strip()
            new_pass = input("Masukkan password baru: ").strip()
            cetak("Pilih Role:")
            cetak("1. admin")
            cetak("2. admin gudang")
            cetak("3. kasir")
            r_pilih = input("Masukkan pilihan role (1-3): ").strip()
            if r_pilih == "1":
                new_role = "admin"
            elif r_pilih == "2":
                new_role = "admin gudang"
            elif r_pilih == "3":
                new_role = "kasir"
            else:
                cetak("\n[!] Role tidak valid.")
                tekan_enter_kembali("\nTekan Enter untuk kembali...")
                continue

            if not new_user or not new_pass or "," in new_user or "," in new_pass:
                cetak("\n[!] Username/password wajib diisi dan tidak boleh mengandung koma.")
                tekan_enter_kembali("\nTekan Enter untuk kembali...")
                continue

            username_sudah_ada = False
            for u in users_list:
                if u[0].casefold() == new_user.casefold():
                    username_sudah_ada = True
                    break
            if username_sudah_ada:
                cetak("\n[!] Username '" + str(new_user) + "' sudah terdaftar!")
                tekan_enter_kembali("\nTekan Enter untuk kembali...")
                continue

            if not konfirmasi_aksi("Tambahkan pengguna baru '" + str(new_user) + "' dengan role " + str(new_role) + "?"):
                tekan_enter_kembali("\nTekan Enter untuk kembali...")
                continue

            users_list.append([new_user, hash_password(new_pass), new_role, "aktif"])
            tulis_file_pengguna(users_list)
            cetak("\n[V] Pengguna '" + str(new_user) + "' berhasil ditambahkan!")
            tekan_enter_kembali("\nTekan Enter untuk kembali...")
        elif pilih == "3":
            bersihkan_layar()
            if not users_list:
                cetak("\n[!] Data pengguna kosong.")
                tekan_enter_kembali("\nTekan Enter untuk kembali...")
                continue
            tampilkan_tabel_pengguna(users_list, "PILIH AKUN UNTUK UBAH STATUS")
            target_user = input("Masukkan username yang ingin dinonaktifkan (Soft Delete) (0 untuk batal): ").strip()
            if target_user == "0":
                continue
            if target_user.casefold() == current_user.casefold():
                cetak("\n[!] Anda tidak dapat menonaktifkan akun yang sedang digunakan saat ini!")
                tekan_enter_kembali("\nTekan Enter untuk kembali...")
                continue

            target_obj = None
            for item in users_list:
                if item[0].casefold() == target_user.casefold():
                    target_obj = item
                    break
            if target_obj is None:
                cetak("\n[!] Pengguna '" + str(target_user) + "' tidak ditemukan.")
                tekan_enter_kembali("\nTekan Enter untuk kembali...")
                continue

            if not konfirmasi_aksi("Nonaktifkan akun '" + str(target_obj[0]) + "'?"):
                tekan_enter_kembali("\nTekan Enter untuk kembali...")
                continue

            target_obj[3] = "tidak_aktif"
            tulis_file_pengguna(users_list)
            cetak("\n[V] Pengguna '" + str(target_user) + "' berhasil diubah statusnya menjadi TIDAK AKTIF.")
            tekan_enter_kembali("\nTekan Enter untuk kembali...")
        elif pilih == "4":
            bersihkan_layar()
            akun_nonaktif = []
            for u in users_list:
                if u[3] == "tidak_aktif":
                    akun_nonaktif.append(u)
            if not akun_nonaktif:
                cetak("\n[!] Tidak ada akun berstatus TIDAK AKTIF untuk di-restore.")
                tekan_enter_kembali("\nTekan Enter untuk kembali...")
                continue
            tampilkan_tabel_pengguna(akun_nonaktif, "DAFTAR AKUN TIDAK AKTIF (SIAP RESTORE)")
            target_user = input("Masukkan username yang ingin di-restore (diaktifkan kembali) (0 untuk batal): ").strip()
            if target_user == "0":
                continue

            target_obj = None
            for item in users_list:
                if item[0].casefold() == target_user.casefold() and item[3] == "tidak_aktif":
                    target_obj = item
                    break
            if target_obj is None:
                cetak("\n[!] Akun nonaktif dengan username '" + str(target_user) + "' tidak ditemukan.")
                tekan_enter_kembali("\nTekan Enter untuk kembali...")
                continue

            if not konfirmasi_aksi("Aktifkan kembali akun '" + str(target_obj[0]) + "'?"):
                tekan_enter_kembali("\nTekan Enter untuk kembali...")
                continue

            target_obj[3] = "aktif"
            tulis_file_pengguna(users_list)
            cetak("\n[V] Pengguna '" + str(target_user) + "' berhasil di-restore (AKTIF).")
            tekan_enter_kembali("\nTekan Enter untuk kembali...")
        elif pilih == "5":
            bersihkan_layar()
            if not users_list:
                cetak("\n[!] Data pengguna kosong.")
                tekan_enter_kembali("\nTekan Enter untuk kembali...")
                continue
            tampilkan_tabel_pengguna(users_list, "DAFTAR AKUN (HAPUS PERMANEN)")
            target_user = input("Masukkan username yang ingin dihapus PERMANEN (0 untuk batal): ").strip()
            if target_user == "0":
                continue
            if target_user.casefold() == current_user.casefold():
                cetak("\n[!] Anda tidak dapat menghapus akun yang sedang digunakan saat ini!")
                tekan_enter_kembali("\nTekan Enter untuk kembali...")
                continue

            target_obj = None
            for u in users_list:
                if u[0].casefold() == target_user.casefold():
                    target_obj = u
                    break
            if target_obj is None:
                cetak("\n[!] Pengguna '" + str(target_user) + "' tidak ditemukan.")
                tekan_enter_kembali("\nTekan Enter untuk kembali...")
                continue

            if not konfirmasi_aksi(
                "Hapus permanen akun '" + str(target_obj[0]) + "'? Data tidak bisa dikembalikan",
                "Penghapusan permanen dibatalkan.",
            ):
                tekan_enter_kembali("\nTekan Enter untuk kembali...")
                continue

            users_tersisa = []
            for u in users_list:
                if u[0].casefold() != target_user.casefold():
                    users_tersisa.append(u)
            users_list = users_tersisa
            tulis_file_pengguna(users_list)
            cetak("\n[V] Pengguna '" + str(target_obj[0]) + "' berhasil dihapus secara permanen.")
            tekan_enter_kembali("\nTekan Enter untuk kembali...")
        else:
            cetak("\n[!] Pilihan tidak valid.")
            tekan_enter_kembali("\nTekan Enter untuk kembali...")


# =============================================================================
# TAHAP 8 - GANTI PASSWORD, SCANNER, CHECKOUT, LOGIN, RIWAYAT, KERANJANG
# Pengganti baris 2649-3272 pada "sistem gudang.py".
# =============================================================================


# Fitur: Ganti password sendiri
def ganti_password_sendiri():
    cetak("\n==========================================================================")
    cetak("                         GANTI PASSWORD SENDIRI                           ")
    cetak("==========================================================================")
    pass_lama = input("Masukkan password lama: ").strip()
    pass_baru = input("Masukkan password baru: ").strip()
    konfirmasi = input("Konfirmasi password baru: ").strip()

    if not pass_baru or "," in pass_baru:
        cetak("\n[!] Password baru wajib diisi dan tidak boleh mengandung koma!")
        return
    if pass_baru != konfirmasi:
        cetak("\n[!] Konfirmasi password baru tidak cocok!")
        return

    users_list = []
    berhasil = False
    if os.path.exists(USER_FILE):
        with open(USER_FILE, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    parts = []
                    for p in line.strip().split(","):
                        parts.append(p.strip())
                    if len(parts) >= 3:
                        u, p, r = parts[0], parts[1], parts[2]
                        st = parts[3] if len(parts) > 3 else "aktif"
                        if u == current_user:
                            if verifikasi_password(pass_lama, p):
                                p = hash_password(pass_baru)
                                berhasil = True
                            else:
                                cetak("\n[!] Password lama salah!")
                                return
                        users_list.append([u, p, r, st])

    if berhasil:
        tulis_file_pengguna(users_list)
        cetak("\n[V] Password berhasil diperbarui!")


# Fitur: Barcode scanner
def scanner_barang():
    muat_data()
    cetak("\n==========================================================================")
    cetak("                         BARCODE SCANNER MODE                             ")
    cetak("==========================================================================")
    cetak("Scan barcode produk untuk menambah satu unit ke keranjang. Masukkan 0 untuk keluar.")
    while True:
        barcode_input = input("\nSCAN BARCODE: ").strip()
        if barcode_input == "0":
            cetak("\nKeluar dari Scanner Mode...")
            return
        if not barcode_input:
            continue
        muat_data()
        target = None
        for nama, detail in data_barang.items():
            if (detail.get("status", "aktif") == "aktif"
                    and detail.get("barcode", "") == barcode_input):
                target = (nama, detail)
                break
        if target is None:
            cetak("[!] Barcode tidak ditemukan atau barang tidak aktif.")
            continue
        nama, detail = target
        item_keranjang = None
        for item in keranjang:
            if item["id"] == detail["id"]:
                item_keranjang = item
                break
        jumlah_di_keranjang = item_keranjang["jumlah"] if item_keranjang else 0
        if jumlah_di_keranjang >= detail["stok"]:
            cetak("[!] Stok '" + nama + "' tidak mencukupi; stok tersedia " + str(detail["stok"]) + ".")
            continue
        if item_keranjang:
            item_keranjang["jumlah"] += 1
        else:
            keranjang.append({
                "id": detail["id"],
                "nama": nama,
                "jumlah": 1,
                "harga": detail["harga"],
            })
        cetak("[V] " + nama + " ditambahkan. Jumlah di keranjang: " + str(jumlah_di_keranjang + 1) + ".")


# Fitur: Checkout
def checkout():
    muat_data()
    if not keranjang:
        cetak("\n[!] Keranjang belanja kosong. Silakan tambah barang terlebih dahulu.")
        return
    kebutuhan_fifo = {}
    item_per_id = {}
    for item in keranjang:
        detail = data_barang.get(item["nama"])
        if (detail is None or detail.get("status", "aktif") != "aktif"
                or detail["id"] != item["id"]):
            cetak("\n[!] Barang '" + item["nama"] + "' sudah tidak tersedia. Periksa keranjang.")
            return
        if item["jumlah"] > detail["stok"]:
            cetak("\n[!] Stok '" + item["nama"] + "' hanya " + str(detail["stok"]) + "; checkout dibatalkan.")
            return
        id_barang = detail["id"]
        if jumlah_stok_batch(id_barang) != detail["stok"]:
            cetak("\n[!] Stok batch FIFO '" + item["nama"] + "' berbeda dari stok barang; checkout dibatalkan.")
            return
        kebutuhan_fifo[id_barang] = kebutuhan_fifo.get(id_barang, 0) + item["jumlah"]
        item_per_id[id_barang] = item["nama"]

    rencana_transaksi = []
    total_modal = 0
    modal_lengkap = True
    for id_barang, jumlah in kebutuhan_fifo.items():
        rencana, modal_barang = rencana_fifo(id_barang, jumlah)
        if rencana is None:
            nama = item_per_id[id_barang]
            stok_batch = jumlah_stok_batch(id_barang)
            cetak("\n[!] Batch FIFO '" + nama + "' hanya mencatat " + str(stok_batch) + " unit; checkout dibatalkan agar stok tidak salah.")
            return
        rencana_transaksi.append((id_barang, rencana))
        if modal_barang is None:
            modal_lengkap = False
        elif modal_lengkap:
            total_modal += modal_barang
    rincian_modal_fifo = []
    for id_barang, rencana in rencana_transaksi:
        for index, jumlah_batch in rencana:
            batch = batch_stok[index]
            if batch["harga_modal"] is None:
                rincian_modal_fifo.append(
                    "- ID " + str(id_barang) + ", batch " + str(batch["urutan"]) + ": " + str(jumlah_batch) + " unit, modal belum diketahui\n"
                )
            else:
                subtotal_modal = jumlah_batch * batch["harga_modal"]
                modal_batch_fmt = format_rupiah(batch["harga_modal"])
                subtotal_modal_fmt = format_rupiah(subtotal_modal)
                rincian_modal_fifo.append(
                    "- ID " + str(id_barang) + ", batch " + str(batch["urutan"]) + ": " + str(jumlah_batch) + " x "
                    + modal_batch_fmt + " = " + subtotal_modal_fmt + "\n"
                )
    total_modal = total_modal if modal_lengkap else None
    waktu_transaksi = datetime.now()
    waktu_str = waktu_transaksi.strftime("%Y-%m-%d %H:%M")
    total_harga = 0
    cetak("\n==========================================================================")
    cetak("                             STRUK PEMBELIAN                              ")
    cetak("==========================================================================")
    cetak(" Tanggal : " + waktu_str)
    cetak(" Kasir   : " + current_user)
    cetak("--------------------------------------------------------------------------")
    cetak(" {:<6} {:<32} {:>6} {:>10} {:>12}".format("ID", "Nama Barang", "Jumlah", "Harga", "Subtotal"))
    cetak("--------------------------------------------------------------------------")
    for item in keranjang:
        subtotal = item["jumlah"] * item["harga"]
        total_harga += subtotal
        cetak(
            " {:<6} {:<32} {:>6} {:>10} {:>12}".format(
                item["id"], item["nama"][:32], item["jumlah"],
                format_rupiah(item["harga"]), format_rupiah(subtotal)
            )
        )
    total_fmt = format_rupiah(total_harga)
    laba_val = total_harga - total_modal if total_modal is not None else None
    modal_fmt = (
        format_rupiah(total_modal)
        if total_modal is not None
        else "Belum dihitung (modal batch belum lengkap)"
    )
    laba_fmt = (
        format_rupiah(laba_val)
        if laba_val is not None
        else "Belum dihitung (modal batch belum lengkap)"
    )
    cetak("--------------------------------------------------------------------------")
    cetak(" {:<12}: {:>12}".format("TOTAL HARGA", total_fmt))
    cetak("==========================================================================")
    cetak("\nPilih Metode Pembayaran:")
    cetak("1. Cash")
    cetak("2. Debit")
    cetak("3. QRIS")
    metode_pilih = input("Masukkan pilihan (1-3): ").strip()
    if metode_pilih == "1":
        metode = "Cash"
    elif metode_pilih == "2":
        metode = "Debit"
    elif metode_pilih == "3":
        metode = "QRIS"
    else:
        cetak("\n[!] Metode pembayaran tidak valid.")
        return

    bank_debit = ""
    nomor_kartu_debit = ""
    if metode == "Cash":
        try:
            uang_dibayarkan = int(input("\nMasukkan jumlah uang yang dibayarkan: Rp"))
            if uang_dibayarkan < total_harga:
                cetak("\n[!] Uang pembayaran kurang! Pembatalan checkout.")
                return
            kembalian = uang_dibayarkan - total_harga
        except ValueError:
            cetak("\n[!] Input nominal uang tidak valid!")
            return
    elif metode == "Debit":
        uang_dibayarkan = total_harga
        kembalian = 0
        bank_debit = input("\nMasukkan nama bank (contoh: BRI, BCA, Mandiri): ").strip()
        if not bank_debit:
            cetak("\n[!] Nama bank tidak boleh kosong! Pembatalan checkout.")
            return
        while True:
            nomor_kartu_debit = (
                input("Masukkan nomor kartu debit: ").strip().replace(" ", "").replace("-", "")
            )
            if not nomor_kartu_debit.isdigit():
                cetak("[!] Nomor kartu debit hanya boleh berisi angka. Coba lagi.")
                continue
            if not 16 <= len(nomor_kartu_debit) <= 19:
                cetak("[!] Nomor kartu debit harus terdiri dari 16-19 digit. Coba lagi.")
                continue
            break
        cetak("\n[V] Pembayaran via Debit " + bank_debit + " sebesar " + total_fmt + ".")
    else:
        uang_dibayarkan = total_harga
        kembalian = 0
        cetak("\n[V] Pembayaran via " + metode + " sebesar " + total_fmt + ".")

    if not konfirmasi_aksi(
        "Proses pembayaran " + metode + " sebesar " + total_fmt + "?",
        "Checkout dibatalkan. Keranjang tidak diubah.",
    ):
        return

    nomor_urut = hitung_transaksi_hari_ini() + 1
    kode_transaksi = "SMK" + "{:03d}".format(nomor_urut)
    total_fmt_log = format_rupiah(total_harga)
    dibayar_fmt = format_rupiah(uang_dibayarkan)
    kembali_fmt = format_rupiah(kembalian)

    lebar_nama = 30
    log_transaksi = "=== TRANSAKSI ===\n"
    log_transaksi += "ID Transaksi : " + kode_transaksi + waktu_transaksi.strftime('%Y%m%d%H%M%S') + "\n"
    log_transaksi += "Tanggal      : " + waktu_str + "\n"
    log_transaksi += "Kasir        : " + current_user + "\n"
    log_transaksi += "Metode       : " + metode + "\n"
    if metode == "Debit":
        log_transaksi += "Bank Debit   : " + bank_debit + "\n"
        log_transaksi += "Kartu Debit  : " + nomor_kartu_debit + "\n"
    log_transaksi += "----------------------------------------\n"
    for item in keranjang:
        subtotal = item["jumlah"] * item["harga"]
        nama = item["nama"]
        spasi = " " * max(1, lebar_nama - len(nama))
        log_transaksi += "- [" + str(item["id"]) + "] " + nama + spasi + " x" + "{:<3}".format(item["jumlah"]) + " = " + format_rupiah(subtotal) + "\n"
    log_transaksi += "----------------------------------------\n"
    log_transaksi += "TOTAL        : " + total_fmt_log + "\n"
    log_transaksi += "Dibayar      : " + dibayar_fmt + "\n"
    log_transaksi += "Kembalian    : " + kembali_fmt + "\n"
    log_transaksi += "Modal FIFO   : " + modal_fmt + "\n"
    log_transaksi += "Laba         : " + laba_fmt + "\n"
    log_transaksi += "----------------------------------------\n"
    log_transaksi += "Rincian modal FIFO:\n"
    log_transaksi += "".join(rincian_modal_fifo)
    log_transaksi += "----------------------------------------\n\n"
    buat_backup(alasan="sebelum checkout", tampilkan=False)
    try:
        with open(RIWAYAT_TRANSAKSI_FILE, "a", encoding="utf-8") as riwayat_file:
            riwayat_file.write(log_transaksi)
    except OSError as error:
        cetak("\n[!] Gagal menyimpan riwayat transaksi: " + str(error) + ". Checkout dibatalkan.")
        return

    stok_sebelum_transaksi = {}
    for id_barang in kebutuhan_fifo:
        detail = None
        for item in data_barang.values():
            if item["id"] == id_barang:
                detail = item
                break
        if detail is not None:
            stok_sebelum_transaksi[id_barang] = detail["stok"]

    daftar_rencana = []
    for _, rencana in rencana_transaksi:
        daftar_rencana.append(rencana)
    terapkan_banyak_rencana_fifo(daftar_rencana)
    for id_barang in kebutuhan_fifo:
        detail = None
        for item in data_barang.values():
            if item["id"] == id_barang:
                detail = item
                break
        if detail is not None:
            detail["stok"] = jumlah_stok_batch(id_barang)

    try:
        simpan_batch_stok()
        simpan_data()
    except OSError as error:
        muat_data()
        keranjang.clear()
        cetak("\n[!] Transaksi sudah tercatat, tetapi gagal memperbarui stok: " + str(error))
        cetak("    Periksa data.txt dan batch_stok.txt secara manual.")
        return

    for id_barang, jumlah in kebutuhan_fifo.items():
        detail = None
        for item in data_barang.values():
            if item["id"] == id_barang:
                detail = item
                break
        if detail is not None:
            catat_alur_stok(
                id_barang, "KELUAR", jumlah, stok_sebelum_transaksi.get(id_barang, detail["stok"]),
                detail["stok"], "Penjualan", "Transaksi " + kode_transaksi,
            )
    catat_riwayat_gudang("JUAL", "Transaksi " + kode_transaksi + " | " + str(len(kebutuhan_fifo)) + " jenis barang | Total: " + total_fmt_log)

    cetak("\n[V] Pembayaran berhasil! Stok telah diperbarui dan riwayat disimpan.")
    cetak("\n==========================================================================")
    cetak("                             STRUK PEMBELIAN                              ")
    cetak("==========================================================================")
    cetak(" ID Transaksi : " + kode_transaksi + waktu_transaksi.strftime('%Y%m%d%H%M%S'))
    cetak(" Tanggal      : " + waktu_str)
    cetak(" Kasir        : " + current_user)
    cetak(" Metode       : " + metode)
    if metode == "Debit":
        cetak(" Bank Debit   : " + bank_debit)
        cetak(" Kartu Debit  : " + nomor_kartu_debit)
    cetak("--------------------------------------------------------------------------")
    cetak(" {:<6} {:<32} {:>6} {:>10} {:>12}".format("ID", "Nama Barang", "Jumlah", "Harga", "Subtotal"))
    cetak("--------------------------------------------------------------------------")
    for item in keranjang:
        subtotal = item["jumlah"] * item["harga"]
        cetak(
            " {:<6} {:<32} {:>6} {:>10} {:>12}".format(
                item["id"], item["nama"][:32], item["jumlah"],
                format_rupiah(item["harga"]), format_rupiah(subtotal)
            )
        )
    cetak("--------------------------------------------------------------------------")
    cetak(" {:<12}: {:>12}".format("TOTAL HARGA", total_fmt))
    cetak(" {:<12}: {:>12}".format("DIBAYAR", format_rupiah(uang_dibayarkan)))
    cetak(" {:<12}: {:>12}".format("KEMBALIAN", format_rupiah(kembalian)))
    cetak("==========================================================================")
    cetak("            Terima kasih telah berbelanja di SMKMART!                    ")
    cetak("==========================================================================")
    keranjang.clear()


# Fitur: Cooldown login
def cooldown_login(durasi):
    for sisa in range(durasi, 0, -1):
        cetak(
            "\rTerlalu banyak percobaan. Coba lagi dalam " + str(sisa) + " detik... \033[K",
            end="",
            flush=True,
        )
        time.sleep(1)

    cetak("\rCooldown selesai. Silakan coba login kembali.\033[K")


# Fitur: Input password tersembunyi
def get_password(prompt="Password: "):
    if msvcrt is None:
        return getpass.getpass(prompt)
    cetak(prompt, end="", flush=True)
    password = []
    while True:
        karakter = msvcrt.getwch()
        if karakter in ("\r", "\n"):
            cetak()
            return "".join(password)
        if karakter == "\003":
            raise KeyboardInterrupt
        if karakter == "\b":
            if password:
                password.pop()
                cetak("\b \b", end="", flush=True)
        elif karakter in ("\x00", "\xe0"):
            msvcrt.getwch()
        else:
            password.append(karakter)
            cetak("*", end="", flush=True)


# Fitur: Tampilkan riwayat gudang
def tampilkan_riwayat_gudang(daftar, judul="RIWAYAT GUDANG", ukuran_halaman=15):
    """Tampilkan riwayat gudang sebagai tabel bertanggal dengan navigasi halaman."""
    if not daftar:
        cetak("\n[!] Tidak ada catatan riwayat untuk ditampilkan.")
        return
    total_item = len(daftar)
    total_halaman = max(1, (total_item + ukuran_halaman - 1) // ukuran_halaman)
    halaman = 0

    while True:
        awal = halaman * ukuran_halaman
        potongan = daftar[awal:awal + ukuran_halaman]
        bersihkan_layar()
        cetak("\n==========================================================================")
        cetak(" " + judul + "  (Halaman " + str(halaman + 1) + "/" + str(total_halaman) + " | " + str(total_item) + " catatan)")
        cetak("==========================================================================")
        cetak(" {:<20} {:<15} Keterangan".format("Tanggal", "Jenis"))
        cetak("--------------------------------------------------------------------------")
        for baris in potongan:
            waktu = baris["waktu"] or "-"
            jenis = baris["jenis"][:15]
            teks = textwrap.wrap(baris["pesan"], width=60) or [""]
            cetak(" {:<20} {:<15} ".format(waktu, jenis) + teks[0])
            for lanjutan in teks[1:]:
                cetak(" {:<20} {:<15} ".format("", "") + lanjutan)
            cetak("--------------------------------------------------------------------------")
        if total_halaman == 1:
            break
        tombol = baca_tombol_navigasi("[n] Berikutnya  |  [p] Sebelumnya  |  [s/0/Enter] Selesai: ")
        if tombol == "n":
            halaman = (halaman + 1) % total_halaman
        elif tombol == "p":
            halaman = (halaman - 1) % total_halaman
        elif tombol in ("s", "0", "\r", "\n", ""):
            break


# Fitur: Lihat riwayat gudang
def lihat_riwayat_gudang():
    bersihkan_layar()
    semua = muat_riwayat_gudang()
    if not semua:
        cetak("\n[!] Belum ada riwayat gudang.")
        return

    while True:
        bersihkan_layar()
        cetak("\n==========================================================================")
        cetak("                            RIWAYAT GUDANG                                ")
        cetak("==========================================================================")
        cetak("1. Tampilkan semua catatan")
        cetak("2. Tampilkan berdasarkan rentang tanggal")
        cetak("0. Kembali")
        cetak("==========================================================================")
        pilihan = input("Masukkan pilihan (0-2): ").strip()

        if pilihan == "0":
            return
        if pilihan == "1":
            daftar = list(reversed(semua))
            judul = "RIWAYAT GUDANG"
        elif pilihan == "2":
            try:
                mulai = datetime.strptime(input("Tanggal mulai (YYYY-MM-DD): ").strip(), "%Y-%m-%d").date()
                selesai = datetime.strptime(input("Tanggal selesai (YYYY-MM-DD): ").strip(), "%Y-%m-%d").date()
            except ValueError:
                cetak("\n[!] Format tanggal tidak valid. Gunakan YYYY-MM-DD.")
                tekan_enter_kembali("\nTekan Enter untuk kembali...")
                continue
            if mulai > selesai:
                cetak("\n[!] Tanggal mulai tidak boleh setelah tanggal selesai.")
                tekan_enter_kembali("\nTekan Enter untuk kembali...")
                continue
            daftar = []
            for baris in reversed(semua):
                if baris["waktu"] and mulai <= datetime.strptime(baris["waktu"][:10], "%Y-%m-%d").date() <= selesai:
                    daftar.append(baris)
            judul = "RIWAYAT GUDANG " + mulai.strftime("%Y-%m-%d") + " s/d " + selesai.strftime("%Y-%m-%d")
        else:
            cetak("\n[!] Pilihan tidak valid.")
            tekan_enter_kembali("\nTekan Enter untuk kembali...")
            continue

        tampilkan_riwayat_gudang(daftar, judul)
        tekan_enter_kembali("\nTekan Enter untuk kembali...")


# Fitur: Lihat keranjang
def lihat_keranjang_ui():
    if not keranjang:
        cetak("\n[!] Keranjang belanja masih kosong.")
        return
    cetak("\n==========================================================================")
    cetak("                             KERANJANG BELANJA                            ")
    cetak("==========================================================================")
    cetak("{:<6} {:<30} {:<8} {:<15}".format("ID", "Nama Barang", "Jumlah", "Harga Satuan"))
    cetak("==========================================================================")
    for item in keranjang:
        harga_fmt = ("Rp" + "{:,.0f}".format(item["harga"])).replace(",", ".")
        cetak("{:<6} {:<30} {:<8} {:<15}".format(item["id"], item["nama"], item["jumlah"], harga_fmt))
    cetak("==========================================================================")


# Fitur: Hapus item keranjang
def hapus_item_keranjang_ui():
    if not keranjang:
        cetak("\n[!] Keranjang belanja kosong, tidak ada yang bisa dihapus.")
        return

    while True:
        bersihkan_layar()
        lihat_keranjang_ui()
        cetak("0. Batal")
        id_raw = input("Masukkan ID barang yang ingin dihapus dari keranjang: ").strip()
        if id_raw == "0":
            return
        try:
            id_hapus = int(id_raw)
        except ValueError:
            cetak("\n[!] Error: Masukkan angka yang valid!")
            tekan_enter_kembali("\nTekan Enter untuk coba lagi...")
            continue

        target_idx = -1
        for i, item in enumerate(keranjang):
            if item["id"] == id_hapus:
                target_idx = i
                break

        if target_idx != -1:
            item = keranjang[target_idx]
            item["jumlah"] -= 1
            if item["jumlah"] == 0:
                keranjang.pop(target_idx)
                cetak("\n[V] '" + item["nama"] + "' (ID: " + str(item["id"]) + ") dihapus dari keranjang.")
            else:
                cetak("\n[V] Jumlah '" + item["nama"] + "' dikurangi 1. Sisa: " + str(item["jumlah"]) + ".")
            return

        cetak("\n[!] ID barang tidak ditemukan di keranjang.")
        tekan_enter_kembali("\nTekan Enter untuk coba lagi...")


# Fitur: Tambah barang ke keranjang
def tambah_barang_keranjang_ui():
    cetak("\nPilih cara menambahkan barang:")
    cetak("1. Masukkan ID / Barcode barang")
    cetak("2. Scan barcode")
    jenis_pemasukkan = input("Masukkan pilihan (1-2): ").strip()

    if jenis_pemasukkan == "2":
        bersihkan_layar()
        scanner_barang()
        return
    if jenis_pemasukkan != "1":
        cetak("\n[!] Pilihan tidak valid. Silakan pilih 1 atau 2.")
        return

    muat_data()
    active_items = []
    for nama, detail in data_barang.items():
        if detail.get("status", "aktif") == "aktif":
            active_items.append((nama, detail))
    if not active_items:
        cetak("\n[!] Tidak ada barang aktif yang bisa dibeli.")
        return

    target_nama = None
    while True:
        bersihkan_layar()
        tampilkan_tabel_grouped(judul="PILIH BARANG UNTUK DIBELI")
        cetak("Ketik ID (angka) atau scan/tulis barcode barang.")
        cetak("0. Batal")
        kode_raw = input("Masukkan ID atau Barcode barang yang ingin dibeli: ").strip()
        if kode_raw == "0":
            return
        if not kode_raw:
            cetak("\n[!] ID atau barcode tidak boleh kosong!")
            tekan_enter_kembali("\nTekan Enter untuk coba lagi...")
            continue

        # Utamakan ID bila input berupa angka supaya tidak bentrok dengan barcode
        target_nama = None
        try:
            id_input = int(kode_raw)
        except ValueError:
            id_input = None

        if id_input is not None:
            for nama, detail in data_barang.items():
                if detail.get("status", "aktif") == "aktif" and detail["id"] == id_input:
                    target_nama = nama
                    break

        # Jika bukan ID barang, coba sebagai barcode (bisa berupa angka atau teks)
        if target_nama is None:
            for nama, detail in data_barang.items():
                if (detail.get("status", "aktif") == "aktif"
                        and detail.get("barcode", "") == kode_raw):
                    target_nama = nama
                    break

        if target_nama is not None:
            break

        cetak("\n[!] ID atau barcode barang tidak ditemukan atau barang sudah terhapus.")
        tekan_enter_kembali("\nTekan Enter untuk coba lagi...")

    stok_tersedia = data_barang[target_nama]["stok"]
    harga_satuan = data_barang[target_nama]["harga"]
    try:
        jumlah_beli = int(input("Masukkan jumlah | " + target_nama + " | yang ingin dibeli: "))
    except ValueError:
        cetak("\n[!] Error: Masukkan angka yang valid!")
        return
    if jumlah_beli <= 0:
        cetak("\n[!] Jumlah pembelian harus lebih dari 0.")
    elif jumlah_beli <= stok_tersedia:
        item_keranjang = None
        for item in keranjang:
            if item["id"] == data_barang[target_nama]["id"]:
                item_keranjang = item
                break
        jumlah_di_keranjang = item_keranjang["jumlah"] if item_keranjang else 0
        if jumlah_di_keranjang + jumlah_beli > stok_tersedia:
            cetak("\n[!] Total " + target_nama + " di keranjang akan melebihi stok (" + str(stok_tersedia) + ").")
            return
        if item_keranjang:
            item_keranjang["jumlah"] += jumlah_beli
        else:
            keranjang.append({
                "id": data_barang[target_nama]["id"],
                "nama": target_nama,
                "jumlah": jumlah_beli,
                "harga": harga_satuan
            })
        cetak("\n[V] " + str(jumlah_beli) + " " + target_nama + " berhasil ditambahkan ke keranjang.")
    else:
        cetak("\n[!] Stok " + target_nama + " tidak mencukupi (Tersisa: " + str(stok_tersedia) + ").")


# Fitur: Kelola data barang
def kelola_data_barang_ui():
    while True:
        bersihkan_layar()
        cetak("\n--- KELOLA DATA BARANG ---")
        cetak("1. Tambah Barang")
        cetak("2. Ubah Barang")
        cetak("3. Hapus Barang")
        cetak("4. Recycle Bin (Restore/Hapus Permanen)")
        cetak("5. Tambah/Kurangi Stok")
        cetak("6. Alur Stok (Riwayat Pergerakan)")
        cetak("0. Kembali ke Menu Utama")
        sub = input("Pilih aksi (0-6): ").strip()
        if sub == "0":
            return
        if sub == "1":
            jalankan_fitur(tambah_barang)
        elif sub == "2":
            jalankan_fitur(ubah_barang)
        elif sub == "3":
            jalankan_fitur(hapus_barang)
        elif sub == "4":
            menu_recycle_bin()
        elif sub == "5":
            menu_ubah_stok()
        elif sub == "6":
            menu_alur_stok()
        else:
            bersihkan_layar()
            cetak("\n[!] Pilihan tidak valid.")
            tekan_enter_kembali("\nTekan Enter untuk kembali...")


# =============================================================================
# TAHAP 9 - LOOP MENU, EKSPOR EXCEL, MENU BACKUP, MAIN
# Pengganti baris 3273-4058 pada "sistem gudang.py".
# =============================================================================


# Fitur: Menu Gudang
def loop_menu_gudang(dari_admin=False):
    while True:
        bersihkan_layar()
        cetak("")
        judul_kotak("MENU UTAMA SISTEM PENGELOLAAN BARANG SMKMART")
        cetak("1. Tambah Barang")
        cetak("2. Lihat Stok Barang (per Kategori)")
        cetak("3. Restok Barang")
        cetak("4. Riwayat Gudang")
        cetak("5. Ubah Barang")
        cetak("6. Hapus Barang")
        cetak("7. Cari Barang")
        cetak("8. Summary Penjualan")
        cetak("9. Recycle Bin")
        cetak("10. Kelola Barcode")
        cetak("11. Ekspor Laporan Excel")
        cetak("12. Backup & Restore Data")
        cetak("13. Ubah Stok (Tambah/Kurangi)")
        cetak("14. Alur Stok (Riwayat Pergerakan)")
        if dari_admin:
            cetak("0. Kembali ke Menu Utama Admin")
        else:
            cetak("0. Kembali ke halaman login")
        cetak("==========================================================================")

        pilihan = input("Masukkan pilihan menu (0-14): ").strip()

        if pilihan == "1":
            jalankan_fitur(tambah_barang)
        elif pilihan == "2":
            bersihkan_layar()
            muat_data()
            if not data_barang:
                cetak("\n[!] Data barang masih kosong.")
            else:
                tampilkan_tabel_grouped()
            tekan_enter_kembali("\nTekan Enter untuk kembali...")
        elif pilihan == "3":
            jalankan_fitur(restok_barang)
        elif pilihan == "4":
            jalankan_fitur(lihat_riwayat_gudang)
        elif pilihan == "5":
            jalankan_fitur(ubah_barang)
        elif pilihan == "6":
            jalankan_fitur(hapus_barang)
        elif pilihan == "7":
            jalankan_fitur(cari_barang_linear, data_barang)
        elif pilihan == "8":
            summary_penjualan()
        elif pilihan == "9":
            menu_recycle_bin()
        elif pilihan == "10":
            jalankan_fitur(kelola_barcode)
        elif pilihan == "11":
            menu_ekspor_excel()
        elif pilihan == "12":
            menu_backup()
        elif pilihan == "13":
            menu_ubah_stok()
        elif pilihan == "14":
            menu_alur_stok()
        elif pilihan == "0":
            break
        else:
            bersihkan_layar()
            cetak("\n[!] Pilihan tidak valid. Silakan masukkan pilihan angka 0-14.")
            tekan_enter_kembali("\nTekan Enter untuk kembali...")


# Fitur: Menu Kasir
def loop_menu_kasir(dari_admin=False):
    while True:
        bersihkan_layar()
        cetak("")
        judul_kotak("SISTEM KASIR SMKMART")
        cetak("1. Tambah Barang ke Keranjang")
        cetak("2. Lihat Keranjang")
        cetak("3. Hapus Barang dari Keranjang")
        cetak("4. Checkout")
        cetak("5. Riwayat Transaksi")
        cetak("6. Cari Barang")
        cetak("7. Summary Penjualan")
        cetak("8. Barcode Scanner")
        if dari_admin:
            cetak("0. Kembali ke Menu Utama Admin")
        else:
            cetak("0. Kembali ke Halaman Login")
        cetak("==========================================================================")

        pilihan_kasir = input("Masukkan pilihan menu (0-8): ").strip()

        if pilihan_kasir == "1":
            jalankan_fitur(tambah_barang_keranjang_ui)
        elif pilihan_kasir == "2":
            jalankan_fitur(lihat_keranjang_ui)
        elif pilihan_kasir == "3":
            jalankan_fitur(hapus_item_keranjang_ui)
        elif pilihan_kasir == "4":
            jalankan_fitur(checkout)
        elif pilihan_kasir == "5":
            riwayat_transaksi()
        elif pilihan_kasir == "6":
            jalankan_fitur(cari_barang_linear, data_barang)
        elif pilihan_kasir == "7":
            summary_penjualan()
        elif pilihan_kasir == "8":
            jalankan_fitur(scanner_barang)
        elif pilihan_kasir == "0":
            if keranjang:
                keranjang.clear()
            break
        else:
            bersihkan_layar()
            cetak("\n[!] Pilihan tidak valid. Silakan pilih 0-8.")
            tekan_enter_kembali("\nTekan Enter untuk kembali...")


# Fitur: Ekspor Excel - impor pustaka
def _impor_openpyxl():
    try:
        import openpyxl
        from openpyxl.chart import PieChart, Reference
        from openpyxl.styles import Alignment, Font, PatternFill
        from openpyxl.utils import get_column_letter
    except ImportError:
        return None
    return {
        "openpyxl": openpyxl,
        "Font": Font,
        "PatternFill": PatternFill,
        "Alignment": Alignment,
        "get_column_letter": get_column_letter,
        "PieChart": PieChart,
        "Reference": Reference,
    }


# Fitur: Ekspor Excel - siapkan pustaka
def _siapkan_openpyxl():
    ox = _impor_openpyxl()
    if ox is None:
        cetak("\n[!] Fitur ekspor Excel membutuhkan pustaka 'openpyxl'.")
        cetak("    Pasang dengan perintah: pip install openpyxl")
    return ox


# Fitur: Ekspor Excel - tulis header
def _tulis_header(ws, headers, ox):
    fill = ox["PatternFill"]("solid", fgColor="1F4E78")
    for kolom, judul in enumerate(headers, start=1):
        sel = ws.cell(row=1, column=kolom, value=judul)
        sel.font = ox["Font"](bold=True, color="FFFFFF")
        sel.fill = fill
        sel.alignment = ox["Alignment"](horizontal="center", vertical="center", wrap_text=True)
    ws.freeze_panes = "A2"
    ws.row_dimensions[1].height = 28


# Fitur: Ekspor Excel - atur lebar kolom
def _atur_lebar(ws, daftar_lebar, ox):
    for kolom, ukuran in enumerate(daftar_lebar, start=1):
        ws.column_dimensions[ox["get_column_letter"](kolom)].width = ukuran


# Fitur: Ekspor Excel - format uang
def _format_uang(sel):
    sel.number_format = '"Rp"#,##0'


# Fitur: Ekspor Excel - simpan workbook
def _simpan_workbook(wb, awalan):
    os.makedirs(EXPORT_DIR, exist_ok=True)
    stempel = datetime.now().strftime('%Y%m%d_%H%M%S')
    lokasi = os.path.join(EXPORT_DIR, awalan + "_" + stempel + ".xlsx")
    nomor = 2
    while os.path.exists(lokasi):
        lokasi = os.path.join(EXPORT_DIR, awalan + "_" + stempel + "_" + str(nomor) + ".xlsx")
        nomor += 1
    wb.save(lokasi)
    cetak("\n[V] Berkas Excel berhasil dibuat:\n    " + lokasi)
    return lokasi


# Fitur: Ekspor Excel - kunci urut berdasarkan id
def _kunci_id_barang(item):
    return item[1]["id"]


# Fitur: Ekspor Excel - daftar stok
def ekspor_stok_excel():
    ox = _siapkan_openpyxl()
    if ox is None:
        return
    muat_data()
    if not data_barang:
        cetak("\n[!] Data barang masih kosong.")
        return

    wb = ox["openpyxl"].Workbook()
    ws = wb.active
    ws.title = "Stok"
    headers = [
        "ID", "Nama Barang", "Kategori", "Stok", "Batas Restock",
        "Harga Jual", "Harga Beli Terakhir", "Nilai Persediaan",
        "Barcode", "Status", "Keterangan Stok",
    ]
    _tulis_header(ws, headers, ox)

    peringatan = ox["PatternFill"]("solid", fgColor="FFC7CE")
    aman = ox["PatternFill"]("solid", fgColor="C6EFCE")

    urut = sorted(data_barang.items(), key=_kunci_id_barang)
    for baris, pasangan in enumerate(urut, start=2):
        nama = pasangan[0]
        detail = pasangan[1]
        kategori = get_nama_kategori(id_ke_kategori(detail["id"]))
        stok = detail.get("stok", 0)
        batas = detail.get("batas_restock", 5)
        harga_beli = detail.get("hargaBeli")
        menipis = stok < batas
        if harga_beli is not None:
            harga_beli_nilai = harga_beli
        else:
            harga_beli_nilai = None
        if detail.get("status", "aktif") == "aktif":
            status_teks = "Aktif"
        else:
            status_teks = "Terhapus"
        if menipis:
            keterangan = "Segera restock"
        else:
            keterangan = "Aman"
        nilai_baris = [
            detail["id"], nama, kategori, stok, batas, detail.get("harga", 0),
            harga_beli_nilai,
            stok * detail.get("harga", 0),
            str(detail.get("barcode", "0") or "0"),
            status_teks,
            keterangan,
        ]
        for kolom, nilai_sel in enumerate(nilai_baris, start=1):
            sel = ws.cell(row=baris, column=kolom, value=nilai_sel)
            if kolom in (6, 7, 8):
                _format_uang(sel)
            if kolom == 9:
                sel.number_format = "@"
        if menipis:
            ws.cell(row=baris, column=4).fill = peringatan
        else:
            ws.cell(row=baris, column=4).fill = aman
        if menipis:
            ws.cell(row=baris, column=11).fill = peringatan
        else:
            ws.cell(row=baris, column=11).fill = aman

    _atur_lebar(ws, [8, 32, 18, 8, 14, 14, 18, 18, 18, 12, 16], ox)
    ws.auto_filter.ref = "A1:K" + str(ws.max_row)

    ws_kat = wb.create_sheet("Per Kategori")
    _tulis_header(ws_kat, ["Kategori", "Jumlah Barang", "Total Stok", "Nilai Persediaan"], ox)
    rekap = {}
    for pasangan in urut:
        detail = pasangan[1]
        kategori = get_nama_kategori(id_ke_kategori(detail["id"]))
        data = rekap.setdefault(kategori, {"jumlah": 0, "stok": 0, "nilai": 0})
        data["jumlah"] += 1
        data["stok"] += detail.get("stok", 0)
        data["nilai"] += detail.get("stok", 0) * detail.get("harga", 0)
    for baris, pasangan in enumerate(sorted(rekap.items()), start=2):
        kategori = pasangan[0]
        data = pasangan[1]
        ws_kat.cell(row=baris, column=1, value=kategori)
        ws_kat.cell(row=baris, column=2, value=data["jumlah"])
        ws_kat.cell(row=baris, column=3, value=data["stok"])
        _format_uang(ws_kat.cell(row=baris, column=4, value=data["nilai"]))
    _atur_lebar(ws_kat, [26, 14, 12, 20], ox)

    if len(rekap) >= 2:
        chart = ox["PieChart"]()
        chart.title = "Nilai Persediaan per Kategori"
        data = ox["Reference"](ws_kat, min_col=4, min_row=1, max_row=ws_kat.max_row)
        kategori_ref = ox["Reference"](ws_kat, min_col=1, min_row=2, max_row=ws_kat.max_row)
        chart.add_data(data, titles_from_data=True)
        chart.set_categories(kategori_ref)
        chart.height = 9
        chart.width = 16
        ws_kat.add_chart(chart, "F2")

    _simpan_workbook(wb, "stok")


# Fitur: Ekspor Excel - kunci urut waktu transaksi
def _kunci_waktu_transaksi(trx):
    return trx["waktu"]


# Fitur: Ekspor Excel - baca riwayat transaksi
def baca_transaksi_untuk_ekspor():
    """Baca riwayat transaksi menjadi data terstruktur."""
    hasil = []
    if not os.path.exists(RIWAYAT_TRANSAKSI_FILE) or os.path.getsize(RIWAYAT_TRANSAKSI_FILE) == 0:
        return hasil
    with open(RIWAYAT_TRANSAKSI_FILE, "r", encoding="utf-8") as file:
        isi = file.read()

    pola_item_baru = r"-\s*\[(\d+)\]\s*(.*?)\s*x(\d+)\s*=\s*Rp([\d.]+)"
    pola_item_lama = r"^-\s*(.+?)\s*x(\d+)\s*=\s*Rp([\d.]+)\s*$"

    for blok in re.split(r"=== TRANSAKSI(?: BARU)? ===", isi):
        if not blok.strip():
            continue
        tanggal_match = re.search(r"Tanggal\s*:\s*(\d{4}-\d{2}-\d{2})(?:\s+(\d{2}:\d{2}))?", blok)
        total_match = re.search(r"TOTAL\s*:\s*Rp([\d.]+)", blok)
        if not (tanggal_match and total_match):
            continue
        try:
            jam = tanggal_match.group(2) or "00:00"
            waktu = datetime.strptime(tanggal_match.group(1) + " " + jam, "%Y-%m-%d %H:%M")
            total = int(total_match.group(1).replace(".", ""))
        except ValueError:
            continue

        modal_match = re.search(r"Modal FIFO\s*:\s*Rp([\d.]+)", blok)
        laba_match = re.search(r"^Laba\s*:\s*Rp(-?[\d.]+)\s*$", blok, re.MULTILINE)
        dibayar_match = re.search(r"Dibayar\s*:\s*Rp([\d.]+)", blok)
        kembali_match = re.search(r"Kembalian\s*:\s*Rp([\d.]+)", blok)
        id_match = re.search(r"ID Transaksi\s*:\s*(\S+)", blok)
        kasir_match = re.search(r"Kasir\s*:\s*(.+)", blok)
        metode_match = re.search(r"Metode\s*:\s*(.+)", blok)
        bank_match = re.search(r"Bank Debit\s*:\s*(.+)", blok)
        kartu_match = re.search(r"Kartu Debit\s*:\s*(.+)", blok)

        items = []
        for baris in blok.splitlines():
            cocok = re.search(pola_item_baru, baris)
            if cocok:
                items.append({
                    "id": int(cocok.group(1)),
                    "nama": cocok.group(2).strip(),
                    "qty": int(cocok.group(3)),
                    "subtotal": int(cocok.group(4).replace(".", "")),
                })
                continue
            cocok_lama = re.match(pola_item_lama, baris.strip())
            if cocok_lama:
                items.append({
                    "id": None,
                    "nama": cocok_lama.group(1).strip(),
                    "qty": int(cocok_lama.group(2)),
                    "subtotal": int(cocok_lama.group(3).replace(".", "")),
                })

        if id_match:
            id_transaksi = id_match.group(1).strip()
        else:
            id_transaksi = ""
        if kasir_match:
            kasir_transaksi = kasir_match.group(1).strip()
        else:
            kasir_transaksi = ""
        if metode_match:
            metode_transaksi = metode_match.group(1).strip()
        else:
            metode_transaksi = ""
        if bank_match:
            bank_transaksi = bank_match.group(1).strip()
        else:
            bank_transaksi = ""
        if kartu_match:
            kartu_transaksi = kartu_match.group(1).strip()
        else:
            kartu_transaksi = ""
        if dibayar_match:
            dibayar_nilai = int(dibayar_match.group(1).replace(".", ""))
        else:
            dibayar_nilai = None
        if kembali_match:
            kembali_nilai = int(kembali_match.group(1).replace(".", ""))
        else:
            kembali_nilai = None
        if modal_match:
            modal_nilai = int(modal_match.group(1).replace(".", ""))
        else:
            modal_nilai = None
        if laba_match:
            laba_nilai = int(laba_match.group(1).replace(".", ""))
        else:
            laba_nilai = None

        hasil.append({
            "waktu": waktu,
            "id": id_transaksi,
            "kasir": kasir_transaksi,
            "metode": metode_transaksi,
            "bank": bank_transaksi,
            "kartu": kartu_transaksi,
            "total": total,
            "dibayar": dibayar_nilai,
            "kembalian": kembali_nilai,
            "modal": modal_nilai,
            "laba": laba_nilai,
            "items": items,
        })

    hasil.sort(key=_kunci_waktu_transaksi)
    return hasil


# Fitur: Ekspor Excel - kunci urut qty barang
def _kunci_qty_barang(item):
    return item["qty"]


# Fitur: Ekspor Excel - kunci urut pendapatan kategori
def _kunci_pendapatan_kategori(pasangan):
    return pasangan[1]["pendapatan"]


# Fitur: Ekspor Excel - laporan penjualan
def ekspor_penjualan_excel():
    ox = _siapkan_openpyxl()
    if ox is None:
        return
    semua = baca_transaksi_untuk_ekspor()
    if not semua:
        cetak("\n[!] Belum ada transaksi yang bisa diekspor.")
        return

    cetak("\nKosongkan tanggal untuk mengekspor seluruh transaksi.")
    try:
        mulai_str = input("Tanggal mulai (YYYY-MM-DD): ").strip()
        selesai_str = input("Tanggal selesai (YYYY-MM-DD): ").strip()
        if mulai_str:
            mulai = datetime.strptime(mulai_str, "%Y-%m-%d").date()
        else:
            mulai = semua[0]["waktu"].date()
        if selesai_str:
            selesai = datetime.strptime(selesai_str, "%Y-%m-%d").date()
        else:
            selesai = semua[-1]["waktu"].date()
    except ValueError:
        cetak("\n[!] Format tanggal tidak valid. Gunakan YYYY-MM-DD.")
        return
    if mulai > selesai:
        cetak("\n[!] Tanggal mulai tidak boleh setelah tanggal selesai.")
        return

    transaksi = []
    for trx in semua:
        if mulai <= trx["waktu"].date() <= selesai:
            transaksi.append(trx)
    if not transaksi:
        cetak("\n[!] Tidak ada transaksi pada rentang tanggal tersebut.")
        return

    wb = ox["openpyxl"].Workbook()

    ws = wb.active
    ws.title = "Transaksi"
    _tulis_header(ws, ["Tanggal & Jam", "ID Transaksi", "Kasir", "Metode", "Bank Debit", "Kartu Debit", "Total", "Modal FIFO", "Laba", "Jumlah Item"], ox)
    for baris, trx in enumerate(transaksi, start=2):
        sel_waktu = ws.cell(row=baris, column=1, value=trx["waktu"])
        sel_waktu.number_format = "yyyy-mm-dd hh:mm"
        ws.cell(row=baris, column=2, value=trx["id"])
        ws.cell(row=baris, column=3, value=trx["kasir"])
        ws.cell(row=baris, column=4, value=trx["metode"])
        ws.cell(row=baris, column=5, value=trx.get("bank", ""))
        ws.cell(row=baris, column=6, value=trx.get("kartu", ""))
        _format_uang(ws.cell(row=baris, column=7, value=trx["total"]))
        _format_uang(ws.cell(row=baris, column=8, value=trx["modal"]))
        _format_uang(ws.cell(row=baris, column=9, value=trx["laba"]))
        jumlah_item = 0
        for item in trx["items"]:
            jumlah_item += item["qty"]
        ws.cell(row=baris, column=10, value=jumlah_item)
    _atur_lebar(ws, [18, 22, 16, 12, 16, 22, 16, 16, 16, 12], ox)
    ws.auto_filter.ref = "A1:J" + str(ws.max_row)

    baris_total = ws.max_row + 1
    ws.cell(row=baris_total, column=4, value="TOTAL").font = ox["Font"](bold=True)
    for kolom in (7, 8, 9, 10):
        huruf = ox["get_column_letter"](kolom)
        sel = ws.cell(row=baris_total, column=kolom, value="=SUM(" + huruf + "2:" + huruf + str(baris_total - 1) + ")")
        sel.font = ox["Font"](bold=True)
        if kolom in (7, 8, 9):
            _format_uang(sel)

    rekap_barang = {}
    for trx in transaksi:
        for item in trx["items"]:
            kunci = item["nama"].casefold()
            data = rekap_barang.setdefault(kunci, {
                "id": item["id"], "nama": item["nama"], "qty": 0, "subtotal": 0,
            })
            data["qty"] += item["qty"]
            data["subtotal"] += item["subtotal"]
    urut_barang = sorted(rekap_barang.values(), key=_kunci_qty_barang, reverse=True)

    ws_barang = wb.create_sheet("Barang Terjual")
    _tulis_header(ws_barang, ["ID", "Nama Barang", "Kategori", "Unit Terjual", "Total Pendapatan"], ox)
    for baris, item in enumerate(urut_barang, start=2):
        if item["id"] is not None:
            kategori = get_nama_kategori(id_ke_kategori(item["id"]))
        else:
            kategori = "Tidak diketahui"
        if item["id"] is not None:
            id_barang = item["id"]
        else:
            id_barang = ""
        ws_barang.cell(row=baris, column=1, value=id_barang)
        ws_barang.cell(row=baris, column=2, value=item["nama"])
        ws_barang.cell(row=baris, column=3, value=kategori)
        ws_barang.cell(row=baris, column=4, value=item["qty"])
        _format_uang(ws_barang.cell(row=baris, column=5, value=item["subtotal"]))
    _atur_lebar(ws_barang, [8, 32, 18, 14, 20], ox)
    ws_barang.auto_filter.ref = "A1:E" + str(ws_barang.max_row)

    if len(urut_barang) >= 2:
        chart = ox["PieChart"]()
        chart.title = "Proporsi Unit Terjual per Barang (Top 10)"
        max_baris = min(11, ws_barang.max_row)
        data = ox["Reference"](ws_barang, min_col=4, min_row=1, max_row=max_baris)
        kategori_ref = ox["Reference"](ws_barang, min_col=2, min_row=2, max_row=max_baris)
        chart.add_data(data, titles_from_data=True)
        chart.set_categories(kategori_ref)
        chart.height = 10
        chart.width = 18
        ws_barang.add_chart(chart, "G2")

    rekap_kategori = {}
    for item in urut_barang:
        if item["id"] is not None:
            kategori = get_nama_kategori(id_ke_kategori(item["id"]))
        else:
            kategori = "Tidak diketahui"
        data = rekap_kategori.setdefault(kategori, {"qty": 0, "pendapatan": 0})
        data["qty"] += item["qty"]
        data["pendapatan"] += item["subtotal"]

    ws_kategori = wb.create_sheet("Kategori")
    _tulis_header(ws_kategori, ["Kategori", "Unit Terjual", "Pendapatan"], ox)
    for baris, pasangan in enumerate(
        sorted(rekap_kategori.items(), key=_kunci_pendapatan_kategori, reverse=True), start=2
    ):
        kategori = pasangan[0]
        data = pasangan[1]
        ws_kategori.cell(row=baris, column=1, value=kategori)
        ws_kategori.cell(row=baris, column=2, value=data["qty"])
        _format_uang(ws_kategori.cell(row=baris, column=3, value=data["pendapatan"]))
    _atur_lebar(ws_kategori, [26, 14, 20], ox)

    if len(rekap_kategori) >= 2:
        chart = ox["PieChart"]()
        chart.title = "Proporsi Pendapatan per Kategori"
        data = ox["Reference"](ws_kategori, min_col=3, min_row=1, max_row=ws_kategori.max_row)
        kategori_ref = ox["Reference"](ws_kategori, min_col=1, min_row=2, max_row=ws_kategori.max_row)
        chart.add_data(data, titles_from_data=True)
        chart.set_categories(kategori_ref)
        chart.height = 9
        chart.width = 16
        ws_kategori.add_chart(chart, "E2")

    rekap_harian = {}
    for trx in transaksi:
        tanggal = trx["waktu"].date()
        data = rekap_harian.setdefault(tanggal, {"jumlah": 0, "total": 0, "laba": 0, "bermodal": 0})
        data["jumlah"] += 1
        data["total"] += trx["total"]
        if trx["laba"] is not None:
            data["laba"] += trx["laba"]
            data["bermodal"] += 1

    ws_harian = wb.create_sheet("Ringkasan Harian")
    _tulis_header(ws_harian, ["Tanggal", "Jumlah Transaksi", "Total Penjualan", "Total Laba", "Transaksi Bermodal"], ox)
    for baris, pasangan in enumerate(sorted(rekap_harian.items()), start=2):
        tanggal = pasangan[0]
        data = pasangan[1]
        sel_tgl = ws_harian.cell(row=baris, column=1, value=datetime.combine(tanggal, datetime.min.time()))
        sel_tgl.number_format = "yyyy-mm-dd"
        ws_harian.cell(row=baris, column=2, value=data["jumlah"])
        _format_uang(ws_harian.cell(row=baris, column=3, value=data["total"]))
        _format_uang(ws_harian.cell(row=baris, column=4, value=data["laba"]))
        ws_harian.cell(row=baris, column=5, value=data["bermodal"])
    _atur_lebar(ws_harian, [16, 16, 18, 18, 20], ox)

    awalan = "penjualan_" + mulai.strftime("%Y%m%d") + "_" + selesai.strftime("%Y%m%d")
    _simpan_workbook(wb, awalan)

    total_penjualan = 0
    for trx in transaksi:
        total_penjualan += trx["total"]
    total_laba = 0
    for trx in transaksi:
        if trx["laba"] is not None:
            total_laba += trx["laba"]
    baris_ringkas = "    " + str(len(transaksi)) + " transaksi | Penjualan: Rp" + "{:,.0f}".format(total_penjualan) + " | Laba: Rp" + "{:,.0f}".format(total_laba)
    cetak(baris_ringkas.replace(",", "."))


# Fitur: Menu Backup & Restore
def menu_backup():
    while True:
        bersihkan_layar()
        cetak("\n==========================================================================")
        cetak("                         BACKUP & RESTORE DATA                            ")
        cetak("==========================================================================")
        cetak("Folder backup: " + BACKUP_DIR)
        cetak("1. Buat Backup Sekarang")
        cetak("2. Lihat Daftar Backup")
        cetak("3. Restore dari Backup")
        cetak("0. Kembali")
        cetak("==========================================================================")
        pilihan = input("Masukkan pilihan (0-3): ").strip()

        if pilihan == "0":
            return
        if pilihan == "1":
            bersihkan_layar()
            buat_backup(alasan="manual")
            tekan_enter_kembali("\nTekan Enter untuk kembali...")
        elif pilihan == "2":
            bersihkan_layar()
            daftar = daftar_backup()
            if not daftar:
                cetak("\n[!] Belum ada berkas backup di folder backup.")
            else:
                cetak("\n==========================================================================")
                cetak("                            DAFTAR BACKUP                                 ")
                cetak("==========================================================================")
                cetak("{:<4} {:<26} {:<20} {:<10}".format("No", "Berkas Asal", "Waktu Backup", "Ukuran"))
                cetak("--------------------------------------------------------------------------")
                for nomor, pasangan in enumerate(daftar, start=1):
                    waktu = pasangan[0]
                    lokasi = pasangan[1]
                    asal = nama_asal_backup(os.path.basename(lokasi))
                    ukuran = os.path.getsize(lokasi)
                    waktu_fmt = datetime.fromtimestamp(waktu).strftime("%Y-%m-%d %H:%M:%S")
                    cetak("{:<4} {:<26} {:<20} {:<10}".format(nomor, asal, waktu_fmt, ukuran))
                cetak("==========================================================================")
                cetak("Total " + str(len(daftar)) + " berkas backup (maks " + str(BATAS_BACKUP_PER_BERKAS) + " per berkas asal).")
            tekan_enter_kembali("\nTekan Enter untuk kembali...")
        elif pilihan == "3":
            bersihkan_layar()
            daftar = daftar_backup()
            if not daftar:
                cetak("\n[!] Belum ada berkas backup untuk dipulihkan.")
                tekan_enter_kembali("\nTekan Enter untuk kembali...")
                continue
            cetak("\n==========================================================================")
            cetak("                          PILIH BACKUP UNTUK RESTORE                      ")
            cetak("==========================================================================")
            cetak("{:<4} {:<26} {:<20}".format("No", "Berkas Asal", "Waktu Backup"))
            cetak("--------------------------------------------------------------------------")
            for nomor, pasangan in enumerate(daftar, start=1):
                waktu = pasangan[0]
                lokasi = pasangan[1]
                asal = nama_asal_backup(os.path.basename(lokasi))
                waktu_fmt = datetime.fromtimestamp(waktu).strftime("%Y-%m-%d %H:%M:%S")
                cetak("{:<4} {:<26} {:<20}".format(nomor, asal, waktu_fmt))
            cetak("==========================================================================")
            pilih_no = input("Nomor backup yang ingin dipulihkan (0 untuk batal): ").strip()
            if pilih_no == "0":
                continue
            try:
                nomor = int(pilih_no)
                if not 1 <= nomor <= len(daftar):
                    raise ValueError
            except ValueError:
                cetak("\n[!] Nomor backup tidak valid.")
                tekan_enter_kembali("\nTekan Enter untuk kembali...")
                continue
            waktu, lokasi = daftar[nomor - 1]
            asal = nama_asal_backup(os.path.basename(lokasi))
            pertanyaan = "Pulihkan '" + asal + "' dari " + datetime.fromtimestamp(waktu).strftime("%Y-%m-%d %H:%M:%S") + "?"
            if not konfirmasi_aksi(
                pertanyaan,
                "Restore dibatalkan.",
            ):
                tekan_enter_kembali("\nTekan Enter untuk kembali...")
                continue
            buat_backup(alasan="sebelum restore", tampilkan=False)
            pulihkan_backup(lokasi)
            tekan_enter_kembali("\nTekan Enter untuk kembali...")
        else:
            cetak("\n[!] Pilihan tidak valid.")
            tekan_enter_kembali("\nTekan Enter untuk kembali...")


# Fitur: Menu Ekspor Excel
def menu_ekspor_excel():
    while True:
        bersihkan_layar()
        cetak("\n==========================================================================")
        cetak("                         EKSPOR LAPORAN KE EXCEL (.XLSX)                  ")
        cetak("==========================================================================")
        cetak("1. Ekspor Daftar Stok")
        cetak("2. Ekspor Laporan Penjualan")
        cetak("0. Kembali")
        cetak("==========================================================================")
        pilihan = input("Masukkan pilihan (0-2): ").strip()
        if pilihan == "0":
            return
        ekspor = {
            "1": ekspor_stok_excel,
            "2": ekspor_penjualan_excel,
        }.get(pilihan)
        if ekspor is None:
            cetak("\n[!] Pilihan tidak valid.")
            tekan_enter_kembali("\nTekan Enter untuk kembali...")
            continue

        try:
            ekspor()
        except (EOFError, KeyboardInterrupt):
            cetak("\n[!] Ekspor dibatalkan.")
        except (OSError, PermissionError, ImportError, ValueError) as error:
            cetak("\n[!] Gagal membuat berkas Excel: " + str(error))
        tekan_enter_kembali("\nTekan Enter untuk kembali...")


# Fitur: Login dan Menu Admin Utama
def main():
    global admin_menu, Gudang, kasir, current_user, Kesempatan
    backup_harian()
    while True:
        bersihkan_layar()
        admin_menu = False
        Gudang = False
        kasir = False

        judul_kotak("LOGIN SISTEM PENGELOLAAN BARANG SMKMART")
        cetak("Masukkan username dan password untuk masuk ke sistem.")
        cetak("(Keluar Aplikasi: 0)")

        kunci = 0
        if os.path.exists(USER_FILE):
            with open(USER_FILE, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line.startswith("Kunci="):
                        try:
                            kunci = int(line.split("=", 1)[1])
                        except ValueError:
                            cetak("[!] Nilai Kunci di User.txt tidak valid; mode admin-only diabaikan.")
                        break
        if kunci == 1:
            cetak("[!] MODE ADMIN ONLY: sementara hanya akun dengan role admin yang dapat login.")

        username = input("Username: ").strip()
        if username == "0":
            sys.exit()
        password = get_password("Password: ")

        login_berhasil = False
        role_login = ""
        akun_nonaktif = False
        akun_role_dibatasi = False
        akun_role_tidak_dikenal = False
        if os.path.exists(USER_FILE):
            with open(USER_FILE, "r", encoding="utf-8") as f:
                user_lines = f.readlines()

            for line in user_lines:
                if not line.strip() or line.strip().startswith("Kunci="):
                    continue
                parts = []
                for p in line.strip().split(","):
                    parts.append(p.strip())

                if len(parts) < 3:
                    continue
                user, pwd, role = parts[0], parts[1], parts[2]
                if len(parts) > 3:
                    status = parts[3].lower()
                else:
                    status = "aktif"

                if user != username:
                    continue
                if not verifikasi_password(password, pwd):
                    continue
                # Migrasi otomatis akun lama ke hash setelah login yang berhasil.
                if not pwd.startswith("pbkdf2_sha256$"):
                    baris_baru = []
                    for row in user_lines:
                        if row is line:
                            baris_baru.append(user + "," + hash_password(password) + "," + role + "," + status + "\n")
                        else:
                            baris_baru.append(row)
                    user_lines = baris_baru
                    with open(USER_FILE, "w", encoding="utf-8") as f:
                        f.writelines(user_lines)
                if status == "tidak_aktif":
                    akun_nonaktif = True
                elif kunci == 1 and role.strip().lower() != "admin":
                    akun_role_dibatasi = True
                elif role.strip().lower() not in {"admin", "admin gudang", "kasir"}:
                    akun_role_tidak_dikenal = True
                else:
                    role_login = role
                    login_berhasil = True
                break

        if not login_berhasil:
            bersihkan_layar()
            judul_kotak("LOGIN SISTEM PENGELOLAAN BARANG SMKMART")
            if akun_nonaktif:
                cetak("\n[!] Akun Anda berstatus TIDAK AKTIF (dinonaktifkan). Hubungi Admin.")
            elif akun_role_dibatasi:
                cetak("\n[!] Akun ditemukan, tetapi mode admin-only hanya mengizinkan role admin.")
            elif akun_role_tidak_dikenal:
                cetak("\n[!] Akun Anda memiliki role yang tidak dikenal. Hubungi Admin.")
            elif Kesempatan == 2 or Kesempatan == 5:
                cetak("\n[!] Username atau password salah!")
                Kesempatan += 1
                cooldown_login(30)
            elif Kesempatan >= 8:
                cetak("\n[!] Batas percobaan login tercapai. Mode sementara admin saja diaktifkan.")
                if os.path.exists(USER_FILE):
                    with open(USER_FILE, "r", encoding="utf-8") as f:
                        baris_data = f.readlines()

                    kunci_ditemukan = False
                    for i, line in enumerate(baris_data):
                        if line.strip().startswith("Kunci="):
                            baris_data[i] = "Kunci=1\n"
                            kunci_ditemukan = True
                            break
                    if not kunci_ditemukan:
                        baris_data.insert(0, "Kunci=1\n")

                    with open(USER_FILE, "w", encoding="utf-8") as f:
                        f.writelines(baris_data)
                Kesempatan = 0
            else:
                cetak("\n[!] Username atau password salah!")
                Kesempatan += 1
            continue

        current_user = username
        Kesempatan = 0
        role_clean = role_login.strip().lower()
        is_admin_utama = (role_clean == "admin")

        if is_admin_utama:
            admin_menu = True
        elif role_clean == "admin gudang":
            Gudang = True
        elif role_clean == "kasir":
            kasir = True

        muat_data()
        siapkan_alur_stok_awal()

        while admin_menu:
            bersihkan_layar()
            cetak("")
            judul_kotak("MENU ADMIN UTAMA - SMKMART")
            cetak("1. Kelola Pengguna")
            cetak("2. Kelola Data Barang")
            cetak("3. Lihat dan Cari Barang")
            cetak("4. Daftar Stok Barang")
            cetak("5. Laporan Penjualan")
            cetak("6. Laporan Stok dan Aktivitas Gudang (Riwayat Gudang)")
            cetak("7. Log Aktivitas (Riwayat Transaksi)")
            cetak("8. Ganti Password Sendiri")
            cetak("9. Menu Kasir")
            cetak("10. Menu Gudang")
            cetak("11. Ekspor Laporan Excel")
            cetak("12. Backup & Restore Data")
            cetak("13. Ubah Stok (Tambah/Kurangi)")
            cetak("14. Alur Stok (Riwayat Pergerakan)")
            cetak("0. Kembali ke halaman login")
            cetak("==========================================================================")

            pilihan_adm = input("Masukkan pilihan menu (0-14): ").strip()

            if pilihan_adm == "1":
                kelola_pengguna()
            elif pilihan_adm == "2":
                kelola_data_barang_ui()
            elif pilihan_adm == "3":
                jalankan_fitur(cari_barang_linear, data_barang)
            elif pilihan_adm == "4":
                bersihkan_layar()
                muat_data()
                if not data_barang:
                    cetak("\n[!] Data barang masih kosong.")
                else:
                    tampilkan_tabel_grouped()
                tekan_enter_kembali("\nTekan Enter untuk kembali...")
            elif pilihan_adm == "5":
                summary_penjualan()
            elif pilihan_adm == "6":
                jalankan_fitur(lihat_riwayat_gudang)
            elif pilihan_adm == "7":
                riwayat_transaksi()
            elif pilihan_adm == "8":
                jalankan_fitur(ganti_password_sendiri)
            elif pilihan_adm == "9":
                loop_menu_kasir(dari_admin=True)
            elif pilihan_adm == "10":
                loop_menu_gudang(dari_admin=True)
            elif pilihan_adm == "11":
                menu_ekspor_excel()
            elif pilihan_adm == "12":
                menu_backup()
            elif pilihan_adm == "13":
                menu_ubah_stok()
            elif pilihan_adm == "14":
                menu_alur_stok()
            elif pilihan_adm == "0":
                admin_menu = False
            else:
                bersihkan_layar()
                cetak("\n[!] Pilihan tidak valid.")
                tekan_enter_kembali("\nTekan Enter untuk kembali...")

        if Gudang:
            loop_menu_gudang(dari_admin=False)

        if kasir:
            loop_menu_kasir(dari_admin=False)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        cetak("\nKeluar dari aplikasi.")
