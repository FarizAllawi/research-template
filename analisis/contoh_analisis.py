"""Contoh kerangka analisis: baca CSV di data/raw/, hitung ringkasan per kelompok, cetak tabel.

Ini hanya contoh bentuk alur kerja. Ganti isinya dengan analisis penelitian Anda
(bisa juga skrip R, Julia, dsb.; cukup letakkan di folder analisis/).

Prinsip yang dianjurkan:
- Baca data mentah dari data/raw/ dan JANGAN mengubahnya.
- Tulis hasil olahan ke tempat lain (mis. output/ atau data/processed/).
- Setiap angka di naskah harus bisa ditelusuri ke skrip ini.

Jalankan:  python3 tasks.py analisis        (Windows: py tasks.py analisis)
"""
import csv
import statistics
import sys
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data" / "raw" / "contoh_data.csv"


def baca_per_kelompok(path):
    """Kembalikan {kelompok: [nilai, ...]} dari CSV berkolom `kelompok` dan `nilai`."""
    kelompok = {}
    with path.open(newline="", encoding="utf-8") as f:
        for baris in csv.DictReader(f):
            kelompok.setdefault(baris["kelompok"], []).append(float(baris["nilai"]))
    return kelompok


def tabel_markdown(kelompok):
    """Buat tabel ringkasan Markdown (n, rerata, simpangan baku) yang siap ditempel ke naskah."""
    baris = ["| Kelompok | n | Rerata | Simpangan baku |", "|---|--:|--:|--:|"]
    for nama in sorted(kelompok):
        nilai = kelompok[nama]
        sd = statistics.stdev(nilai) if len(nilai) > 1 else float("nan")
        baris.append(f"| {nama} | {len(nilai)} | {statistics.mean(nilai):.2f} | {sd:.2f} |")
    return "\n".join(baris)


def main():
    if not DATA.is_file():
        print(f"Data tidak ditemukan: {DATA}", file=sys.stderr)
        return 2
    print(tabel_markdown(baca_per_kelompok(DATA)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
