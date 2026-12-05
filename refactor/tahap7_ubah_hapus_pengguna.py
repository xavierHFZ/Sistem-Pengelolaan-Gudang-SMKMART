# =============================================================================
# TAHAP 7 - UBAH/HAPUS BARANG, RECYCLE BIN, BARCODE, KELOLA PENGGUNA
# Pengganti baris 1996-2648 pada "sistem gudang.py".
# =============================================================================
# IMPORTS: os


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
