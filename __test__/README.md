# Tes: impor dokumen Word dan ekspor ulang

Menguji `python3 tasks.py impor` dan alur bolak-balik **docx -> naskah (Markdown) -> docx**. Memakai `unittest`
bawaan Python, jadi tidak ada yang perlu dipasang selain Pandoc.

```
python3 -m unittest discover -s __test__ -v      # Windows: py -m unittest discover -s __test__ -v
python3 -m unittest discover -s __test__ -p "test_roundtrip.py"   # satu berkas saja
```

## Isi folder

| Berkas | Fungsi |
|---|---|
| `fixtures/*.docx` | dokumen sumber kecil (di-commit): `makalah`, `jurnal`, `tugas-akhir`, dan `rumit` |
| `buat_fixtures.py` | membuat ulang fixture dari isi contoh template |
| `helpers.py` | salin proyek ke folder sementara, baca teks/heading/gaya/margin dari docx |
| `test_roundtrip.py` | alur bolak-balik (di bawah) |
| `test_impor_galat.py` | berkas bermasalah ditolak tanpa menyentuh apa pun; mode `--hanya`; kegagalan di tengah jalan tidak merusak naskah, gambar, atau format lama |
| `test_impor_unit.py` | fungsi murni (tanpa Pandoc): pemulih pemisah halaman, pemecah bab, pembuat nama berkas |
| `.hasil/` | docx dan naskah tiap tes, untuk dibuka manual (tidak masuk git) |

`rumit.docx` = `tugas-akhir.docx` ditambah entri daftar isi bergaya TOC1, sitasi plugin (field `ADDIN CSL_CITATION`),
dan nomor halaman romawi. Ini dokumen **buatan**, bukan dokumen Mendeley atau Word asli.

## Alur `test_roundtrip.py`

Untuk tiap fixture, di salinan proyek di `.hasil/<NamaKelas>/proyek/`:

1. **Impor** fixture menjadi `draft/<kategori>/`.
2. **Ekspor**: `tasks.py <kategori>` membangun naskah itu menjadi docx (`.hasil/<NamaKelas>/ekspor.docx`).
3. **Bandingkan ekspor dengan sumber**: teks tiap paragraf, heading (tingkat dan teks), jumlah gambar/tabel/pemisah
   halaman, ukuran kertas dan margin, serta XML gaya Normal, Heading 1-3, dan Hyperlink.
4. **Impor ekspor itu sekali lagi** (dengan nama berkas sumber): naskah harus identik dengan impor pertama.

Yang sengaja dikecualikan dari perbandingan: paragraf daftar isi/tabel/gambar (dibuang `impor` karena dibuat ulang
oleh Word lewat Update Field), spasi tata letak tabel Markdown, nama jangkar tautan internal (Pandoc 3.14+ menulisnya ber-hash,
3.11 tidak), dan gaya sampul (`Sampul*`, hilang menjadi teks biasa,
sesuai laporan `impor`).

## Yang belum diuji

- Dokumen Word atau Mendeley asli. Fixture dibuat Pandoc; `TestGayaBentukWord` meniru dua kekhasan Word
  (pemisah halaman `w:clear="all"`, ID gaya angka), tetapi itu tetap dokumen buatan.
- Tampilan di Word/ONLYOFFICE (tes membaca XML docx, tidak merender halaman).
- Daftar isi yang terisi dan nomor halaman setelah Update Field.
- Gaya sitasi MLA: naskah hasil impor tidak berisi sitasi hidup, jadi gaya (APA/MLA) tidak memengaruhi alur ini.

## Membuat ulang fixture

Jalankan dari checkout bersih (naskah di `draft/` belum Anda ubah): `python3 __test__/buat_fixtures.py`.
Fixture hanya boleh berisi teks contoh template; repositori ini publik.
