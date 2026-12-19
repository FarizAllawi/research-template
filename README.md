# Template Penelitian (Markdown → Word, sitasi APA 7)

Menulis naskah dalam Markdown, mengelola sitasi lewat file `.bib`, lalu membuat `.docx`
dengan satu perintah. Hasilnya dirapikan di ONLYOFFICE. Dirancang untuk bekerja bersama
Claude Code (aturannya ada di `CLAUDE.md`).

## Persiapan (sekali saja)

```bash
sudo pacman -S pandoc          # Arch/Omarchy. Python 3 dan make biasanya sudah ada
make reference                 # membuat pandoc/reference.docx
```

Buka `pandoc/reference.docx` di ONLYOFFICE, atur gaya sesuai pedoman kampus
(Times New Roman 12, spasi 1,5, margin, gaya Heading 1–3), lalu simpan dengan nama yang sama.
Semua naskah berikutnya mengikuti gaya itu.

## Memulai penelitian baru

```bash
cp -r ~/Work/RESEARCH-TEMPLATE ~/Work/penelitian-saya
cd ~/Work/penelitian-saya
rm -rf .git                    # lepaskan riwayat git template, lalu mulai riwayat sendiri
git init
claude                         # buka Claude Code di folder ini
```

Lalu: edit judul di `draft/naskah.md`, ubah "Pengaturan proyek" di `CLAUDE.md`
(tahun, batas usia referensi), dan hapus dua entri contoh di `refs/library.bib`.

## Sehari-hari

| Tujuan | Perintah |
|---|---|
| Buat `.docx` dari naskah | `make docx` → `output/naskah.docx` |
| Cek usia dan status referensi | `make cek-referensi` |
| Contoh hitung nilai tambah (Hayami) | `make hayami` |

## Referensi dari Mendeley

1. Di Mendeley (versi web atau aplikasi), pilih referensi → **Export** → **BibTeX (.bib)**.
2. Gabungkan hasilnya ke `refs/library.bib`.
3. Kunci sitasi (misalnya `santi2021`) dipakai di naskah: `[@santi2021]`.
4. Mendeley kadang menghasilkan kunci acak. Ubah ke pola `nama-tahun` agar mudah diingat.
5. Setelah menambah entri, isi field `note` (`[dibaca penuh]` / `[abstrak saja]` /
   `[belum diverifikasi]`) lalu jalankan `make cek-referensi`.

Plugin sitasi di dalam ONLYOFFICE tidak diperlukan, karena sitasi dibuat oleh Pandoc.

## Struktur folder

```
CLAUDE.md             aturan yang dibaca Claude (APA, batas usia sumber, larangan mengarang)
Makefile              perintah build dan cek
draft/naskah.md       naskah (edit di sini)
refs/library.bib      daftar referensi
refs/pdf/             PDF jurnal (tidak masuk git)
data/raw/             data mentah (jangan diubah)
analisis/             skrip analisis (Python/R)
notes/                catatan bacaan, ringkasan jurnal
pandoc/               apa.csl (gaya APA 7) dan reference.docx (gaya Word)
scripts/cek_tahun.py  pemeriksa usia dan status referensi
output/               hasil .docx (dibuat ulang, tidak masuk git)
```

## Yang perlu diperiksa manual

- **Nomor halaman, daftar isi, sampul:** Pandoc tidak membuatnya. Tambahkan di ONLYOFFICE
  pada `output/naskah.docx`.
- **Gaya APA 7:** `apa.csl` berasal dari repositori resmi CSL (citation-style-language/styles).
  Cocokkan sesekali dengan pedoman kampus.
- **Sitasi bahasa Indonesia:** `lang: id-ID` di naskah membuat "dkk." dan "dan" dipakai otomatis.
  Periksa hasilnya pada pembuatan pertama.
