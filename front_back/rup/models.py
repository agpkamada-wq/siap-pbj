from django.conf import settings
from django.db import models

class PbjRup(models.Model):
    kd_rup = models.CharField(max_length=100, primary_key=True)
    tahun_anggaran = models.IntegerField(null=True, blank=True)
    kd_klpd = models.CharField(max_length=50, null=True, blank=True)
    nama_klpd = models.CharField(max_length=255, null=True, blank=True)
    kd_satker = models.CharField(max_length=50, null=True, blank=True)
    kd_satker_str = models.CharField(max_length=100, null=True, blank=True)
    nama_satker = models.CharField(max_length=255, null=True, blank=True)
    jenis_klpd = models.CharField(max_length=100, null=True, blank=True)
    jenis_pengadaan = models.CharField(max_length=100, null=True, blank=True)
    kd_jenis_pengadaan = models.CharField(max_length=50, null=True, blank=True)
    nama_paket = models.TextField(null=True, blank=True)
    urarian_pekerjaan = models.TextField(null=True, blank=True)
    spesifikasi_pekerjaan = models.TextField(null=True, blank=True)
    pagu = models.DecimalField(
        max_digits=18, decimal_places=2, null=True, blank=True
    )
    metode_pengadaan = models.CharField(max_length=100, null=True, blank=True)
    kd_metode_pengadaan = models.CharField(max_length=50, null=True, blank=True)
    tipe_paket = models.CharField(max_length=100, null=True, blank=True)

    # Status yang benar-benar boolean / angka 1/0
    status_aktif_rup = models.BooleanField(default=False)
    status_delete_rup = models.BooleanField(default=False)
    status_dikecualikan = models.BooleanField(default=False)

    # Status yang berupa teks dari API (CharField)
    status_umumkan_rup = models.CharField(
        max_length=100, null=True, blank=True
    )
    status_konsolidasi = models.CharField(
        max_length=100, null=True, blank=True
    )
    status_pradipa = models.CharField(max_length=100, null=True, blank=True)
    status_pdn = models.CharField(max_length=100, null=True, blank=True)
    status_ukm = models.CharField(max_length=100, null=True, blank=True)

    volume_pekerjaan = models.CharField(max_length=255, null=True, blank=True)
    nomor_kontrak = models.CharField(max_length=100, null=True, blank=True)

    tgl_awal_kontrak = models.DateField(null=True, blank=True)
    tgl_akhir_kontrak = models.DateField(null=True, blank=True)
    tgl_awal_pemanfaatan = models.DateField(null=True, blank=True)
    tgl_akhir_pemanfaatan = models.DateField(null=True, blank=True)
    tgl_awal_pemilihan = models.DateField(null=True, blank=True)
    tgl_akhir_pemilihan = models.DateField(null=True, blank=True)
    tgl_pengumuman_paket = models.DateField(null=True, blank=True)
    tgl_buat_paket = models.DateTimeField(null=True, blank=True)

    kode_rup_tahun_pertama = models.CharField(
        max_length=100, null=True, blank=True
    )
    tahun_pertama = models.CharField(max_length=50, null=True, blank=True)
    kd_rup_lokal = models.CharField(max_length=100, null=True, blank=True)
    kd_rup_swakelola = models.CharField(max_length=100, null=True, blank=True)

    nip_ppk = models.CharField(max_length=50, null=True, blank=True)
    nama_ppk = models.CharField(max_length=255, null=True, blank=True)
    username_ppk = models.CharField(max_length=150, null=True, blank=True)
    tgl_tarik_data = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "pbj_rup"
        verbose_name = "PBJ RUP"
        verbose_name_plural = "PBJ RUP"

    def __str__(self):
        return f"{self.kd_rup} - {self.nama_paket}"