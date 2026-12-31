from django.db import models

class GoPermission(models.Model):
    id = models.BigAutoField(primary_key=True)
    name = models.CharField(max_length=150, unique=True)
    codename = models.CharField(max_length=100, unique=True)

    class Meta:
        managed = False
        db_table = 'go_permission'  # Sesuaikan dengan nama tabel di database Anda

    def __str__(self):
        return self.name