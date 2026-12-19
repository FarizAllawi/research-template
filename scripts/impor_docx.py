"""Impor dokumen Word (.docx) ke template: format menjadi pandoc/reference.docx, isi menjadi Markdown.

Dipanggil oleh `python3 tasks.py impor <dokumen.docx> --kategori <kategori>`. Hanya memakai pustaka
standar dan Pandoc. Yang akan ditimpa (pandoc/reference.docx dan draft/<kategori>/) dicadangkan
dulu; konversi dan pengujian format dijalankan sebelum naskah dan gambar disentuh.
"""
import os
import re
import shutil
import subprocess
import tempfile
import unicodedata
import zipfile
from collections import Counter
from datetime import datetime
from pathlib import Path

from scripts import reference_docx

KATEGORI = ("makalah", "jurnal", "tugas-akhir")
PECAH_PER_BAB = {"tugas-akhir"}  # satu berkas per Heading 1; kategori lain satu naskah.md
BAGIAN_DIBUANG = {"DAFTAR ISI", "DAFTAR TABEL", "DAFTAR GAMBAR", "TABLE OF CONTENTS"}  # dibuat ulang template
BAGIAN_PUSTAKA = {"DAFTAR PUSTAKA", "DAFTAR REFERENSI", "REFERENSI", "RUJUKAN", "REFERENCES", "WORKS CITED",
                  "BIBLIOGRAPHY"}
PEMISAH_HALAMAN = '```{=openxml}\n<w:p><w:r><w:br w:type="page"/></w:r></w:p>\n```\n\n'
YAML_WAJIB = {"lang": "id-ID", "link-citations": "true"}
# Gaya daftar isi/tabel/gambar dikenali dari NAMA gaya (styles.xml menyimpan nama bawaan dalam bahasa Inggris),
# karena ID-nya bisa berbeda (mis. angka) pada dokumen buatan alat lain.
NAMA_GAYA_DAFTAR = re.compile(r"toc \d|toc heading|table of figures", re.I)
ID_GAYA_DAFTAR_BAWAAN = ("TOC\\d", "TOCHeading", "TableofFigures")
MAKS_SLUG = 40
# Pandoc membuang pemisah halaman (<w:br w:type="page"/>); kita tandai dulu lalu pulihkan sebagai blok mentah.
MARKA_PEMISAH = "PEMISAHHALAMANXQZ"
# Word menulis <w:br w:type="page" w:clear="all"/> dan variasi lain, jadi atribut apa pun boleh ada.
PEMISAH_DOCX = re.compile(r'<w:br\b(?=[^>]*\bw:type="page")[^>]*?(?:/>|>\s*</w:br>)')


class ImporError(Exception):
    """Galat yang dijelaskan ke pengguna (bukan bug)."""


def _bersih(judul):
    return re.sub(r"[^\w ]", "", judul).strip().upper()


def slug(judul):
    """Nama berkas aman dari judul bab: huruf kecil, angka, tanda hubung."""
    ascii_ = unicodedata.normalize("NFKD", judul).encode("ascii", "ignore").decode()
    hasil = re.sub(r"[^a-z0-9]+", "-", ascii_.lower()).strip("-")[:MAKS_SLUG].strip("-")
    return hasil or "bagian"


def periksa_sumber(path):
    """Pastikan `path` adalah .docx yang bisa dibaca; jelaskan bila bukan."""
    if not path.is_file():
        raise ImporError(f"Berkas tidak ditemukan: {path}")
    if path.suffix.lower() == ".dotx":
        raise ImporError("Berkas .dotx belum didukung. Buka di Word/ONLYOFFICE lalu simpan sebagai .docx.")
    if path.suffix.lower() != ".docx":
        raise ImporError(f"Hanya .docx yang didukung (bukan {path.suffix or 'tanpa ekstensi'}). "
                         "Simpan ulang dokumen sebagai .docx.")
    if not zipfile.is_zipfile(path):
        raise ImporError("Berkas ini bukan .docx yang valid (rusak, atau berkas .doc lama yang hanya diganti nama).")
    with zipfile.ZipFile(path) as z:
        if "word/document.xml" not in z.namelist():
            raise ImporError("Berkas ini bukan dokumen Word yang valid (word/document.xml tidak ada).")


def analisis(path):
    """Hitung hal-hal di dokumen sumber yang tidak (sepenuhnya) terbawa ke naskah."""
    with zipfile.ZipFile(path) as z:
        nama = z.namelist()
        dok = z.read("word/document.xml").decode("utf-8", "replace")
        komentar = z.read("word/comments.xml").decode("utf-8", "replace") if "word/comments.xml" in nama else ""
    plugin = Counter(m.group(1) for m in re.finditer(r'(?:<w:instrText[^>]*>|w:instr=")\s*ADDIN\s+([\w.]+)', dok))
    return {
        "plugin_sitasi": dict(plugin),
        "daftar_isi": bool(re.search(r'(?:<w:instrText[^>]*>|w:instr=")\s*TOC\b', dok)),
        "nomor_romawi": bool(re.search(r'<w:pgNumType[^>]*w:fmt="(?:lower|upper)Roman"', dok)),
        "bagian_halaman": dok.count("<w:sectPr"),
        "header_footer": sorted(n for n in nama if re.match(r"word/(header|footer)\d*\.xml$", n)),
        "kotak_teks": len(re.findall(r"<w:txbxContent\b", dok)),
        "perubahan_terlacak": len(re.findall(r"<w:(?:ins|del)\b", dok)),
        "komentar": len(re.findall(r"<w:comment\b", komentar)),
        "persamaan": len(re.findall(r"<m:oMath\b", dok)),
        "tabel": len(re.findall(r"<w:tbl>", dok)),
    }


def pola_paragraf_daftar(styles_xml):
    """Pola regex paragraf bergaya daftar isi/tabel/gambar, berdasar nama gaya di styles.xml."""
    ids = list(ID_GAYA_DAFTAR_BAWAAN)
    for blok in re.findall(r"<w:style\b.*?</w:style>", styles_xml, re.S):
        nama, kode = re.search(r'<w:name w:val="([^"]*)"', blok), re.search(r'w:styleId="([^"]+)"', blok)
        if nama and kode and NAMA_GAYA_DAFTAR.fullmatch(nama.group(1)):
            ids.append(re.escape(kode.group(1)))
    return re.compile(r'<w:p\b(?:(?!</w:p>).)*?<w:pStyle w:val="(?:' + "|".join(ids) + r')"\s*/>(?:(?!</w:p>).)*</w:p>',
                      re.S)


def siapkan_sumber(docx, folder):
    """Salin docx ke `folder` bila perlu: buang paragraf daftar isi/tabel/gambar dan tandai pemisah halaman.
    Kembalikan (jalur, jumlah paragraf daftar yang dibuang)."""
    with zipfile.ZipFile(docx) as sumber:
        xml = sumber.read("word/document.xml").decode("utf-8")
        styles = sumber.read("word/styles.xml").decode("utf-8") if "word/styles.xml" in sumber.namelist() else ""
        bersih, jumlah = pola_paragraf_daftar(styles).subn("", xml)
        bersih, pemisah = PEMISAH_DOCX.subn(f"<w:t>{MARKA_PEMISAH}</w:t>", bersih)
        if not (jumlah or pemisah):
            return docx, 0
        salinan = Path(folder) / "sumber-siap.docx"
        with zipfile.ZipFile(salinan, "w", zipfile.ZIP_DEFLATED) as hasil:
            for info in sumber.infolist():
                data = sumber.read(info.filename)
                hasil.writestr(info, bersih.encode("utf-8") if info.filename == "word/document.xml" else data)
    return salinan, jumlah


# Baris Markdown yang strukturnya rusak bila disisipi blok mentah: tabel, kutipan, daftar, atau teks bermarkah.
BARIS_STRUKTUR = re.compile(r"\s*(?:[|+>:]|[-*+] |\d+[.)] )")
RAW_PEMISAH = PEMISAH_HALAMAN.strip().splitlines()


def pulihkan_pemisah(md):
    """Ganti penanda pemisah halaman dengan blok mentah OpenXML, hanya di tempat yang aman:
    paragraf biasa (di mana pun di dalamnya) dan sebelum judul. Di tabel, daftar, kutipan, dan teks tebal/miring
    penanda dihapus saja. Kembalikan (markdown, jumlah penanda yang dihapus tanpa dipulihkan)."""
    if MARKA_PEMISAH not in md:
        return md, 0
    keluar, hilang, lewati_kosong = [], 0, False

    def blok():
        while keluar and not keluar[-1].strip():
            keluar.pop()
        keluar.extend(["", *RAW_PEMISAH, ""])

    for baris in md.split("\n"):
        if lewati_kosong and not baris.strip():
            continue
        lewati_kosong = False
        n = baris.count(MARKA_PEMISAH)
        if not n:
            keluar.append(baris)
            continue
        tanpa = baris.replace(MARKA_PEMISAH, "")
        if re.match(r"\s*#{1,6}\s", baris):  # judul: pemisah di depannya, judulnya tetap judul
            blok()
            if tanpa.strip("# \t"):
                keluar.append(re.sub(r"[ \t]{2,}", " ", tanpa))
            lewati_kosong = not tanpa.strip("# \t")
        elif not tanpa.strip():  # paragraf berisi pemisah saja
            for _ in range(n):
                blok()
            lewati_kosong = True
        elif BARIS_STRUKTUR.match(baris) or re.search(r"[*_]", baris):
            keluar.append(tanpa)
            hilang += n
        else:  # paragraf biasa: teks, pemisah, teks
            potongan = baris.split(MARKA_PEMISAH)
            for urut, teks in enumerate(potongan):
                if teks.strip():
                    if keluar and keluar[-1].strip():
                        keluar.append("")
                    keluar.append(teks.strip())
                if urut < len(potongan) - 1:
                    blok()
            lewati_kosong = not potongan[-1].strip()
    return "\n".join(keluar), hilang


def namai_gambar(md, basis, media_rel):
    """Ganti nama gambar hasil ekstraksi (rId9.png) menjadi gambar-01.png dst. menurut urutan muncul.
    Kembalikan (markdown baru, jumlah gambar)."""
    urut = {}

    def baru(m):
        asli = m.group(1)
        if asli not in urut:
            urut[asli] = f"gambar-{len(urut) + 1:02d}{Path(asli).suffix.lower()}"
        return f"{media_rel}/{urut[asli]}"

    md = re.sub(re.escape(media_rel) + r'/media/([^\s)"}\]]+)', baru, md)
    folder = basis / media_rel
    for asli, nama in urut.items():
        if (folder / "media" / asli).is_file():
            os.replace(folder / "media" / asli, folder / nama)
    try:
        (folder / "media").rmdir()
    except OSError:
        pass  # folder media tidak ada atau masih berisi berkas lain: biarkan
    return md, len(urut)


def ke_markdown(pandoc, docx, basis, media_rel):
    """Konversi docx -> Markdown dan ekstrak gambar ke basis/media_rel (basis = folder sementara, belum proyek).
    Kembalikan (markdown, peringatan, jumlah gambar, jumlah pemisah halaman yang tidak dipulihkan)."""
    perintah = [pandoc, str(docx), "-f", "docx", "-t", "markdown", "-s", "--wrap=none",
                "--markdown-headings=atx", f"--extract-media={media_rel}"]
    hasil = subprocess.run(perintah, cwd=basis, capture_output=True, text=True, encoding="utf-8")
    if hasil.returncode != 0:
        raise ImporError(f"Pandoc gagal membaca dokumen:\n{hasil.stderr.strip()}")
    md = hasil.stdout.replace(str(Path(media_rel)), media_rel)
    md = re.sub(re.escape(media_rel) + r'[^)\s"}]*', lambda m: m.group(0).replace("\\", "/"), md)  # jalur: selalu /
    md = re.sub(r"\[\]\{#_[A-Za-z0-9_]+(?: \.anchor)?\}", "", md)  # penanda buku (_Toc123, _GoBack) tanpa isi
    md = re.sub(r"(?m)^(#{1,6} .*?)[ \t]*\{#_[A-Za-z0-9_]+[^}]*\}[ \t]*$", r"\1", md)
    md, jumlah_gambar = namai_gambar(md, basis, media_rel)
    md, pemisah_hilang = pulihkan_pemisah(md)
    return md, hasil.stderr.strip(), jumlah_gambar, pemisah_hilang


def lengkapi_yaml(awal):
    """Pastikan blok YAML di awal memuat lang dan link-citations (tanpa menimpa nilai yang sudah ada)."""
    m = re.match(r"---\n(.*?)\n(?:---|\.\.\.)\n", awal, re.S)
    isi, sisa = (m.group(1), awal[m.end():]) if m else ("", awal)
    for kunci, nilai in YAML_WAJIB.items():
        if not re.search(rf"^{re.escape(kunci)}:", isi, re.M):
            isi += ("\n" if isi else "") + f"{kunci}: {nilai}"
    return f"---\n{isi}\n---\n\n{sisa.lstrip(chr(10))}"


def pecah_bagian(md):
    """Pisahkan Markdown pada Heading 1 di luar blok kode. Kembalikan (awal, [(judul, isi), ...])."""
    awal, bagian, sekarang, pagar = [], [], None, None
    for baris in md.splitlines(keepends=True):
        m = re.match(r"^(`{3,}|~{3,})", baris)
        if m and pagar is None:
            pagar = m.group(1)[0]
        elif m and m.group(1)[0] == pagar:
            pagar = None
        if pagar is None and re.match(r"^# \S", baris):
            sekarang = (baris[2:].strip(), [baris])
            bagian.append(sekarang)
        elif sekarang:
            sekarang[1].append(baris)
        else:
            awal.append(baris)
    return "".join(awal), [(judul, "".join(isi)) for judul, isi in bagian]


def _cadangkan(path, stempel):
    """Pindahkan/salin `path` ke nama cadangan bertanda waktu; kembalikan jalur cadangan."""
    nama = f"{path.stem}.bak-{stempel}{path.suffix}"
    cadangan = path.with_name(nama)
    if path.is_dir():
        shutil.move(str(path), str(cadangan))
    else:
        shutil.copy2(path, cadangan)
    return cadangan


def pasang_format(pandoc, docx, akar, stempel):
    """Jadikan docx sebagai pandoc/reference.docx; uji dengan Pandoc dan pulihkan format lama bila gagal."""
    tujuan = akar / "pandoc" / "reference.docx"
    tujuan.parent.mkdir(parents=True, exist_ok=True)
    cadangan = _cadangkan(tujuan, stempel) if tujuan.exists() else None

    def pulihkan():
        if cadangan:
            shutil.copy2(cadangan, tujuan)
        else:
            tujuan.unlink(missing_ok=True)
        tujuan.with_suffix(".tmp").unlink(missing_ok=True)

    try:
        shutil.copy2(docx, tujuan)
        reference_docx.lengkapi_sampul(tujuan)
        with tempfile.TemporaryDirectory() as folder:
            uji = subprocess.run([pandoc, "--reference-doc", str(tujuan), "-o", str(Path(folder) / "uji.docx")],
                                 input="uji", capture_output=True, text=True, encoding="utf-8")
    except Exception as galat:  # dokumen rusak (zip/XML/encoding) atau disk bermasalah
        pulihkan()
        raise ImporError(f"Dokumen ini tidak bisa dipakai sebagai format; berkas lama dipulihkan. ({galat})") from galat
    if uji.returncode != 0:
        pulihkan()
        raise ImporError(f"Pandoc menolak dokumen ini sebagai format; berkas lama dipulihkan.\n{uji.stderr.strip()}")
    return cadangan


def _tanpa_pemisah_akhir(teks):
    """Buang pemisah halaman di ujung teks: berkas bab berikutnya sudah diawali pemisah sendiri."""
    akhir = PEMISAH_HALAMAN.strip()
    teks_rapi = teks.rstrip()
    return teks_rapi[:-len(akhir)].rstrip() + "\n" if teks_rapi.endswith(akhir) else teks


def _pasang_gambar(dari, ke, stempel):
    """Pindahkan gambar hasil ekstraksi `dari` ke `ke`; folder `ke` yang sudah ada dicadangkan (bukan ditimpa)."""
    cadangan = _cadangkan(ke, stempel) if ke.exists() else None
    ke.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(dari, ke)
    return cadangan


def _siapkan_draft(akar, kategori, awal, bagian, stempel):
    """Tulis naskah ke folder sementara draft/<kategori>.baru-<stempel>/ (naskah lama belum disentuh).
    Kembalikan (daftar nama berkas, folder baru)."""
    baru = akar / "draft" / f"{kategori}.baru-{stempel}"
    if kategori in PECAH_PER_BAB:
        lebar = max(2, len(str(len(bagian))))
        berkas = {"00-awal.md": _tanpa_pemisah_akhir(awal)}
        for urut, (judul, isi) in enumerate(bagian, start=1):
            berkas[f"{urut:0{lebar}d}-{slug(judul)}.md"] = PEMISAH_HALAMAN + _tanpa_pemisah_akhir(isi)
    else:
        berkas = {"naskah.md": awal + "".join(isi for _, isi in bagian)}
    shutil.rmtree(baru, ignore_errors=True)
    try:
        baru.mkdir(parents=True)
        for nama, isi in berkas.items():
            (baru / nama).write_text(isi.rstrip("\n") + "\n", encoding="utf-8")
    except OSError as galat:
        shutil.rmtree(baru, ignore_errors=True)
        raise ImporError(f"Gagal menulis naskah (naskah lama tidak diubah): {galat}") from galat
    return list(berkas), baru


def _tukar_draft(akar, kategori, baru, stempel):
    """Cadangkan draft/<kategori>/ lama (bila ada) lalu jadikan `baru` sebagai gantinya. Kembalikan cadangan."""
    folder = akar / "draft" / kategori
    cadangan = _cadangkan(folder, stempel) if folder.exists() else None
    baru.rename(folder)
    return cadangan


def laporan_tidak_terbawa(info, kategori, jumlah_bab, dibuang, ada_pustaka, peringatan, paragraf_daftar=0, isi_diimpor=True, ada_judul=True, pemisah_hilang=0):
    """Daftar kalimat tentang apa yang tidak terbawa dan perlu dicek pengguna."""
    baris = []
    for nama, n in info["plugin_sitasi"].items():
        baris.append(f"{n} sitasi berupa field plugin ({nama}) menjadi teks biasa. Pasang ulang sebagai "
                     "[@kunci] dan isi refs/library.bib (skill verifikasi-referensi).")
    if dibuang or paragraf_daftar:
        rincian = [f"{paragraf_daftar} paragraf daftar isi/tabel/gambar"] if paragraf_daftar else []
        rincian += [f"bagian {judul}" for judul in dibuang]
        baris.append("Dibuang karena dibuat ulang template lewat field Word (Update Field): "
                     + ", ".join(rincian) + ".")
    elif info["daftar_isi"] and isi_diimpor:
        baris.append("Ada field daftar isi di dokumen sumber tetapi tidak dikenali untuk dibuang; periksa apakah "
                     "teks daftar isi ikut masuk naskah dan hapus manual.")
    if ada_pustaka and not info["plugin_sitasi"]:
        baris.append("Daftar pustaka berupa teks statis. Pindahkan sumber ke refs/library.bib lalu ganti "
                     "isi bagian itu dengan blok ::: {#refs} / :::.")
    if isi_diimpor and not ada_judul:
        baris.append("Tidak ada gaya Heading di dokumen sumber: judul bab/subbab masuk sebagai teks biasa. "
                     "Pakai gaya Heading 1/2/3 di sumber agar menjadi # / ## / ### di naskah.")
    elif kategori in PECAH_PER_BAB and jumlah_bab == 0:
        baris.append("Tidak ada Heading 1 di dokumen: seluruh isi masuk 00-awal.md. Pakai gaya Heading 1 "
                     "untuk judul bab di dokumen sumber agar bisa dipecah per bab.")
    if info["nomor_romawi"] or info["bagian_halaman"] > 1:
        baris.append("Nomor halaman (romawi/angka) dan bagian halaman yang berbeda tidak masuk naskah; "
                     "atur di Word. Format halaman hanya ditiru dari pengaturan dokumen sumber secara umum.")
    if info["header_footer"]:
        baris.append("Header/footer dokumen sumber ikut sebagai format (bila format diimpor); isinya tidak "
                     "masuk naskah.")
    if info["kotak_teks"] and isi_diimpor:
        baris.append(f"{info['kotak_teks']} kotak teks mungkin tidak terbawa; periksa hasilnya.")
    if info["perubahan_terlacak"]:
        baris.append(f"{info['perubahan_terlacak']} perubahan terlacak: semua diterima otomatis.")
    if info["komentar"]:
        baris.append(f"{info['komentar']} komentar diabaikan.")
    if pemisah_hilang:
        baris.append(f"{pemisah_hilang} pemisah halaman di dalam tabel, daftar, atau teks tebal/miring tidak "
                     "dipulihkan; tambahkan manual di naskah bila perlu.")
    if info["tabel"] and isi_diimpor:
        baris.append(f"{info['tabel']} tabel diimpor sebagai tabel Markdown; lebar kolom mengikuti bawaan Pandoc, "
                     "periksa tampilannya di .docx.")
    if info["persamaan"]:
        baris.append(f"{info['persamaan']} persamaan dikonversi ke LaTeX ($...$); periksa hasil di .docx.")
    if peringatan:
        baris.append("Peringatan Pandoc: " + peringatan.replace("\n", " "))
    if isi_diimpor:
        baris.append("Sampul dan bagian depan sebelum bab pertama ikut sebagai teks biasa; bukan sampul template.")
    return baris


def impor(docx, kategori, akar, pandoc, hanya="semua", stempel=None):
    """Jalankan impor. Kembalikan daftar baris laporan; lempar ImporError bila gagal.
    Urutan: (1) konversi di folder sementara, (2) pasang format (dipulihkan bila gagal), (3) gambar dan naskah.
    Jadi kegagalan di tahap 1-2 tidak meninggalkan perubahan di proyek."""
    if kategori not in KATEGORI:
        raise ImporError(f"Kategori tidak dikenal: {kategori} (pilih: {', '.join(KATEGORI)})")
    docx, akar = Path(docx).resolve(), Path(akar)
    periksa_sumber(docx)
    stempel = stempel or datetime.now().strftime("%Y%m%d-%H%M%S")
    info = analisis(docx)
    isi_diimpor, format_diimpor = hanya in ("semua", "isi"), hanya in ("semua", "format")
    media_rel = f"assets/impor-{slug(docx.stem)}"
    hasil = {"jumlah_bab": 0, "dibuang": [], "ada_pustaka": False, "peringatan": "", "paragraf_daftar": 0,
             "ada_judul": True, "pemisah_hilang": 0}
    laporan = [f"Impor {docx.name} -> kategori {kategori}"]

    with tempfile.TemporaryDirectory() as sementara:
        if isi_diimpor:
            sumber_md, hasil["paragraf_daftar"] = siapkan_sumber(docx, sementara)
            md, hasil["peringatan"], gambar, hasil["pemisah_hilang"] = ke_markdown(
                pandoc, sumber_md, Path(sementara), media_rel)
            hasil["ada_judul"] = bool(re.search(r"(?m)^#{1,6} \S", md))
            awal, semua = pecah_bagian(md)
            bagian = []
            for judul, isi in semua:
                if _bersih(judul) in BAGIAN_DIBUANG:
                    hasil["dibuang"].append(judul)
                else:
                    bagian.append((judul, isi))
            hasil["jumlah_bab"] = len(bagian)
            hasil["ada_pustaka"] = any(_bersih(j) in BAGIAN_PUSTAKA for j, _ in bagian)
        cad_ref = pasang_format(pandoc, docx, akar, stempel) if format_diimpor else None
        if isi_diimpor:
            berkas, baru = _siapkan_draft(akar, kategori, lengkapi_yaml(awal), bagian, stempel)
            try:
                cad_media = _pasang_gambar(Path(sementara) / media_rel, akar / media_rel, stempel) if gambar else None
            except OSError as galat:
                shutil.rmtree(baru, ignore_errors=True)
                raise ImporError(f"Gagal memasang gambar (naskah lama tidak diubah): {galat}") from galat
            cad_draft = _tukar_draft(akar, kategori, baru, stempel)

    if isi_diimpor:
        laporan.append(f"Isi: {len(berkas)} berkas di draft/{kategori}/ ({', '.join(berkas)})")
        if cad_draft:
            laporan.append(f"  naskah lama dicadangkan di: draft/{cad_draft.name}/")
        laporan.append(f"Gambar: {gambar} berkas di {media_rel}/" if gambar else "Gambar: tidak ada")
        if gambar and cad_media:
            laporan.append(f"  gambar impor sebelumnya dicadangkan di: assets/{cad_media.name}/")
    if format_diimpor:
        laporan.append("Format: pandoc/reference.docx diganti dengan format dokumen ini"
                       + (f" (cadangan: pandoc/{cad_ref.name})" if cad_ref else ""))
    laporan.append("Tidak terbawa / perlu dicek:")
    laporan += [f"  - {b}" for b in laporan_tidak_terbawa(
        info, kategori, hasil["jumlah_bab"], hasil["dibuang"], hasil["ada_pustaka"], hasil["peringatan"],
        hasil["paragraf_daftar"], isi_diimpor, hasil["ada_judul"], hasil["pemisah_hilang"])]
    return laporan
