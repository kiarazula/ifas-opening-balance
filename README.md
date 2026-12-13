# IFAS Opening Balance

Modul Python mandiri untuk memvalidasi saldo pembukaan dengan pembukuan berpasangan.
Draf boleh kosong atau belum seimbang. Sebelum pembukuan, setiap baris harus punya
unit, akun, dan nominal di salah satu sisi; total debit dan kredit harus sama
di setiap unit. Pemeriksaan ini tidak membukukan atau menyimpan transaksi.

**Status:** rilis awal, bukan sistem akuntansi lengkap. Ini turunan kecil dari logika validasi
IFAS, bukan aplikasi IFAS lengkap. Aturan unit dan tanggal minimum tidak
dikunci ke organisasi tertentu. Contoh hanya berisi data fiktif.

## Coba

Python 3.10+; tidak perlu instal paket, database, akun, atau koneksi internet.

```sh
python opening_balance.py draft.json
python opening_balance.py balanced.json --posting --unit DEMO
python -m unittest -v
```

Contoh kedua menghasilkan status valid dengan neto `0` sen untuk unit DEMO.
Kode keluar `0` berarti valid, `1` berarti gagal validasi atau berkas tidak
dapat dibaca. Gunakan nominal desimal dengan titik, misalnya `"125.50"`.
Tidak ada pembulatan otomatis; hasil neto berupa satuan terkecil (sen).
Ini adalah validator struktur dan keseimbangan, bukan pemeriksaan kewajaran akuntansi.

## Pakai dari Python

```python
from opening_balance import validate_lines

lines = [
    {"unit": "DEMO", "account": "CASH", "debit": "125.50"},
    {"unit": "DEMO", "account": "OPENING_EQUITY", "credit": "125.50"},
]
assert validate_lines(lines, posting=True, allowed_units={"DEMO"}) == {"DEMO": 0}
```

## Lisensi

[MIT](LICENSE). Contoh dan tes menggunakan data fiktif.
