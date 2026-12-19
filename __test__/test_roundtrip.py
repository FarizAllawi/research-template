"""Alur bolak-balik: docx -> impor -> naskah (draft/*.md) -> bangun ulang -> docx; lalu impor sekali lagi.

Tiap kelas mengerjakan alurnya sekali (setUpClass) di salinan proyek di __test__/.hasil/<Kelas>/, lalu
memeriksa hasilnya per aspek. Jalankan: python3 -m unittest discover -s __test__ -v
"""
import difflib
import re
import shutil
import tempfile
import unittest
from pathlib import Path

import helpers
from scripts import impor_docx

PANDOC = shutil.which("pandoc")


def selisih(a, b, maks=30):
    """Teks perbedaan dua daftar/berkas (kosong bila sama), dipotong supaya pesan galat terbaca."""
    baris = list(difflib.unified_diff([f"{x}\n" for x in a], [f"{x}\n" for x in b], "sumber", "hasil", n=1))
    return "".join(baris[:maks]) + ("..." if len(baris) > maks else "")


def tanpa_variasi_pandoc(teks):
    """Samakan dua hal yang berbeda antar versi/putaran Pandoc tetapi bukan isi naskah:
    1. spasi/garis tata letak tabel Markdown (Pandoc menghitung ulang lebar kolom dari docx hasil ekspor);
    2. nama jangkar tautan internal: Pandoc 3.14+ menulis tautan docx dengan jangkar ber-hash
       (#ref-creswell2023 -> #_3aefb93...), sedangkan 3.11 mempertahankan namanya. Teks tautannya tetap dibandingkan."""
    teks = re.sub(r"\]\(#[^)\s]+\)", "](#jangkar)", teks)
    baris = []
    for b in teks.splitlines():
        if re.fullmatch(r"\s+-{3,}(?: +-{3,})*", b):
            b = "  ---"
        elif re.match(r"  \S", b):
            b = re.sub(r"(?<=\S) {2,}(?=\S)", " ", b)
        baris.append(b)
    return baris


class AlurBolakBalik:
    """Dasar tes; bukan TestCase supaya tidak ikut dijalankan sendiri. Subkelas mengisi atribut kelas."""
    kategori = None
    fixture = None
    pecah = False         # True: naskah dipecah per bab (tugas-akhir)
    punya_gambar = True   # False: dokumen sumber tidak berisi gambar

    @classmethod
    def buat_sumber(cls):
        """Dokumen sumber tes; bawaannya fixture. Subkelas boleh membuat varian di cls.folder."""
        return helpers.FIXTURES / cls.fixture

    @classmethod
    def setUpClass(cls):
        if not PANDOC:
            raise unittest.SkipTest("Pandoc belum terpasang")
        cls.folder = helpers.siapkan_folder(helpers.HASIL / cls.__name__)
        cls.akar = helpers.salin_proyek(cls.folder / "proyek")
        cls.sumber = cls.buat_sumber()
        cls.laporan1 = impor_docx.impor(cls.sumber, cls.kategori, cls.akar, PANDOC, stempel="putaran1")
        cls.naskah1 = helpers.baca_naskah(cls.akar / "draft" / cls.kategori)
        cls.ekspor = helpers.bangun(cls.akar, cls.kategori)
        shutil.copy2(cls.ekspor, cls.folder / "ekspor.docx")  # untuk dibuka dan diperiksa manual
        ulang = shutil.copy2(cls.ekspor, cls.folder / cls.fixture)  # nama sama dengan sumber, seperti impor ulang
        cls.laporan2 = impor_docx.impor(ulang, cls.kategori, cls.akar, PANDOC, stempel="putaran2")
        cls.naskah2 = helpers.baca_naskah(cls.akar / "draft" / cls.kategori)

    def test_naskah_terisi(self):
        self.assertTrue(self.naskah1, "impor tidak menghasilkan berkas .md")
        self.assertTrue(all(isi.strip() for isi in self.naskah1.values()), "ada berkas naskah yang kosong")

    def test_struktur_berkas(self):
        nama = list(self.naskah1)
        if self.pecah:
            self.assertIn("00-awal.md", nama)
            self.assertGreater(len(nama), 5, f"tidak dipecah per bab: {nama}")
            self.assertTrue(any("bab-i-pendahuluan" in n for n in nama), f"tidak ada berkas bab I: {nama}")
        else:
            self.assertEqual(nama, ["naskah.md"])

    def test_naskah_lama_dicadangkan(self):
        cadangan = self.akar / "draft" / f"{self.kategori}.bak-putaran1"
        self.assertTrue(cadangan.is_dir(), "naskah contoh lama tidak dicadangkan")

    def test_teks_ekspor_sama_dengan_sumber(self):
        sumber, ekspor = helpers.teks_tanpa_daftar(self.sumber), helpers.teks_tanpa_daftar(self.ekspor)
        self.assertEqual(sumber, ekspor, "teks paragraf berbeda:\n" + selisih(sumber, ekspor))

    def test_heading_sama(self):
        sumber, ekspor = helpers.judul(self.sumber), helpers.judul(self.ekspor)
        self.assertTrue(sumber, "dokumen sumber tidak punya heading")
        self.assertEqual(sumber, ekspor, "heading berbeda:\n" + selisih(sumber, ekspor))

    def test_gambar_dan_tabel_sama(self):
        sumber, ekspor = helpers.hitung(self.sumber), helpers.hitung(self.ekspor)
        self.assertEqual({k: sumber[k] for k in ("gambar", "tabel")}, {k: ekspor[k] for k in ("gambar", "tabel")})
        self.assertEqual(sumber["gambar"] > 0, self.punya_gambar)

    def test_pemisah_halaman_tidak_bertambah(self):
        """Pemisah halaman dari impor tidak boleh menggandakan pemisah yang sudah ada di sumber."""
        self.assertEqual(helpers.hitung(self.sumber)["pemisah_halaman"], helpers.hitung(self.ekspor)["pemisah_halaman"])

    def test_jalur_gambar_memakai_garis_miring(self):
        semua = "\n".join(self.naskah1.values())
        if self.punya_gambar:
            self.assertIn("](assets/impor-", semua)
        self.assertNotIn("assets\\", semua)
        if self.punya_gambar:
            nama_gambar = re.findall(r"\]\(assets/impor-[^/)]+/([^)]+)\)", semua)
            self.assertTrue(nama_gambar and all(re.fullmatch(r"gambar-\d\d\.\w+", n) for n in nama_gambar),
                            f"nama gambar tidak berurutan: {nama_gambar}")
            for n in nama_gambar:
                self.assertTrue(any((self.akar / "assets").glob(f"impor-*/{n}")), f"berkas gambar tidak ada: {n}")
        self.assertNotIn("\\media", semua)
        self.assertEqual(any(b.startswith("Gambar: ") and "tidak ada" not in b for b in self.laporan1), self.punya_gambar)

    def test_format_halaman_sama(self):
        self.assertEqual(helpers.format_halaman(self.sumber), helpers.format_halaman(self.ekspor))

    def test_gaya_penting_identik(self):
        sumber, ekspor = helpers.blok_gaya(self.sumber), helpers.blok_gaya(self.ekspor)
        self.assertEqual(set(sumber), set(helpers.GAYA_PENTING), "sumber tidak punya semua gaya penting")
        for nama in helpers.GAYA_PENTING:
            self.assertEqual(sumber[nama], ekspor[nama], f"gaya {nama} berubah setelah impor-ekspor")

    def test_putaran_kedua_stabil(self):
        """Mengimpor hasil ekspor harus menghasilkan naskah yang sama persis dengan impor pertama."""
        self.assertEqual(list(self.naskah1), list(self.naskah2), "nama berkas berubah di putaran kedua")
        for nama in self.naskah1:
            a, b = tanpa_variasi_pandoc(self.naskah1[nama]), tanpa_variasi_pandoc(self.naskah2[nama])
            self.assertEqual(a, b, f"{nama} berubah di putaran kedua:\n" + selisih(a, b))

    def test_laporan_memuat_bagian_tidak_terbawa(self):
        self.assertIn("Tidak terbawa / perlu dicek:", self.laporan1)


class TestMakalah(AlurBolakBalik, unittest.TestCase):
    kategori, fixture = "makalah", "makalah.docx"


class TestJurnal(AlurBolakBalik, unittest.TestCase):
    kategori, fixture, punya_gambar = "jurnal", "jurnal.docx", False


class TestTugasAkhir(AlurBolakBalik, unittest.TestCase):
    kategori, fixture, pecah = "tugas-akhir", "tugas-akhir.docx", True


class TestDokumenRumit(AlurBolakBalik, unittest.TestCase):
    """Dokumen dengan entri daftar isi, sitasi plugin, dan nomor halaman romawi."""
    kategori, fixture, pecah = "tugas-akhir", "rumit.docx", True

    def test_entri_daftar_isi_dibuang(self):
        semua = "\n".join(self.naskah1.values())
        self.assertNotIn("BARIS DAFTAR ISI", semua)
        self.assertNotIn("BARIS DAFTAR ISI", "\n".join(helpers.teks_tanpa_daftar(self.ekspor)))
        self.assertTrue(any("paragraf daftar isi" in b for b in self.laporan1))

    def test_sitasi_plugin_menjadi_teks_dan_dilaporkan(self):
        self.assertIn("(Sitasi plugin)", "\n".join(self.naskah1.values()))
        laporan = "\n".join(self.laporan1)
        self.assertIn("CSL_CITATION", laporan)
        self.assertIn("[@kunci]", laporan)

    def test_nomor_halaman_romawi_dilaporkan(self):
        self.assertIn("Nomor halaman", "\n".join(self.laporan1))


class TestGayaBentukWord(AlurBolakBalik, unittest.TestCase):
    """Bentuk yang ditulis Word/alat lain tetapi tidak oleh Pandoc: pemisah halaman dengan w:clear dan ID gaya
    angka (gaya bernama "heading 1" dan "toc 1" dengan ID 901, 911, dst.). Fixture Pandoc tidak menguji ini."""
    kategori, fixture, pecah = "tugas-akhir", "gaya-word.docx", True

    @classmethod
    def buat_sumber(cls):
        sementara = cls.folder / "tanpa-id-angka.docx"
        helpers.ubah_dokumen(helpers.FIXTURES / "rumit.docx", sementara, sisip_awal=helpers.PEMISAH_WORD)
        (cls.folder / "sumber").mkdir()
        tujuan = cls.folder / "sumber" / cls.fixture  # nama sama dengan salinan putaran kedua, di folder berbeda
        helpers.ganti_id_gaya(sementara, tujuan, {"Heading1": "901", "Heading2": "902", "Heading3": "903",
                                                  "TOC1": "911"}, gaya_tambahan=helpers.GAYA_TOC_NUMERIK)
        return tujuan

    def test_sumber_memang_berbentuk_word(self):
        xml = helpers.baca_bagian(self.sumber)
        self.assertIn('w:clear="all"', xml)
        self.assertIn('<w:pStyle w:val="901"', xml)
        self.assertGreater(len(helpers.judul(self.sumber)), 5, "heading numerik tidak terbaca lewat nama gaya")

    def test_entri_daftar_isi_numerik_dibuang(self):
        self.assertNotIn("BARIS DAFTAR ISI", "\n".join(self.naskah1.values()))
        self.assertTrue(any("paragraf daftar isi" in b for b in self.laporan1))


class TestPemisahDiTengahParagraf(unittest.TestCase):
    @unittest.skipUnless(PANDOC, "Pandoc belum terpasang")
    def test_pemisah_di_tengah_paragraf_menjadi_blok_mentah(self):
        with tempfile.TemporaryDirectory() as folder:
            akar = helpers.salin_proyek(Path(folder) / "proyek")
            sumber = Path(folder) / "tengah.docx"
            helpers.ubah_dokumen(helpers.FIXTURES / "makalah.docx", sumber, sisip_awal=helpers.PEMISAH_DI_TENGAH)
            impor_docx.impor(sumber, "makalah", akar, PANDOC, stempel="t")
            naskah = helpers.baca_naskah(akar / "draft" / "makalah")["naskah.md"]
        self.assertRegex(naskah, r"Sebelum\s+```\{=openxml\}\s*<w:p><w:r><w:br w:type=\"page\"/></w:r></w:p>\s*```\s+Sesudah")


if __name__ == "__main__":
    unittest.main()
