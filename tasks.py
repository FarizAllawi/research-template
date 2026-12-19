"""Pelari tugas lintas platform (Windows, macOS, Linux). Hanya memakai pustaka standar Python.

Pemakaian:
    python3 tasks.py <perintah>        (Windows: py tasks.py <perintah>)

Perintah:
    setup             buat .venv dan pasang paket dari requirements.txt (sekali saja)
    makalah           gabungkan draft/makalah/*.md     -> output/makalah.docx
    jurnal            gabungkan draft/jurnal/*.md      -> output/jurnal.docx
    tugas-akhir       gabungkan draft/tugas-akhir/*.md -> output/tugas-akhir.docx
                      (alias: skripsi, tesis)
    Ketiganya menerima --gaya apa|mla (default apa); gaya mla menulis output/<kategori>-mla.docx.
    reference         buat pandoc/reference.docx (sekali saja)
    impor             impor .docx: format -> pandoc/reference.docx, isi -> draft/<kategori>/ (cadangan otomatis)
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
sys.path.insert(0, str(ROOT))
from scripts import impor_docx, reference_docx  # noqa: E402  (impor dokumen; format reference.docx)
DRAFT = Path("draft")
KATEGORI = ("makalah", "jurnal", "tugas-akhir")  # satu folder di draft/ per kategori naskah
BIB = Path("refs/library.bib")
GAYA_SITASI = {"apa": Path("pandoc/apa.csl"), "mla": Path("pandoc/mla.csl")}  # APA 7 dan MLA 9
GAYA_DEFAULT = "apa"  # ubah ke "mla" bila proyek ini memakai MLA; atau pakai --gaya mla per perintah
REFDOC = Path("pandoc/reference.docx")
VENV = Path(".venv")
REQUIREMENTS = Path("requirements.txt")

MAKS_USIA_DEFAULT = 5  # tahun; samakan dengan aturan dosen/kampus

INSTALL_HINT = {
    "Darwin": "brew install pandoc",
    "Windows": "winget install --id JohnMacFarlane.Pandoc",
    "Linux": "sudo pacman -S pandoc   (Arch)  |  sudo apt install pandoc   (Debian/Ubuntu)",
}


def _jalankan(cmd):
    """Jalankan perintah dari akar proyek dan kembalikan kode keluarnya."""
    return subprocess.run(cmd, cwd=ROOT).returncode


def _python_venv():
    """Path interpreter Python di .venv (Windows: Scripts/python.exe), atau None bila belum dibuat."""
    sub = Path("Scripts") / "python.exe" if platform.system() == "Windows" else Path("bin") / "python"
    path = ROOT / VENV / sub
    return path if path.exists() else None


def _cari_pandoc():
    path = shutil.which("pandoc")
    if path:
        return path
    hint = INSTALL_HINT.get(platform.system(), "lihat https://pandoc.org/installing.html")
    print("Pandoc belum terpasang.", file=sys.stderr)
    print(f"Pasang dengan:  {hint}", file=sys.stderr)
    print("Lalu buka terminal baru dan ulangi perintah ini.", file=sys.stderr)
    return None


def cmd_setup(_args):
    if _python_venv() is None:
        print(f"Membuat lingkungan Python di {VENV}/ ...")
        code = _jalankan([sys.executable, "-m", "venv", str(VENV)])
        if code != 0:
            print("Gagal membuat venv. Di Debian/Ubuntu pasang dulu:  sudo apt install python3-venv",
                  file=sys.stderr)
            return code
    py = _python_venv()
    if py is None:
        print(f"Interpreter tidak ditemukan di {VENV}/. Hapus folder itu lalu coba lagi.", file=sys.stderr)
        return 2
    print(f"Memasang paket dari {REQUIREMENTS} ...")
    code = _jalankan([str(py), "-m", "pip", "install", "-r", str(REQUIREMENTS)])
    if code == 0:
        print("Selesai. Lingkungan siap; perintah analisis otomatis memakai .venv.")
    return code


def cmd_reference(args):
    pandoc = _cari_pandoc()
    if not pandoc:
        return 2
    if (ROOT / REFDOC).exists() and not getattr(args, "paksa", False):
        print(f"{REFDOC} sudah ada (tidak ditimpa). Pakai --paksa untuk membuat ulang.")
        return 0
    code = _jalankan([pandoc, "-o", str(REFDOC), "--print-default-data-file", "reference.docx"])
    if code == 0:
        reference_docx.terapkan(ROOT / REFDOC)
        print(f"Dibuat: {REFDOC} (font {reference_docx.FONT} {reference_docx.UKURAN_PT} pt, "
              f"spasi {reference_docx.SPASI}, margin kiri-atas-kanan-bawah "
              + "-".join(str(reference_docx.MARGIN_CM[s]) for s in ("kiri", "atas", "kanan", "bawah")) + " cm, A4).")
        print("Buka di ONLYOFFICE/Word untuk menyesuaikan, lalu simpan dengan nama sama.")
    return code


def _bangun_docx(args, masukan, keluaran, folder_sumber):
    """Jalankan Pandoc: gabungkan berkas `masukan` (berurutan) menjadi `keluaran` (.docx)."""
    pandoc = _cari_pandoc()
    if not pandoc:
        return 2
    if not (ROOT / REFDOC).exists():
        code = cmd_reference(args)
        if code != 0:
            return code
    (ROOT / keluaran).parent.mkdir(parents=True, exist_ok=True)
    resource_path = os.pathsep.join([*folder_sumber, "."])  # ';' di Windows, ':' di macOS/Linux
    code = _jalankan([
        pandoc, *[str(m) for m in masukan],
        "--citeproc",
        f"--bibliography={BIB}",
        f"--csl={GAYA_SITASI[args.gaya]}",
        f"--reference-doc={REFDOC}",
        f"--resource-path={resource_path}",
        "-o", str(keluaran),
    ])
    if code == 0:
        print(f"Selesai: {keluaran}")
    return code


def cmd_naskah(args):
    """Gabungkan draft/<kategori>/*.md (berurutan nama) menjadi output/<kategori>.docx."""
    folder = DRAFT / args.kategori
    berkas = sorted((ROOT / folder).glob("*.md"))
    if not berkas:
        print(f"Tidak ada berkas .md di {folder}/ (folder sudah dihapus atau kosong?)", file=sys.stderr)
        return 2
    print("Menggabungkan:", ", ".join(b.name for b in berkas))
    # Gaya bawaan memakai nama polos; gaya lain diberi akhiran supaya tidak saling menimpa.
    akhiran = "" if args.gaya == GAYA_DEFAULT else f"-{args.gaya}"
    return _bangun_docx(args, [folder / b.name for b in berkas],
                        Path("output") / f"{args.kategori}{akhiran}.docx", [str(folder)])


def cmd_impor(args):
    pandoc = _cari_pandoc()
    if not pandoc:
        return 2
    try:
        for baris in impor_docx.impor(args.dokumen, args.kategori, ROOT, pandoc, hanya=args.hanya):
            print(baris)
    except impor_docx.ImporError as galat:
        print(f"Impor gagal: {galat}", file=sys.stderr)
        return 1
    return 0


def cmd_cek(args):
    return _jalankan([
        sys.executable, "-I", "scripts/cek_tahun.py", str(BIB),
        "--tahun", str(args.tahun), "--maks", str(args.maks),
    ])


def cmd_analisis(_args):
    py = _python_venv()
    if py is None:
        print("Lingkungan Python belum dibuat. Jalankan dulu:  python3 tasks.py setup", file=sys.stderr)
        print("(Windows: py tasks.py setup)", file=sys.stderr)
        return 2
    return _jalankan([str(py), "-I", "analisis/contoh_analisis.py"])


def main(argv):
    # Konsol Windows lama memakai pengodean non-UTF-8; paksa UTF-8 agar teks Indonesia aman.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="perintah", required=True)
    sub.add_parser("setup", help="buat .venv dan pasang requirements.txt").set_defaults(fn=cmd_setup)
    for kategori in KATEGORI:
        alias = ["skripsi", "tesis"] if kategori == "tugas-akhir" else []
        p = sub.add_parser(kategori, aliases=alias, help=f"draft/{kategori}/*.md -> output/{kategori}.docx")
        p.add_argument("--gaya", choices=sorted(GAYA_SITASI), default=GAYA_DEFAULT,
                       help=f"gaya sitasi (default: {GAYA_DEFAULT})")
        p.set_defaults(fn=cmd_naskah, kategori=kategori)
    ref = sub.add_parser("reference", help="buat pandoc/reference.docx (font, ukuran, spasi, margin)")
    ref.add_argument("--paksa", action="store_true", help="buat ulang meski sudah ada (menimpa pengaturan manual)")
    ref.set_defaults(fn=cmd_reference)
    imp = sub.add_parser("impor", help="impor .docx: format -> reference.docx, isi -> draft/<kategori>/")
    imp.add_argument("dokumen", help="berkas .docx sumber (template kampus, makalah lama, dst.)")
    imp.add_argument("--kategori", required=True, choices=KATEGORI, help="kategori naskah tujuan")
    imp.add_argument("--hanya", choices=["semua", "format", "isi"], default="semua",
                     help="semua (bawaan), format saja (template kampus), atau isi saja (naskah lama)")
    imp.set_defaults(fn=cmd_impor)
    cek = sub.add_parser("cek-referensi", help="periksa usia dan status referensi")
    cek.add_argument("--tahun", type=int, default=date.today().year, help="tahun penulisan (default: tahun ini)")
    cek.add_argument("--maks", type=int, default=MAKS_USIA_DEFAULT, help="usia maksimum sumber (tahun)")
    cek.set_defaults(fn=cmd_cek)
    sub.add_parser("analisis", help="jalankan analisis/contoh_analisis.py").set_defaults(fn=cmd_analisis)

    args = parser.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
