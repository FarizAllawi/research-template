"""Periksa struktur output/<kategori>.docx (dipakai CI; boleh dijalankan manual).

Pemakaian:  python3 scripts/cek_docx.py <makalah|jurnal|tugas-akhir>

Memastikan bagian wajib ada dan berurutan, sitasi dan daftar pustaka muncul, dan untuk
tugas-akhir: field daftar isi/tabel/gambar serta pemisah halaman. Keluar dengan kode 1 bila gagal.
"""
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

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


def periksa(kategori):
    """Kembalikan daftar masalah (kosong bila lolos)."""
    path = ROOT / "output" / f"{kategori}.docx"
    if not path.is_file():
        return [f"berkas tidak ada: {path}"]
    xml = zipfile.ZipFile(path).read("word/document.xml").decode("utf-8")
    teks = re.sub(r"<[^>]+>", "", xml)
    masalah = []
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
    if len(argv) != 1 or argv[0] not in BAGIAN:
        print(__doc__, file=sys.stderr)
        return 2
    masalah = periksa(argv[0])
    for m in masalah:
        print(f"GAGAL: {m}", file=sys.stderr)
    if not masalah:
        print(f"OK: struktur {argv[0]} lengkap")
    return 1 if masalah else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
