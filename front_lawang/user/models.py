from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from front_back.opd.models import PbjOpd


class GoUserManager(BaseUserManager):
    def create_user(self, username, password=None, **extra_fields):
        if not username:
            raise ValueError('Username harus diisi')
        username = username.strip()[:150]
        email = extra_fields.get('email')
        if email:
            extra_fields['email'] = self.normalize_email(email)
        if not password or len(password) < 8:
            raise ValueError('Password minimal 8 karakter')
        user = self.model(username=username, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, username, password=None, **extra_fields):
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser harus is_superuser=True')
        return self.create_user(username, password, **extra_fields)
    
class GoUser(AbstractBaseUser):
    id = models.BigAutoField(primary_key=True)
    username = models.CharField(max_length=150, unique=True)
    #first_name = models.CharField(max_length=150, blank=True)
    #last_name = models.CharField(max_length=150, blank=True)
    email = models.EmailField(max_length=254, blank=True)
    is_active = models.BooleanField(default=True)
    date_joined = models.DateTimeField(auto_now_add=True)

    objects = GoUserManager()

    USERNAME_FIELD = 'username'
    REQUIRED_FIELDS = ['email']

    class Meta:
        db_table = 'go_user'
        #app_label = 'user'  # PENTING: karena kamu pakai kasir.lawang.user

    @property
    def is_staff(self):
        return self.is_superuser

class GoSession(models.Model):
    session_key = models.CharField(max_length=64, primary_key=True)
    session_data = models.TextField()
    expire_date = models.DateTimeField(db_index=True)
    go_user = models.ForeignKey(
        GoUser, 
        on_delete=models.CASCADE, 
        db_column='user_id',
        related_name='sessions'
    )

    class Meta:
        db_table = 'go_session'
        managed = False
       # app_label = 'user'

class GoUserGroups(models.Model):
    id = models.BigAutoField(primary_key=True)
    go_user = models.ForeignKey(GoUser, on_delete=models.CASCADE, db_column='user_id') 
    # pakai string reference biar tidak circular import
    go_group = models.ForeignKey('group.GoGroup', on_delete=models.CASCADE, db_column='group_id')

    class Meta:
        db_table = 'go_user_groups'
        managed = False
       # app_label = 'user'
        constraints = [
            models.UniqueConstraint(fields=['go_user', 'go_group'], name='unique_user_group_user')
        ]

