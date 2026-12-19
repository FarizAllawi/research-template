"""Buat ulang __test__/fixtures/*.docx dari isi contoh template.

Jalankan dari checkout bersih (naskah di draft/ belum Anda ubah):  python3 __test__/buat_fixtures.py
Fixture hanya berisi teks contoh template, tanpa data pribadi, karena repositori ini publik.
"""
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import helpers  # noqa: E402


def main():
    helpers.FIXTURES.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as folder:
        akar = helpers.salin_proyek(Path(folder) / "proyek", draft_bersih=False)
        for kategori in helpers.KATEGORI:
            shutil.copy2(helpers.bangun(akar, kategori), helpers.FIXTURES / f"{kategori}.docx")
            print(f"fixtures/{kategori}.docx")
        # Dokumen "rumit": entri daftar isi bergaya TOC1, sitasi plugin (field ADDIN), nomor halaman romawi.
        helpers.ubah_dokumen(helpers.FIXTURES / "tugas-akhir.docx", helpers.FIXTURES / "rumit.docx",
                             sisip_awal=helpers.PARAGRAF_TOC + helpers.PARAGRAF_PLUGIN, sisip_sect=helpers.ROMAWI)
        print("fixtures/rumit.docx")


if __name__ == "__main__":
    main()
