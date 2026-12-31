import os, re
import fitz
from datetime import datetime
from PIL import Image, ImageEnhance
import pytesseract

# --- AUTO CARI TESSERACT, JANGAN PAKAI FILE SETUP .exe ---
POSSIBLE_PATHS = [
    r'C:\Program Files\Tesseract-OCR\tesseract.exe',
    r'C:\Tesseract-OCR\tesseract.exe',
    r'C:\Users\ASUS\AppData\Local\Tesseract-OCR\tesseract.exe',
]

for p in POSSIBLE_PATHS:
    if os.path.exists(p):
        pytesseract.pytesseract.tesseract_cmd = p
        print(f"[INFO] Tesseract ketemu di: {p}")
        break
else:
    # fallback, coba dari PATH
    pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

def preprocess(pil_img):
    img = pil_img.convert("L")
    w,h = img.size
    img = img.resize((w*2, h*2), Image.LANCZOS)
    img = ImageEnhance.Contrast(img).enhance(2.5)
    img = ImageEnhance.Sharpness(img).enhance(2.0)
    return img.point(lambda x: 0 if x < 140 else 255, '1')

def baca_surat_dengan_ai(file_path):
    full_text = ""
    try:
        doc = fitz.open(file_path)
        for page in doc:
            txt = page.get_text("text")
            if len(txt.strip()) < 40: # SCAN
                pix = page.get_pixmap(dpi=400)
                pil = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                pil = preprocess(pil)
                try:
                    # coba ind+eng, kalau ind gak ada fallback ke eng
                    try:
                        txt = pytesseract.image_to_string(pil, lang='ind+eng', config='--oem 3 --psm 6')
                    except:
                        txt = pytesseract.image_to_string(pil, lang='eng', config='--oem 3 --psm 6')
                except Exception as oe:
                    print(f"OCR gagal di halaman: {oe}")
                    txt = ""
            full_text += txt + "\n"
    except Exception as e:
        print(f"ERROR BUKA PDF: {e}")
        full_text = ""

    print("===== TEKS OCR =====")
    print(full_text[:3000])
    print("=====================")

    # --- NOMOR SURAT ---
    nomor = ""
    m = re.search(r'Nomor\s*[:\-]\s*([^\n]+)', full_text, re.I)
    if m: nomor = m.group(1).strip()
    
    if not nomor:
        m = re.search(r'(6\s*0\s*0[\.\,\s]*1[\.\,\s]*14[^\n]{0,50})', full_text, re.I)
        if m: nomor = m.group(1).strip()
    
    if not nomor:
        fname = os.path.basename(file_path)
        m = re.search(r'(\d{2,}[\.\-]+\d+[\.\-/\d]+)', fname)
        if m: nomor = m.group(1)

    # Bersihin tapi jangan jadi /// semua
    if nomor:
        nomor = nomor.replace('//','/').replace('S/.','Srt.').strip()[:120]

    # --- TANGGAL ---
    tanggal = ""
    m = re.search(r'(\d{1,2}\s+(?:Januari|Februari|Maret|April|Mei|Juni|Juli|Agustus|September|Oktober|November|Desember)\s+\d{4})', full_text, re.I)
    if m: tanggal = m.group(1)
    else:
        m = re.search(r'(\d{1,2}[-/]\d{1,2}[-/]\d{4})', full_text)
        if m: tanggal = m.group(1)
    
    if not tanggal:
        try:
            ts = os.path.getmtime(file_path)
            tanggal = datetime.fromtimestamp(ts).strftime("%d %B %Y")
        except:
            tanggal = datetime.now().strftime("%d %B %Y")

    tahun = re.search(r'20\d{2}', nomor or full_text)
    tahun = tahun.group(0) if tahun else str(datetime.now().year)

    pengirim = f"DPUPRPKP/{tahun}"
    perihal = "Delegasi Tahap II"
    m = re.search(r'Perihal\s*[:\-]\s*([^\n]+)', full_text, re.I)
    if m:
        raw = m.group(1).strip()
        if len(raw) > 3:
            perihal = raw[:150]

    if len(full_text.strip()) > 50:
        ringkasan = " ".join(full_text.split())[:600]
    else:
        ringkasan = f"Surat {perihal} dari {pengirim} Nomor {nomor} Tahun {tahun}"

    return {
        "nomor_surat": nomor,
        "pengirim": pengirim,
        "perihal": perihal,
        "tanggal_surat": tanggal,
        "ringkasan": ringkasan,
        "kategori": "Delegasi"
    }