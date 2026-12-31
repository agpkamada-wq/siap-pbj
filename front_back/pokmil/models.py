from django.db import models
from django.utils import timezone

from front_back.pegawai.models import PbjPegawai
from front_back.permohonan.models import PbjSuratPermohonan

class PbjPokmil(models.Model):
    kode_pokmil = models.CharField(max_length=50, unique=True)
    nama_pokmil = models.CharField(max_length=150)
    keterangan = models.TextField(blank=True, null=True)
    tgl_spt = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=20, default='aktif')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'pbj_pokmil'
        ordering = ['-tgl_spt']
        verbose_name = 'Pokmil'
        verbose_name_plural = 'Data Pokmil'

    def __str__(self):
        return f"{self.kode_pokmil} - {self.nama_pokmil}"

class PbjPokmilAnggota(models.Model):
    class Peran(models.TextChoices):
        KETUA = 'ketua', 'Ketua'
        SEKRETARIS = 'sekretaris', 'Sekretaris'
        ANGGOTA = 'anggota', 'Anggota'

    pokmil = models.ForeignKey(
        PbjPokmil, 
        on_delete=models.CASCADE, 
        related_name='anggotas', 
        db_column='pokmil_id'
    )
    pegawai = models.ForeignKey(
        PbjPegawai, 
        on_delete=models.CASCADE, 
        db_column='pegawai_id',
        related_name='keanggotaan_pokmil'
    )

   
    
    peran = models.CharField(max_length=20, choices=Peran.choices, default=Peran.ANGGOTA)
    status = models.CharField(max_length=20, default='aktif')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'pbj_pokmil_anggota'
        unique_together = ('pokmil', 'pegawai')
        verbose_name = 'Anggota Pokmil'

    def __str__(self):
        return f"{self.pegawai.nama} - {self.get_peran_display()}"

class PbjPenugasanPokmil(models.Model):

    # pokmil = models.ForeignKey(PbjPokmil, on_delete=models.CASCADE)
    #surat_permohonan = models.ForeignKey(PbjSuratPermohonan, on_delete=models.CASCADE)

    surat_permohonan = models.ForeignKey(
        PbjSuratPermohonan, 
        on_delete=models.CASCADE, 
        related_name='penugasan', 
        db_column='surat_permohonan_id'
    )
    pokmil = models.ForeignKey(
        PbjPokmil, 
        on_delete=models.CASCADE, 
        related_name='penugasans', 
        db_column='pokmil_id'
    )
    #ditugaskan_oleh = models.ForeignKey(
       # PbjPegawai, 
        #on_delete=models.SET_NULL, 
        #null=True, 
        #blank=True,
        #related_name='penugasan_dibuat'
    #)
    tanggal_penugasan = models.DateField(default=timezone.now)
    catatan = models.TextField(blank=True, null=True)
    status = models.CharField(max_length=20, default='ditugaskan')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'pbj_penugasan_pokmil'
        ordering = ['-tanggal_penugasan']
        verbose_name = 'Penugasan Pokmil'
        # INI KUNCINYA: 1 surat permohonan hanya boleh 1x ditugaskan
        constraints = [
           models.UniqueConstraint(fields=['surat_permohonan'], name='uniq_1_surat_1_pokmil')
        ]


    def __str__(self):
        return f"{self.pokmil.kode_pokmil} -> {self.surat_permohonan.nama_paket}"

class PbjAksesReview(models.Model):
    penugasan = models.ForeignKey(PbjPenugasanPokmil, on_delete=models.CASCADE, related_name='akses_reviews')
    anggota = models.ForeignKey(PbjPokmilAnggota, on_delete=models.CASCADE, related_name='akses_review')
    status_kirim = models.CharField(max_length=20, default='belum_kirim')
    status_review = models.CharField(max_length=20, default='belum_review')
    tgl_kirim = models.DateTimeField(null=True, blank=True)
    tgl_review = models.DateTimeField(null=True, blank=True)
    catatan_review = models.TextField(blank=True, null=True)

    class Meta:
        db_table = 'pbj_akses_review'  # PENTING: pakai tabel lama kamu
        unique_together = ('penugasan','anggota')