# nama_app/models.py
import os
from django.db import models
from apcore.kompres import surat_upload_path, compress_file


class Surat(models.Model):
    kode_rup = models.CharField(max_length=100, db_index=True)
    kode_unik = models.CharField(max_length=100, unique=True)
    tgl_file = models.DateField()
    file_surat = models.FileField(upload_to=surat_upload_path)
    created_at = models.DateTimeField(auto_now_add=True)

    #representasi teks yang mudah dibaca (misalnya di Django Admin), 
    #yaitu menampilkan gabungan antara kode_rup dan kode_unik.
    def __str__(self):
        return f"Surat {self.kode_rup} - {self.kode_unik}"

    #Sebelum file disimpan permanen, sistem mendeteksi ekstensi filenya (ext), 
    #lalu memanggil fungsi compress_file untuk memperkecil ukuran file tersebut.
    def save(self, *args, **kwargs):
        # Jalankan kompresi file sebelum disimpan
        if self.file_surat and hasattr(self.file_surat, 'file'):
            ext = self.file_surat.name.split('.')[-1].lower()
            compress_file(self.file_surat, ext)

       #Jika data ini sudah ada sebelumnya (self.pk ada) dan pengguna mengunggah file baru yang berbeda dengan file lama, 
       # maka file fisik yang lama akan otomatis dihapus dari server agar tidak menumpuk dan memboroskan penyimpanan.
        if self.pk:
            try:
                old_file = Surat.objects.get(pk=self.pk).file_surat
                if old_file and old_file != self.file_surat:
                    if os.path.isfile(old_file.path):
                        os.remove(old_file.path)
            except Surat.DoesNotExist:
                pass
                
        super().save(*args, **kwargs)

        

    #Ketika baris data Surat dihapus dari database, fungsi ini memastikan file fisik 
    #yang ada di dalam penyimpanan server 
    #ikut terhapus secara bersih, sehingga tidak meninggalkan junk files (file sampah).
    def delete(self, *args, **kwargs):
        # Hapus file fisik dari storage saat data dihapus
        if self.file_surat and os.path.isfile(self.file_surat.path):
            os.remove(self.file_surat.path)
        super().delete(*args, **kwargs)