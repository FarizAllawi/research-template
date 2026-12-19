# Aturan Penelitian (dibaca Claude di setiap sesi)

Proyek ini adalah template penelitian/makalah. Naskah ditulis dalam Markdown, lalu
diubah ke `.docx` dengan Pandoc supaya bisa dirapikan di ONLYOFFICE.

## Bahasa dan gaya
- Bahasa Indonesia formal/akademik. Istilah asing dicetak miring pada kemunculan pertama.
- Sitasi dan daftar pustaka memakai **APA 7** (`pandoc/apa.csl`, bawaan) atau **MLA 9**
  (`pandoc/mla.csl`, lewat `--gaya mla` atau konstanta `GAYA_DEFAULT` di `tasks.py`). Ikuti gaya yang
  dipilih proyek ini dan jangan menyampuradukkan keduanya. `lang: id-ID` membuat "et al." menjadi
  "dkk." dan "and" menjadi "dan". Sumber ditulis sekali di `refs/library.bib`; gayanya diatur saat build.
- Nomor halaman sitasi: `[@kunci, 12]`. MLA mewajibkannya untuk kutipan langsung, dan tidak memuat
  tahun di teks.
- Sitasi di teks ditulis `[@kunci]` atau `[@kunci1; @kunci2]`. Jangan menulis sitasi manual
  seperti "(Creswell, 2023)", karena tidak akan masuk ke daftar pustaka.

## Referensi (aturan paling penting)
- **Batas usia sumber: 5 tahun** dari tahun penulisan, yaitu `tahun_penulisan - 5` sampai sekarang.
  Ubah angka ini di bagian "Pengaturan proyek" bila dosen meminta lain.
- **Dilarang mengarang sumber.** Setiap entri harus ditemukan di halaman penerbit, DOI, atau
  portal jurnal. Jika tidak bisa diverifikasi, jangan dimasukkan; laporkan ke pengguna.
- **Baca isinya sebelum mengutip klaim spesifik** (angka, definisi, metode). Ekstrak PDF dengan
  `pdftotext -layout file.pdf -` (paket poppler) bila terpasang; jika tidak, pakai alat baca PDF
  bawaan Claude Code. Abstrak saja hanya cukup untuk klaim umum.
- Beri tanda status verifikasi di field `note` pada `refs/library.bib`:
  - `[dibaca penuh]`: teks lengkap sudah dibaca.
  - `[abstrak saja]`: hanya abstrak yang dibaca.
  - `[belum diverifikasi]`: ada, tetapi belum dicek ke sumber. Jangan dikutip untuk klaim spesifik.
- Jalankan `python3 tasks.py cek-referensi` setiap kali `refs/library.bib` berubah.
- Untuk menambah atau memeriksa referensi, ikuti skill `verifikasi-referensi`
  (`.claude/skills/verifikasi-referensi/SKILL.md`).
- Satu sumber yang dikutip dari sumber lain (kutipan sekunder) harus ditandai sebagai
  "dalam" dan lebih baik dicari sumber aslinya.

## Alur kerja
- Ada tiga kategori naskah, masing-masing satu folder di `draft/` yang digabung berurutan nama berkas
  menjadi `output/<kategori>.docx` oleh `python3 tasks.py <kategori>`:
  - **makalah** (`draft/makalah/`): makalah akademik, Bab I–III.
  - **jurnal** (`draft/jurnal/`): artikel jurnal penelitian (IMRaD, abstrak Indonesia dan Inggris).
  - **tugas-akhir** (`draft/tugas-akhir/`, alias `skripsi`/`tesis`): satu berkas per bab
    (`00-depan`, `01`–`05` bab, `06-daftar-pustaka`, `99-lampiran`).
  Kerjakan hanya kategori yang dipakai proyek ini; abaikan folder kategori lain.
- `tasks.py impor` menimpa `pandoc/reference.docx` dan `draft/<kategori>/` (keduanya dicadangkan
  dulu). Jalankan hanya bila pengguna meminta dan menyebut berkas sumbernya. Baca laporannya ke
  pengguna, terutama bagian "Tidak terbawa" (sitasi plugin harus dipasang ulang ke `[@kunci]`).
- Jangan mengedit `.docx` di `output/` lewat tangan; berkas itu hasil jadi dan boleh ditimpa.
- Daftar isi, daftar tabel, dan daftar gambar di mode skripsi/tesis berupa field Word: pengguna
  memperbaruinya (klik kanan → Update Field). Nomor tabel/gambar ditulis manual di keterangannya.
  Pengesahan dan nomor halaman romawi/angka dikerjakan pengguna di Word.
- Sampul `makalah` dan `tugas-akhir` (judul, logo, nama - NIM, fakultas, kampus, tahun; urutan itu
  tetap) ada di awal `draft/makalah/naskah.md` dan `draft/tugas-akhir/00-depan.md`, memakai gaya
  `Sampul*` dan logo `assets/logo-kampus.png` (placeholder ACME; pengguna menggantinya). Jangan
  mengubah urutan atau menghapus sampul tanpa diminta; CI memeriksanya.
- **Lingkungan Python:** semua paket analisis tinggal di `.venv/` (dibuat oleh
  `python3 tasks.py setup` dari `requirements.txt`). Tambahkan paket baru ke `requirements.txt`
  lalu jalankan `setup` lagi. Jangan `pip install` ke Python sistem. Jalankan skrip analisis lewat
  `tasks.py` atau interpreter di `.venv/`, bukan `python` sistem.
- Proyek ini harus tetap berjalan di Windows, macOS, dan Linux: gunakan `tasks.py` (Python murni),
  `pathlib`, dan daftar argumen pada `subprocess`. Jangan menambah skrip bash/PowerShell atau
  perintah khusus satu OS (`rm -rf`, `cp -r`) ke alur kerja.
- Pengeditan akhir (halaman, daftar isi, sampul) dilakukan di ONLYOFFICE pada salinan
  `output/`, bukan di sumber Markdown.
- Setiap angka di naskah harus bisa ditelusuri ke sumber (sitasi) atau ke skrip di `analisis/`.
- Data mentah di `data/raw/` tidak boleh diubah. Data olahan dibuat ulang oleh skrip.
- Tulis `TODO:` di naskah untuk hal yang belum pasti, jangan diisi dengan dugaan.

## Etika
- Alat bantu AI dipakai sesuai aturan kampus. Penulis wajib memahami dan memeriksa seluruh isi.
- Jangan menyalin teks sumber. Parafrase dan beri sitasi.

## Pengaturan proyek
- Tahun penulisan: tahun berjalan (otomatis; ubah dengan `--tahun`)
- Maksimum usia referensi: 5 tahun (konstanta `MAKS_USIA_DEFAULT` di `tasks.py`)
- Format keluaran: `.docx` dengan format dari `pandoc/reference.docx`, diatur otomatis oleh
  `tasks.py reference` (konstanta di `scripts/reference_docx.py`): font **Times New Roman**, ukuran
  **12 pt**, spasi **1,5** (tabel/daftar/keterangan/daftar pustaka spasi tunggal), margin
  **kiri 4, atas 3, kanan 3, bawah 3 cm**, kertas **A4**, judul dan tautan **hitam** (judul juga tebal). Jangan mengubah
  nilai ini tanpa diminta (pengguna yang menyesuaikannya dengan pedoman kampus); CI
  (`scripts/cek_docx.py`) memeriksanya.

## Perintah
```
python3 tasks.py setup            # buat .venv dan pasang requirements.txt (sekali; ulangi bila paket bertambah)
python3 tasks.py makalah          # draft/makalah/*.md -> output/makalah.docx   (Windows: py tasks.py makalah)
python3 tasks.py jurnal           # draft/jurnal/*.md -> output/jurnal.docx
python3 tasks.py tugas-akhir      # draft/tugas-akhir/*.md -> output/tugas-akhir.docx (alias: skripsi, tesis)
python3 tasks.py makalah --gaya mla   # gaya MLA 9 -> output/makalah-mla.docx (berlaku untuk ketiga kategori)
python3 tasks.py impor dok.docx --kategori <kategori> [--hanya format|isi]   # impor .docx (cadangan otomatis)
python3 -m unittest discover -s __test__ -v   # tes impor -> naskah -> ekspor ulang (lihat __test__/README.md)
python3 tasks.py reference        # buat pandoc/reference.docx (sekali saja; --paksa untuk membuat ulang)
python3 tasks.py cek-referensi    # tandai referensi yang melewati batas usia
python3 tasks.py analisis         # jalankan analisis/contoh_analisis.py (ganti dengan analisis Anda)
```
Pengguna macOS/Linux boleh memakai `make makalah` dan sejenisnya (pembungkus untuk `tasks.py`).
