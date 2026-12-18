import sys
import argparse
import cv2
import requests
from pyzbar.pyzbar import decode

# Database Kode NNS / Pengakuisisi (Acquirer) Populer di Indonesia
ACQUIRER_MAP = {
    "93600002": "BRI (Bank Rakyat Indonesia)",
    "93600008": "Bank Mandiri",
    "93600009": "BNI (Bank Negara Indonesia)",
    "93600014": "BCA (Bank Central Asia)",
    "93600022": "CIMB Niaga",
    "93600451": "BSI (Bank Syariah Indonesia)",
    "93600503": "Nobu Bank",
    "93600811": "OVO (PT Visionet Internasional)",
    "93600812": "DANA (PT Espay Debit Indonesia Koe)",
    "93600814": "ShopeePay (PT AirPay International Indonesia)",
    "93600815": "LinkAja (PT Fintek Karya Nusantara)",
    "93600898": "Bank Jago",
    "93600911": "LinkAja",
    "93600914": "GoPay (PT Dompet Anak Bangsa)",
    "93600915": "DANA",
    "93600918": "SeaBank",
}

def read_qr_from_image(image_path):
    """Membaca payload string QRIS dari gambar dengan teknik enhancement."""
    img = cv2.imread(image_path)
    if img is None:
        raise FileNotFoundError(f"Gambar tidak ditemukan: {image_path}")

    # Percobaan 1: Gambar asli
    decoded = decode(img)
    if decoded:
        return decoded[0].data.decode("utf-8")

    # Percobaan 2: Grayscale & Otsu Thresholding (untuk screenshot gelap/low contrast)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    decoded = decode(thresh)
    if decoded:
        return decoded[0].data.decode("utf-8")

    raise ValueError("Gagal mendeteksi kode QR pada gambar. Pastikan QR terlihat jelas.")

def parse_tlv(data):
    """Mengurai format Tag-Length-Value (TLV) standar EMVCo QRIS."""
    index = 0
    parsed = {}
    while index < len(data):
        if index + 4 > len(data):
            break
        tag = data[index:index+2]
        try:
            length = int(data[index+2:index+4])
        except ValueError:
            break
        value = data[index+4:index+4+length]
        parsed[tag] = value
        index += 4 + length
    return parsed

def lookup_postal_code(postal_code):
    """Mencari detail Kelurahan, Kecamatan, Kota/Kabupaten dari Kode Pos."""
    if not postal_code or not postal_code.isdigit():
        return []
    try:
        url = f"https://vercel.app{postal_code}"
        response = requests.get(url, timeout=8)
        if response.status_code == 200:
            res_json = response.json()
            if res_json.get("statusCode") == 200 and res_json.get("data"):
                return res_json["data"]
    except requests.RequestException:
        pass
    return []

def analyze_qris(payload):
    """Mengekstrak informasi intelijen dari payload string QRIS."""
    root_tags = parse_tlv(payload)
    
    # Ekstrak informasi Merchant Account (Tag 26 - 45) & NMID (Tag 51)
    acquirer_domain = "-"
    acquirer_id = "-"
    mpan = "-"
    merchant_criteria = "-"
    nmid = "-"

    for tag in range(26, 46):
        tag_str = f"{tag:02d}"
        if tag_str in root_tags:
            sub_tags = parse_tlv(root_tags[tag_str])
            acquirer_domain = sub_tags.get("00", acquirer_domain)
            mpan = sub_tags.get("01", mpan)
            if len(mpan) >= 8:
                acquirer_id = mpan[:8]
            merchant_criteria = sub_tags.get("03", merchant_criteria)

    if "51" in root_tags:
        sub_51 = parse_tlv(root_tags["51"])
        nmid = sub_51.get("02", "-")
        if merchant_criteria == "-":
            merchant_criteria = sub_51.get("03", "-")

    acquirer_name = ACQUIRER_MAP.get(acquirer_id, f"Tidak Dikenal ({acquirer_id})")
    merchant_name = root_tags.get("59", "-")
    merchant_city = root_tags.get("60", "-")
    postal_code = root_tags.get("61", "-")
    mcc = root_tags.get("52", "-")
    country = root_tags.get("58", "-")
    poi_method = "Statis (11)" if root_tags.get("01") == "11" else "Dinamis (12)" if root_tags.get("01") == "12" else root_tags.get("01", "-")

    # Pencarian Lokasi Kode Pos
    locations = lookup_postal_code(postal_code)

    # Tampilkan Hasil
    print("\n" + "="*55)
    print("               HASIL ANALISIS OSINT QRIS")
    print("="*55)
    print(f"[+] Nama Merchant     : {merchant_name}")
    print(f"[+] NMID              : {nmid}")
    print(f"[+] Kriteria Usaha    : {merchant_criteria} (UMI/UKE/UME/UBE)")
    print(f"[+] Kode Kategori(MCC): {mcc}")
    print(f"[+] Tipe QR           : {poi_method}")
    print("-" * 55)
    print("INFORMASI PENYEDIA JASA PEMBAYARAN (ACQUIRER)")
    print("-" * 55)
    print(f"[+] Pengakuisisi      : {acquirer_name}")
    print(f"[+] Kode NNS          : {acquirer_id}")
    print(f"[+] Domain Reverse    : {acquirer_domain}")
    print(f"[+] Merchant PAN      : {mpan}")
    print("-" * 55)
    print("INFORMASI WILAYAH & GEOLOKASI")
    print("-" * 55)
    print(f"[+] Kota/Kab (Tag 60) : {merchant_city}, {country}")
    print(f"[+] Kode Pos (Tag 61) : {postal_code}")

    if locations:
        print(f"\n[!] Pemetaan Kode Pos {postal_code} (Ditemukan {len(locations)} wilayah):")
        # Cocokkan kata kunci dari nama merchant jika ada nama desa di dalamnya
        name_tokens = [w.lower() for w in merchant_name.replace(",", " ").split() if len(w) > 3]
        
        for loc in locations:
            village = loc.get("village", "-")
            district = loc.get("district", "-")
            regency = loc.get("regency", "-")
            province = loc.get("province", "-")
            
            match_flag = ""
            if any(token in village.lower() or village.lower() in token for token in name_tokens):
                match_flag = "  <-- [COCOK DENGAN NAMA MERCHANT]"
                
            print(f"    - Desa/Kel: {village} | Kec: {district} | {regency}, {province}{match_flag}")
    else:
        print("\n[!] Data detail kecamatan/desa tidak ditemukan dari API kode pos.")

    print("="*55 + "\n")

def main():
    parser = argparse.ArgumentParser(description="QRIS OSINT & Location Analyzer CLI")
    parser.add_argument("-i", "--image", help="Path ke file gambar QRIS (JPG/PNG)")
    parser.add_argument("-s", "--string", help="Raw string payload QRIS langsung")
    args = parser.parse_args()

    if not args.image and not args.string:
        parser.print_help()
        sys.exit(1)

    try:
        if args.image:
            print(f"[*] Memindai gambar: {args.image}...")
            payload = read_qr_from_image(args.image)
        else:
            payload = args.string.strip()

        analyze_qris(payload)
    except Exception as e:
        print(f"\n[ERROR] {e}\n")
        sys.exit(1)

if __name__ == "__main__":
    main()
