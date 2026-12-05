# =============================================================================
# TAHAP 8 - GANTI PASSWORD, SCANNER, CHECKOUT, LOGIN, RIWAYAT, KERANJANG
# Pengganti baris 2649-3272 pada "sistem gudang.py".
# =============================================================================
# IMPORTS: os, time, msvcrt, getpass, textwrap, datetime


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
