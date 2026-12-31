from django.views.generic import CreateView, UpdateView, ListView
from django.db import transaction
from django.urls import reverse_lazy
from .models import PbjPpk
from front_lawang.group.models import GoGroup
from apcore.decorators import custom_session_required, role_required
from django.shortcuts import render, redirect, get_object_or_404
from front_lawang.user.models import GoSession, GoUser, GoUserGroups
from django.contrib import messages
from front_back.opd.models import PbjOpd # Sesuaikan import model OPD Anda
from apcore.wa import kirim_wa_text


@custom_session_required
def index_ppk(request):
    # 1. Ambil objek grup khusus 'Kelompok Pemilihan' dan 'Pejabat Pembuat Komitmen' saja
    target_groups = GoGroup.objects.filter(
        #name__in=['Kelompok Pemilihan', 'Pejabat Pembuat Komitmen']
        name__in=['Pejabat Pembuat Komitmen']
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
     #pegawai_list = PbjPegawai.objects.select_related('user', 'opd').all()

    context = {
        #'pegawai_list': PbjPegawai.objects.all().order_by('nama'),
        'ppk_list' : PbjPpk.objects.filter(status='AKTIF').select_related('user', 'opd').all(),
        'users': users_tertentu,      
        'groups': target_groups,      # Mengirim hanya 2 grup target ke template
        "boleh_tambah": 'add_ppk' in request.go_permissions,
        "boleh_edit": 'edit_ppk' in request.go_permissions,
        "boleh_hapus": 'delete_ppk' in request.go_permissions,
    }
    return render(request, "ppk/index_ppk.html", context)

@custom_session_required
def add_ppk(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        email = request.POST.get('email')
        
        nip = request.POST.get('nip')
        nama = request.POST.get('nama')
        opd_id = request.POST.get('opd_id')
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

                # 2. Simpan pegawai ke tabel pbj_pegawai
                PbjPpk.objects.create(
                    user=user_baru,          
                    opd_id=opd_id,
                    nip=nip,
                    nama=nama,
                    no_hp=no_hp,
                    status=status
                )

            # 3. Kirim WA ke No HP / Telp PPK
            if no_hp:
                try:
                    pesan = (
                        f"Halo {nama}, akun PPK Anda di SIAP-PBJ sudah dibuat.\n"
                        f"Username: {username}\n"
                        f"Silakan login dan segera ganti password Anda."
                    )
                    hasil = kirim_wa_text(no_hp, pesan)
                    print('Hasil WA add_ppk:', hasil)
                except Exception as e:
                    print('WA add_ppk gagal:', e)
            
            messages.success(request, "Data PPK berhasil ditambahkan!")
            return redirect('index_ppk')

        except Exception as e:
            messages.error(request, f"Gagal menyimpan data: {e}")

    # Kirim data opd_list ke form
    opd_list = PbjOpd.objects.all().order_by('nama_satker')
    return render(request, 'ppk/add_ppk.html', {'opd_list': opd_list})

@custom_session_required
def edit_ppk(request, id):
    # Ambil data pegawai berdasarkan ID beserta relasi user dan opd-nya
    ppk = get_object_or_404(PbjPpk.objects.select_related('user', 'opd'), pk=id)
    user = ppk.user

    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password') # Opsional
        
        nip = request.POST.get('nip')
        nama = request.POST.get('nama')
        opd_id = request.POST.get('opd_id')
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
                ppk.nip = nip
                ppk.nama = nama
                ppk.opd_id = opd_id
                ppk.no_hp = no_hp
                ppk.status = status
                
                if foto:
                    ppk.foto = foto
                    
                ppk.save()
            
            messages.success(request, f"Data PPK {nama} berhasil diperbarui!")
            return redirect('index_ppk') # Sesuaikan dengan nama rute halaman indeks pegawai

        except Exception as e:
            messages.error(request, f"Gagal memperbarui data: {e}")

    # Jika method GET, render form edit dengan membawa data pegawai & list OPD
    opd_list = PbjOpd.objects.all().order_by('nama_satker')
    context = {
        'ppk': ppk,
        'opd_list': opd_list,
    }
    return render(request, 'ppk/edit_ppk.html', context)

@custom_session_required
def delete_ppk(request, id):
    # Ambil data pegawai berdasarkan ID
    ppk = get_object_or_404(PbjPpk, id=id)
    
    if request.method == 'POST':
        try:
            with transaction.atomic():
                # Simpan referensi user terkait sebelum data pegawai dihapus
                user_akun = ppk.user
                
                # 1. Hapus data pegawai dari tabel pbj_pegawai
                ppk.delete()
                
                # 2. Hapus juga akun login dari tabel go_user jika ada
                if user_akun:
                    user_akun.delete()
            
            messages.success(request, "Data PPK beserta akun login berhasil dihapus!")
        except Exception as e:
            messages.error(request, f"Gagal menghapus data: {e}")
            
    return redirect('ppk/index_ppk')