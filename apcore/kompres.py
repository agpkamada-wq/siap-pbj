import os
import uuid
import sys
from io import BytesIO
from PIL import Image
from pypdf import PdfReader, PdfWriter
from django.core.files.uploadedfile import InMemoryUploadedFile

def surat_upload_path(instance, filename):
    ext = filename.split('.')[-1].lower()
    filename_baru = f"{uuid.uuid4()}.{ext}"
    return os.path.join('surat_uploads', filename_baru)

def compress_file(file_obj, ext):
    """
    Fungsi helper untuk mengompres Gambar atau memproses PDF secara aman.
    """
    try:
        print(f"--- Memproses file: {file_obj.name} dengan ekstensi: {ext} ---")
        
        if ext in ['jpg', 'jpeg', 'png']:
            img = Image.open(file_obj)
            if img.mode in ('RGBA', 'P'):
                img = img.convert('RGB')
            
            # Resize gambar agar resolusi & ukuran mengecil
            img.thumbnail((800, 800), Image.Resampling.LANCZOS)
            
            output = BytesIO()
            img.save(output, format='JPEG', quality=75, optimize=True)
            output.seek(0)

            nama_file = file_obj.name.rsplit('.', 1)[0] + '.jpg'
            file_size = output.getbuffer().nbytes
            
            print(f"Berhasil kompres gambar! Ukuran baru: {file_size} bytes")
            
            return InMemoryUploadedFile(
                output, 'ImageField', nama_file, 'image/jpeg', file_size, None
            )

        elif ext == 'pdf':
            reader = PdfReader(file_obj)
            writer = PdfWriter()
            
            for page in reader.pages:
                writer.add_page(page)
            
            output_pdf = BytesIO()
            writer.write(output_pdf)
            output_pdf.seek(0)
            
            file_size = output_pdf.getbuffer().nbytes
            print(f"Berhasil memproses PDF! Ukuran baru: {file_size} bytes")
            
            return InMemoryUploadedFile(
                output_pdf, 'FileField', file_obj.name, 'application/pdf', file_size, None
            )
            
        else:
            print(f"Ekstensi .{ext} tidak dikompres.")

    except Exception as e:
        print(f"❌ ERROR SAAT KOMPRESI: {str(e)}")
        
    return file_obj