# nama_app/kompres.py (atau letakkan di file terpisah khusus upload path)
import os
from django.core.exceptions import ValidationError
from django.utils.text import slugify

def surat_upload_path(instance, filename):
    # 1. Ambil ekstensi file dan ubah ke huruf kecil
    ext = filename.split('.')[-1].lower()
    
    # 2. Whitelist ekstensi file yang diizinkan
    allowed_extensions = ['pdf', 'doc', 'docx', 'xls', 'xlsx', 'jpg', 'jpeg', 'png']
    if ext not in allowed_extensions:
        raise ValidationError("Format file tidak didukung.")
    
    # 3. Sanitasi teks agar aman digunakan sebagai nama folder/file di sistem operasi
    safe_rup = slugify(str(instance.kode_rup))
    safe_unik = slugify(str(instance.kode_unik))
    
    # 4. Format nama file baru: TANGGAL_KODEUNIK.ext
    new_filename = f"{instance.tgl_file}_{safe_unik}.{ext}"
    
    # 5. Buat struktur folder: media/rup_//
    folder_path = os.path.join(f"data_{safe_rup}", safe_unik)
    
    # Gabungkan folder dan nama file akhir
    return os.path.join(folder_path, new_filename)