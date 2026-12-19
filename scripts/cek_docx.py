"""Periksa struktur output/<kategori>.docx (dipakai CI; boleh dijalankan manual).

Pemakaian:  python3 scripts/cek_docx.py <makalah|jurnal|tugas-akhir> [--gaya apa|mla]

Memastikan font gaya Times New Roman, format (ukuran, spasi, margin, warna judul), sampul, bagian wajib ada dan berurutan, sitasi dan daftar pustaka muncul, dan untuk
tugas-akhir: field daftar isi/tabel/gambar serta pemisah halaman. Keluar dengan kode 1 bila gagal.
"""
import argparse
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scripts import reference_docx as fmt  # noqa: E402  (nilai format yang diharapkan)
from tasks import GAYA_DEFAULT, GAYA_SITASI  # noqa: E402  (gaya dan aturan nama berkas dibagi dengan tasks.py)

# Judul bagian yang harus muncul, dalam urutan ini.
BAGIAN = {
    "makalah": ["BAB I PENDAHULUAN", "BAB II PEMBAHASAN", "BAB III PENUTUP", "DAFTAR PUSTAKA"],
    "jurnal": ["ABSTRAK", "ABSTRACT", "PENDAHULUAN", "METODE PENELITIAN", "HASIL DAN PEMBAHASAN",
               "KESIMPULAN", "DAFTAR PUSTAKA"],
    "tugas-akhir": ["KATA PENGANTAR", "ABSTRAK", "DAFTAR ISI", "BAB I PENDAHULUAN",
                    "BAB II TINJAUAN PUSTAKA", "BAB III METODE PENELITIAN", "BAB IV HASIL DAN PEMBAHASAN",
                    "BAB V PENUTUP", "DAFTAR PUSTAKA", "LAMPIRAN"],
}
# Sampul (hanya makalah dan tugas-akhir): judul, logo, nama-NIM, fakultas, kampus, tahun.
JUDUL_SAMPUL = {"makalah": "JUDUL MAKALAH", "tugas-akhir": "JUDUL SKRIPSI/TESIS"}
IDENTITAS_SAMPUL = ["NAMA MAHASISWA - NIM", "NAMA FAKULTAS", "NAMA KAMPUS/UNIVERSITAS"]
MIN_PEMISAH_HALAMAN = {"tugas-akhir": 9}


def periksa_font(arsip):
    """Gaya harus memakai Times New Roman secara eksplisit, bukan font tema Office (Aptos/Calibri)."""
    masalah = []
    gaya = arsip.read("word/styles.xml").decode("utf-8")
    if "Times New Roman" not in gaya:
        masalah.append("font Times New Roman tidak ada di gaya")
    if "asciiTheme" in gaya:
        masalah.append("masih ada gaya yang memakai font tema (asciiTheme)")
    for nama in arsip.namelist():
        if nama.startswith("word/theme/") and nama.endswith(".xml"):
            tema = arsip.read(nama).decode("utf-8")
            for font in re.findall(r'<a:(?:major|minor)Font>\s*<a:latin typeface="([^"]*)"', tema):
                if font != "Times New Roman":
                    masalah.append(f"font tema bukan Times New Roman: {font}")
    return masalah


def periksa_format(arsip):
    """Ukuran huruf, spasi, margin, dan warna judul harus sesuai konstanta di reference_docx.py."""
    masalah = []
    dokumen = arsip.read("word/document.xml").decode("utf-8")
    gaya = arsip.read("word/styles.xml").decode("utf-8")
    sect = dokumen[dokumen.rfind("<w:sectPr"):]
    harapan = fmt.margin_twip()
    for sisi, nama in (("kiri", "left"), ("atas", "top"), ("kanan", "right"), ("bawah", "bottom")):
        nilai = re.search(rf'<w:pgMar\b[^>]*w:{nama}="(\d+)"', sect)
        if not nilai or int(nilai.group(1)) != harapan[sisi]:
            masalah.append(f"margin {sisi} bukan {fmt.MARGIN_CM[sisi]} cm")
    ukuran = re.search(r'<w:pgSz\b[^>]*w:w="(\d+)"', sect)
    if not ukuran or int(ukuran.group(1)) != fmt.KERTAS_A4_TWIP[0]:
        masalah.append("ukuran kertas bukan A4")
    bawaan = re.search(r"<w:pPrDefault>.*?</w:pPrDefault>", gaya, re.S)
    if not bawaan or f'w:line="{fmt.spasi_baris()}"' not in bawaan.group(0):
        masalah.append(f"spasi teks isi bukan {fmt.SPASI}")
    for nomor in (1, 2, 3):
        isi = re.search(rf'<w:style\b[^>]*w:styleId="Heading{nomor}"[^>]*>(.*?)</w:style>', gaya, re.S)
        if not isi:
            masalah.append(f"gaya Heading{nomor} tidak ada")
            continue
        warna = re.findall(r'<w:color\b[^>]*w:val="([0-9A-Fa-f]{6})"', isi.group(1))
        if warna and any(w != "000000" for w in warna):
            masalah.append(f"judul Heading{nomor} tidak hitam")
        if f'<w:sz w:val="{fmt.UKURAN_PT * 2}"' not in isi.group(1):
            masalah.append(f"ukuran Heading{nomor} bukan {fmt.UKURAN_PT} pt")
    tautan = re.search(r'<w:style\b[^>]*w:styleId="Hyperlink"[^>]*>(.*?)</w:style>', gaya, re.S)
    if tautan and any(w != "000000" for w in re.findall(r'<w:color\b[^>]*w:val="([0-9A-Fa-f]{6})"', tautan.group(1))):
        masalah.append("tautan (Hyperlink) tidak hitam")
    return masalah


def periksa_sampul(arsip, xml, kategori):
    """Sampul: judul, logo (gambar), nama-NIM, fakultas, kampus, lalu tahun, berurutan."""
    if kategori not in JUDUL_SAMPUL:
        return []
    if not any(n.startswith("word/media/") for n in arsip.namelist()):
        return ["logo sampul tidak tertanam (assets/logo-kampus.png)"]
    urutan = [JUDUL_SAMPUL[kategori], "<w:drawing", *IDENTITAS_SAMPUL]
    posisi = [xml.find(x) for x in urutan]
    if -1 in posisi or posisi != sorted(posisi):
        return [f"urutan sampul salah atau tidak lengkap: {urutan}"]
    if not re.search(r">\d{4}<", xml[posisi[-1]:posisi[-1] + 1500]):
        return ["tahun tidak ada setelah nama kampus di sampul"]
    return []


def periksa_gaya(teks, gaya):
    """Daftar pustaka harus berbentuk gaya yang diminta: APA memakai inisial, MLA nama depan lengkap."""
    if gaya == "apa" and "Creswell, J. W." not in teks:
        return ["daftar pustaka bukan bentuk APA (inisial penulis 'Creswell, J. W.' tidak ada)"]
    if gaya == "mla" and ("Creswell, John" not in teks or "Creswell, J. W." in teks):
        return ["daftar pustaka bukan bentuk MLA (nama depan lengkap 'Creswell, John' tidak ada)"]
    return []


def periksa(kategori, gaya=GAYA_DEFAULT):
    """Kembalikan daftar masalah (kosong bila lolos)."""
    akhiran = "" if gaya == GAYA_DEFAULT else f"-{gaya}"  # sama dengan aturan nama berkas di tasks.py
    path = ROOT / "output" / f"{kategori}{akhiran}.docx"
    if not path.is_file():
        return [f"berkas tidak ada: {path}"]
    arsip = zipfile.ZipFile(path)
    xml = arsip.read("word/document.xml").decode("utf-8")
    teks = re.sub(r"<[^>]+>", "", xml)
    masalah = (periksa_font(arsip) + periksa_format(arsip) + periksa_sampul(arsip, xml, kategori)
               + periksa_gaya(teks, gaya))
    posisi = []
    for judul in BAGIAN[kategori]:
        idx = teks.find(judul)
        if idx < 0:
            masalah.append(f"bagian tidak ada: {judul}")
        posisi.append(idx)
    ada = [p for p in posisi if p >= 0]
    if ada != sorted(ada):
        masalah.append("urutan bagian salah")
    for kata in ("Creswell", "SAGE Publications"):
        if kata not in teks:
            masalah.append(f"sitasi/daftar pustaka tidak muncul: {kata}")
    if kategori == "tugas-akhir":
        if xml.count("TOC \\") < 3:
            masalah.append("field daftar isi/tabel/gambar kurang dari 3")
        if xml.count('w:type="page"') < MIN_PEMISAH_HALAMAN[kategori]:
            masalah.append("pemisah halaman kurang")
    return masalah


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("kategori", choices=sorted(BAGIAN))
    parser.add_argument("--gaya", choices=sorted(GAYA_SITASI), default=GAYA_DEFAULT)
    args = parser.parse_args(argv)
    masalah = periksa(args.kategori, args.gaya)
    for m in masalah:
        print(f"GAGAL: {m}", file=sys.stderr)
    if not masalah:
        print(f"OK: struktur {args.kategori} ({args.gaya}) lengkap")
    return 1 if masalah else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
