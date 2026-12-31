from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from datetime import datetime
from django.db.models import Q
from apcore.decorators import custom_session_required
from front_back.permohonan.models import PbjSuratPermohonan
from front_back.ppk.models import PbjPpk
from front_back.rup.models import PbjRup
from front_back.opd.models import PbjOpd

# HELPER biar gak error kalau model gak ada
def get_rup_model():
    try:
        return PbjRup
    except:
        return None

# 1. INI UNTUK INDEX / DASHBOARD - Tampilkan user login

@custom_session_required
def index_dashboard_ppk(request):
    # user yang login
    user_login = getattr(request, 'go_user', None) or request.user
    user_id_login = user_login.id
    username_login = user_login.username
    username_email = getattr(user_login, 'email', '')

    # 1. Ambil PPK milik user yang login + langsung join OPD & USER biar 1 query
    #ppk_obj = PbjPpk.objects.select_related('opd', 'user').filter(user_id=user_id_login).first()

    #tahun 2026
    # ppk_obj = PbjPpk.objects.select_related('opd', 'user').filter(user_id=user_id_login, tahun=2026).first()
    ppk_obj = PbjPpk.objects.select_related('opd', 'user').filter(user_id=user_id_login, status='AKTIF').first()

    # 2. Ambil OPD nya si PPK ini (aman kalo ppk_obj None)
    opd_obj = None
    if ppk_obj:
        # karena sudah select_related('opd'), ini gak query lagi
        opd_obj = getattr(ppk_obj, 'opd', None)

    # 3. List semua OPD buat dropdown / tabel - ini yang bener baca tabel pbj_opd
    #opd_list = PbjOpd.objects.all().order_by('nama_satker')
    opd_list = PbjOpd.objects.filter(status_satker='AKTIF').order_by('nama_satker')

    # 4. Kalo lo cuma mau OPD yang kepake di tabel PPK aja, pakai ini (komen baris di atas):
    # opd_list = PbjOpd.objects.filter(
    #     id__in=PbjPpk.objects.values_list('opd_id', flat=True).distinct()
    # ).order_by('nama_satker')

    # 5. List permohonan punya dia
    permohonan_list = PbjSuratPermohonan.objects.filter(
        ppk__user_id=user_id_login
    ).select_related('ppk', 'ppk__opd').order_by('-id')

    context = {
        'user_id_login': user_id_login,
        'username_login': username_login,
        'username_email': username_email,
        'user_obj': user_login,
        'permohonan_list': permohonan_list,
        'ppk_obj': ppk_obj,  # gue ganti nama biar jelas ini 1 object, bukan list
        'ppk_list': ppk_obj, # biar template lama lo gak error, gue keep
        'opd_obj': opd_obj,  # OPD milik user login
        'opd_list': opd_list, # SEMUA OPD dari tabel pbj_opd
    }
    return render(request, "front_ppk/index_dashboard_ppk.html", context)

# 2. INI UNTUK EDIT - Baru butuh id permohonan
@custom_session_required
def edit_dashboard_ppk(request, id):
    """Mengubah data permohonan tender yang sudah ada"""
    permohonan = get_object_or_404(PbjSuratPermohonan, pk=id)
    
    # Security: pastikan hanya pemilik yang bisa edit
    # if permohonan.ppk.user_id != request.user.id:
    #     messages.error(request, "Anda tidak berhak edit permohonan ini")
    #     return redirect("dashboard_ppk:index_dashboard_ppk")

    rup_list = PbjRup.objects.filter(
        Q(metode_pengadaan__icontains="Tender") | Q(metode_pengadaan__icontains="Seleksi")
    ).order_by("-tgl_tarik_data")

    if request.method == "POST":
        try:
            permohonan.nomor_surat = request.POST.get("nomor_surat")
            permohonan.tanggal_surat = request.POST.get("tanggal_surat") or None
            # INI SALAH TADI: permohonan.ppk_id = request.POST.get("id") -> id itu id permohonan, bukan ppk
            # Ganti jadi:
            permohonan.ppk_id = request.POST.get("ppk_id") or permohonan.ppk_id
            permohonan.nama_paket = request.POST.get("nama_paket")
            permohonan.pagu = request.POST.get("pagu") or 0
            permohonan.hps = request.POST.get("hps") or 0
            permohonan.uraian = request.POST.get("uraian")
            permohonan.status_alur = request.POST.get("status_alur")
          
            if permohonan.status_alur in ["Diverifikasi", "Disetujui", "Ditolak"] and not permohonan.tanggal_verifikasi_admin:
                permohonan.tanggal_verifikasi_admin = datetime.now()

            permohonan.save()
            messages.success(request, "Data permohonan tender berhasil diperbarui.")
            # REDIRECT PAKAI NAMESPACE
            return redirect("front_ppk:index_dashboard_ppk")

        except Exception as e:
            messages.error(request, f"Terjadi kesalahan: {str(e)}")
    
    ppk_list = PbjPpk.objects.select_related('user', 'opd').all()
    
    context = {
        "permohonan": permohonan,
        "ppk_list": ppk_list,
        "rup_list": rup_list,
        "user_id_login": request.user.id, # kirim juga ke form edit
    }
    return render(request, "front_ppk/edit_dashboard_ppk.html", context)