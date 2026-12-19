"""Alat bantu bersama untuk tes di __test__/ (hanya pustaka standar)."""
import html
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

FOLDER_TES = Path(__file__).resolve().parent
ROOT = FOLDER_TES.parent
FIXTURES = FOLDER_TES / "fixtures"
HASIL = FOLDER_TES / ".hasil"  # docx dan naskah tiap tes, untuk diperiksa manual; tidak masuk git
KATEGORI = ("makalah", "jurnal", "tugas-akhir")
# Gaya paragraf daftar isi/tabel/gambar: sengaja dibuang `impor` karena dibuat ulang template.
# Nama gaya ("toc 1") atau, bila gaya tidak didefinisikan, ID-nya ("TOC1"): spasi opsional, huruf besar/kecil bebas.
GAYA_DAFTAR = re.compile(r"toc ?\d|toc ?heading|table ?of ?figures")
# Hal lokal yang tidak boleh ikut ke salinan uji, supaya hasilnya sama di mesin mana pun.
ABAIKAN_SALINAN = shutil.ignore_patterns(
    ".git", ".venv", "__pycache__", "__test__", "output", "pdf", "*.bak-*", "impor-*", "reference.docx")
GAYA_PENTING = ("normal", "heading 1", "heading 2", "heading 3", "hyperlink")  # nama gaya, huruf kecil

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def salin_proyek(tujuan, draft_bersih=True):
    """Salin template ke `tujuan` tanpa berkas lokal; pandoc/reference.docx dibuat ulang oleh tasks.py.
    draft_bersih: ganti isi draft/<kategori>/ dengan satu naskah lama yang diketahui, supaya tes tidak
    bergantung pada naskah yang sedang Anda tulis di draft/ (False: pakai naskah contoh apa adanya)."""
    shutil.copytree(ROOT, tujuan, ignore=ABAIKAN_SALINAN)
    if draft_bersih:
        for kategori in KATEGORI:
            folder = Path(tujuan) / "draft" / kategori
            shutil.rmtree(folder, ignore_errors=True)
            folder.mkdir(parents=True)
            (folder / "contoh-lama.md").write_text("# Naskah lama\n\nIsi lama sebelum impor.\n", encoding="utf-8")
    return Path(tujuan)


def siapkan_folder(path):
    """Kosongkan lalu buat `path` (hasil tes sebelumnya dibuang)."""
    shutil.rmtree(path, ignore_errors=True)
    path.mkdir(parents=True, exist_ok=True)
    return path


def bangun(akar, kategori):
    """Jalankan `tasks.py <kategori>` di proyek `akar`; kembalikan jalur output/<kategori>.docx."""
    hasil = subprocess.run([sys.executable, "tasks.py", kategori], cwd=akar,
                           capture_output=True, text=True, encoding="utf-8")
    if hasil.returncode != 0:
        raise AssertionError(f"tasks.py {kategori} gagal ({hasil.returncode}):\n{hasil.stdout}\n{hasil.stderr}")
    return Path(akar) / "output" / f"{kategori}.docx"


def baca_bagian(docx, bagian="word/document.xml"):
    with zipfile.ZipFile(docx) as z:
        return z.read(bagian).decode("utf-8")


def nama_gaya(docx):
    """{styleId: nama gaya huruf kecil}. Dibandingkan lewat NAMA karena ID bisa berbeda antar alat (mis. angka)."""
    hasil = {}
    for blok in re.findall(r"<w:style\b.*?</w:style>", baca_bagian(docx, "word/styles.xml"), re.S):
        kode, nama = re.search(r'w:styleId="([^"]+)"', blok), re.search(r'<w:name w:val="([^"]*)"', blok)
        if kode and nama:
            hasil[kode.group(1)] = nama.group(1).lower()
    return hasil


def paragraf(docx):
    """[(nama gaya, teks)] seluruh paragraf yang tidak kosong, spasi dirapikan. Tanpa gaya: nama kosong."""
    nama_dari_id = nama_gaya(docx)
    hasil = []
    for p in re.findall(r"<w:p[ >].*?</w:p>", baca_bagian(docx), re.S):
        gaya = re.search(r'<w:pStyle w:val="([^"]+)"', p)
        teks = html.unescape("".join(re.findall(r"<w:t(?: [^>]*)?>([^<]*)</w:t>", p)))
        teks = " ".join(teks.split())
        if teks:
            hasil.append((nama_dari_id.get(gaya.group(1), gaya.group(1)) if gaya else "", teks))
    return hasil


def teks_tanpa_daftar(docx):
    """Teks paragraf, tanpa paragraf daftar isi/tabel/gambar (yang memang dibuang impor)."""
    return [teks for gaya, teks in paragraf(docx) if not GAYA_DAFTAR.fullmatch(gaya.lower())]


def judul(docx):
    """[(tingkat, teks)] untuk paragraf bergaya Heading 1..9."""
    hasil = []
    for gaya, teks in paragraf(docx):
        m = re.fullmatch(r"heading (\d)", gaya)
        if m:
            hasil.append((int(m.group(1)), teks))
    return hasil


def hitung(docx):
    """Jumlah gambar, tabel, dan pemisah halaman di dokumen."""
    xml = baca_bagian(docx)
    return {"gambar": xml.count("<w:drawing"), "tabel": len(re.findall(r"<w:tbl>", xml)),
            "pemisah_halaman": len(re.findall(r'<w:br w:type="page"', xml))}


def _atribut(tag):
    return dict(re.findall(r'w:(\w+)="([^"]*)"', tag))


def format_halaman(docx):
    """Ukuran kertas dan margin (twip) dari sectPr terakhir."""
    sect = re.findall(r"<w:sectPr\b.*?</w:sectPr>", baca_bagian(docx), re.S)[-1]
    ukuran = _atribut(re.search(r"<w:pgSz[^>]*>", sect).group(0))
    margin = _atribut(re.search(r"<w:pgMar[^>]*>", sect).group(0))
    return {"kertas": {k: ukuran[k] for k in ("w", "h")},
            "margin": {k: margin[k] for k in ("top", "right", "bottom", "left")}}


def blok_gaya(docx):
    """{nama gaya huruf kecil: XML gaya} untuk GAYA_PENTING yang ada di styles.xml."""
    hasil = {}
    for blok in re.findall(r"<w:style\b.*?</w:style>", baca_bagian(docx, "word/styles.xml"), re.S):
        nama = re.search(r'<w:name w:val="([^"]*)"', blok)
        if nama and nama.group(1).lower() in GAYA_PENTING:
            hasil[nama.group(1).lower()] = blok
    return hasil


def ganti_id_gaya(sumber, tujuan, peta, gaya_tambahan=""):
    """Salin docx dengan styleId diganti menurut `peta` {id lama: id baru}, meniru dokumen buatan alat lain
    yang memakai ID angka untuk gaya bernama "heading 1", "toc 1", dst. `gaya_tambahan`: XML <w:style> yang
    ditambahkan ke styles.xml (mis. gaya "toc 1" yang tidak ada di dokumen asal)."""
    with zipfile.ZipFile(sumber) as z, zipfile.ZipFile(tujuan, "w", zipfile.ZIP_DEFLATED) as h:
        for info in z.infolist():
            data = z.read(info.filename)
            if info.filename in ("word/document.xml", "word/styles.xml"):
                xml = data.decode("utf-8")
                for lama, baru in peta.items():
                    xml = re.sub(rf'(w:(?:styleId|val)=")({re.escape(lama)})(")', rf"\g<1>{baru}\g<3>", xml)
                if info.filename == "word/styles.xml":
                    xml = xml.replace("</w:styles>", gaya_tambahan + "</w:styles>")
                data = xml.encode("utf-8")
            h.writestr(info, data)


def baca_naskah(folder):
    """{nama berkas: isi} semua .md di `folder`."""
    return {p.name: p.read_text(encoding="utf-8") for p in sorted(Path(folder).glob("*.md"))}


def ubah_dokumen(sumber, tujuan, sisip_awal="", sisip_sect=""):
    """Salin docx dengan XML tambahan (meniru dokumen Word yang rumit): sisip_awal di awal body, sisip_sect di sectPr akhir."""
    with zipfile.ZipFile(sumber) as z, zipfile.ZipFile(tujuan, "w", zipfile.ZIP_DEFLATED) as h:
        for info in z.infolist():
            data = z.read(info.filename)
            if info.filename == "word/document.xml":
                xml = data.decode("utf-8")
                xml = re.sub(r"(<w:body>)", lambda m: m.group(1) + sisip_awal, xml, count=1)
                akhir = xml.rfind("</w:sectPr>")
                data = (xml[:akhir] + sisip_sect + xml[akhir:]).encode("utf-8")
            h.writestr(info, data)


PARAGRAF_TOC = ('<w:p><w:pPr><w:pStyle w:val="TOC1"/></w:pPr><w:r><w:t>BAB ZZ BARIS DAFTAR ISI ....... 9</w:t></w:r></w:p>')
PARAGRAF_PLUGIN = ('<w:p><w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve"> ADDIN CSL_CITATION {} '
                   '</w:instrText></w:r><w:r><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:t>(Sitasi plugin)</w:t></w:r>'
                   '<w:r><w:fldChar w:fldCharType="end"/></w:r></w:p>')
ROMAWI = '<w:pgNumType w:fmt="lowerRoman"/>'


# Pemisah halaman bentuk Word (atribut w:clear) dalam paragraf sendiri; dan teks di kedua sisinya dalam satu paragraf.
PEMISAH_WORD = '<w:p><w:r><w:br w:type="page" w:clear="all"/></w:r></w:p>'
PEMISAH_DI_TENGAH = ('<w:p><w:r><w:t>Sebelum</w:t></w:r><w:r><w:br w:type="page" w:clear="all"/></w:r>'
                     '<w:r><w:t>Sesudah</w:t></w:r></w:p>')
GAYA_TOC_NUMERIK = '<w:style w:type="paragraph" w:styleId="911"><w:name w:val="toc 1"/></w:style>'
