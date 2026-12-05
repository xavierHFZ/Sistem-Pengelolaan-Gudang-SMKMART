# =============================================================================
# TAHAP 4 - DATA BARANG, BATCH STOK, KADALUARSA
# Pengganti baris 714-1050 pada "sistem gudang.py".
# =============================================================================
# IMPORTS: os, datetime (from datetime import datetime)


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
