# =============================================================================
# TAHAP 9 - LOOP MENU, EKSPOR EXCEL, MENU BACKUP, MAIN
# Pengganti baris 3273-4058 pada "sistem gudang.py".
# =============================================================================
# IMPORTS: os, sys, re, datetime, openpyxl (diimpor di dalam fungsi)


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
