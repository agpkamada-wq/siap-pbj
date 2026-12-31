import json
import secrets
import sys
from datetime import timedelta
from io import BytesIO

from PIL import Image

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import Group, Permission
from django.core.files.uploadedfile import InMemoryUploadedFile
from django.db import connection
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

# Impor lokal aplikasi kasir
from apcore.decorators import custom_session_required
from .models import GoProfilUsaha


def kompres_gambar(file_gambar, max_lebar=800, max_tinggi=800, kualitas=75):
    """Fungsi untuk mengecilkan ukuran resolusi dan kompres file gambar"""
    try:
        img = Image.open(file_gambar)

        # Konversi gambar transparan (PNG) ke RGB agar aman disimpan ke format JPEG
        if img.mode in ("RGBA", "P"):
            img = img.convert("RGB")

        # Ubah ukuran (resize) dengan menjaga rasio aspek agar tidak gepeng
        img.thumbnail((max_lebar, max_tinggi), Image.Resampling.LANCZOS)

        # Simpan ke memori sementara
        output = BytesIO()
        img.save(output, format="JPEG", quality=kualitas)
        output.seek(0)

        # Buat ulang file yang siap disimpan oleh Django
        nama_file = file_gambar.name.rsplit(".", 1)[0] + ".jpg"
        return InMemoryUploadedFile(
            output,
            "ImageField",
            nama_file,
            "image/jpeg",
            sys.getsizeof(output),
            None,
        )
    except Exception:
        # Jika gagal diproses (misal file bukan gambar valid), kembalikan file aslinya
        return file_gambar
    
@custom_session_required
def index_profilusaha(request):
    profilusaha = GoProfilUsaha.objects.all()  # Mengambil data langsung dari tabel go_group
    context = {'profilusaha': profilusaha}
    return render(request, 'profilusaha/index_profilusaha.html', context)

@custom_session_required
def add_profilusaha(request):
    profilusaha = GoProfilUsaha.objects.all()  # Mengambil data langsung dari tabel go_group
    context = {'profilusaha': profilusaha}
    if request.method == 'POST':
            profilusaha_nama= request.POST.get('profilusaha_nama')
            profilusaha_alamat = request.POST.get('profilusaha_alamat')
            profilusaha_nokontak = request.POST.get('profilusaha_nokontak')
            profilusaha_email = request.POST.get('profilusaha_email')
            profilusaha_medsos = request.POST.get('profilusaha_medsos')
            profilusaha_logo=request.POST.get('profilusaha_logo'),
            profilusaha_status = request.POST.get('profilusaha_status') == '1'
            
            if GoProfilUsaha.objects.filter(profilusaha_nama=profilusaha_nama).exists():
                messages.error(request, f"profilusaha_nama'{profilusaha_nama}' sudah digunakan!")
            else:

                # Kompres gambar
                gambar_terupload = request.FILES.get("profilusaha_logo")
                if gambar_terupload:
                        gambar_terupload = kompres_gambar(
                        gambar_terupload,
                        max_lebar=800,
                        max_tinggi=800,
                        kualitas=75,
                            )

                profilusaha = GoProfilUsaha.objects.create(
                    profilusaha_nama= profilusaha_nama,
                    profilusaha_alamat = profilusaha_alamat,
                    profilusaha_nokontak = profilusaha_nokontak,
                    profilusaha_email = profilusaha_email,
                    profilusaha_medsos = profilusaha_medsos,
                    profilusaha_logo=gambar_terupload,
                    profilusaha_status = '1'
                )
               
                profilusaha.save()
                messages.success(request, f"profilusaha_nama'{profilusaha_nama}' berhasil ditambahkan!")
                #return redirect('profilusaha_tambah.html')
            
    return render(request, 'profilusaha/add_profilusaha.html', context)


@custom_session_required
def edit_profilusaha(request, profilusaha_id):
    profilusaha = get_object_or_404(GoProfilUsaha, pk=profilusaha_id)
    
    if request.method == "POST":
        profilusaha.profilusaha_nama = request.POST.get("profilusaha_nama")
        profilusaha.profilusaha_alamat = request.POST.get("profilusaha_alamat")
        profilusaha.profilusaha_nokontak = request.POST.get("profilusaha_nokontak")
        profilusaha.profilusaha_email = request.POST.get("profilusaha_email")
        profilusaha.profilusaha_medsos = request.POST.get("profilusaha_medsos")
        profilusaha.profilusaha_status = request.POST.get("profilusaha_status")
        
        # Menangani update logo jika ada file baru yang diunggah
        if "profilusaha_logo" in request.FILES:
            profilusaha.profilusaha_logo = request.FILES["profilusaha_logo"]
            
        profilusaha.save()
        messages.success(
            request, f"Profil usaha '{profilusaha.profilusaha_nama}' berhasil diperbarui!"
        )
        return redirect("index_profilusaha") # Ganti dengan nama URL tujuan setelah sukses

    context = {"profilusaha": profilusaha}
    return render(request, "profilusaha/edit_profilusaha.html", context)

@custom_session_required
def delete_profilusaha(request, profilusaha_id):
    if 'delete_profilusaha' not in request.go_permissions:
        messages.error(request, "Anda tidak memiliki izin untuk menghapus profil usaha.")
        return redirect("index_profilusaha")

    profilusaha = get_object_or_404(GoProfilUsaha, pk=profilusaha_id)

    if request.method == "POST":
        nama_usaha = profilusaha.profilusaha_nama
        profilusaha.delete()
        messages.success(
            request, f"Profil usaha '{nama_usaha}' berhasil dihapus!"
        )
        return redirect("index_profilusaha")

    context = {"profilusaha": profilusaha}
    return render(request, 'profilusaha/delete_profilusaha.html', context)


