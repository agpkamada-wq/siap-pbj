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
from .models import GoGroup, GoGroupPermission  # <-- Tambahkan GoGroup di sini
from front_lawang.permission.models import GoPermission

@custom_session_required
def index_group(request):
    groups = GoGroup.objects.all()  # Mengambil data langsung dari tabel go_group
    context = {'groups': groups}
    return render(request, 'group/index_group.html', context)


@custom_session_required
def add_group(request):
    permission = GoPermission.objects.all()
    if request.method == 'POST':
        name = request.POST.get('name')
        selected_perms = request.POST.getlist('permissions')
        
        if GoGroup.objects.filter(name=name).exists():
            messages.error(request, f"Grup '{name}' sudah ada!")
        else:
            # 1. Simpan data ke tabel go_group
            group = GoGroup.objects.create(name=name)
            
            # 2. Simpan hak akses ke tabel go_group_permisions
            for perm_id in selected_perms:
                GoGroupPermission.objects.create(
                    group_id=group.id,
                    permission_id=perm_id
                )
                
            messages.success(request, f"Grup '{name}' berhasil ditambahkan!")
            return redirect('group/index_group')
            
    context = {'permission': permission}
    return render(request, 'group/add_group.html', context)

@custom_session_required
def edit_group(request, group_id):
    group = get_object_or_404(GoGroup, id=group_id)
    permissions = GoPermission.objects.all()
    
    # Ambil daftar ID permission yang sudah dimiliki oleh grup ini
    assigned_permission_ids = list(
        GoGroupPermission.objects.filter(group_id=group.id).values_list('permission_id', flat=True)
    )

    if request.method == 'POST':
        name = request.POST.get('name')
        selected_perms = request.POST.getlist('permissions') # List ID dari checkbox
        
        # Update nama grup
        group.name = name
        group.save()
        
        # Perbarui relasi permission: Hapus yang lama, masukkan yang baru
        GoGroupPermission.objects.filter(group_id=group.id).delete()
        for perm_id in selected_perms:
            GoGroupPermission.objects.create(
                group_id=group.id,
                permission_id=perm_id
            )
            
        messages.success(request, f"Grup '{name}' berhasil diperbarui!")
        return redirect('index_group')

    context = {
        'group': group,
        'permissions': permissions,
        'assigned_permission_ids': assigned_permission_ids, # Kirim list ID ke template
    }
    return render(request, 'group/edit_group.html', context)


@custom_session_required
def delete_group(request, group_id):
    group = get_object_or_404(GoGroup, id=group_id)
    if request.method == 'POST':
        name = group.name
        group.delete()
        messages.success(request, f"Grup '{name}' berhasil dihapus!")
    return redirect('group/index_group')

