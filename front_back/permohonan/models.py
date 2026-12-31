from django.db import models
from front_back.rup.models import PbjRup
from apcore.kompres import compress_file
from django.conf import settings

class PbjSuratPermohonan(models.Model):
    id = models.BigAutoField(primary_key=True)
    nomor_surat = models.CharField(max_length=150, null=True, blank=True)
    tanggal_surat = models.DateField(null=True, blank=True)
    kd_rup = models.ForeignKey(PbjRup, on_delete=models.CASCADE, db_column='kd_rup', null=True, blank=True)
    ppk = models.ForeignKey(
        "ppk.PbjPpk",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        db_column="ppk_id",
    )
    perihal = models.CharField(max_length=255, null=True, blank=True)
    nama_paket = models.TextField(null=True, blank=True)
    nama_satker = models.TextField(null=True, blank=True)
    pagu = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    hps = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    status_kelengkapan = models.CharField(max_length=100, null=True, blank=True)
    tanggal_pengajuan = models.DateTimeField(null=True, blank=True)
    tanggal_verifikasi_admin = models.DateTimeField(null=True, blank=True)
    status_kelengkapan = models.CharField(
        max_length=20,
        null=True, blank=True,
        choices=[
            ('Lengkap', 'Lengkap'),
            ('Belum Lengkap', 'Belum Lengkap'),
            ('Verifikasi', 'Verifikasi'),
        ],
        default='Verifikasi',
        db_column='status_kelengkapan'
    )
    catatan_verifikasi = models.TextField(null=True, blank=True, db_column='catatan_verifikasi')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "pbj_surat_permohonan"
        verbose_name = "PBJ Surat Permohonan"
        verbose_name_plural = "PBJ Surat Permohonan"

    def __str__(self):
        return f"{self.nomor_surat} - {self.nama_paket}"

class PbjDokumenPendukung(models.Model):
    surat_permohonan = models.ForeignKey('PbjSuratPermohonan', on_delete=models.CASCADE, db_column='surat_permohonan_id')
    nama_dokumen = models.CharField(max_length=255, null=True, blank=True)
    jenis_dokumen = models.CharField(max_length=100, null=True, blank=True)
    nama_file = models.CharField(max_length=255, null=True, blank=True)
    path_file = models.CharField(max_length=500, null=True, blank=True)
    ekstensi = models.CharField(max_length=50, null=True, blank=True)
    ukuran_file = models.BigIntegerField(null=True, blank=True)
    keterangan = models.TextField(null=True, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    status_rev = models.CharField(max_length=15, null=True, blank=True)

    class Meta:
        db_table = 'pbj_dokumen_pendukung'

# === TABEL BARU - CUMA TAMBAH INI AJA ===
class PbjStatusReview(models.Model):
    STATUS_CHOICES = [
        ('LENGKAP', 'Lengkap'),
        ('REVIEW_1', 'Review 1'),
        ('REVIEW_2', 'Review 2'),
        ('REVIEW_3', 'Review 3'),
        ('REVIEW_4', 'Review 4'),
    ]

    # PENGHUBUNG KE TABEL DOKUMEN LAMA (dokumen_id)
    dokumen = models.ForeignKey(
        PbjDokumenPendukung,
        on_delete=models.CASCADE,
        related_name='status_history',
        db_column='dokumen_id'
    )

    siklus_review = models.IntegerField(default=1, help_text="1=Review 1, 2=Review 2")
    status_review = models.CharField(max_length=20, choices=STATUS_CHOICES, default='LENGKAP')
    alasan = models.TextField(verbose_name="Alasan Review (dipakai untuk semua file yg tidak sesuai)")
    
    direview_oleh = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    tanggal_review = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'pbj_status_review'
        ordering = ['-tanggal_review']

    def __str__(self):
        return f"{self.dokumen.jenis_dokumen} - {self.status_review}"