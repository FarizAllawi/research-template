"""Periksa struktur output/<kategori>.docx (dipakai CI; boleh dijalankan manual).

Pemakaian:  python3 scripts/cek_docx.py <makalah|jurnal|tugas-akhir> [--gaya apa|mla]

Memastikan font gaya Times New Roman, bagian wajib ada dan berurutan, sitasi dan daftar pustaka muncul, dan untuk
tugas-akhir: field daftar isi/tabel/gambar serta pemisah halaman. Keluar dengan kode 1 bila gagal.
"""
import argparse
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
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
    masalah = periksa_font(arsip) + periksa_gaya(teks, gaya)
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
