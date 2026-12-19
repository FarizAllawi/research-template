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
    cek-referensi     tandai referensi yang terlalu lama atau belum dibaca penuh
    analisis          jalankan analisis/contoh_analisis.py (ganti dengan analisis Anda)
"""
import argparse
import os
import platform
import re
import shutil
import subprocess
import sys
import zipfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DRAFT = Path("draft")
KATEGORI = ("makalah", "jurnal", "tugas-akhir")  # satu folder di draft/ per kategori naskah
BIB = Path("refs/library.bib")
GAYA_SITASI = {"apa": Path("pandoc/apa.csl"), "mla": Path("pandoc/mla.csl")}  # APA 7 dan MLA 9
GAYA_DEFAULT = "apa"  # ubah ke "mla" bila proyek ini memakai MLA; atau pakai --gaya mla per perintah
REFDOC = Path("pandoc/reference.docx")
VENV = Path(".venv")
REQUIREMENTS = Path("requirements.txt")

MAKS_USIA_DEFAULT = 5  # tahun; samakan dengan aturan dosen/kampus
FONT = "Times New Roman"  # font semua gaya di pandoc/reference.docx (kode tetap monospace)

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


def _tulis_ulang_font(path, font):
    """Ganti font semua gaya dan font tema di .docx `path` menjadi `font`. Font kode (Consolas) dipertahankan."""
    rfonts = re.compile(r"<w:rfonts\b[^>]*/>", re.IGNORECASE)
    tema = re.compile(r"(<a:(?:major|minor)Font>\s*)<a:latin [^>]*/>")
    penuh = (f'<w:rFonts w:ascii="{font}" w:hAnsi="{font}" w:eastAsia="{font}" w:cs="{font}"/>')
    sementara = path.with_suffix(".tmp")
    with zipfile.ZipFile(path) as sumber, zipfile.ZipFile(sementara, "w", zipfile.ZIP_DEFLATED) as hasil:
        for info in sumber.infolist():
            data = sumber.read(info.filename)
            if info.filename == "word/styles.xml":
                xml = rfonts.sub(lambda m: m.group(0) if "Consolas" in m.group(0) else penuh, data.decode("utf-8"))
                data = xml.encode("utf-8")
            elif info.filename.startswith("word/theme/") and info.filename.endswith(".xml"):
                data = tema.sub(rf'\1<a:latin typeface="{font}"/>', data.decode("utf-8")).encode("utf-8")
            hasil.writestr(info, data)
    sementara.replace(path)


def cmd_reference(_args):
    pandoc = _cari_pandoc()
    if not pandoc:
        return 2
    if (ROOT / REFDOC).exists():
        print(f"{REFDOC} sudah ada (tidak ditimpa).")
        return 0
    code = _jalankan([pandoc, "-o", str(REFDOC), "--print-default-data-file", "reference.docx"])
    if code == 0:
        _tulis_ulang_font(ROOT / REFDOC, FONT)
        print(f"Dibuat: {REFDOC} (font {FONT}). Buka di ONLYOFFICE/Word, atur gayanya, lalu simpan dengan nama sama.")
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
