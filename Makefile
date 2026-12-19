# Pembungkus tipis untuk pengguna macOS/Linux. Semua logika ada di tasks.py,
# yang juga bisa dijalankan langsung di Windows: py tasks.py makalah

PYTHON ?= python3

.PHONY: setup makalah jurnal tugas-akhir reference cek-referensi analisis help

help:
	@$(PYTHON) tasks.py --help

setup makalah jurnal tugas-akhir reference cek-referensi analisis:
	@$(PYTHON) tasks.py $@
