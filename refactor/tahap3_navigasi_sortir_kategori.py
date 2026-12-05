# =============================================================================
# TAHAP 3 - NAVIGASI HALAMAN, SORTING, KATEGORI
# Pengganti baris 466-712 pada "sistem gudang.py".
# =============================================================================
# IMPORTS: msvcrt, sys, os, re, datetime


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
