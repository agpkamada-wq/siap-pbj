# --- Standard Library ---
import datetime
import json
from django.core.files.storage import default_storage
# --- Django ---
from django.contrib import messages
from django.db import IntegrityError, transaction
from django.db.models import Q, Prefetch
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.http import JsonResponse

# --- Project ---
from apcore.decorators import custom_session_required
from front_back.pegawai.models import PbjPegawai
from front_back.permohonan.models import PbjSuratPermohonan
from front_back.pokmil.models import PbjPenugasanPokmil
from front_back.pokmil.models import PbjAksesReview
from front_back.pokmil.models import PbjPokmil
from front_back.pokmil.models import PbjPokmilAnggota
from front_back.permohonan.models import PbjDokumenPendukung
from front_back.permohonan.models import PbjStatusReview

# ===================== ADMIN =====================

@custom_session_required
def index_front_pokmil(request):
    login_user = request.user
    penugasan = (
        PbjPenugasanPokmil.objects
        .filter(pokmil__anggotas__pegawai__user=login_user)
        .select_related('pokmil', 'surat_permohonan')
        .prefetch_related('pokmil__anggotas__pegawai', 'akses_reviews')
        .order_by('-tanggal_penugasan')
    )
    return render(request, 'front_pokmil/index_front_pokmil.html', {'penugasan': penugasan})

@custom_session_required
def detail_front_pokmil(request, id):
    permohonan = get_object_or_404(
        PbjSuratPermohonan.objects.select_related('ppk', 'kd_rup'), 
        pk=id
    )
    
    # FIX: order_by -tanggal_review biar .first() = yang terbaru
    dokumen_list = PbjDokumenPendukung.objects.filter(
        surat_permohonan_id=id
    ).prefetch_related(
        Prefetch('status_history', queryset=PbjStatusReview.objects.order_by('-tanggal_review'))
    ).order_by('id')

    if not permohonan.status_kelengkapan:
        permohonan.status_kelengkapan = 'Baru/Diajukan'

    penugasan = (
        PbjPenugasanPokmil.objects
        .select_related('pokmil')
        .prefetch_related('pokmil__anggotas__pegawai', 'pokmil__anggotas__pegawai__user')
        .filter(surat_permohonan_id=id)
        .order_by('-tanggal_penugasan')
        .first()
    )

    anggota_list = []
    pokmil = None
    if penugasan and penugasan.pokmil:
        pokmil = penugasan.pokmil
        try:
            anggota_list = penugasan.pokmil.anggotas.all()
        except Exception:
            anggota_list = penugasan.pokmil.pbjpokmilanggota_set.all()

    context = {
        'p': permohonan,
        'dokumen_list': dokumen_list,
        'penugasan': penugasan,
        'pokmil': pokmil,
        'anggota_list': anggota_list,
    }
    return render(request, 'front_pokmil/detail_front_pokmil.html', context)

# === PERBAIKAN: CHECKLIST + TEXTAREA PER FILE + GLOBAL ===
# === CATATAN GLOBAL SAJA + TOMBOL LENGKAP ===
@custom_session_required
def simpan_review_dokumen(request, surat_id):
    if request.method != 'POST':
        return redirect('detail_front_pokmil', id=surat_id)

    aksi = request.POST.get('aksi')  # 'lengkap' atau 'tidak_lengkap'
    alasan_global = request.POST.get('alasan', '').strip()
    siklus = int(request.POST.get('siklus_review', 1))
    status_rev = request.POST.get('status_review', f'REVIEW_{siklus}')

    dokumen_list = PbjDokumenPendukung.objects.filter(surat_permohonan_id=surat_id)
    if not dokumen_list.exists():
        messages.error(request, "Belum ada dokumen!")
        return redirect('detail_front_pokmil', id=surat_id)

    # Tombol Lengkap: catatan tidak wajib
    if aksi == 'lengkap':
        try:
            with transaction.atomic():
                PbjStatusReview.objects.bulk_create([
                    PbjStatusReview(
                        dokumen=dok,
                        siklus_review=siklus,
                        status_review='LENGKAP',
                        alasan=alasan_global or 'Dokumen lengkap',
                        direview_oleh=request.user,
                    ) for dok in dokumen_list
                ])
                PbjSuratPermohonan.objects.filter(id=surat_id).update(
                    status_kelengkapan='Lengkap'
                )
            messages.success(request, "Dokumen ditandai LENGKAP")
        except Exception as e:
            messages.error(request, f"Gagal simpan: {e}")
        return redirect('detail_front_pokmil', id=surat_id)

    # Tombol Simpan & Kirim ke PPK: catatan global wajib
    if not alasan_global:
        messages.error(request, "Isi catatan global untuk PPK!")
        return redirect('detail_front_pokmil', id=surat_id)

    try:
        with transaction.atomic():
            PbjStatusReview.objects.bulk_create([
                PbjStatusReview(
                    dokumen=dok,
                    siklus_review=siklus,
                    status_review=status_rev,
                    alasan=alasan_global,
                    direview_oleh=request.user,
                ) for dok in dokumen_list
            ])
            PbjSuratPermohonan.objects.filter(id=surat_id).update(
                status_kelengkapan='Belum Lengkap'
            )
        messages.success(request, f"Berhasil simpan sebagai {status_rev} dan kirim ke PPK")
    except Exception as e:
        messages.error(request, f"Gagal simpan: {e}")

    return redirect('detail_front_pokmil', id=surat_id)

@custom_session_required
def edit_front_pokmil(request, id):
    row = get_object_or_404(
        PbjPenugasanPokmil.objects
        .select_related('pokmil', 'surat_permohonan')
        .prefetch_related('pokmil__anggotas__pegawai'),
        id=id
    )
    pokmil = row.pokmil
    if request.method == 'POST':
        try:
            with transaction.atomic():
                kode_pokmil = request.POST.get('kode_pokmil', '').strip()
                nama_pokmil = request.POST.get('nama_pokmil', '').strip()
                tgl_spt = request.POST.get('tgl_spt')
                tanggal_penugasan = request.POST.get('tanggal_penugasan')
                catatan = request.POST.get('catatan', '').strip()
                surat_permohonan_id = request.POST.get('surat_permohonan_id')
                pokmil_ids = request.POST.getlist('pokmil_ids')

                if not nama_pokmil:
                    raise ValueError("Nama Pokmil wajib diisi")
                if not pokmil_ids:
                    raise ValueError("Pilih minimal 1 anggota")
                if PbjPenugasanPokmil.objects.filter(surat_permohonan_id=surat_permohonan_id).exclude(id=row.id).exists():
                    raise ValueError("Paket sudah dipakai Pokja lain")

                perans = [request.POST.get(f'peran_{pid}', 'anggota') for pid in pokmil_ids]
                if perans.count('ketua') > 1:
                    raise ValueError("Ketua hanya boleh 1 orang")
                if perans.count('sekretaris') > 1:
                    raise ValueError("Sekretaris hanya boleh 1 orang")

                pokmil.kode_pokmil = kode_pokmil or pokmil.kode_pokmil
                pokmil.nama_pokmil = nama_pokmil
                if tgl_spt:
                    pokmil.tgl_spt = tgl_spt
                pokmil.status = 'AKTIF'
                pokmil.save()

                row.surat_permohonan_id = int(surat_permohonan_id)
                if tanggal_penugasan:
                    row.tanggal_penugasan = tanggal_penugasan
                row.status = 'AKTIF'
                row.catatan = catatan
                row.save()

                new_ids = [int(i) for i in pokmil_ids]
                pokmil.anggotas.exclude(pegawai_id__in=new_ids).delete()
                for pid in new_ids:
                    PbjPokmilAnggota.objects.update_or_create(
                        pokmil=pokmil,
                        pegawai_id=pid,
                        defaults={
                            'peran': request.POST.get(f'peran_{pid}', 'anggota'),
                            'status': 'AKTIF'
                        }
                    )
                messages.success(request, f"Berhasil update {pokmil.kode_pokmil}")
                return redirect('index_pokmil')
        except Exception as e:
            messages.error(request, f"Gagal: {e}")
            return redirect('edit_front_pokmil', id=id)

    anggota_ids = list(pokmil.anggotas.values_list('pegawai_id', flat=True))
    sudah_dipakai = PbjPenugasanPokmil.objects.exclude(id=row.id).values_list('surat_permohonan_id', flat=True)
    return render(request, 'front_pokmil/edit_front_pokmil.html', {
        'row': row,
        'pegawai_list': PbjPegawai.objects.all().order_by('nama')[:100],
        'surat_permohonan_list': PbjSuratPermohonan.objects.exclude(id__in=sudah_dipakai).order_by('-id'),
        'anggota_ids': anggota_ids,
    })

@custom_session_required
def kirim_review(request, id):
    penugasan = get_object_or_404(PbjPenugasanPokmil, id=id)
    count = 0
    for anggota in penugasan.pokmil.anggotas.all():
        obj, created = PbjAksesReview.objects.get_or_create(
            penugasan=penugasan,
            anggota=anggota,
            defaults={'status_kirim': 'kirim','status_review': 'belum_review','tgl_kirim': timezone.now()}
        )
        if not created and obj.status_kirim == 'belum_kirim':
            obj.status_kirim = 'kirim'
            obj.tgl_kirim = timezone.now()
            obj.save()
            count += 1
        elif created:
            count += 1
    messages.success(request, f"Berhasil kirim ke {count} anggota")
    return redirect('index_front_pokmil')

@custom_session_required
def batal_kirim_review(request, id):
    penugasan = get_object_or_404(PbjPenugasanPokmil, id=id)
    deleted, _ = PbjAksesReview.objects.filter(penugasan=penugasan).delete()
    messages.warning(request, f"Batal kirim, {deleted} akses dihapus")
    return redirect('index_front_pokmil')

def dashboard_pokmil(request):
    pegawai_id = request.session.get('pegawai_id')
    if not pegawai_id:
        messages.error(request, "Session pegawai tidak ditemukan")
        return redirect('login')
    penugasan_qs = (
        PbjPenugasanPokmil.objects.filter(pokmil__anggotas__pegawai_id=pegawai_id, akses_reviews__anggota__pegawai_id=pegawai_id, akses_reviews__status_kirim='kirim')
        .select_related('pokmil', 'surat_permohonan').prefetch_related('akses_reviews__anggota').distinct().order_by('-tanggal_penugasan')
    )
    penugasan_list = []
    belum = 0
    sudah = 0
    for p in penugasan_qs:
        my_akses = next((a for a in p.akses_reviews.all() if a.anggota.pegawai_id == pegawai_id), None)
        if my_akses:
            p.my_akses = my_akses
            my_akses.peran = my_akses.anggota.peran
            if my_akses.status_review == 'sudah_review':
                sudah += 1
            else:
                belum += 1
            penugasan_list.append(p)
    return render(request, 'front_pokmil/dashboard_front_pokmil.html', {'penugasan': penugasan_list,'belum_review': belum,'sudah_review': sudah})

def cetak_spt(request, id):
    row = get_object_or_404(PbjPenugasanPokmil, id=id)
    return render(request, 'pokmil/spt_cetak.html', {'row': row})

@custom_session_required
def update_status_dokumen(request, dokumen_id):
    try:
        dokumen = PbjDokumenPendukung.objects.get(id=dokumen_id)
        status_baru = request.POST.get('status_rev')
        if status_baru == "Lengkap":
            dokumen.status_rev = 0
        elif status_baru == "Revisi":
            dokumen.status_rev = 1
        else:
            return JsonResponse({"status": "error", "message": "Status tidak valid"}, status=400)
        dokumen.save()
        return redirect(request.META.get('HTTP_REFERER', '/'))
    except PbjDokumenPendukung.DoesNotExist:
        return JsonResponse({"status": "error", "message": "Dokumen tidak ditemukan"}, status=404)
    except Exception as e:
        return JsonResponse({"status": "error", "message": str(e)}, status=500)

@custom_session_required
def upload_revisi_dokumen(request, dokumen_id):
    dok = get_object_or_404(PbjDokumenPendukung, id=dokumen_id)
    f = request.FILES.get('file_revisi')
    if not f:
        return JsonResponse({'success': False, 'error': 'File kosong'})
    # simpan
    save_path = f"dokumen/revisi/{dok.id}_{f.name}"
    default_storage.save(save_path, f)
    dok.nama_file = f.name
    dok.path_file = default_storage.url(save_path)
    dok.ukuran_file = f.size
    dok.ekstensi = f.name.split('.')[-1]
    dok.save()
    # auto jadi verifikasi ulang
    PbjStatusReview.objects.create(
        dokumen=dok, siklus_review=1, status_review='LENGKAP',
        alasan=f'PPK upload revisi {f.name}', direview_oleh=request.user
    )
    return JsonResponse({'success': True})