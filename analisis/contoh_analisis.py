"""Contoh kerangka analisis: baca CSV di data/raw/, hitung ringkasan per kelompok, cetak tabel.

Ini hanya contoh bentuk alur kerja. Ganti isinya dengan analisis penelitian Anda
(bisa juga skrip R, Julia, dsb.; cukup letakkan di folder analisis/).

Skrip ini memakai pandas dari lingkungan Python proyek (.venv), jadi siapkan dulu:
    python3 tasks.py setup          (Windows: py tasks.py setup)
Lalu jalankan:
    python3 tasks.py analisis       (Windows: py tasks.py analisis)

Prinsip yang dianjurkan:
- Baca data mentah dari data/raw/ dan JANGAN mengubahnya.
- Tulis hasil olahan ke tempat lain (mis. output/ atau data/processed/).
- Setiap angka di naskah harus bisa ditelusuri ke skrip ini.
- Paket baru ditambahkan ke requirements.txt, bukan dipasang manual ke Python sistem.
"""
import sys
from pathlib import Path

import pandas as pd

DATA = Path(__file__).resolve().parent.parent / "data" / "raw" / "contoh_data.csv"


def ringkasan_per_kelompok(df):
    """Kembalikan DataFrame n, rerata, dan simpangan baku `nilai` per `kelompok`."""
    return df.groupby("kelompok")["nilai"].agg(n="count", rerata="mean", sd="std").reset_index()


def tabel_markdown(ringkasan):
    """Ubah ringkasan menjadi tabel Markdown yang siap ditempel ke naskah."""
    baris = ["| Kelompok | n | Rerata | Simpangan baku |", "|---|--:|--:|--:|"]
    for r in ringkasan.itertuples(index=False):
        baris.append(f"| {r.kelompok} | {r.n} | {r.rerata:.2f} | {r.sd:.2f} |")
    return "\n".join(baris)


def main():
    if not DATA.is_file():
        print(f"Data tidak ditemukan: {DATA}", file=sys.stderr)
        return 2
    df = pd.read_csv(DATA)
    print(tabel_markdown(ringkasan_per_kelompok(df)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
