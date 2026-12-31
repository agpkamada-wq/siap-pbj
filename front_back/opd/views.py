import datetime
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db import models as db_models
from django.db.models import ProtectedError

from .models import PbjOpd
from apcore.decorators import custom_session_required, role_required
from front_lawang.group.models import GoGroup

@custom_session_required
def index_admin(request):
    #opd_list = PbjOpd.objects.all().order_by('nama_satker')
    opd_list = PbjOpd.objects.filter(status_satker='Aktif').order_by('nama_satker')
    context = {
        'opd_list': opd_list,
        'go_group': GoGroup,
        "boleh_tambah": 'add_opd' in request.go_permissions,
        "boleh_edit": 'edit_opd' in request.go_permissions,
        "boleh_hapus": 'delete_opd' in request.go_permissions,
    }
    return render(request, "opd/index_opd.html", context)

@custom_session_required
def index_opd(request):
    """Halaman manajemen OPD untuk proses tambah, edit, dan hapus dengan validasi permission"""

    # Cek izin buka halaman
    if 'view_opd' not in request.go_permissions:
        messages.error(request, "Anda tidak punya akses ke halaman OPD.")
        return redirect("index_opd")

    if request.method == "POST":
        action = request.POST.get("action")

        if action == "tambah":
            if 'add_opd' not in request.go_permissions:
                messages.error(request, "Anda tidak memiliki izin untuk menambah OPD.")
                return redirect("index_opd")

            # Ambil data sesuai model PbjOpd
            kd_satker = request.POST.get("kd_satker", "").strip()
            kd_satker_str = request.POST.get("kd_satker_str", "").strip()
            nama_satker = request.POST.get("nama_satker", "").strip()
            alamat = request.POST.get("alamat") or None
            telepon = request.POST.get("telepon") or None
            fax = request.POST.get("fax") or None
            kodepos = request.POST.get("kodepos") or None
            status_satker = request.POST.get("status_satker") or "aktif"
            ket_satker = request.POST.get("ket_satker") or None
            jenis_satker = request.POST.get("jenis_satker") or ""
            kd_klpd = request.POST.get("kd_klpd") or ""
            nama_klpd = request.POST.get("nama_klpd") or ""
            jenis_klpd = request.POST.get("jenis_klpd") or ""

            if not nama_satker:
                messages.error(request, "Nama Satker wajib diisi!")
                return redirect("index_opd")

            # Auto-generate jika kd kosong (biar form kamu yang lama tetap jalan)
            if not kd_satker:
                inisial = ''.join(nama_satker.split())[:3].upper() if nama_satker else "OPD"
                timestamp_unik = datetime.datetime.now().strftime("%H%M%S")
                kd_satker = f"{inisial}{timestamp_unik}"
            if not kd_satker_str:
                kd_satker_str = f"{kd_satker}-01"

            # Validasi unik
            if PbjOpd.objects.filter(nama_satker__iexact=nama_satker).exists():
                messages.error(request, f"Nama Satker '{nama_satker}' sudah terdaftar!")
                return redirect("index_opd")
            if PbjOpd.objects.filter(kd_satker__iexact=kd_satker).exists():
                messages.error(request, f"Kode Satker '{kd_satker}' sudah dipakai!")
                return redirect("index_opd")
            if PbjOpd.objects.filter(kd_satker_str__iexact=kd_satker_str).exists():
                messages.error(request, f"Kode Satker String '{kd_satker_str}' sudah dipakai!")
                return redirect("index_opd")

            PbjOpd.objects.create(
                kd_satker=kd_satker,
                kd_satker_str=kd_satker_str,
                nama_satker=nama_satker,
                alamat=alamat,
                telepon=telepon,
                fax=fax,
                kodepos=kodepos,
                status_satker=status_satker,
                ket_satker=ket_satker,
                jenis_satker=jenis_satker,
                kd_klpd=kd_klpd,
                nama_klpd=nama_klpd,
                jenis_klpd=jenis_klpd,
            )
            messages.success(request, f"Satker '{nama_satker}' ({kd_satker_str}) berhasil ditambahkan!")
            return redirect("index_opd")

        elif action == "edit":
            if 'edit_opd' not in request.go_permissions:
                messages.error(request, "Anda tidak memiliki izin untuk mengubah OPD.")
                return redirect("index_opd")

            opd_id = request.POST.get("id")
            opd = get_object_or_404(PbjOpd, id=opd_id)

            opd.kd_satker = request.POST.get("kd_satker", opd.kd_satker).strip()
            opd.kd_satker_str = request.POST.get("kd_satker_str", opd.kd_satker_str).strip()
            opd.nama_satker = request.POST.get("nama_satker", opd.nama_satker).strip()
            opd.alamat = request.POST.get("alamat") or None
            opd.telepon = request.POST.get("telepon") or None
            opd.fax = request.POST.get("fax") or None
            opd.kodepos = request.POST.get("kodepos") or None
            opd.status_satker = request.POST.get("status_satker") or "aktif"
            opd.ket_satker = request.POST.get("ket_satker") or None
            opd.jenis_satker = request.POST.get("jenis_satker") or ""
            opd.kd_klpd = request.POST.get("kd_klpd") or ""
            opd.nama_klpd = request.POST.get("nama_klpd") or ""
            opd.jenis_klpd = request.POST.get("jenis_klpd") or ""

            opd.save()
            messages.success(request, f"Satker '{opd.nama_satker}' berhasil diperbarui!")
            return redirect("index_opd")

        elif action == "hapus":
            if 'delete_opd' not in request.go_permissions:
                messages.error(request, "Anda tidak memiliki izin untuk menghapus OPD.")
                return redirect("index_opd")

            opd_id = request.POST.get("id")
            opd = get_object_or_404(PbjOpd, id=opd_id)
            nama = opd.nama_satker
            try:
                opd.delete()
                messages.success(request, f"Satker '{nama}' berhasil dihapus!")
            except ProtectedError:
                messages.error(request, f"GAGAL! Satker '{nama}' masih dipakai data transaksi PBJ.")
            return redirect("index_opd")

   # opd_list = PbjOpd.objects.all().order_by('nama_satker')
    opd_list = PbjOpd.objects.filter(status_satker='Aktif').order_by('nama_satker')
    
    context = {
        "opd_list": opd_list,
        "boleh_tambah": 'add_opd' in request.go_permissions,
        "boleh_edit": 'edit_opd' in request.go_permissions,
        "boleh_hapus": 'delete_opd' in request.go_permissions,
    }
    return render(request, "opd/index_opd.html", context)