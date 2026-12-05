# =============================================================================
# TAHAP 6 - TAMBAH BARANG, RESTOK, UBAH STOK, ALUR STOK (UI)
# Pengganti baris 1428-1995 pada "sistem gudang.py".
# =============================================================================
# IMPORTS: datetime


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
