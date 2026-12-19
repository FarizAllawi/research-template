# Template Penelitian (Markdown → Word, sitasi APA 7 atau MLA 9)

Template untuk menulis makalah, skripsi, tesis, laporan, atau artikel dari bidang apa pun: naskah
ditulis dalam Markdown, sitasi dikelola lewat file `.bib`, lalu dibuat menjadi `.docx` dengan satu
perintah dan dirapikan di Word atau ONLYOFFICE. Berjalan di **Windows, macOS, dan Linux**, dan
dirancang untuk bekerja bersama Claude Code (aturannya ada di `CLAUDE.md`).

Repositori ini hanya kerangka. Isi penelitian, data, analisis, dan referensi adalah milik Anda.

## Memulai penelitian baru

Cara termudah: klik tombol **Use this template** di halaman repositori GitHub ini. Cara lain:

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

Di Debian/Ubuntu, pasang juga `sudo apt install python3-venv` (untuk membuat lingkungan Python).
Disarankan Python 3.11–3.13; versi yang terlalu baru kadang belum punya paket siap pakai.

Buat lingkungan Python proyek (memasang paket dari `requirements.txt` ke folder `.venv/`,
tidak menyentuh Python sistem):

```
python3 tasks.py setup            # Windows: py tasks.py setup
```

Anda tidak perlu mengaktifkan `.venv` secara manual: perintah `tasks.py` otomatis memakainya.
Kalau ingin memakainya langsung di terminal, aktifkan dengan `source .venv/bin/activate`
(macOS/Linux) atau `.venv\Scripts\Activate.ps1` (Windows PowerShell).

Lalu buat dokumen acuan gaya:

```
python3 tasks.py reference        # Windows: py tasks.py reference
```

Format bawaan berkas acuan (format umum skripsi/makalah di Indonesia):

| Pengaturan | Nilai |
|---|---|
| Font | Times New Roman di semua gaya (blok kode tetap monospace) |
| Ukuran huruf | 12 pt, termasuk judul dokumen dan Heading 1–3 (Heading dicetak tebal) |
| Spasi | 1,5 untuk teks isi; spasi tunggal untuk tabel, daftar, keterangan tabel/gambar, kutipan blok, abstrak, daftar pustaka, dan catatan kaki |
| Margin | kiri 4 cm, atas 3 cm, kanan 3 cm, bawah 3 cm (sering ditulis 4-3-3-3) |
| Kertas | A4 |
| Judul dan tautan | hitam (tautan sitasi di teks tampil seperti teks biasa, tanpa garis bawah) |

Nilai-nilai ini adalah konstanta di bagian atas `scripts/reference_docx.py` (`FONT`, `UKURAN_PT`,
`SPASI`, `MARGIN_CM`, dst.). Ubah di sana bila pedoman kampus Anda berbeda, lalu buat ulang berkas
acuan dengan `python3 tasks.py reference --paksa`. Anda juga bisa membuka `pandoc/reference.docx`
di Word/ONLYOFFICE dan mengatur gayanya langsung, lalu menyimpannya dengan nama yang sama. Semua
naskah berikutnya mengikuti gaya itu.

Catatan font:

- **Windows dan macOS:** Times New Roman sudah ada di Word.
- **Linux:** pasang font yang kompatibel. Tanpa itu ONLYOFFICE/LibreOffice menggantinya diam-diam
  dengan font lain. Arch/Omarchy: `sudo pacman -S ttf-liberation` (metrik sama dengan Times New
  Roman) atau paket `ttf-ms-fonts` dari AUR (Times New Roman asli). Debian/Ubuntu:
  `sudo apt install fonts-liberation` atau `ttf-mscorefonts-installer`.
- `reference.docx` yang sudah ada **tidak ditimpa** oleh `tasks.py reference`. Kalau berkas Anda
  dibuat sebelum aturan format ini, jalankan `python3 tasks.py reference --paksa` (pengaturan
  manual Anda di berkas lama ikut hilang, jadi salin dulu bila perlu).

## Pilih kategori naskah

| Kategori | Folder naskah | Perintah | Hasil | Cocok untuk |
|---|---|---|---|---|
| Makalah (academic paper) | `draft/makalah/` | `python3 tasks.py makalah` | `output/makalah.docx` | tugas kuliah, makalah akademik (Bab I–III) |
| Jurnal penelitian | `draft/jurnal/` | `python3 tasks.py jurnal` | `output/jurnal.docx` | artikel jurnal: abstrak Indonesia/Inggris, IMRaD |
| Tugas akhir | `draft/tugas-akhir/` | `python3 tasks.py tugas-akhir` (alias `skripsi`, `tesis`) | `output/tugas-akhir.docx` | skripsi dan tesis (Bab I–V, lampiran) |

Pakai satu kategori, lalu hapus folder kategori yang tidak dipakai. Tiap folder digabung
berurutan nama berkas, jadi naskah panjang boleh dipecah (`01-...md`, `02-...md`).

**Makalah** dan **jurnal** masing-masing satu berkas `naskah.md`. Kerangka jurnal mengikuti alur
IMRaD; urutan bagian, batas kata, dan gaya sitasi berbeda antarjurnal, jadi cocokkan dengan
pedoman penulis jurnal tujuan Anda.

**Tugas akhir** terdiri dari `00-depan` (sampul, kata pengantar, abstrak, daftar isi/tabel/gambar),
`01`–`05` (Bab I–V), `06-daftar-pustaka`, dan `99-lampiran`. Tambah atau pecah bab dengan membuat
berkas berawalan angka, misalnya `04b-hasil-lanjutan.md`. Tiap bab diawali pemisah halaman.
Kerangka subbab mengikuti struktur umum; sesuaikan dengan pedoman kampus Anda.

Yang dikerjakan manual di Word/ONLYOFFICE setelah `.docx` jadi (terutama untuk tugas akhir):

- **Daftar isi, daftar tabel, daftar gambar:** field Word. Klik kanan → Update Field (Perbarui
  Bidang), atau tekan F9 setelah memilihnya. Daftar tabel/gambar mengambil gaya keterangan
  bawaan Pandoc; tulis nomornya sendiri di keterangan ("Tabel 4.1 ...").
- **Tampilan judul "DAFTAR ISI/TABEL/GAMBAR":** memakai gaya `Judul Daftar`, yang tampil polos
  sampai Anda mendefinisikannya di `pandoc/reference.docx` (atau mengubahnya di hasil `.docx`).
- **Halaman pengesahan dan nomor halaman** (romawi untuk bagian depan, angka untuk isi).
- **Rujukan silang** ("lihat Tabel 3.2") ditulis manual; belum ada penomoran otomatis.

## Sampul (makalah dan tugas akhir)

Naskah `makalah` dan `tugas-akhir` diawali halaman sampul rata tengah dengan urutan:

1. Judul
2. Logo kampus
3. Nama mahasiswa - NIM
4. Nama fakultas
5. Nama kampus/universitas
6. Tahun

Cara mengisinya:

- **Teks:** edit bagian sampul di awal `draft/makalah/naskah.md` atau `draft/tugas-akhir/00-depan.md`
  (ganti `JUDUL ...`, `NAMA MAHASISWA - NIM`, `NAMA FAKULTAS`, `NAMA KAMPUS/UNIVERSITAS`, dan tahun).
  Setiap baris adalah satu blok `::: {custom-style="Sampul"}`; jangan ubah nama gayanya.
- **Logo:** timpa `assets/logo-kampus.png` dengan logo kampus Anda (PNG atau JPG persegi; kalau
  memakai nama atau format lain, ubah jalurnya di baris `![](assets/logo-kampus.png)`). Logo yang
  ada sekarang hanyalah placeholder "ACME". Ukurannya 4 cm; ubah di `{width=4cm height=4cm}`.
- **Tampilan:** gaya `Sampul Judul`, `Sampul Logo`, dan `Sampul` (rata tengah, tebal, spasi tunggal)
  dibuat otomatis di `reference.docx`; jarak antarbagian diatur di `GAYA_SAMPUL` pada
  `scripts/reference_docx.py`.
- Template `jurnal` tidak memakai sampul (artikel jurnal diawali judul dan penulis).
- Sampul yang tidak sesuai pedoman kampus (misalnya ada kolom pembimbing atau tulisan "Diajukan
  untuk memenuhi ...") ditambahkan dengan menyisipkan blok `Sampul` baru di urutan yang diinginkan.

## Impor dari dokumen Word

Sudah punya `.docx`: template resmi kampus, atau makalah lama? Perintah `impor` mengambil
**format** dan/atau **isinya** untuk kategori mana pun (`makalah`, `jurnal`, `tugas-akhir`):

```
python3 tasks.py impor dokumen.docx --kategori tugas-akhir              # format dan isi
python3 tasks.py impor template-kampus.docx --kategori tugas-akhir --hanya format
python3 tasks.py impor makalah-lama.docx --kategori makalah --hanya isi
```

(Windows: `py tasks.py impor ...`.)

| Yang diambil | Hasilnya |
|---|---|
| **Format** (margin, kertas, font, gaya judul; header/footer menurut dokumentasi Pandoc, belum diuji di sini) | menjadi `pandoc/reference.docx` |
| **Isi** | `draft/<kategori>/`: makalah dan jurnal menjadi satu `naskah.md`; tugas akhir dipecah per Heading 1 (`00-awal.md`, `01-kata-pengantar.md`, `02-bab-i-pendahuluan.md`, dst.) dan tiap bab diawali pemisah halaman. Pemisah halaman di dokumen sumber dipertahankan bila berada di paragraf biasa atau di depan judul; di dalam tabel, daftar, atau teks tebal/miring dihapus dan dilaporkan |
| **Gambar** | `assets/impor-<nama-berkas>/gambar-01.png`, `gambar-02.png`, dst. (urutan kemunculan) |
| **Laporan** | dicetak di terminal: apa yang tidak terbawa dan perlu Anda cek |

Pengamannya:

- Berkas yang akan ditimpa dicadangkan lebih dulu: `pandoc/reference.bak-<waktu>.docx`,
  `draft/<kategori>.bak-<waktu>/`, dan `assets/impor-<nama>.bak-<waktu>/` (tidak masuk git). Dokumen sumber
  tidak diubah.
- Urutannya: dokumen dikonversi di folder sementara, format baru diuji dengan Pandoc (dikembalikan bila
  ditolak), baru gambar dan naskah ditulis. Gagal di tahap mana pun sebelum itu tidak mengubah proyek.
- Gaya sampul (`Sampul`, `Sampul Judul`, `Sampul Logo`) ditambahkan ke format hasil impor bila belum
  ada, tanpa mengubah font, ukuran, atau margin dokumen Anda.

Yang sebaiknya Anda ketahui:

- **Judul bab harus bergaya Heading 1** di dokumen sumber agar tugas akhir bisa dipecah per bab.
  Dokumen yang judulnya hanya dicetak tebal tanpa gaya masuk seluruhnya ke `00-awal.md`.
- **Sitasi:** sitasi plugin (Mendeley, Zotero, EndNote) menjadi teks biasa, dan laporan
  menghitungnya. Pasang ulang sebagai `[@kunci]` dengan skill `verifikasi-referensi`. Pengenalan
  plugin hanya diuji dengan dokumen buatan, belum dengan dokumen Mendeley asli.
- **Daftar isi/tabel/gambar** (paragraf bergaya TOC) dibuang, karena template membuatnya lewat field
  Word. Daftar pustaka berupa teks statis tetap ada sampai Anda menggantinya dengan `::: {#refs}`.
- **Sampul dan bagian depan** dokumen sumber masuk sebagai teks biasa, bukan sampul template.
  Nomor halaman romawi/angka, kotak teks, dan komentar tidak terbawa; perubahan terlacak diterima
  otomatis; persamaan menjadi LaTeX.
- **Format `.dotx` dan `.doc`** tidak langsung didukung: simpan sebagai `.docx` dulu.
- Setelah impor, `scripts/cek_docx.py` dan tes di `__test__/` (dijalankan di CI) mengharapkan isi
  contoh template. Di repositori penelitian Anda, hapus langkah CI itu atau sesuaikan.

## Menyesuaikan template untuk penelitian Anda

1. **Naskah:** edit judul dan isi di folder kategori yang Anda pilih. Ubah struktur bab sesuai
   kebutuhan.
2. **Referensi:** hapus dua contoh di `refs/library.bib` dan isi dengan sumber Anda.
3. **Aturan untuk Claude:** sesuaikan `CLAUDE.md` (batas usia referensi, bahasa, aturan bidang Anda).
4. **Analisis:** ganti `analisis/contoh_analisis.py` dengan skrip analisis Anda (Python, R, dsb.)
   dan taruh data mentah di `data/raw/`. Butuh paket tambahan? Tulis di `requirements.txt`
   lalu jalankan `python3 tasks.py setup` lagi.
5. **Bahasa:** ubah `lang: id-ID` di berkas naskah (mis. `en-US`) bila menulis bukan dalam
   bahasa Indonesia. Heading "Daftar Pustaka" ikut diubah manual.
6. **Gaya sitasi:** APA 7 dan MLA 9 sudah tersedia (lihat bagian "Gaya sitasi: APA atau MLA").
   Gaya lain (IEEE, Harvard, Chicago, dst.): unduh berkas `.csl` dari
   <https://github.com/citation-style-language/styles>, simpan ke `pandoc/`, lalu tambahkan satu
   baris di `GAYA_SITASI` pada `tasks.py`.

## Gaya sitasi: APA atau MLA

Referensi ditulis sekali di `refs/library.bib`; gaya sitasi dipilih saat build:

| | APA 7 (bawaan) | MLA 9 |
|---|---|---|
| Perintah | `python3 tasks.py makalah` | `python3 tasks.py makalah --gaya mla` |
| Hasil | `output/makalah.docx` | `output/makalah-mla.docx` |
| Sitasi di teks | (Creswell & Creswell, 2023, hlm. 12) | (Creswell dan Creswell 12) |
| Daftar pustaka | Creswell, J. W., & Creswell, J. D. (2023). *Judul*. Penerbit. | Creswell, John W., dan J. David Creswell. *Judul*. Penerbit, 2023. |

Berlaku untuk `makalah`, `jurnal`, dan `tugas-akhir`. Kalau proyek Anda seluruhnya MLA, ubah
`GAYA_DEFAULT = "mla"` di `tasks.py` supaya tidak perlu mengetik `--gaya mla`; gaya yang bukan
bawaan diberi akhiran nama berkas supaya tidak saling menimpa.

Tips untuk MLA:

- Tulis nomor halaman di sitasi: `[@creswell2023, 12]`. MLA tidak memuat tahun di teks.
- Daftar pustaka MLA disebut *Works Cited*. Judul bagiannya ditulis manual di berkas naskah
  (mis. ganti "DAFTAR PUSTAKA" sesuai pedoman Anda).
- Edisi buku: tulis `edition = {6th}` di `.bib` supaya tercetak "6th ed.", bukan "6 ed.".
- Yang diatur otomatis hanya sitasi dan daftar pustaka. Format dokumen MLA (spasi ganda, kepala
  halaman dengan nama dan nomor halaman, blok identitas di halaman pertama) diatur di Word atau
  `pandoc/reference.docx`.
- Batas usia referensi 5 tahun (`cek-referensi`) tidak ada hubungannya dengan MLA; itu aturan
  proyek Anda dan bisa diubah dengan `--maks`.

## Sehari-hari

| Tujuan | macOS / Linux | Windows |
|---|---|---|
| Siapkan lingkungan Python (sekali) | `python3 tasks.py setup` | `py tasks.py setup` |
| Buat `.docx` makalah | `python3 tasks.py makalah` | `py tasks.py makalah` |
| Buat `.docx` jurnal | `python3 tasks.py jurnal` | `py tasks.py jurnal` |
| Buat `.docx` skripsi/tesis | `python3 tasks.py tugas-akhir` | `py tasks.py tugas-akhir` |
| Cek usia dan status referensi | `python3 tasks.py cek-referensi` | `py tasks.py cek-referensi` |
| Jalankan analisis | `python3 tasks.py analisis` | `py tasks.py analisis` |

Hasilnya ada di `output/<kategori>.docx`. Pengguna macOS/Linux yang punya `make` bisa memakai
`make makalah`, `make cek-referensi`, dan seterusnya (pembungkus untuk `tasks.py`).

`cek-referensi` memakai tahun berjalan sebagai tahun penulisan dan batas usia sumber 5 tahun.
Ubah dengan `--tahun 2027` dan `--maks 10`.

## Referensi dari Mendeley atau Zotero

1. Di pengelola referensi Anda, ekspor ke format **BibTeX (.bib)**. Nama menunya bisa berbeda
   antarversi.
2. Gabungkan hasilnya ke `refs/library.bib`.
3. Kunci sitasi (misalnya `creswell2023`) dipakai di naskah: `[@creswell2023]`.
4. Pengelola referensi kadang menghasilkan kunci acak. Ubah ke pola `nama-tahun` agar mudah diingat.
5. Setelah menambah entri, isi field `note` (`[dibaca penuh]` / `[abstrak saja]` /
   `[belum diverifikasi]`) lalu jalankan `cek-referensi`.

Plugin sitasi di dalam Word/ONLYOFFICE tidak diperlukan, karena sitasi dibuat oleh Pandoc.

## Struktur folder

```
CLAUDE.md             aturan yang dibaca Claude (gaya sitasi, batas usia sumber, larangan mengarang)
.claude/skills/       skill agen: verifikasi-referensi (cara mencari dan memverifikasi sumber)
tasks.py              pelari tugas lintas platform (setup, makalah, jurnal, tugas-akhir, impor, reference, cek-referensi, analisis)
requirements.txt      daftar paket Python untuk analisis (dipasang ke .venv/ oleh `setup`)
Makefile              pembungkus tipis untuk tasks.py (macOS/Linux)
draft/makalah/        naskah makalah akademik (edit di sini bila memilih makalah)
draft/jurnal/         naskah artikel jurnal penelitian
draft/tugas-akhir/    naskah skripsi/tesis, satu berkas per bab
refs/library.bib      daftar referensi
refs/pdf/             PDF jurnal (tidak masuk git)
data/raw/             data mentah (jangan diubah); berisi contoh_data.csv untuk contoh
analisis/             skrip analisis; berisi contoh_analisis.py untuk contoh
assets/               logo-kampus.png (logo sampul; placeholder ACME, ganti dengan logo kampus Anda)
notes/                catatan bacaan, ringkasan jurnal
pandoc/               apa.csl (APA 7), mla.csl (MLA 9), dan reference.docx (gaya Word)
scripts/cek_tahun.py  pemeriksa usia dan status referensi
scripts/cek_docx.py   pemeriksa struktur dan format .docx hasil build (dipakai CI)
scripts/reference_docx.py  mengatur format reference.docx (font, ukuran, spasi, margin)
scripts/impor_docx.py      logika perintah impor (docx -> format + Markdown); tes: __test__/ (lihat __test__/README.md)
output/               hasil .docx (dibuat ulang, tidak masuk git)
.github/workflows/    CI: menguji pipeline di Windows, macOS, dan Linux
```

## Memakai agen AI: Claude Code atau OpenCode

Aturan proyek ada di `CLAUDE.md` dan skill di `.claude/skills/`. Keduanya dibaca oleh:

- **Claude Code:** otomatis. Minta, misalnya, "tambahkan referensi tentang X dan verifikasi".
- **OpenCode:** berdasarkan [dokumentasi OpenCode](https://opencode.ai/docs/instructions),
  `CLAUDE.md` dibaca selama tidak ada `AGENTS.md` di folder yang sama, dan `.claude/skills/`
  termasuk lokasi skill yang dipindai. Skill dimuat model lewat alat `skill`, atau Anda panggil
  dengan `@verifikasi-referensi` di prompt. Jangan membuat `AGENTS.md` terpisah kecuali Anda
  memang ingin menggantikan `CLAUDE.md` (kalau dibuat, `CLAUDE.md` diabaikan di folder itu).
  Variabel lingkungan `OPENCODE_DISABLE_CLAUDE_CODE=1` mematikan pembacaan itu.

Skill hanya berisi prosedur. Pencarian web dan pembacaan PDF memakai alat yang dimiliki agen
yang Anda pakai, dan butuh model/penyedia yang aktif di akun Anda.

## Membaca PDF jurnal (opsional)

Claude membaca PDF lewat `pdftotext` (paket poppler) bila tersedia:
macOS `brew install poppler`, Windows `winget install poppler` atau `scoop install poppler`,
Debian/Ubuntu `sudo apt install poppler-utils`.

## Yang perlu diperiksa manual

- **Nomor halaman dan daftar isi:** Pandoc tidak membuatnya. Tambahkan di Word/ONLYOFFICE
  pada berkas `.docx` di `output/`.
- **Gaya APA 7 dan MLA 9:** `apa.csl` dan `mla.csl` berasal dari repositori resmi CSL
  (citation-style-language/styles, lisensi CC BY-SA 3.0). Cocokkan sesekali dengan pedoman
  institusi Anda. Dengan `lang: id-ID`, MLA menulis "dan" dan "dkk." (bukan "and" dan "et al.").
- **Sitasi bahasa Indonesia:** `lang: id-ID` membuat sitasi dalam kurung memakai "dkk."
  (contoh: `(Wickham dkk., 2023)`). Sudah diuji di Windows, macOS, dan Linux lewat CI.
- **Sitasi dalam kalimat:** `@creswell2023` menghasilkan "Creswell & Creswell (2023)", sedangkan
  APA 7 meminta "dan" pada sitasi naratif. Tulis manual: `Creswell dan Creswell [-@creswell2023]`.
