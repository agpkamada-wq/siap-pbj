from django.conf import settings
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
import os

class PbjOpd(models.Model):
    class StatusChoices(models.TextChoices):
        AKTIF = 'aktif', 'Aktif'
        NONAKTIF = 'nonaktif', 'Non-Aktif'

    id = models.AutoField(primary_key=True)
    kd_satker = models.CharField(max_length=20, unique=True)
    kd_satker_str = models.CharField(max_length=50, unique=True)
    nama_satker = models.CharField(max_length=255)
    alamat = models.TextField(blank=True, null=True)
    telepon = models.CharField(max_length=20, blank=True, null=True)
    fax = models.CharField(max_length=20, blank=True, null=True)
    kodepos = models.CharField(max_length=20, blank=True, null=True)
    status_satker = models.CharField(
        max_length=10,
        choices=StatusChoices.choices,
        default=StatusChoices.AKTIF
    )
    ket_satker = models.TextField(blank=True, null=True)
    jenis_satker = models.CharField(max_length=255)
    kd_klpd = models.CharField(max_length=255)
    nama_klpd = models.CharField(max_length=255)
    jenis_klpd = models.CharField(max_length=255)

    class Meta:
        db_table = 'pbj_opd'
        ordering = ['nama_satker']

    def __str__(self):
        return f"{self.kd_satker_str} - {self.nama_satker}"