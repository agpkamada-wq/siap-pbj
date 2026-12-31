from django.views.generic import CreateView, UpdateView, ListView
from django.db import transaction
from django.urls import reverse_lazy
from .models import PbjPegawai
from front_lawang.group.models import GoGroup
from apcore.decorators import custom_session_required, role_required
from django.shortcuts import render, redirect, get_object_or_404
from front_lawang.user.models import GoSession, GoUser, GoUserGroups
from django.contrib import messages
from front_back.opd.models import PbjOpd # Sesuaikan import model OPD Anda


@custom_session_required
def index_pegawai(request):
    # 1. Ambil objek grup khusus 'Kelompok Pemilihan' dan 'Pejabat Pembuat Komitmen' saja
    target_groups = GoGroup.objects.filter(
        #name__in=['Kelompok Pemilihan', 'Pejabat Pembuat Komitmen']
        name__in=['Kelompok Pemilihan']
    )
    target_group_ids = target_groups.values_list('id', flat=True)

    # 2. Ambil ID user yang terdaftar di dalam kedua grup tersebut
    user_ids_in_groups = GoUserGroups.objects.filter(
        go_group_id__in=target_group_ids
    ).values_list('go_user_id', flat=True).distinct()

    users_tertentu = GoUser.objects.filter(id__in=user_ids_in_groups).order_by('username')

    # 3. PENTING: Ambil relasi GoUserGroups HANYA untuk 2 grup target ini saja 
    # (agar grup lain milik user tidak ikut terpanggil ke dalam badge)
    all_user_groups = GoUserGroups.objects.filter(
        go_group_id__in=target_group_ids
    ).values_list('go_user_id', 'go_group_id')
    
    user_group_map = {}
    for uid, gid in all_user_groups:
        user_group_map.setdefault(uid, []).append(gid)

    for u in users_tertentu:
        u.assigned_group_ids = user_group_map.get(u.id, [])

    # Mengambil data pegawai beserta relasi tabel go_user-nya
    pegawai_list = PbjPegawai.objects.filter(status='AKTIF').select_related('user', 'opd').all()

    context = {
        #'pegawai_list': PbjPegawai.objects.all().order_by('nama'),
        'pegawai_list' : pegawai_list,
        'users': users_tertentu,      
        'groups': target_groups,      # Mengirim hanya 2 grup target ke template
        "boleh_tambah": 'add_pegawai' in request.go_permissions,
        "boleh_edit": 'edit_pegawai' in request.go_permissions,
        "boleh_hapus": 'delete_pegawai' in request.go_permissions,
    }
    return render(request, "pegawai/index_pegawai.html", context)

@custom_session_required
def add_pegawai(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        email = request.POST.get('email')
        
        nip = request.POST.get('nip')
        nama = request.POST.get('nama')
        opd_id = request.POST.get('opd_id')
        jabatan = request.POST.get('jabatan')
        #unit_kerja = request.POST.get('unit_kerja')
        no_hp = request.POST.get('no_hp')
        status = request.POST.get('status', 'aktif')
     
        try:
            with transaction.atomic():
                # 1. Simpan user ke tabel go_user
                user_baru = GoUser.objects.create_user(
                    username=username,
                    email=email,
                    password=password
                )

                # 1. Simpan user ke tabel go_user
                GoUserGroups.objects.create(
                    go_user_id=user_baru.id,
                    go_group_id=8
)
                
               # 2. Simpan pegawai ke tabel pbj_pegawai
                PbjPegawai.objects.create(
                    user=user_baru,          
                    opd_id=opd_id,
                    nip=nip,
                    nama=nama,
                    jabatan=jabatan,
                    #unit_kerja=unit_kerja,
                    no_hp=no_hp,
                    status=status
                )
            
            messages.success(request, "Data pegawai berhasil ditambahkan!")
            return redirect('index_pegawai')

        except Exception as e:
            messages.error(request, f"Gagal menyimpan data: {e}")

    # Kirim data opd_list ke form
    opd_list = PbjOpd.objects.all().order_by('nama_satker')
    return render(request, 'pegawai/add_pegawai.html', {'opd_list': opd_list})

@custom_session_required
def edit_pegawai(request, id):
    # Ambil data pegawai berdasarkan ID beserta relasi user dan opd-nya
    pegawai = get_object_or_404(PbjPegawai.objects.select_related('user', 'opd'), pk=id)
    user = pegawai.user

    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password') # Opsional
        
        nip = request.POST.get('nip')
        nama = request.POST.get('nama')
        opd_id = request.POST.get('opd_id')
        jabatan = request.POST.get('jabatan')
        unit_kerja = request.POST.get('unit_kerja')
        no_hp = request.POST.get('no_hp')
        status = request.POST.get('status', 'aktif')
        foto = request.FILES.get('foto') # Opsional

        try:
            with transaction.atomic():
                # 1. Perbarui data User (go_user)
                user.username = username
                user.email = email
                
                if password and password.strip() != "":
                    user.set_password(password)
                user.save()

                # 2. Perbarui data Pegawai (pbj_pegawai)
                pegawai.nip = nip
                pegawai.nama = nama
                pegawai.opd_id = opd_id
                pegawai.jabatan = jabatan
                pegawai.unit_kerja = unit_kerja
                pegawai.no_hp = no_hp
                pegawai.status = status
                
                if foto:
                    pegawai.foto = foto
                    
                pegawai.save()
            
            messages.success(request, f"Data personil {nama} berhasil diperbarui!")
            return redirect('index_pegawai') # Sesuaikan dengan nama rute halaman indeks pegawai

        except Exception as e:
            messages.error(request, f"Gagal memperbarui data: {e}")

    # Jika method GET, render form edit dengan membawa data pegawai & list OPD
    opd_list = PbjOpd.objects.all().order_by('nama_satker')
    context = {
        'pegawai': pegawai,
        'opd_list': opd_list,
    }
    return render(request, 'pegawai/edit_pegawai.html', context)

@custom_session_required
def delete_pegawai(request, id):
    # Ambil data pegawai berdasarkan ID
    pegawai = get_object_or_404(PbjPegawai, id=id)
    
    if request.method == 'POST':
        try:
            with transaction.atomic():
                # Simpan referensi user terkait sebelum data pegawai dihapus
                user_akun = pegawai.user
                
                # 1. Hapus data pegawai dari tabel pbj_pegawai
                pegawai.delete()
                
                # 2. Hapus juga akun login dari tabel go_user jika ada
                if user_akun:
                    user_akun.delete()
            
            messages.success(request, "Data pegawai beserta akun login berhasil dihapus!")
        except Exception as e:
            messages.error(request, f"Gagal menghapus data: {e}")
            
    return redirect('index_pegawai')