# Pembungkus tipis untuk pengguna macOS/Linux. Semua logika ada di tasks.py,
# yang juga bisa dijalankan langsung di Windows: py tasks.py docx

PYTHON ?= python3

.PHONY: docx reference cek-referensi analisis help

help:
	@$(PYTHON) tasks.py --help

docx reference cek-referensi analisis:
	@$(PYTHON) tasks.py $@
