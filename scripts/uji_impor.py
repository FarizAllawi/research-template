"""Uji perintah `impor` pada salinan proyek di folder sementara (dipakai CI; boleh dijalankan manual).

Prasyarat: Pandoc terpasang dan output/makalah.docx, output/jurnal.docx, output/tugas-akhir.docx sudah
dibuat (python3 tasks.py makalah / jurnal / tugas-akhir). Keluar dengan kode 1 bila ada uji yang gagal.
"""
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scripts import impor_docx  # noqa: E402

gagal = []


def periksa(kondisi, pesan):
    print(("OK    " if kondisi else "GAGAL ") + pesan)
    if not kondisi:
        gagal.append(pesan)


def salin_proyek(tujuan):
    for nama in ("draft", "pandoc", "assets", "refs"):
        shutil.copytree(ROOT / nama, tujuan / nama)
    return tujuan


def gabung(folder):
    return "\n".join(p.read_text(encoding="utf-8") for p in sorted(Path(folder).glob("*.md")))


def ubah_dokumen(sumber, tujuan, sisip_awal="", sisip_sect=""):
    """Salin docx dengan paragraf/pengaturan tambahan (untuk meniru dokumen Word yang rumit)."""
    with zipfile.ZipFile(sumber) as z, zipfile.ZipFile(tujuan, "w", zipfile.ZIP_DEFLATED) as h:
        for info in z.infolist():
            data = z.read(info.filename)
            if info.filename == "word/document.xml":
                xml = data.decode("utf-8")
                xml = re.sub(r"(<w:body>)", lambda m: m.group(1) + sisip_awal, xml, count=1)
                xml = xml[:xml.rfind("</w:sectPr>")] + sisip_sect + xml[xml.rfind("</w:sectPr>"):]
                data = xml.encode("utf-8")
            h.writestr(info, data)


def uji_impor_dasar(pandoc, akar):
    for kategori, harus in (("tugas-akhir", "BAB I PENDAHULUAN"), ("jurnal", "ABSTRAK"), ("makalah", "BAB I PENDAHULUAN")):
        folder = akar / "draft" / kategori
        laporan = impor_docx.impor(ROOT / "output" / f"{kategori}.docx", kategori, akar, pandoc, stempel=f"u-{kategori}")
        berkas = sorted(p.name for p in folder.glob("*.md"))
        periksa((folder.parent / f"{kategori}.bak-u-{kategori}").is_dir(), f"{kategori}: naskah lama dicadangkan")
        periksa(harus in gabung(folder), f"{kategori}: isi diimpor ({harus})")
        periksa("Tidak terbawa" in "\n".join(laporan), f"{kategori}: laporan memuat bagian 'Tidak terbawa'")
        if kategori == "tugas-akhir":
            periksa("00-awal.md" in berkas and len(berkas) > 5, f"tugas-akhir: dipecah per bab ({len(berkas)} berkas)")
            periksa(any("lampiran" in b for b in berkas) and any("bab-i-pendahuluan" in b for b in berkas),
                    "tugas-akhir: nama berkas memuat judul bab")
            periksa(any((akar / "assets").glob("impor-*/media/*")), "tugas-akhir: gambar diekstrak ke assets/impor-*/")
            periksa(any("Gambar: 1 berkas" in b for b in laporan), "tugas-akhir: hitungan gambar hanya berkas")
            naskah = gabung(folder)
            periksa("assets/impor-" in naskah and "assets\\impor" not in naskah and "\\media" not in naskah,
                    "tugas-akhir: jalur gambar di naskah memakai garis miring /")
        else:
            periksa(berkas == ["naskah.md"], f"{kategori}: satu berkas naskah.md")
        # Hasil impor harus bisa dibangun lagi menjadi docx dengan format hasil impor.
        keluar = akar / f"balik-{kategori}.docx"
        hasil = subprocess.run([pandoc, *map(str, sorted(folder.glob("*.md"))), "--reference-doc",
                                str(akar / "pandoc" / "reference.docx"), "--resource-path", str(akar),
                                "-o", str(keluar)], capture_output=True, text=True, encoding="utf-8", cwd=akar)
        periksa(hasil.returncode == 0 and keluar.is_file(), f"{kategori}: hasil impor bisa dibangun lagi ({hasil.stderr.strip()[:80]})")


def uji_dokumen_rumit(pandoc, akar):
    toc = ('<w:p><w:pPr><w:pStyle w:val="TOC1"/></w:pPr><w:r><w:t>BAB ZZ BARIS DAFTAR ISI ....... 9</w:t></w:r></w:p>')
    plugin = ('<w:p><w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve"> ADDIN CSL_CITATION {} '
              '</w:instrText></w:r><w:r><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:t>(Sitasi plugin)</w:t></w:r>'
              '<w:r><w:fldChar w:fldCharType="end"/></w:r></w:p>')
    rumit = akar / "rumit.docx"
    ubah_dokumen(ROOT / "output" / "tugas-akhir.docx", rumit, sisip_awal=toc + plugin,
                 sisip_sect='<w:pgNumType w:fmt="lowerRoman"/>')
    laporan = "\n".join(impor_docx.impor(rumit, "tugas-akhir", akar, pandoc, stempel="rumit"))
    naskah = gabung(akar / "draft" / "tugas-akhir")
    periksa("BARIS DAFTAR ISI" not in naskah, "dokumen rumit: paragraf daftar isi (TOC1) dibuang dari naskah")
    periksa("paragraf daftar isi" in laporan, "dokumen rumit: laporan menyebut paragraf daftar isi")
    periksa("CSL_CITATION" in laporan and "[@kunci]" in laporan, "dokumen rumit: laporan menyebut sitasi plugin")
    periksa("Nomor halaman" in laporan, "dokumen rumit: laporan menyebut nomor halaman romawi")
    periksa("Sitasi plugin" in naskah, "dokumen rumit: teks sitasi plugin tetap ada sebagai teks biasa")


def uji_mode_dan_galat(pandoc, akar):
    ref = akar / "pandoc" / "reference.docx"
    ref_sebelum = ref.read_bytes() if ref.exists() else None
    draft_sebelum = gabung(akar / "draft" / "jurnal")
    impor_docx.impor(ROOT / "output" / "makalah.docx", "jurnal", akar, pandoc, hanya="format", stempel="f")
    periksa(gabung(akar / "draft" / "jurnal") == draft_sebelum, "--hanya format: naskah tidak berubah")
    periksa(ref.read_bytes() != ref_sebelum, "--hanya format: reference.docx berubah")
    ref_tengah = ref.read_bytes()
    impor_docx.impor(ROOT / "output" / "makalah.docx", "makalah", akar, pandoc, hanya="isi", stempel="i")
    periksa(ref.read_bytes() == ref_tengah, "--hanya isi: reference.docx tidak berubah")

    palsu = akar / "palsu.docx"
    palsu.write_text("bukan zip", encoding="utf-8")
    kosong = akar / "kosong.docx"
    with zipfile.ZipFile(kosong, "w") as z:
        z.writestr("halo.txt", "x")
    rusak = akar / "rusak.docx"
    with zipfile.ZipFile(rusak, "w") as z:
        z.writestr("word/document.xml", "<bukan-xml")
    (akar / "templat.dotx").write_bytes(b"x")
    draft_makalah = gabung(akar / "draft" / "makalah")
    for nama, kategori in (("palsu.docx", "makalah"), ("kosong.docx", "makalah"), ("rusak.docx", "makalah"),
                           ("templat.dotx", "makalah"), ("tidak-ada.docx", "makalah"), ("palsu.docx", "skripsi")):
        try:
            impor_docx.impor(akar / nama, kategori, akar, pandoc, stempel="galat")
            periksa(False, f"galat: {nama} ({kategori}) seharusnya ditolak")
        except impor_docx.ImporError:
            periksa(True, f"galat: {nama} ({kategori}) ditolak dengan pesan jelas")
    periksa(gabung(akar / "draft" / "makalah") == draft_makalah, "galat: naskah tidak tersentuh saat impor gagal")
    periksa(not (akar / "draft" / "makalah.bak-galat").exists(), "galat: tidak ada cadangan sisa saat impor gagal")


def main():
    pandoc = shutil.which("pandoc")
    if not pandoc:
        print("Pandoc belum terpasang.", file=sys.stderr)
        return 2
    for kategori in impor_docx.KATEGORI:
        if not (ROOT / "output" / f"{kategori}.docx").is_file():
            print(f"output/{kategori}.docx belum ada. Jalankan: python3 tasks.py {kategori}", file=sys.stderr)
            return 2
    with tempfile.TemporaryDirectory() as folder:
        akar = salin_proyek(Path(folder) / "proyek")
        uji_impor_dasar(pandoc, akar)
        uji_dokumen_rumit(pandoc, salin_proyek(Path(folder) / "proyek-rumit"))
        uji_mode_dan_galat(pandoc, salin_proyek(Path(folder) / "proyek-mode"))
    print(f"\n{len(gagal)} uji gagal" if gagal else "\nSemua uji impor lolos")
    return 1 if gagal else 0


if __name__ == "__main__":
    sys.exit(main())
