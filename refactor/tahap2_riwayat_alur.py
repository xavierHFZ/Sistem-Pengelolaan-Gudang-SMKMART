# =============================================================================
# TAHAP 2 - RIWAYAT GUDANG & ALUR STOK
# Pengganti baris 359-463 pada "sistem gudang.py".
# Butuh fungsi dari Tahap 1: waktu_sekarang(), cetak().
# =============================================================================

import os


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
