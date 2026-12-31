from django.conf import settings
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
import os


class GoProfilUsaha(models.Model):
    profilusaha_id = models.AutoField(primary_key=True)
    profilusaha_nama=models.TextField(blank=True, null=True, db_column='profilusaha_nama') 
    profilusaha_alamat=models.TextField(blank=True, null=True, db_column='profilusaha_alamat') 
    profilusaha_nokontak=models.TextField(blank=True, null=True, db_column='profilusaha_nokontak') 
    profilusaha_email=models.TextField(blank=True, null=True, db_column='profilusaha_email')
    profilusaha_medsos=models.TextField(blank=True, null=True, db_column='profilusaha_medsos')
    #profilusaha_logo=models.TextField(blank=True, null=True, db_column='profilusaha_logo')
    profilusaha_status=models.TextField(blank=True, null=True, db_column='profilusaha_status')
    profilusaha_logo = models.ImageField(upload_to='logo/', blank=True, null=True)
       
  

    class Meta:
        managed = False  
        db_table = 'go_profilusaha'
        
        
