from django.db import models

class SuratMasuk(models.Model):
    nomor_surat = models.CharField(max_length=255, blank=True)
    pengirim = models.CharField(max_length=255, blank=True)
    perihal = models.CharField(max_length=255, blank=True)
    tanggal_surat = models.CharField(max_length=100, blank=True)
    file_surat = models.FileField(upload_to='surat_masuk/')
    ringkasan = models.TextField(blank=True)
    kategori = models.CharField(max_length=50, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)