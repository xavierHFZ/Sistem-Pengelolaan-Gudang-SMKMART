# =============================================================================
# TAHAP 5 - TABEL BARANG, PENCARIAN, RIWAYAT TRANSAKSI, RINGKASAN PENJUALAN
# Pengganti baris 1051-1427 pada "sistem gudang.py".
# =============================================================================
# IMPORTS: os, re, datetime (dari datetime)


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
