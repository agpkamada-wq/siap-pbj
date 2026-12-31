from django.conf import settings
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
import os
from front_lawang.permission.models import GoPermission # memnaggil menu gopermissin
#from front_lawang.user.models import GoUser

# Group & User Groups (Kustom)
class GoGroup(models.Model):
    id = models.BigAutoField(primary_key=True)
    name = models.CharField(max_length=150, unique=True)

    class Meta:
        managed = False  
        db_table = 'go_group'

    def __str__(self):
        return self.name

class GoGroupPermission(models.Model):
    id = models.BigAutoField(primary_key=True)
    group = models.ForeignKey(GoGroup, on_delete=models.CASCADE, db_column='group_id', related_name='group_permissions')
    permission = models.ForeignKey(GoPermission, on_delete=models.CASCADE, db_column='permission_id', related_name='permission_groups')

    class Meta:
        managed = False
        db_table = 'go_group_permission'