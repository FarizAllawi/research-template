"""Hitung nilai tambah pengolahan dengan metode Hayami.

Semua nilai dihitung per kg BAHAN BAKU (input), sesuai kerangka Hayami.
Contoh di bagian bawah memakai angka Santi & Wahyudi (2021) tentang jahe merah instan,
sehingga hasil hitungan bisa dicocokkan dengan angka yang mereka laporkan.

Jalankan:  python3 -I analisis/nilai_tambah_hayami.py
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class MasukanHayami:
    input_kg: float                      # bahan baku per periode (kg)
    output_kg: float                     # produk jadi per periode (kg)
    harga_output_per_kg: float           # harga jual produk (Rp/kg produk)
    harga_bahan_baku_per_kg: float       # harga bahan baku (Rp/kg bahan baku)
    input_lain_per_kg: float             # sumbangan input lain (Rp/kg bahan baku)
    pendapatan_tk_per_kg: float          # pendapatan tenaga kerja (Rp/kg bahan baku)


@dataclass(frozen=True)
class HasilHayami:
    faktor_konversi: float
    nilai_output: float                  # Rp/kg bahan baku
    nilai_tambah: float                  # Rp/kg bahan baku
    rasio_nilai_tambah: float            # % dari nilai output
    pangsa_tenaga_kerja: float           # % dari nilai tambah
    keuntungan: float                    # Rp/kg bahan baku
    tingkat_keuntungan: float            # % dari nilai output


def hitung(m: MasukanHayami) -> HasilHayami:
    if m.input_kg <= 0 or m.output_kg < 0:
        raise ValueError("input_kg harus > 0 dan output_kg tidak boleh negatif")
    faktor = m.output_kg / m.input_kg
    nilai_output = faktor * m.harga_output_per_kg
    if nilai_output <= 0:
        raise ValueError("nilai output harus > 0")
    nilai_tambah = nilai_output - m.harga_bahan_baku_per_kg - m.input_lain_per_kg
    keuntungan = nilai_tambah - m.pendapatan_tk_per_kg
    return HasilHayami(
        faktor_konversi=faktor,
        nilai_output=nilai_output,
        nilai_tambah=nilai_tambah,
        rasio_nilai_tambah=nilai_tambah / nilai_output * 100,
        pangsa_tenaga_kerja=(m.pendapatan_tk_per_kg / nilai_tambah * 100) if nilai_tambah else float("nan"),
        keuntungan=keuntungan,
        tingkat_keuntungan=keuntungan / nilai_output * 100,
    )


def _contoh_santi_wahyudi_2021() -> None:
    hasil = hitung(MasukanHayami(
        input_kg=50, output_kg=100, harga_output_per_kg=175_000,
        harga_bahan_baku_per_kg=50_000, input_lain_per_kg=114_739,
        pendapatan_tk_per_kg=45_000,
    ))
    print(f"Faktor konversi      : {hasil.faktor_konversi:.2f}")
    print(f"Nilai output         : Rp{hasil.nilai_output:,.0f}/kg bahan baku")
    print(f"Nilai tambah         : Rp{hasil.nilai_tambah:,.0f}/kg bahan baku")
    print(f"Rasio nilai tambah   : {hasil.rasio_nilai_tambah:.2f}%")
    print(f"Pangsa tenaga kerja  : {hasil.pangsa_tenaga_kerja:.2f}%")
    print(f"Keuntungan           : Rp{hasil.keuntungan:,.0f}/kg bahan baku")
    print(f"Tingkat keuntungan   : {hasil.tingkat_keuntungan:.2f}%")
    # Angka yang dilaporkan Santi & Wahyudi (2021): 185.261 | 52,93% | 24,29% | 140.261 | 40,07%
    assert round(hasil.nilai_tambah) == 185_261
    assert round(hasil.rasio_nilai_tambah, 2) == 52.93
    assert round(hasil.pangsa_tenaga_kerja, 2) == 24.29
    assert round(hasil.keuntungan) == 140_261
    assert round(hasil.tingkat_keuntungan, 2) == 40.07
    print("Cocok dengan angka yang dilaporkan di artikel.")


if __name__ == "__main__":
    _contoh_santi_wahyudi_2021()
