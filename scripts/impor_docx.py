"""Impor dokumen Word (.docx) ke template: format menjadi pandoc/reference.docx, isi menjadi Markdown.

Dipanggil oleh `python3 tasks.py impor <dokumen.docx> --kategori <kategori>`. Hanya memakai pustaka
standar dan Pandoc. Yang akan ditimpa (pandoc/reference.docx dan draft/<kategori>/) dicadangkan
dulu; konversi dijalankan di memori sebelum berkas apa pun disentuh.
"""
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
# Paragraf hasil field daftar isi/tabel/gambar Word (entri TOC1..TOC9, judul TOC, daftar tabel/gambar).
PARAGRAF_DAFTAR = re.compile(
    r'<w:p\b(?:(?!</w:p>).)*?<w:pStyle w:val="(?:TOC\d|TOCHeading|TableofFigures)"\s*/>(?:(?!</w:p>).)*</w:p>',
    re.S)
MAKS_SLUG = 40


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
    }


def tanpa_daftar_isi(docx, folder):
    """Salin docx ke `folder` tanpa paragraf daftar isi/tabel/gambar. Kembalikan (jalur, jumlah dibuang)."""
    with zipfile.ZipFile(docx) as sumber:
        xml = sumber.read("word/document.xml").decode("utf-8")
        bersih, jumlah = PARAGRAF_DAFTAR.subn("", xml)
        if not jumlah:
            return docx, 0
        salinan = Path(folder) / "tanpa-daftar-isi.docx"
        with zipfile.ZipFile(salinan, "w", zipfile.ZIP_DEFLATED) as hasil:
            for info in sumber.infolist():
                data = sumber.read(info.filename)
                hasil.writestr(info, bersih.encode("utf-8") if info.filename == "word/document.xml" else data)
    return salinan, jumlah


def ke_markdown(pandoc, docx, akar, media_rel):
    """Konversi docx -> Markdown (teks) dan ekstrak gambar ke akar/media_rel. Kembalikan (markdown, peringatan)."""
    perintah = [pandoc, str(docx), "-f", "docx", "-t", "markdown", "-s", "--wrap=none",
                "--markdown-headings=atx", f"--extract-media={media_rel}"]
    hasil = subprocess.run(perintah, cwd=akar, capture_output=True, text=True, encoding="utf-8")
    if hasil.returncode != 0:
        raise ImporError(f"Pandoc gagal membaca dokumen:\n{hasil.stderr.strip()}")
    md = hasil.stdout.replace(str(Path(media_rel)), media_rel)
    md = re.sub(re.escape(media_rel) + r'[^)\s"}]*', lambda m: m.group(0).replace("\\", "/"), md)  # jalur: selalu /
    md = re.sub(r"\[\]\{#_[A-Za-z0-9_]+(?: \.anchor)?\}", "", md)  # penanda buku (_Toc123, _GoBack) tanpa isi
    md = re.sub(r"(?m)^(#{1,6} .*?)\s*\{#_[A-Za-z0-9_]+[^}]*\}\s*$", r"\1", md)
    return md, hasil.stderr.strip()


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
    awal, bagian, sekarang, dalam_kode = [], [], None, False
    for baris in md.splitlines(keepends=True):
        if re.match(r"^(```|~~~)", baris):
            dalam_kode = not dalam_kode
        if not dalam_kode and re.match(r"^# \S", baris):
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
    """Jadikan docx sebagai pandoc/reference.docx; uji dengan Pandoc dan pulihkan bila gagal."""
    tujuan = akar / "pandoc" / "reference.docx"
    tujuan.parent.mkdir(parents=True, exist_ok=True)
    cadangan = _cadangkan(tujuan, stempel) if tujuan.exists() else None
    shutil.copy2(docx, tujuan)
    reference_docx.lengkapi_sampul(tujuan)
    with tempfile.TemporaryDirectory() as folder:
        uji = subprocess.run([pandoc, "--reference-doc", str(tujuan), "-o", str(Path(folder) / "uji.docx")],
                             input="uji", capture_output=True, text=True, encoding="utf-8")
    if uji.returncode != 0:
        if cadangan:
            shutil.copy2(cadangan, tujuan)
        else:
            tujuan.unlink()
        raise ImporError(f"Pandoc menolak dokumen ini sebagai format; berkas lama dipulihkan.\n{uji.stderr.strip()}")
    return cadangan


def _tulis_draft(akar, kategori, awal, bagian, stempel):
    """Tulis naskah ke draft/<kategori>/ (lama dicadangkan). Kembalikan (daftar nama berkas, cadangan)."""
    folder = akar / "draft" / kategori
    cadangan = _cadangkan(folder, stempel) if folder.exists() else None
    folder.mkdir(parents=True)
    if kategori in PECAH_PER_BAB:
        lebar = max(2, len(str(len(bagian))))
        berkas = {"00-awal.md": awal}
        for urut, (judul, isi) in enumerate(bagian, start=1):
            berkas[f"{urut:0{lebar}d}-{slug(judul)}.md"] = PEMISAH_HALAMAN + isi
    else:
        berkas = {"naskah.md": awal + "".join(isi for _, isi in bagian)}
    for nama, isi in berkas.items():
        (folder / nama).write_text(isi.rstrip("\n") + "\n", encoding="utf-8")
    return list(berkas), cadangan


def laporan_tidak_terbawa(info, kategori, jumlah_bab, dibuang, ada_pustaka, peringatan, paragraf_daftar=0, isi_diimpor=True):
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
    if kategori in PECAH_PER_BAB and jumlah_bab == 0:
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
    if info["persamaan"]:
        baris.append(f"{info['persamaan']} persamaan dikonversi ke LaTeX ($...$); periksa hasil di .docx.")
    if peringatan:
        baris.append("Peringatan Pandoc: " + peringatan.replace("\n", " "))
    if isi_diimpor:
        baris.append("Sampul dan bagian depan sebelum bab pertama ikut sebagai teks biasa; bukan sampul template.")
    return baris


def impor(docx, kategori, akar, pandoc, hanya="semua", stempel=None):
    """Jalankan impor. Kembalikan daftar baris laporan; lempar ImporError bila gagal."""
    if kategori not in KATEGORI:
        raise ImporError(f"Kategori tidak dikenal: {kategori} (pilih: {', '.join(KATEGORI)})")
    docx, akar = Path(docx).resolve(), Path(akar)
    periksa_sumber(docx)
    stempel = stempel or datetime.now().strftime("%Y%m%d-%H%M%S")
    info = analisis(docx)
    laporan = [f"Impor {docx.name} -> kategori {kategori}"]
    jumlah_bab, dibuang, ada_pustaka, peringatan, paragraf_daftar = 0, [], False, "", 0

    if hanya in ("semua", "isi"):
        media_rel = f"assets/impor-{slug(docx.stem)}"
        with tempfile.TemporaryDirectory() as sementara:
            sumber_md, paragraf_daftar = tanpa_daftar_isi(docx, sementara)
            md, peringatan = ke_markdown(pandoc, sumber_md, akar, media_rel)  # sebelum menyentuh berkas apa pun
        awal, semua = pecah_bagian(md)
        bagian = []
        for judul, isi in semua:
            if _bersih(judul) in BAGIAN_DIBUANG:
                dibuang.append(judul)
            else:
                bagian.append((judul, isi))
        jumlah_bab = len(bagian)
        ada_pustaka = any(_bersih(j) in BAGIAN_PUSTAKA for j, _ in bagian)
        berkas, cad_draft = _tulis_draft(akar, kategori, lengkapi_yaml(awal), bagian, stempel)
        gambar = sum(1 for f in (akar / media_rel).rglob("*") if f.is_file()) if (akar / media_rel).exists() else 0
        laporan.append(f"Isi: {len(berkas)} berkas di draft/{kategori}/ ({', '.join(berkas)})")
        if cad_draft:
            laporan.append(f"  naskah lama dicadangkan di: draft/{cad_draft.name}/")
        laporan.append(f"Gambar: {gambar} berkas di {media_rel}/" if gambar else "Gambar: tidak ada")

    if hanya in ("semua", "format"):
        cad_ref = pasang_format(pandoc, docx, akar, stempel)
        laporan.append("Format: pandoc/reference.docx diganti dengan format dokumen ini"
                       + (f" (cadangan: pandoc/{cad_ref.name})" if cad_ref else ""))

    laporan.append("Tidak terbawa / perlu dicek:")
    laporan += [f"  - {b}" for b in laporan_tidak_terbawa(info, kategori, jumlah_bab, dibuang, ada_pustaka, peringatan,
                                                           paragraf_daftar, hanya != "format")]
    return laporan
