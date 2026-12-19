# Pembungkus tipis untuk pengguna macOS/Linux. Semua logika ada di tasks.py,
# yang juga bisa dijalankan langsung di Windows: py tasks.py makalah

PYTHON ?= python3

.PHONY: setup makalah jurnal tugas-akhir impor reference cek-referensi analisis help

help:
	@$(PYTHON) tasks.py --help

setup makalah jurnal tugas-akhir reference cek-referensi analisis:
	@$(PYTHON) tasks.py $@

# make tidak menerima opsi bergaya --kategori, jadi impor memakai variabel:
#   make impor DOK=dokumen.docx KATEGORI=makalah [HANYA=format|isi]
impor:
	@test -n "$(DOK)" -a -n "$(KATEGORI)" || { echo "Pakai: make impor DOK=dokumen.docx KATEGORI=makalah|jurnal|tugas-akhir [HANYA=format|isi]"; exit 2; }
	@$(PYTHON) tasks.py impor "$(DOK)" --kategori "$(KATEGORI)" $(if $(HANYA),--hanya $(HANYA))
