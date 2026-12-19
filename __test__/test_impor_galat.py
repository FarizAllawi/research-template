"""Penanganan galat dan mode --hanya pada `impor`: berkas bermasalah ditolak tanpa menyentuh apa pun."""
import shutil
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

import helpers
from scripts import impor_docx

PANDOC = shutil.which("pandoc")
SUMBER = helpers.FIXTURES / "makalah.docx"
KASUS_DITOLAK = (  # (nama berkas, kategori, bagian pesan yang diharapkan)
    ("palsu.docx", "makalah", "bukan .docx"),
    ("kosong.docx", "makalah", "word/document.xml"),
    ("rusak.docx", "makalah", "Pandoc gagal"),
    ("templat.dotx", "makalah", ".dotx"),
    ("naskah.doc", "makalah", "Hanya .docx"),
    ("tidak-ada.docx", "makalah", "tidak ditemukan"),
    ("makalah.docx", "skripsi", "Kategori tidak dikenal"),
)


@unittest.skipUnless(PANDOC, "Pandoc belum terpasang")
class TestImporPenolakan(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.akar = helpers.salin_proyek(Path(cls.folder.name) / "proyek")
        shutil.copy2(SUMBER, cls.akar / "makalah.docx")
        (cls.akar / "palsu.docx").write_text("bukan zip", encoding="utf-8")
        (cls.akar / "templat.dotx").write_bytes(b"x")
        (cls.akar / "naskah.doc").write_bytes(b"x")
        with zipfile.ZipFile(cls.akar / "kosong.docx", "w") as z:
            z.writestr("halo.txt", "x")
        with zipfile.ZipFile(cls.akar / "rusak.docx", "w") as z:
            z.writestr("word/document.xml", "<bukan-xml")
        cls.draft_sebelum = helpers.baca_naskah(cls.akar / "draft" / "makalah")

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def test_berkas_bermasalah_ditolak_dengan_pesan_jelas(self):
        for nama, kategori, pesan in KASUS_DITOLAK:
            with self.subTest(berkas=nama, kategori=kategori):
                with self.assertRaises(impor_docx.ImporError) as konteks:
                    impor_docx.impor(self.akar / nama, kategori, self.akar, PANDOC, stempel="galat")
                self.assertIn(pesan, str(konteks.exception))

    def test_impor_gagal_tidak_menyentuh_apa_pun(self):
        for nama, kategori, _ in KASUS_DITOLAK:
            with self.subTest(berkas=nama):
                try:
                    impor_docx.impor(self.akar / nama, kategori, self.akar, PANDOC, stempel="galat")
                except impor_docx.ImporError:
                    pass
        self.assertEqual(helpers.baca_naskah(self.akar / "draft" / "makalah"), self.draft_sebelum)
        self.assertFalse((self.akar / "draft" / "makalah.bak-galat").exists(), "ada cadangan sisa")
        self.assertFalse((self.akar / "pandoc" / "reference.docx").exists(), "reference.docx ikut dibuat")
        self.assertFalse(list((self.akar / "assets").glob("impor-*")), "gambar impor tertinggal")


@unittest.skipUnless(PANDOC, "Pandoc belum terpasang")
class TestImporMode(unittest.TestCase):
    """--hanya format hanya menyentuh pandoc/reference.docx; --hanya isi hanya menyentuh draft/ dan assets/."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.akar = helpers.salin_proyek(Path(folder.name) / "proyek")
        self.referensi = self.akar / "pandoc" / "reference.docx"
        self.referensi.write_bytes(b"format-lama")
        self.draft_sebelum = helpers.baca_naskah(self.akar / "draft" / "jurnal")

    def test_hanya_format(self):
        impor_docx.impor(SUMBER, "jurnal", self.akar, PANDOC, hanya="format", stempel="f")
        self.assertEqual(helpers.baca_naskah(self.akar / "draft" / "jurnal"), self.draft_sebelum, "naskah berubah")
        self.assertNotEqual(self.referensi.read_bytes(), b"format-lama", "reference.docx tidak diganti")
        self.assertEqual((self.akar / "pandoc" / "reference.bak-f.docx").read_bytes(), b"format-lama",
                         "format lama tidak dicadangkan utuh")
        self.assertFalse((self.akar / "draft" / "jurnal.bak-f").exists())

    def test_hanya_isi(self):
        impor_docx.impor(SUMBER, "jurnal", self.akar, PANDOC, hanya="isi", stempel="i")
        self.assertEqual(self.referensi.read_bytes(), b"format-lama", "reference.docx berubah")
        self.assertFalse(list((self.akar / "pandoc").glob("reference.bak-*")))
        self.assertNotEqual(helpers.baca_naskah(self.akar / "draft" / "jurnal"), self.draft_sebelum)
        self.assertEqual(helpers.baca_naskah(self.akar / "draft" / "jurnal.bak-i"), self.draft_sebelum,
                         "naskah lama tidak dicadangkan utuh")

    def test_format_ditolak_pandoc_dipulihkan(self):
        """Bila Pandoc menolak dokumen sebagai format, reference.docx lama dikembalikan."""
        rusak = self.akar / "rusak.docx"
        with zipfile.ZipFile(SUMBER) as z, zipfile.ZipFile(rusak, "w") as h:
            for info in z.infolist():
                data = b"<bukan-xml" if info.filename == "word/styles.xml" else z.read(info.filename)
                h.writestr(info.filename, data)
        with self.assertRaises(impor_docx.ImporError):
            impor_docx.impor(rusak, "jurnal", self.akar, PANDOC, hanya="format", stempel="r")
        self.assertEqual(self.referensi.read_bytes(), b"format-lama", "reference.docx lama tidak dipulihkan")


@unittest.skipUnless(PANDOC, "Pandoc belum terpasang")
class TestImporKeamanan(unittest.TestCase):
    """Kegagalan di tengah jalan tidak boleh merusak naskah, gambar, atau format yang sudah ada."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.akar = helpers.salin_proyek(Path(folder.name) / "proyek")
        self.referensi = self.akar / "pandoc" / "reference.docx"
        self.referensi.write_bytes(b"format-lama")
        self.draft_sebelum = helpers.baca_naskah(self.akar / "draft" / "jurnal")

    def _tidak_berubah(self):
        self.assertEqual(helpers.baca_naskah(self.akar / "draft" / "jurnal"), self.draft_sebelum, "naskah berubah")
        self.assertEqual(self.referensi.read_bytes(), b"format-lama", "format berubah")
        self.assertFalse(list((self.akar / "draft").glob("jurnal.ba*")), "cadangan atau folder sementara tertinggal")
        self.assertFalse(list((self.akar / "assets").glob("impor-*")), "gambar impor tertinggal")

    def test_format_ditolak_pada_mode_semua_tidak_menyentuh_naskah(self):
        """Format divalidasi sebelum naskah ditulis: dokumen dengan styles.xml rusak ditolak utuh."""
        rusak = self.akar / "rusak.docx"
        with zipfile.ZipFile(helpers.FIXTURES / "makalah.docx") as z, zipfile.ZipFile(rusak, "w") as h:
            for info in z.infolist():
                data = b"<bukan-xml" if info.filename == "word/styles.xml" else z.read(info.filename)
                h.writestr(info.filename, data)
        with self.assertRaises(impor_docx.ImporError):
            impor_docx.impor(rusak, "jurnal", self.akar, PANDOC, stempel="r")
        self._tidak_berubah()

    def test_galat_non_importerror_saat_format_dipulihkan_menjadi_importerror(self):
        with mock.patch.object(impor_docx.reference_docx, "lengkapi_sampul", side_effect=UnicodeDecodeError(
                "utf-8", b"x", 0, 1, "rusak")):
            with self.assertRaises(impor_docx.ImporError):
                impor_docx.impor(SUMBER, "jurnal", self.akar, PANDOC, stempel="u")
        self._tidak_berubah()
        self.assertFalse((self.akar / "pandoc" / "reference.tmp").exists())

    def test_gagal_menulis_naskah_tidak_merusak_naskah_lama(self):
        with mock.patch.object(Path, "write_text", side_effect=OSError("disk penuh")):
            with self.assertRaises(impor_docx.ImporError) as konteks:
                impor_docx.impor(SUMBER, "jurnal", self.akar, PANDOC, hanya="isi", stempel="w")
        self.assertIn("naskah lama tidak diubah", str(konteks.exception))
        self._tidak_berubah()

    def test_impor_ulang_mencadangkan_gambar_lama(self):
        impor_docx.impor(SUMBER, "makalah", self.akar, PANDOC, hanya="isi", stempel="a")
        (self.akar / "assets" / "impor-makalah" / "gambar-01.png").write_bytes(b"suntingan-pengguna")
        laporan = impor_docx.impor(SUMBER, "makalah", self.akar, PANDOC, hanya="isi", stempel="b")
        cadangan = self.akar / "assets" / "impor-makalah.bak-b" / "gambar-01.png"
        self.assertEqual(cadangan.read_bytes(), b"suntingan-pengguna", "gambar lama tidak dicadangkan utuh")
        self.assertNotEqual((self.akar / "assets" / "impor-makalah" / "gambar-01.png").read_bytes(),
                            b"suntingan-pengguna")
        self.assertTrue(any("gambar impor sebelumnya dicadangkan" in b for b in laporan))


if __name__ == "__main__":
    unittest.main()
