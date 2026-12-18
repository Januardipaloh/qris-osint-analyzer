# QRIS OSINT & Location Analyzer

Alat baris perintah (CLI) berbasis Python untuk mengekstrak metadata teknis dari gambar atau *raw string* QRIS standar Bank Indonesia (EMVCo), mengidentifikasi bank/e-wallet pengakuisisi (*acquirer*), serta memetakan lokasi administratif hingga tingkat desa/kelurahan berdasarkan kode pos.

## Instalasi

1. Clone repositori ini:
   ```bash
   git clone https://github.com
   cd qris-osint-analyzer
   ```

2. Instal dependensi:
   ```bash
   pip install -r requirements.txt
   ```

## Cara Penggunaan (CMD / Terminal)

**Analisis dari file gambar (PNG/JPG/Screenshot):**
```bash
python analyzer.py -i lokasi/gambar_qris.png
```

**Analisis dari teks mentah (Raw Payload QR):**
```bash
python analyzer.py -s "00020101021126610014COM.GO-JEK.WWW..."
```
