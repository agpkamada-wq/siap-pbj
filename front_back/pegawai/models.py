from django.conf import settings
from django.db import models
import os
from front_lawang.user.models import GoUser
from front_back.opd.models import PbjOpd  # <-- 1. Import langsung model Opd untuk mengatasi error E300/E307

def ganti_nama_gambar(instance, filename):
    ext = filename.split('.')[-1]
    filename = f"{instance.produk_id}.{ext}"
    return os.path.join('produk_gambar/', filename)


class PbjPegawai(models.Model):
    # 1. Tambahkan related_name untuk mengatasi error E305 (bentrok relasi user)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        db_column='user_id',
        related_name='pbj_pegawai_user' 
    )
    
    # 2. Gunakan import langsung (bukan string) untuk mengatasi error E300 & E307
    opd = models.ForeignKey(
        PbjOpd, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        db_column='opd_id'
    )
    
    nip = models.CharField(max_length=50, unique=True, verbose_name="NIP")
    nama = models.CharField(max_length=255, verbose_name="Nama Lengkap")
    #gelar_depan = models.CharField(max_length=50, blank=True, null=True, verbose_name="Gelar Depan")
    #gelar_belakang = models.CharField(max_length=50, blank=True, null=True, verbose_name="Gelar Belakang")
    jabatan = models.CharField(max_length=255, blank=True, null=True, verbose_name="Jabatan")
    #unit_kerja = models.CharField(max_length=255, blank=True, null=True, verbose_name="Unit Kerja")
    #email = models.EmailField(max_length=255, blank=True, null=True, verbose_name="Email")
    no_hp = models.CharField(max_length=30, blank=True, null=True, verbose_name="No HP / Telp")
    foto = models.ImageField(upload_to='foto_personil/', blank=True, null=True, verbose_name="Foto")
    status = models.CharField(max_length=50, default='aktif', verbose_name="Status")
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Dibuat Pada")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Diperbarui Pada")

    def __str__(self):
        return f"{self.nama} ({self.nip})"

    class Meta:
        db_table = 'pbj_pegawai'
        verbose_name = 'Personil & PPK'
        verbose_name_plural = 'Daftar Personil & PPK'

        