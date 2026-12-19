# Template penelitian: Markdown -> .docx (APA 7) dengan Pandoc.
# Prasyarat: pandoc (sudo pacman -S pandoc) dan python3.

PANDOC  ?= pandoc
PYTHON  ?= python3
NASKAH  := draft/naskah.md
BIB     := refs/library.bib
CSL     := pandoc/apa.csl
REFDOC  := pandoc/reference.docx
OUT     := output/naskah.docx

# Samakan dengan bagian "Pengaturan proyek" di CLAUDE.md bila diubah.
TAHUN_TULIS ?= 2026
MAKS_USIA   ?= 5

.PHONY: docx reference cek-referensi hayami help

help:
	@echo "make docx            naskah.md -> $(OUT)"
	@echo "make reference       buat $(REFDOC) (sekali saja)"
	@echo "make cek-referensi   tandai referensi yang terlalu lama"
	@echo "make hayami          contoh hitung nilai tambah (metode Hayami)"

docx: $(OUT)

$(OUT): $(NASKAH) $(BIB) $(CSL) $(REFDOC)
	mkdir -p output
	$(PANDOC) $(NASKAH) \
	  --citeproc \
	  --bibliography=$(BIB) \
	  --csl=$(CSL) \
	  --reference-doc=$(REFDOC) \
	  -o $@

# Dokumen acuan gaya (font, spasi, margin). Setelah dibuat, buka di ONLYOFFICE,
# ubah gaya "Normal", "Heading 1-3", dsb., lalu simpan sebagai .docx yang sama.
$(REFDOC):
	$(PANDOC) -o $@ --print-default-data-file reference.docx

reference: $(REFDOC)

cek-referensi:
	$(PYTHON) -I scripts/cek_tahun.py $(BIB) --tahun $(TAHUN_TULIS) --maks $(MAKS_USIA)

hayami:
	$(PYTHON) -I analisis/nilai_tambah_hayami.py
