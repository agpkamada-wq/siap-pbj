from django.db import models

class SuratMasuk(models.Model):
    # Sesuain sama gambar.png lu
    nomor_surat = models.CharField(max_length=255, blank=True, null=True, db_column='nomor_surat')
    pengirim = models.CharField(max_length=255, blank=True, null=True)
    perihal = models.CharField(max_length=255, blank=True, null=True)
    tanggal_surat = models.CharField(max_length=100, blank=True, null=True) # di DB lu varchar(100), jangan DateField dulu
    file_surat = models.CharField(max_length=100, blank=True, null=True)
    ringkasan = models.TextField(blank=True, null=True)
    kategori = models.CharField(max_length=50, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True, null=True)

    class Meta:
        db_table = 'surat_suratmasuk'  # INI KUNCINYA - paksa baca tabel yang di screenshot
        managed = False  # biar Django gak ngotak-atik tabel manual lu

    def __str__(self):
        return self.nomor_surat or f"Surat {self.id}"