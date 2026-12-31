import json
import secrets
import sys
from datetime import timedelta
from io import BytesIO

from PIL import Image

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import Permission
from django.core.files.uploadedfile import InMemoryUploadedFile
from django.db import connection
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone


# Impor lokal aplikasi kasir
from apcore.decorators import custom_session_required
from .models import GoPermission

@custom_session_required
def index_permission(request):
    permission = GoPermission.objects.all()  # Mengambil data langsung dari tabel go_group
    context = {'permission': permission}
    return render(request, 'permission/index_permission.html', context)

@custom_session_required
def edit_permission(request, permission_id):
    permission = get_object_or_404(GoPermission, id=permission_id)

    if request.method == 'POST':
        permission.name = request.POST.get('name')
        # Tambahkan field lain jika ada, misal: permission.codename = request.POST.get('codename')
        
        permission.save()

        messages.success(request, f"Permission '{permission.name}' berhasil diperbarui!")
        return redirect('index_permission')  # Sesuaikan dengan nama url list permission Anda

    context = {'permission': permission}
    return render(request, 'permission/edit_permission.html', context)

@custom_session_required
def delete_permission(request, permission_id):
    permission = get_object_or_404(GoPermission, id=permission_id)
    if request.method == 'POST':
        name = permission.name
        permission.delete()
        messages.success(request, f"Permission '{name}' berhasil dihapus!")
        context = {'permission': permission}
    return render(request, 'permission/index_permission.html')

# Perbaikan pada tambah_permission
@custom_session_required
def add_permission(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        codename = request.POST.get('codename') # Tambahkan jika form mengirim codename
        
        if GoPermission.objects.filter(name=name).exists():
            messages.error(request, f"Permission '{name}' sudah ada!")
        else:
            GoPermission.objects.create(name=name, codename=codename)
            messages.success(request, f"Permission '{name}' berhasil ditambahkan!")
            return redirect('index_permission')
            
    return render(request, 'permission/index_permission.html')
   










