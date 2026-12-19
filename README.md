# Template Penelitian (Markdown → Word, sitasi APA 7)

Menulis naskah dalam Markdown, mengelola sitasi lewat file `.bib`, lalu membuat `.docx`
dengan satu perintah. Hasilnya dirapikan di Word atau ONLYOFFICE. Berjalan di **Windows,
macOS, dan Linux**, dan dirancang untuk bekerja bersama Claude Code (aturannya ada di `CLAUDE.md`).

## Persiapan (sekali saja)

Anda butuh **Python 3** dan **Pandoc** (versi 2.11 ke atas).

| Sistem | Python 3 | Pandoc |
|---|---|---|
| Windows | `winget install Python.Python.3.12` | `winget install --id JohnMacFarlane.Pandoc` |
| macOS | `brew install python` | `brew install pandoc` |
| Linux (Arch/Omarchy) | biasanya sudah ada | `sudo pacman -S pandoc` |
| Linux (Debian/Ubuntu) | `sudo apt install python3` | `sudo apt install pandoc` |

Setelah memasang, **tutup dan buka terminal baru** agar perintahnya dikenali.
Cek dengan `pandoc --version` dan `python3 --version` (di Windows: `py --version`).

Lalu buat dokumen acuan gaya:

```
python3 tasks.py reference        # Windows: py tasks.py reference
```

Buka `pandoc/reference.docx` di Word/ONLYOFFICE, atur gaya sesuai pedoman kampus
(Times New Roman 12, spasi 1,5, margin, gaya Heading 1–3), lalu simpan dengan nama yang sama.
Semua naskah berikutnya mengikuti gaya itu.

## Memulai penelitian baru

macOS / Linux:

```bash
git clone https://github.com/FarizAllawi/research-template penelitian-saya
cd penelitian-saya
rm -rf .git && git init          # lepaskan riwayat template, mulai riwayat sendiri
```

Windows (PowerShell):

```powershell
git clone https://github.com/FarizAllawi/research-template penelitian-saya
cd penelitian-saya
Remove-Item -Recurse -Force .git; git init
```

Tanpa git: unduh ZIP dari halaman repositori (**Code → Download ZIP**) dan ekstrak.

Lalu: edit judul di `draft/naskah.md`, sesuaikan aturan di `CLAUDE.md` (batas usia referensi),
dan hapus dua entri contoh di `refs/library.bib`. Untuk memakai Claude Code, jalankan `claude`
di folder ini.

## Sehari-hari

| Tujuan | macOS / Linux | Windows |
|---|---|---|
| Buat `.docx` dari naskah | `python3 tasks.py docx` | `py tasks.py docx` |
| Cek usia dan status referensi | `python3 tasks.py cek-referensi` | `py tasks.py cek-referensi` |
| Contoh nilai tambah (Hayami) | `python3 tasks.py hayami` | `py tasks.py hayami` |

Hasilnya ada di `output/naskah.docx`. Pengguna macOS/Linux yang punya `make` bisa memakai
`make docx`, `make cek-referensi`, dan seterusnya (pembungkus untuk `tasks.py`).

`cek-referensi` memakai tahun berjalan sebagai tahun penulisan. Ubah dengan
`--tahun 2027`, dan ubah batas usia dengan `--maks 10`.

## Referensi dari Mendeley

1. Di Mendeley (versi web atau aplikasi), pilih referensi → **Export** → **BibTeX (.bib)**.
   Nama menunya bisa berbeda antarversi.
2. Gabungkan hasilnya ke `refs/library.bib`.
3. Kunci sitasi (misalnya `santi2021`) dipakai di naskah: `[@santi2021]`.
4. Mendeley kadang menghasilkan kunci acak. Ubah ke pola `nama-tahun` agar mudah diingat.
5. Setelah menambah entri, isi field `note` (`[dibaca penuh]` / `[abstrak saja]` /
   `[belum diverifikasi]`) lalu jalankan `cek-referensi`.

Plugin sitasi di dalam Word/ONLYOFFICE tidak diperlukan, karena sitasi dibuat oleh Pandoc.

## Struktur folder

```
CLAUDE.md             aturan yang dibaca Claude (APA, batas usia sumber, larangan mengarang)
tasks.py              pelari tugas lintas platform (docx, reference, cek-referensi, hayami)
Makefile              pembungkus tipis untuk tasks.py (macOS/Linux)
draft/naskah.md       naskah (edit di sini)
refs/library.bib      daftar referensi
refs/pdf/             PDF jurnal (tidak masuk git)
data/raw/             data mentah (jangan diubah)
analisis/             skrip analisis (Python/R)
notes/                catatan bacaan, ringkasan jurnal
pandoc/               apa.csl (gaya APA 7) dan reference.docx (gaya Word)
scripts/cek_tahun.py  pemeriksa usia dan status referensi
output/               hasil .docx (dibuat ulang, tidak masuk git)
.github/workflows/    CI: menguji pipeline di Windows, macOS, dan Linux
```

## Membaca PDF jurnal (opsional)

Claude membaca PDF lewat `pdftotext` (paket poppler) bila tersedia:
macOS `brew install poppler`, Windows `winget install poppler` atau `scoop install poppler`,
Debian/Ubuntu `sudo apt install poppler-utils`.

## Yang perlu diperiksa manual

- **Nomor halaman, daftar isi, sampul:** Pandoc tidak membuatnya. Tambahkan di Word/ONLYOFFICE
  pada `output/naskah.docx`.
- **Gaya APA 7:** `apa.csl` berasal dari repositori resmi CSL (citation-style-language/styles).
  Cocokkan sesekali dengan pedoman kampus.
- **Sitasi bahasa Indonesia:** `lang: id-ID` di naskah membuat sitasi dalam kurung memakai "dkk."
  (contoh: `(Afdhaliah dkk., 2024)`). Sudah diuji di Windows, macOS, dan Linux lewat CI.
- **Sitasi dalam kalimat:** `@santi2021` menghasilkan "Santi & Wahyudi (2021)", sedangkan APA 7
  meminta "dan" pada sitasi naratif. Tulis manual: `Santi dan Wahyudi [-@santi2021]`
  (tanda `-` menyembunyikan nama penulis dan hanya menampilkan tahun).
