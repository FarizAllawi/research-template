"""Tandai referensi di file .bib yang melewati batas usia atau belum terverifikasi.

Pemakaian:
    python3 -I scripts/cek_tahun.py refs/library.bib --tahun 2026 --maks 5

Aturan: sumber dianggap lolos bila year >= tahun - maks (2026 - 5 = 2021).
Keluar dengan kode 1 bila ada entri yang melanggar batas usia atau tanpa tahun.
"""
import argparse
import re
import sys
from pathlib import Path

ENTRY_RE = re.compile(r"^@(\w+)\s*\{\s*([^,\s]+)\s*,", re.M)
YEAR_RE = re.compile(r"^\s*year\s*=\s*[{\"]?\s*(\d{4})", re.M | re.I)
NOTE_RE = re.compile(r"^\s*note\s*=\s*\{(.*?)\}\s*,?\s*$", re.M | re.I)
UNVERIFIED_TAGS = ("[belum diverifikasi]", "[abstrak saja]")


def parse_entries(text):
    """Pisahkan teks .bib menjadi daftar (jenis, kunci, isi)."""
    matches = list(ENTRY_RE.finditer(text))
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        yield m.group(1).lower(), m.group(2), text[m.end():end]


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("bib", type=Path)
    parser.add_argument("--tahun", type=int, required=True, help="tahun penulisan")
    parser.add_argument("--maks", type=int, default=5, help="usia maksimum sumber (tahun)")
    args = parser.parse_args(argv)

    if not args.bib.is_file():
        print(f"Berkas tidak ditemukan: {args.bib}", file=sys.stderr)
        return 2

    batas = args.tahun - args.maks
    text = args.bib.read_text(encoding="utf8")
    total = old = missing = unverified = 0
    for kind, key, body in parse_entries(text):
        if kind in ("comment", "string", "preamble"):
            continue
        total += 1
        year = YEAR_RE.search(body)
        note = NOTE_RE.search(body)
        if not year:
            missing += 1
            print(f"  TANPA TAHUN  {key}")
        elif int(year.group(1)) < batas:
            old += 1
            print(f"  TERLALU LAMA {key} ({year.group(1)} < {batas})")
        if note is None or any(t in note.group(1).lower() for t in UNVERIFIED_TAGS) or "[" not in note.group(1):
            unverified += 1
            print(f"  BELUM DIBACA PENUH {key} (cek field note)")

    print(f"{total} entri | batas tahun >= {batas} | terlalu lama: {old} | "
          f"tanpa tahun: {missing} | belum dibaca penuh: {unverified}")
    return 1 if (old or missing) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
