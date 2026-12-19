---
name: verifikasi-referensi
description: Cari, verifikasi, dan catat referensi ilmiah ke refs/library.bib tanpa mengarang sumber. Pakai saat menambah sitasi, mencari jurnal pendukung, memeriksa apakah sumber benar-benar ada, atau sebelum menulis klaim yang perlu dikutip.
---

# Verifikasi referensi

Tujuan: setiap sumber di `refs/library.bib` benar-benar ada, berusia sesuai batas, dan
isinya mendukung klaim yang dikutip. Jangan pernah menulis metadata (penulis, tahun, DOI,
volume, halaman) dari ingatan.

## Langkah

1. **Tentukan klaim.** Tulis dulu kalimat atau data yang butuh sumber. Cari sumber untuk klaim
   itu, bukan sebaliknya.
2. **Cari kandidat** dengan alat pencarian web yang tersedia. Utamakan jurnal bereputasi,
   repositori institusi, atau penerbit resmi. Hormati batas usia di `CLAUDE.md`
   (bawaan: 5 tahun dari tahun penulisan).
3. **Buka halaman sumbernya.** Ambil metadata dari halaman penerbit/DOI, bukan dari hasil
   pencarian. DOI harus dibuka dan cocok dengan judulnya. Jika halaman tidak bisa dibuka,
   anggap belum terverifikasi.
4. **Baca isinya.** Unduh PDF ke `refs/pdf/` lalu ekstrak teks:
   `pdftotext -layout refs/pdf/<berkas>.pdf -` (paket poppler). Bila PDF tidak bisa
   diunduh atau dibaca (paywall, galat server, hasil kosong), baca abstrak saja dan catat itu.
5. **Cocokkan klaim.** Temukan angka atau pernyataan yang dikutip di teks sumber. Jika tidak
   ditemukan, jangan dikutip; cari sumber lain atau ubah klaimnya.
6. **Catat di `refs/library.bib`.** Kunci berpola `namatahun` (mis. `wickham2023`). Isi
   field `note` dengan SATU status:
   - `[dibaca penuh]`: isi PDF dibaca dan klaim dicocokkan.
   - `[abstrak saja]`: hanya abstrak atau halaman penerbit yang terbaca.
   - `[belum diverifikasi]`: ada di pencarian tapi halamannya tidak bisa dibuka.
7. **Jalankan pemeriksa:** `python3 tasks.py cek-referensi` (Windows: `py tasks.py cek-referensi`).
   Perbaiki semua entri yang ditandai: terlalu lama, tanpa tahun, atau belum dibaca penuh.
8. **Sitasi di naskah** hanya dengan kunci dari `library.bib`: `[@kunci]` di berkas naskah di `draft/<kategori>/`.

## Larangan

- Jangan menambah entri tanpa membuka sumbernya.
- Jangan mengisi DOI, halaman, atau nama penulis dari ingatan. Tulis kosong dan beri
  `[belum diverifikasi]`.
- Jangan menyatakan klaim "didukung sumber" bila hanya abstrak yang dibaca; sebutkan batasnya.
- Jangan menulis sitasi manual di naskah (mis. "(Creswell, 2023)") karena tidak masuk daftar pustaka.

## Laporan akhir

Beri ringkasan singkat untuk pengguna: sumber apa yang ditambah, status tiap sumber
(dibaca penuh / abstrak saja / belum diverifikasi), dan apa yang perlu dicek manual
(mis. PDF yang gagal dibuka beserta alasannya).
