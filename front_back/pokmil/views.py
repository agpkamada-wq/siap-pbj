# --- Standard Library ---
import datetime

# --- Django ---
from django.contrib import messages
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

# --- Project ---
from apcore.decorators import custom_session_required
from front_back.pegawai.models import PbjPegawai
from front_back.permohonan.models import PbjSuratPermohonan

from .models import (
    PbjAksesReview,
    PbjPenugasanPokmil,
    PbjPokmil,
    PbjPokmilAnggota,
)

# ===================== ADMIN =====================

@custom_session_required
def index_pokmil(request):
    """List penugasan + search paket / kode pokmil"""
    penugasan = (
        PbjPenugasanPokmil.objects
        .select_related('pokmil', 'surat_permohonan')
        .prefetch_related('pokmil__anggotas__pegawai', 'akses_reviews')
        .order_by('-tanggal_penugasan')
    )

    q = request.GET.get('q')
    if q:
        penugasan = penugasan.filter(
            Q(surat_permohonan__nama_paket__icontains=q) |
            Q(pokmil__kode_pokmil__icontains=q)
        )

    return render(request, 'pokmil/index_pokmil.html', {'penugasan': penugasan})

@custom_session_required
def add_pokmil(request):
    tgl_spt = timezone.localdate()

    if request.method == 'POST':
        kode_pokmil = request.POST.get('kode_pokmil', '').strip()
        nama_pokmil = request.POST.get('nama_pokmil', '').strip()
        surat_permohonan_id = request.POST.get('surat_permohonan_id')
        pokmil_ids = request.POST.getlist('pokmil_ids')

        if not nama_pokmil:
            messages.error(request, "Nama Pokmil wajib diisi")
        elif not surat_permohonan_id:
            messages.error(request, "Surat Permohonan wajib dipilih")
        elif not pokmil_ids:
            messages.error(request, "Pilih minimal 1 anggota")
        # KUNCI UTAMA - 1 SURAT = 1 POKMIL
        elif PbjPenugasanPokmil.objects.filter(surat_permohonan_id=surat_permohonan_id).exists():
            messages.error(request, "GAGAL! Surat permohonan ini SUDAH punya Pokmil. 1 Surat hanya boleh 1 Pokmil.")
        else:
            perans = [request.POST.get(f'peran_{pid}', 'anggota') for pid in pokmil_ids]
            if perans.count('ketua') > 1:
                messages.error(request, "Ketua hanya boleh 1 orang")
            elif perans.count('sekretaris') > 1:
                messages.error(request, "Sekretaris hanya boleh 1 orang")
            else:
                try:
                    with transaction.atomic():
                        # Double check anti double-click
                        if PbjPenugasanPokmil.objects.select_for_update().filter(surat_permohonan_id=surat_permohonan_id).exists():
                            raise ValueError("Surat ini sudah ditugaskan (double submit)")

                        pokmil = PbjPokmil.objects.create(
                            kode_pokmil=kode_pokmil or f"POKMIL/{tgl_spt.year}/{PbjPokmil.objects.count()+1:03d}",
                            nama_pokmil=nama_pokmil,
                            tgl_spt=tgl_spt,
                            status='AKTIF',
                        )
                        bulk_anggota = [
                            PbjPokmilAnggota(pokmil_id=pokmil.id, pegawai_id=int(pid), peran=request.POST.get(f'peran_{pid}', 'anggota'), status='AKTIF')
                            for pid in pokmil_ids
                        ]
                        PbjPokmilAnggota.objects.bulk_create(bulk_anggota)
                        PbjPenugasanPokmil.objects.create(
                            surat_permohonan_id=int(surat_permohonan_id),
                            pokmil_id=pokmil.id,
                            tanggal_penugasan=tgl_spt,
                            status='AKTIF',
                        )
                        messages.success(request, f"Berhasil simpan {pokmil.nama_pokmil}")
                        return redirect('index_pokmil')
                except Exception as e:
                    messages.error(request, f"Gagal! {e}")

    # GET - SEMBUNYIKAN surat yang sudah dipakai
    sudah_dipakai = PbjPenugasanPokmil.objects.values_list('surat_permohonan_id', flat=True)
    permohonan_qs = PbjSuratPermohonan.objects.exclude(id__in=sudah_dipakai).select_related('kd_rup', 'ppk').order_by('-id')
    
    surat_list = []
    for s in permohonan_qs:
        rup = getattr(s, 'kd_rup', None)
        s.pagu_final = getattr(s, 'pagu', None) or getattr(rup, 'pagu', None) or 0
        s.hps_final = getattr(s, 'hps', None) or getattr(rup, 'hps', None) or 0
        surat_list.append(s)

    return render(request, 'pokmil/add_pokmil.html', {
        'surat_permohonan_list': surat_list,
        'pegawai_list': PbjPegawai.objects.all().order_by('nama'),
    })
@custom_session_required
def detail_pokmil(request, id):
    row = get_object_or_404(
        PbjPenugasanPokmil.objects
        .select_related('pokmil', 'surat_permohonan')
        .prefetch_related('pokmil__anggotas__pegawai', 'akses_reviews__anggota__pegawai'),
        id=id
    )
    # Inject final biar template aman dari VariableDoesNotExist
    s = row.surat_permohonan
    rup = getattr(s, 'kd_rup', None)
    s.pagu_final = getattr(s, 'pagu', 0) or (getattr(rup, 'pagu', 0) if rup else 0)
    s.hps_final = getattr(s, 'hps', 0) or (getattr(rup, 'hps', 0) if rup else 0)

    return render(request, 'pokmil/detail_pokmil.html', {'row': row})

@custom_session_required
def edit_pokmil(request, id):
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
            return redirect('edit_pokmil', id=id)

    # GET
    anggota_ids = list(pokmil.anggotas.values_list('pegawai_id', flat=True))
    sudah_dipakai = PbjPenugasanPokmil.objects.exclude(id=row.id).values_list('surat_permohonan_id', flat=True)

    return render(request, 'pokmil/edit_pokmil.html', {
        'row': row,
        'pegawai_list': PbjPegawai.objects.all().order_by('nama')[:100],
        'surat_permohonan_list': PbjSuratPermohonan.objects.exclude(id__in=sudah_dipakai).order_by('-id'),
        'anggota_ids': anggota_ids,
    })

@custom_session_required
@transaction.atomic
def delete_pokmil(request, id):
    if request.method == 'POST':
        pokmil = get_object_or_404(PbjPokmil, id=id)
        pokmil.delete()  # CASCADE ke anggota, penugasan, akses_review
        messages.success(request, f"{pokmil.kode_pokmil} dihapus")
    return redirect('index_pokmil')

# ===================== REVIEW FLOW =====================

@custom_session_required
def kirim_review(request, id):
    """Admin kirim paket ke semua anggota pokmil tersebut"""
    penugasan = get_object_or_404(PbjPenugasanPokmil, id=id)
    count = 0

    for anggota in penugasan.pokmil.anggotas.all():
        obj, created = PbjAksesReview.objects.get_or_create(
            penugasan=penugasan,
            anggota=anggota,
            defaults={
                'status_kirim': 'kirim',
                'status_review': 'belum_review',
                'tgl_kirim': timezone.now()
            }
        )
        if not created and obj.status_kirim == 'belum_kirim':
            obj.status_kirim = 'kirim'
            obj.tgl_kirim = timezone.now()
            obj.save()
            count += 1
        elif created:
            count += 1

    messages.success(request, f"Berhasil kirim ke {count} anggota")
    return redirect('index_pokmil')


@custom_session_required
def batal_kirim_review(request, id):
    penugasan = get_object_or_404(PbjPenugasanPokmil, id=id)
    # hapus semua akses review untuk penugasan ini -> otomatis batal kirim
    deleted, _ = PbjAksesReview.objects.filter(penugasan=penugasan).delete()
    messages.warning(request, f"Batal kirim, {deleted} akses dihapus")
    return redirect('index_pokmil')


def dashboard_pokmil(request):
    pegawai_id = request.session.get('pegawai_id')
    if not pegawai_id:
        messages.error(request, "Session pegawai tidak ditemukan")
        return redirect('login')

    penugasan_qs = (
        PbjPenugasanPokmil.objects
        .filter(
            pokmil__anggotas__pegawai_id=pegawai_id,
            akses_reviews__anggota__pegawai_id=pegawai_id,
            akses_reviews__status_kirim='kirim'
        )
        .select_related('pokmil', 'surat_permohonan')
        .prefetch_related('akses_reviews__anggota')
        .distinct()
        .order_by('-tanggal_penugasan')
    )

    # inject akses pribadi biar template gampang
    penugasan_list = []
    belum = 0
    sudah = 0
    for p in penugasan_qs:
        my_akses = next((a for a in p.akses_reviews.all() if a.anggota.pegawai_id == pegawai_id), None)
        if my_akses:
            p.my_akses = my_akses
            # untuk badge peran
            my_akses.peran = my_akses.anggota.peran
            if my_akses.status_review == 'sudah_review':
                sudah += 1
            else:
                belum += 1
            penugasan_list.append(p)

    return render(request, 'pokmil/dashboard_pokmil.html', {
        'penugasan': penugasan_list,
        'belum_review': belum,
        'sudah_review': sudah,
    })

def cetak_spt(request, id):
    row = get_object_or_404(PbjPenugasanPokmil, id=id)
    return render(request, 'pokmil/spt_cetak.html', {'row': row})