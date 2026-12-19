"""Atur format pandoc/reference.docx: font, ukuran huruf, spasi, margin, dan warna judul/tautan.

Dipanggil oleh `tasks.py reference` setelah Pandoc membuat berkas bawaan. Hanya memakai pustaka
standar. Ubah konstanta di bawah untuk pedoman kampus yang berbeda, lalu buat ulang berkas acuan
dengan `python3 tasks.py reference --paksa` (mengganti pengaturan manual Anda di berkas lama).
"""
import re
import zipfile
from pathlib import Path

FONT = "Times New Roman"  # blok kode (Consolas) sengaja dipertahankan
UKURAN_PT = 12
SPASI = 1.5  # spasi baris teks isi
MARGIN_CM = {"kiri": 4, "atas": 3, "kanan": 3, "bawah": 3}
KERTAS_A4_TWIP = (11906, 16838)  # lebar, tinggi
TWIP_PER_CM = 567
SPASI_TUNGGAL = 240  # satuan 1/240 baris untuk lineRule="auto"
JARAK_PARAGRAF_TWIP = 120  # 6 pt sesudah tiap paragraf isi

GAYA_JUDUL = ("Heading1", "Heading2", "Heading3", "Heading4")  # dicetak tebal
GAYA_HITAM = ("Title", "TitleChar", "Subtitle", "SubtitleChar", "TOCHeading", "Hyperlink",
              *(f"Heading{i}" for i in range(1, 10)), *(f"Heading{i}Char" for i in range(1, 10)))
GAYA_UKURAN = ("Title", "TitleChar", "Subtitle", "SubtitleChar", "Author", "Date", "AbstractTitle", "Abstract",
               *(f"Heading{i}" for i in range(1, 4)), *(f"Heading{i}Char" for i in range(1, 4)))
GAYA_SPASI_TUNGGAL = ("Compact", "Caption", "BlockText", "FootnoteBlockText", "Abstract", "AbstractTitle")

# Gaya sampul (dipakai lewat ::: {custom-style="Sampul"} di naskah): rata tengah, spasi tunggal.
# (id, nama, tebal, jarak sebelum, jarak sesudah) dalam twip.
GAYA_SAMPUL = (
    ("SampulJudul", "Sampul Judul", True, 1134, 1701),  # mulai 2 cm dari margin atas, jarak 3 cm ke logo
    ("SampulLogo", "Sampul Logo", False, 0, 3402),  # jarak 6 cm ke identitas
    ("Sampul", "Sampul", True, 0, 360),
)

_ATRIBUT = re.compile(r'(w:\w+)="([^"]*)"')


def spasi_baris():
    """Nilai atribut w:line untuk SPASI (1,5 -> 360)."""
    return round(SPASI * SPASI_TUNGGAL)


def margin_twip():
    """Margin dalam twip, kunci kiri/atas/kanan/bawah."""
    return {sisi: round(cm * TWIP_PER_CM) for sisi, cm in MARGIN_CM.items()}


def _gaya(xml, gaya_id, ubah):
    """Terapkan `ubah` pada isi gaya `gaya_id` (bila ada)."""
    pola = re.compile(rf'(<w:style\b[^>]*w:styleId="{gaya_id}"[^>]*>)(.*?)(</w:style>)', re.S)
    m = pola.search(xml)
    return xml if not m else xml[:m.start(2)] + ubah(m.group(2)) + xml[m.end(2):]


def _bidang(xml, tag, ubah):
    """Terapkan `ubah` pada isi elemen <w:tag>...</w:tag> pertama (mis. pPrDefault)."""
    m = re.search(rf"(<w:{tag}>)(.*?)(</w:{tag}>)", xml, re.S)
    return xml if not m else xml[:m.start(2)] + ubah(m.group(2)) + xml[m.end(2):]


def _atur_spasi(isi, **atribut):
    """Gabungkan atribut ke <w:spacing/> paragraf; buat <w:pPr> bila gaya belum punya."""
    baru = {f"w:{k}": str(v) for k, v in atribut.items()}

    def gabung(m):
        lama = dict(_ATRIBUT.findall(m.group(0)))
        return "<w:spacing " + " ".join(f'{k}="{v}"' for k, v in {**lama, **baru}.items()) + "/>"

    hasil, jumlah = re.subn(r"<w:spacing\b[^>]*/>", gabung, isi, count=1)
    if jumlah:
        return hasil
    tag = "<w:spacing " + " ".join(f'{k}="{v}"' for k, v in baru.items()) + "/>"
    if re.search(r"<w:pPr\s*/>", isi):
        return re.sub(r"<w:pPr\s*/>", f"<w:pPr>{tag}</w:pPr>", isi, count=1)
    if "<w:pPr>" in isi:
        return isi  # sudah punya pengaturan paragraf lain; urutan elemen XML terlalu berisiko, biarkan
    pos = isi.find("<w:rPr")
    sisip = f"<w:pPr>{tag}</w:pPr>"
    return isi + sisip if pos < 0 else isi[:pos] + sisip + isi[pos:]


def _ukuran(isi):
    setengah = UKURAN_PT * 2  # satuan Word: setengah poin
    isi = re.sub(r"<w:sz\b[^>]*/>", f'<w:sz w:val="{setengah}"/>', isi)
    return re.sub(r"<w:szCs\b[^>]*/>", f'<w:szCs w:val="{setengah}"/>', isi)


def _hitam(isi):
    return re.sub(r"<w:color\b[^>]*/>", '<w:color w:val="000000"/>', isi)


def _tebal(isi):
    if re.search(r"<w:b[\s/>]", isi):
        return isi
    if re.search(r"<w:rFonts\b[^>]*/>", isi):
        return re.sub(r"(<w:rFonts\b[^>]*/>)", r"\1<w:b/><w:bCs/>", isi, count=1)
    if "<w:rPr>" in isi:
        return isi.replace("<w:rPr>", "<w:rPr><w:b/><w:bCs/>", 1)
    return isi + "<w:rPr><w:b/><w:bCs/></w:rPr>"


def _font(xml):
    """Semua gaya memakai FONT, kecuali Consolas (kode)."""
    penuh = f'<w:rFonts w:ascii="{FONT}" w:hAnsi="{FONT}" w:eastAsia="{FONT}" w:cs="{FONT}"/>'
    return re.sub(r"<w:rFonts\b[^>]*/>", lambda m: m.group(0) if "Consolas" in m.group(0) else penuh, xml,
                  flags=re.IGNORECASE)


def format_gaya(xml):
    """Terapkan font, ukuran, spasi, dan warna pada word/styles.xml."""
    xml = _font(xml)
    xml = _bidang(xml, "pPrDefault", lambda i: _atur_spasi(i, after=0, line=spasi_baris(), lineRule="auto"))
    xml = _gaya(xml, "BodyText", lambda i: _atur_spasi(i, before=0, after=JARAK_PARAGRAF_TWIP))
    for gaya_id in GAYA_UKURAN:
        xml = _gaya(xml, gaya_id, _ukuran)
    for gaya_id in GAYA_HITAM:
        xml = _gaya(xml, gaya_id, _hitam)
    for gaya_id in GAYA_JUDUL + ("Title",):
        xml = _gaya(xml, gaya_id, _tebal)
        xml = _gaya(xml, f"{gaya_id}Char", _tebal)
    for gaya_id in GAYA_SPASI_TUNGGAL:
        xml = _gaya(xml, gaya_id, lambda i: _atur_spasi(i, line=SPASI_TUNGGAL, lineRule="auto"))
    # Daftar pustaka dan catatan kaki: spasi tunggal, jarak antarentri 6 pt.
    xml = _gaya(xml, "Bibliography", lambda i: _atur_spasi(i, after=JARAK_PARAGRAF_TWIP, line=SPASI_TUNGGAL,
                                                           lineRule="auto"))
    xml = _gaya(xml, "FootnoteText", lambda i: _atur_spasi(i, after=0, line=SPASI_TUNGGAL, lineRule="auto"))
    return tambah_gaya_sampul(xml)


def tambah_gaya_sampul(xml):
    """Tambahkan gaya paragraf sampul (rata tengah) bila belum ada."""
    baru = ""
    for gaya_id, nama, tebal, sebelum, sesudah in GAYA_SAMPUL:
        if f'w:styleId="{gaya_id}"' in xml:
            continue
        rpr = "<w:rPr><w:b/><w:bCs/></w:rPr>" if tebal else ""
        baru += (f'<w:style w:type="paragraph" w:customStyle="1" w:styleId="{gaya_id}">'
                 f'<w:name w:val="{nama}"/><w:basedOn w:val="Normal"/><w:qFormat/>'
                 f'<w:pPr><w:spacing w:before="{sebelum}" w:after="{sesudah}" '
                 f'w:line="{SPASI_TUNGGAL}" w:lineRule="auto"/><w:jc w:val="center"/></w:pPr>{rpr}</w:style>')
    return xml.replace("</w:styles>", baru + "</w:styles>", 1)


def format_halaman(xml):
    """Tulis ukuran kertas A4 dan margin ke <w:sectPr> terakhir di word/document.xml."""
    awal = xml.rfind("<w:sectPr")
    if awal < 0:
        return xml
    akhir = xml.index("</w:sectPr>", awal)
    blok = xml[awal:akhir]
    blok = re.sub(r"<w:pg(?:Sz|Mar)\b[^>]*/>", "", blok)
    m = margin_twip()
    lebar, tinggi = KERTAS_A4_TWIP
    sisip = (f'<w:pgSz w:w="{lebar}" w:h="{tinggi}"/>'
             f'<w:pgMar w:top="{m["atas"]}" w:right="{m["kanan"]}" w:bottom="{m["bawah"]}" w:left="{m["kiri"]}" '
             f'w:header="709" w:footer="709" w:gutter="0"/>')
    if "</w:footnotePr>" in blok:
        blok = blok.replace("</w:footnotePr>", "</w:footnotePr>" + sisip, 1)
    else:
        buka = re.match(r"<w:sectPr\b[^>]*>", blok)
        blok = blok[:buka.end()] + sisip + blok[buka.end():]
    return xml[:awal] + blok + xml[akhir:]


def format_tema(xml):
    """Font tema (judul dan isi) menjadi FONT supaya gaya baru ikut tidak memakai Aptos/Calibri."""
    return re.sub(r"(<a:(?:major|minor)Font>\s*)<a:latin [^>]*/>", rf'\1<a:latin typeface="{FONT}"/>', xml)


def terapkan(path):
    """Tulis ulang .docx di `path` dengan format di atas (menimpa berkas)."""
    path = Path(path)
    sementara = path.with_suffix(".tmp")
    with zipfile.ZipFile(path) as sumber, zipfile.ZipFile(sementara, "w", zipfile.ZIP_DEFLATED) as hasil:
        for info in sumber.infolist():
            data = sumber.read(info.filename)
            if info.filename == "word/styles.xml":
                data = format_gaya(data.decode("utf-8")).encode("utf-8")
            elif info.filename == "word/document.xml":
                data = format_halaman(data.decode("utf-8")).encode("utf-8")
            elif info.filename.startswith("word/theme/") and info.filename.endswith(".xml"):
                data = format_tema(data.decode("utf-8")).encode("utf-8")
            hasil.writestr(info, data)
    sementara.replace(path)


def lengkapi_sampul(path):
    """Tambahkan hanya gaya Sampul* yang belum ada ke .docx lain (format dari dokumen impor).

    Tidak mengubah font, ukuran, margin, atau gaya lain milik dokumen tersebut.
    """
    path = Path(path)
    sementara = path.with_suffix(".tmp")
    with zipfile.ZipFile(path) as sumber, zipfile.ZipFile(sementara, "w", zipfile.ZIP_DEFLATED) as hasil:
        for info in sumber.infolist():
            data = sumber.read(info.filename)
            if info.filename == "word/styles.xml":
                xml = data.decode("utf-8")
                if 'w:styleId="Normal"' in xml:
                    data = tambah_gaya_sampul(xml).encode("utf-8")
            hasil.writestr(info, data)
    sementara.replace(path)
