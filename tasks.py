"""Pelari tugas lintas platform (Windows, macOS, Linux). Hanya memakai pustaka standar Python.

Pemakaian:
    python3 tasks.py <perintah>        (Windows: py tasks.py <perintah>)

Perintah:
    docx              draft/naskah.md -> output/naskah.docx
    reference         buat pandoc/reference.docx (sekali saja)
    cek-referensi     tandai referensi yang terlalu lama atau belum dibaca penuh
    analisis          jalankan analisis/contoh_analisis.py (ganti dengan analisis Anda)
"""
import argparse
import os
import platform
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
NASKAH = Path("draft/naskah.md")
BIB = Path("refs/library.bib")
CSL = Path("pandoc/apa.csl")
REFDOC = Path("pandoc/reference.docx")
OUT = Path("output/naskah.docx")

MAKS_USIA_DEFAULT = 5  # tahun; samakan dengan aturan dosen/kampus

INSTALL_HINT = {
    "Darwin": "brew install pandoc",
    "Windows": "winget install --id JohnMacFarlane.Pandoc",
    "Linux": "sudo pacman -S pandoc   (Arch)  |  sudo apt install pandoc   (Debian/Ubuntu)",
}


def _jalankan(cmd):
    """Jalankan perintah dari akar proyek dan kembalikan kode keluarnya."""
    return subprocess.run(cmd, cwd=ROOT).returncode


def _cari_pandoc():
    path = shutil.which("pandoc")
    if path:
        return path
    hint = INSTALL_HINT.get(platform.system(), "lihat https://pandoc.org/installing.html")
    print("Pandoc belum terpasang.", file=sys.stderr)
    print(f"Pasang dengan:  {hint}", file=sys.stderr)
    print("Lalu buka terminal baru dan ulangi perintah ini.", file=sys.stderr)
    return None


def cmd_reference(_args):
    pandoc = _cari_pandoc()
    if not pandoc:
        return 2
    if (ROOT / REFDOC).exists():
        print(f"{REFDOC} sudah ada (tidak ditimpa).")
        return 0
    code = _jalankan([pandoc, "-o", str(REFDOC), "--print-default-data-file", "reference.docx"])
    if code == 0:
        print(f"Dibuat: {REFDOC}. Buka di ONLYOFFICE/Word, atur gayanya, lalu simpan dengan nama sama.")
    return code


def cmd_docx(args):
    pandoc = _cari_pandoc()
    if not pandoc:
        return 2
    if not (ROOT / REFDOC).exists():
        code = cmd_reference(args)
        if code != 0:
            return code
    (ROOT / OUT).parent.mkdir(parents=True, exist_ok=True)
    resource_path = os.pathsep.join(["draft", "."])  # ';' di Windows, ':' di macOS/Linux
    code = _jalankan([
        pandoc, str(NASKAH),
        "--citeproc",
        f"--bibliography={BIB}",
        f"--csl={CSL}",
        f"--reference-doc={REFDOC}",
        f"--resource-path={resource_path}",
        "-o", str(OUT),
    ])
    if code == 0:
        print(f"Selesai: {OUT}")
    return code


def cmd_cek(args):
    return _jalankan([
        sys.executable, "-I", "scripts/cek_tahun.py", str(BIB),
        "--tahun", str(args.tahun), "--maks", str(args.maks),
    ])


def cmd_analisis(_args):
    return _jalankan([sys.executable, "-I", "analisis/contoh_analisis.py"])


def main(argv):
    # Konsol Windows lama memakai pengodean non-UTF-8; paksa UTF-8 agar teks Indonesia aman.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="perintah", required=True)
    sub.add_parser("docx", help="naskah.md -> output/naskah.docx").set_defaults(fn=cmd_docx)
    sub.add_parser("reference", help="buat pandoc/reference.docx").set_defaults(fn=cmd_reference)
    cek = sub.add_parser("cek-referensi", help="periksa usia dan status referensi")
    cek.add_argument("--tahun", type=int, default=date.today().year, help="tahun penulisan (default: tahun ini)")
    cek.add_argument("--maks", type=int, default=MAKS_USIA_DEFAULT, help="usia maksimum sumber (tahun)")
    cek.set_defaults(fn=cmd_cek)
    sub.add_parser("analisis", help="jalankan analisis/contoh_analisis.py").set_defaults(fn=cmd_analisis)

    args = parser.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
