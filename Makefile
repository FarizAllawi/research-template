# Pembungkus tipis untuk pengguna macOS/Linux. Semua logika ada di tasks.py,
# yang juga bisa dijalankan langsung di Windows: py tasks.py docx

PYTHON ?= python3

.PHONY: setup docx tugas-akhir reference cek-referensi analisis help

help:
	@$(PYTHON) tasks.py --help

setup docx tugas-akhir reference cek-referensi analisis:
	@$(PYTHON) tasks.py $@
