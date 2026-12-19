"""Tes fungsi murni di scripts/impor_docx.py (tanpa Pandoc): pemulih pemisah halaman dan pemecah bab."""
import unittest

import helpers  # noqa: F401  (menambahkan root proyek ke sys.path)
from scripts import impor_docx

M = impor_docx.MARKA_PEMISAH
RAW = '```{=openxml}\n<w:p><w:r><w:br w:type="page"/></w:r></w:p>\n```'


class TestPulihkanPemisah(unittest.TestCase):
    def test_tanpa_penanda_tidak_berubah(self):
        self.assertEqual(impor_docx.pulihkan_pemisah("A\n\nB\n"), ("A\n\nB\n", 0))

    def test_paragraf_berisi_pemisah_saja(self):
        self.assertEqual(impor_docx.pulihkan_pemisah(f"A\n\n{M}\n\nB\n"), (f"A\n\n{RAW}\n\nB\n", 0))

    def test_di_tengah_paragraf_biasa(self):
        self.assertEqual(impor_docx.pulihkan_pemisah(f"Sebelum{M}Sesudah\n"), (f"Sebelum\n\n{RAW}\n\nSesudah\n", 0))

    def test_judul_berisi_pemisah_saja_tidak_menyisakan_judul_kosong(self):
        md, hilang = impor_docx.pulihkan_pemisah(f"# {M}\n\nteks\n")
        self.assertIn(RAW, md)
        self.assertNotRegex(md, r"(?m)^#+\s*$")
        self.assertIn("teks", md)
        self.assertEqual(hilang, 0)

    def test_pemisah_di_depan_judul_membuat_judul_tetap_judul(self):
        md, hilang = impor_docx.pulihkan_pemisah(f"## {M}Bab I Pendahuluan\n")
        self.assertIn("## Bab I Pendahuluan", md)
        self.assertLess(md.index(RAW), md.index("## Bab I"))
        self.assertEqual(hilang, 0)

    def test_tabel_daftar_dan_teks_tebal_dihapus_dan_dihitung(self):
        for baris in (f"| a | b{M} |", f"- butir{M}", f"1. butir{M}", f"> kutipan{M}", f"**tebal{M}lagi**",
                      f"*miring{M}*"):
            with self.subTest(baris=baris):
                md, hilang = impor_docx.pulihkan_pemisah(f"{baris}\n")
                self.assertNotIn(M, md)
                self.assertNotIn("openxml", md)
                self.assertEqual(hilang, 1)

    def test_baris_kosong_di_blok_kode_tidak_dipadatkan(self):
        md, _ = impor_docx.pulihkan_pemisah(f"```\na\n\n\nb\n```\n\nteks{M}\n")
        self.assertIn("a\n\n\nb", md)


class TestPecahBagian(unittest.TestCase):
    def test_memecah_pada_heading_1(self):
        awal, bagian = impor_docx.pecah_bagian("sampul\n\n# BAB I\n\nisi 1\n\n## 1.1 Sub\n\n# BAB II\n\nisi 2\n")
        self.assertEqual(awal, "sampul\n\n")
        self.assertEqual([judul for judul, _ in bagian], ["BAB I", "BAB II"])
        self.assertIn("## 1.1 Sub", bagian[0][1])

    def test_heading_di_dalam_pagar_kode_bukan_bab(self):
        _, bagian = impor_docx.pecah_bagian("```\n# komentar kode\n```\n\n# BAB I\n")
        self.assertEqual([judul for judul, _ in bagian], ["BAB I"])

    def test_pagar_tilde_berisi_pagar_backtick_tidak_mengacaukan(self):
        awal, bagian = impor_docx.pecah_bagian("~~~\n```\n# bukan bab\n```\n~~~\n\n# BAB I\n")
        self.assertIn("# bukan bab", awal)
        self.assertEqual([judul for judul, _ in bagian], ["BAB I"])


class TestSlug(unittest.TestCase):
    def test_slug_aman_untuk_nama_berkas(self):
        self.assertEqual(impor_docx.slug("BAB I PENDAHULUAN"), "bab-i-pendahuluan")
        self.assertEqual(impor_docx.slug("Ûndang / Ujian: 1.1?"), "undang-ujian-1-1")
        self.assertEqual(impor_docx.slug("???"), "bagian")


if __name__ == "__main__":
    unittest.main()
