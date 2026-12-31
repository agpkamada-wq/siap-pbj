# ======================================================================
# IMPORT - Versi Rapi Final
# ======================================================================
import os
import re
import uuid
import mimetypes
import traceback
from datetime import datetime

from django.apps import apps
from django.conf import settings
from django.contrib import messages
from django.core.files.storage import default_storage
from django.db import transaction
from django.db.models import Q
from django.http import JsonResponse, FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apcore.decorators import custom_session_required
from apcore.kompres import compress_file
from front_back.permohonan.models import PbjDokumenPendukung, PbjSuratPermohonan
from front_back.ppk.models import PbjPpk
from front_back.rup.models import PbjRup
from front_back.opd.models import PbjOpd

# ======================================================================
# HELPER
# ======================================================================
def get_ppk_model():
    try:
        return apps.get_model("ppk", "Ppk")
    except LookupError:
        try:
            return apps.get_model("ppk", "pbj_ppk")
        except LookupError:
            return None

def get_rup_model():
    try:
        return apps.get_model("rup", "PbjRup")
    except LookupError:
        try:
            return apps.get_model("rup", "pbj_rup")
        except LookupError:
            return None

# ======================================================================
# 1. INDEX / LIST
# ======================================================================
@custom_session_required
def index_front_permohonan(request):
    search_query = request.GET.get("q", "").strip()
    user_login = getattr(request, 'go_user', None) or request.user
    ppk_obj = PbjPpk.objects.select_related('user').filter(user_id=user_login.id).first()

    permohonan_list = PbjSuratPermohonan.objects.select_related('kd_rup', 'ppk', 'ppk__opd')
    if ppk_obj:
        permohonan_list = permohonan_list.filter(ppk_id=ppk_obj.id)
    else:
        permohonan_list = permohonan_list.none()

    if search_query:
        permohonan_list = permohonan_list.filter(
            Q(nomor_surat__icontains=search_query)
            | Q(nama_paket__icontains=search_query)
            | Q(status_alur__icontains=search_query)
        )
    permohonan_list = permohonan_list.order_by('-id')

    return render(request, "front_permohonan/index_front_permohonan.html", {
        "permohonan_list": permohonan_list,
        "search_query": search_query,
        "ppk_obj": ppk_obj,
    })

@custom_session_required
def detail_permohonan_tender(request, pk):
    permohonan = get_object_or_404(
        PbjSuratPermohonan.objects.select_related('kd_rup', 'ppk', 'ppk__opd'), pk=pk
    )
    return render(request, "front_permohonan/detail.html", {"permohonan": permohonan})

# ======================================================================
# 2. TAMBAH / ADD
# ======================================================================
@custom_session_required
def add_front_permohonan(request):
    user_login = getattr(request, 'go_user', None) or request.user
    ppk_obj = PbjPpk.objects.select_related('user', 'opd').filter(user_id=user_login.id).first()

    base_q = Q(metode_pengadaan__icontains='Tender') | Q(metode_pengadaan__icontains='Seleksi') | Q(metode_pengadaan__icontains='E-Purchasing')

    if ppk_obj and ppk_obj.opd:
        opd = ppk_obj.opd
        opd_name = getattr(opd, 'nama_satker', '') or getattr(opd, 'nama_opd', '') or getattr(opd, 'nama', '')
        if hasattr(PbjRup, 'opd_id') or hasattr(PbjRup, 'opd'):
            rup_list = PbjRup.objects.filter(base_q, opd=opd).order_by('-tgl_tarik_data')
        elif hasattr(PbjRup, 'id_satker'):
            rup_list = PbjRup.objects.filter(base_q, id_satker=getattr(opd, 'id', None) or getattr(opd, 'id_satker', None)).order_by('-tgl_tarik_data')
        elif hasattr(PbjRup, 'kode_opd'):
            rup_list = PbjRup.objects.filter(base_q, kode_opd=getattr(opd, 'kode_opd', None) or getattr(opd, 'kode_satker', None)).order_by('-tgl_tarik_data')
        else:
            rup_list = PbjRup.objects.filter(base_q, nama_satker__icontains=opd_name).order_by('-tgl_tarik_data')
            if not rup_list.exists() and opd_name:
                kata_kunci = opd_name.split()[0] + " " + (opd_name.split()[1] if len(opd_name.split()) > 1 else "")
                rup_list = PbjRup.objects.filter(base_q, nama_satker__icontains=kata_kunci).order_by('-tgl_tarik_data')
    else:
        rup_list = PbjRup.objects.filter(base_q).order_by('-tgl_tarik_data')[:0]

    if request.method == 'POST':
        wajib_files = {
            'surat_permohonan': 'Surat Permohonan Resmi',
            'kak': 'KAK / Spesifikasi Teknis',
            'rab': 'Rincian HPS (RAB)',
            'dpa': 'DPA'
        }
        errors = []
        for field, label in wajib_files.items():
            if field not in request.FILES or not request.FILES[field]:
                errors.append(f"{label} tidak boleh kosong")
        if errors:
            for err in errors:
                messages.error(request, err)
            return render(request, 'front_permohonan/add_front_permohonan.html', {
                'rup_list': rup_list, 'ppk_list': ppk_obj, 'ppk_obj': ppk_obj,
            })

        saved_file_paths = []
        try:
            with transaction.atomic():
                nomor_surat = request.POST.get('nomor_surat')
                tanggal_surat = request.POST.get('tanggal_surat') or None
                ppk_id = request.POST.get('ppk_id')
                nama_paket = request.POST.get('nama_paket')
                pagu = request.POST.get('pagu') or 0
                hps = request.POST.get('hps') or 0
                nama_satker = request.POST.get('nama_satker')

                kd_rup_id = request.POST.get('kd_rup')
                rup_instance = None
                kd_rup_code = ""
                if kd_rup_id:
                    rup_instance = PbjRup.objects.filter(pk=kd_rup_id).first() or PbjRup.objects.filter(kd_rup=kd_rup_id).first()
                    if rup_instance:
                        kd_rup_code = getattr(rup_instance, 'kd_rup', str(rup_instance.pk))

                permohonan_baru = PbjSuratPermohonan.objects.create(
                    nomor_surat=nomor_surat, tanggal_surat=tanggal_surat, ppk_id=ppk_id,
                    nama_paket=nama_paket, nama_satker=nama_satker, kd_rup=rup_instance,
                    pagu=pagu, hps=hps, status_kelengkapan='Draft',
                )

                daftar_dokumen = [
                    {'input_name': 'surat_permohonan', 'nama': 'Surat Permohonan Resmi', 'jenis': 'Surat Permohonan'},
                    {'input_name': 'kak', 'nama': 'KAK / Spesifikasi Teknis', 'jenis': 'KAK'},
                    {'input_name': 'rab', 'nama': 'RAB / HPS', 'jenis': 'RAB/HPS'},
                    {'input_name': 'dpa', 'nama': 'DPA', 'jenis': 'DPA'},
                    {'input_name': 'lainnya', 'nama': 'LAINNYA', 'jenis': 'LAINNYA'},
                ]

                for doc in daftar_dokumen:
                    file_obj = request.FILES.get(doc['input_name'])
                    if not file_obj:
                        continue
                    extension = os.path.splitext(file_obj.name)[1].lstrip('.').lower()
                    file_obj = compress_file(file_obj, extension)
                    folder_name = re.sub(r'[^a-zA-Z0-9_-]', '_', kd_rup_code) if kd_rup_code else "umum"
                    file_obj.name = f"{folder_name}_{file_obj.name}"
                    file_path = default_storage.save(f'lampiran/{folder_name}/{file_obj.name}', file_obj)
                    saved_file_paths.append(file_path)
                    PbjDokumenPendukung.objects.create(
                        surat_permohonan=permohonan_baru, nama_dokumen=doc['nama'],
                        jenis_dokumen=doc['jenis'], nama_file=file_obj.name,
                        path_file=file_path, ekstensi=extension,
                        ukuran_file=file_obj.size, keterangan="Diunggah melalui form permohonan", status_rev="0"
                    )
                messages.success(request, "Permohonan dan dokumen berhasil disimpan!")
                return redirect('index_front_permohonan')
        except Exception as e:
            for f_path in saved_file_paths:
                if default_storage.exists(f_path):
                    default_storage.delete(f_path)
            messages.error(request, f"Gagal menyimpan: {str(e)}")
            return redirect('front_add_permohonan')

    return render(request, 'front_permohonan/add_front_permohonan.html', {
        'rup_list': rup_list, 'ppk_list': ppk_obj, 'ppk_obj': ppk_obj,
    })

# ======================================================================
# 3. EDIT
# ======================================================================
@custom_session_required
def edit_front_permohonan(request, id):
    permohonan = get_object_or_404(PbjSuratPermohonan, pk=id)
    PbjRupModel = get_rup_model()
    rup_list = PbjRupModel.objects.filter(Q(metode_pengadaan__icontains="Tender") | Q(metode_pengadaan__icontains="Seleksi")).order_by("-kd_rup") if PbjRupModel else []
    ppk_list = PbjPpk.objects.select_related('user', 'opd').all()
    ppk_obj = None
    try:
        if hasattr(permohonan, 'ppk_id') and permohonan.ppk_id:
            ppk_obj = PbjPpk.objects.select_related('user','opd').get(id=permohonan.ppk_id)
    except:
        ppk_obj = None

    dokumen_qs = PbjDokumenPendukung.objects.filter(surat_permohonan=permohonan)
    dokumen_dict = {}
    for d in dokumen_qs:
        if not d.jenis_dokumen: continue
        key = d.jenis_dokumen.lower().strip()
        if 'surat' in key: key = 'surat_permohonan'
        elif 'kak' in key: key = 'kak'
        elif 'rab' in key or 'hps' in key or 'rincian' in key: key = 'rab'
        elif 'gambar' in key: key = 'gambar'
        elif 'dpa' in key: key = 'dpa'
        else: key = 'lainnya'
        dokumen_dict[key] = d

    daftar_dokumen = [
        {'key': 'surat_permohonan', 'label': 'Surat Permohonan Resmi', 'required': True, 'icon': 'file-text'},
        {'key': 'kak', 'label': 'KAK / Spesifikasi Teknis', 'required': True, 'icon': 'file-text'},
        {'key': 'rab', 'label': 'Rincian HPS (RAB)', 'required': True, 'icon': 'file-text'},
        {'key': 'gambar', 'label': 'Gambar', 'required': False, 'icon': 'image'},
        {'key': 'dpa', 'label': 'DPA', 'required': True, 'icon': 'file-text'},
        {'key': 'lainnya', 'label': 'SK PPK / Dokumen Lainnya', 'required': False, 'icon': 'file'},
    ]

    if request.method == "POST":
        saved_file_paths = []
        try:
            with transaction.atomic():
                permohonan.nomor_surat = request.POST.get("nomor_surat")
                permohonan.tanggal_surat = request.POST.get("tanggal_surat") or None
                permohonan.nama_paket = request.POST.get("nama_paket")
                permohonan.nama_satker = request.POST.get("nama_satker")
                def clean_number(val):
                    if not val: return 0
                    v = re.sub(r'[^0-9]', '', str(val))
                    return int(v) if v else 0
                permohonan.pagu = clean_number(request.POST.get("pagu")) or 0
                permohonan.hps = clean_number(request.POST.get("hps")) or 0
                ppk_id = request.POST.get("ppk_id")
                if ppk_id: permohonan.ppk_id = ppk_id
                kd_rup_id = request.POST.get("kd_rup")
                if kd_rup_id:
                    rup_instance = PbjRup.objects.filter(pk=kd_rup_id).first() or PbjRup.objects.filter(kd_rup=kd_rup_id).first()
                    if rup_instance: permohonan.kd_rup = rup_instance
                permohonan.save()

                kd_rup_code = getattr(permohonan.kd_rup, 'kd_rup', '') if permohonan.kd_rup else str(permohonan.id)
                folder_name = re.sub(r'[^a-zA-Z0-9_-]', '_', str(kd_rup_code)) or f"permohonan_{permohonan.id}"

                for doc_cfg in daftar_dokumen:
                    file_obj = request.FILES.get(doc_cfg['key'])
                    if not file_obj: continue
                    extension = os.path.splitext(file_obj.name)[1].lstrip('.').lower()
                    try: file_obj = compress_file(file_obj, extension)
                    except: pass
                    safe_name = re.sub(r'[^a-zA-Z0-9._-]', '_', file_obj.name)
                    final_name = f"{doc_cfg['key']}_{safe_name}"
                    file_path = default_storage.save(f'lampiran/{folder_name}/{final_name}', file_obj)
                    saved_file_paths.append(file_path)
                    existing = dokumen_dict.get(doc_cfg['key'])
                    if existing and existing.path_file and str(existing.path_file)!= file_path:
                        if default_storage.exists(str(existing.path_file)):
                            try: default_storage.delete(str(existing.path_file))
                            except: pass
                    PbjDokumenPendukung.objects.update_or_create(
                        surat_permohonan=permohonan, jenis_dokumen=doc_cfg['key'],
                        defaults={
                            "nama_dokumen": doc_cfg['label'], "nama_file": file_obj.name,
                            "path_file": file_path, "ekstensi": extension,
                            "ukuran_file": file_obj.size, "keterangan": "Diperbarui via edit"
                        }
                    )
            messages.success(request, "Data permohonan berhasil diperbarui.")
            return redirect("index_front_permohonan")
        except Exception as e:
            for f_path in saved_file_paths:
                if default_storage.exists(f_path):
                    try: default_storage.delete(f_path)
                    except: pass
            messages.error(request, f"Error: {str(e)}")
            print(traceback.format_exc())

    dokumen_qs = PbjDokumenPendukung.objects.filter(surat_permohonan=permohonan)
    dokumen_dict = {}
    for d in dokumen_qs:
        if not d.jenis_dokumen: continue
        key = d.jenis_dokumen.lower().strip()
        if 'surat' in key: key = 'surat_permohonan'
        elif 'kak' in key: key = 'kak'
        elif 'rab' in key or 'hps' in key: key = 'rab'
        elif 'gambar' in key: key = 'gambar'
        elif 'dpa' in key: key = 'dpa'
        else: key = 'lainnya'
        dokumen_dict[key] = d
    dokumen_meta = []
    for cfg in daftar_dokumen:
        item = cfg.copy()
        item['doc'] = dokumen_dict.get(cfg['key'])
        dokumen_meta.append(item)

    return render(request, "front_permohonan/edit_front_permohonan.html", {
        "permohonan": permohonan, "ppk_list": ppk_list, "ppk_obj": ppk_obj,
        "rup_list": rup_list, "dokumen_dict": dokumen_dict,
        "dokumen_meta": dokumen_meta, "dokumen_list": dokumen_qs,
        "MEDIA_URL": settings.MEDIA_URL,
    })

# ======================================================================
# 4. DELETE PERMOHONAN
# ======================================================================
@custom_session_required
def delete_front_permohonan(request, id):
    permohonan = get_object_or_404(PbjSuratPermohonan, pk=id)
    try:
        docs = PbjDokumenPendukung.objects.filter(surat_permohonan_id=id)
        for doc in docs:
            if doc.path_file and default_storage.exists(str(doc.path_file)):
                try: default_storage.delete(str(doc.path_file))
                except: pass
        permohonan.delete()
        messages.success(request, "Data permohonan berhasil dihapus.")
    except Exception as e:
        messages.error(request, f"Gagal menghapus: {str(e)}")
    return redirect("index_front_permohonan")

# ======================================================================
# 5. DETAIL
# ======================================================================
@custom_session_required
def detail_front_permohonan(request, id):
    permohonan = get_object_or_404(
        PbjSuratPermohonan.objects.select_related('ppk', 'ppk__opd', 'kd_rup'), pk=id
    )
    dokumen_list = PbjDokumenPendukung.objects.filter(surat_permohonan_id=id).order_by('-id')
    return render(request, 'front_permohonan/detail_front_permohonan.html', {
        'p': permohonan, 'permohonan': permohonan, 'dokumen_list': dokumen_list,
    })

# ======================================================================
# 6. DELETE DOKUMEN
# ======================================================================
@custom_session_required
@require_POST
def delete_front_dokumen_pendukung(request, doc_id):
    try:
        doc = get_object_or_404(PbjDokumenPendukung, id=doc_id)
        path = str(doc.path_file or "").strip().lstrip('/').replace('media/', '', 1)
        if path and default_storage.exists(path):
            try: default_storage.delete(path)
            except Exception as file_err:
                print(f"Gagal hapus {path}: {file_err}")
        doc.delete()
        return JsonResponse({"status": "ok"})
    except Exception as e:
        print(traceback.format_exc())
        return JsonResponse({"status": "error", "message": str(e)}, status=500)

# ======================================================================
# 7. DOWNLOAD & 8. PREVIEW
# ======================================================================
@custom_session_required
def download_front_dokumen_pendukung(request, doc_id):
    doc = get_object_or_404(PbjDokumenPendukung, id=doc_id)
    path = str(doc.path_file or "").strip().lstrip('/').replace('media/', '', 1)
    if not path or not default_storage.exists(path):
        raise Http404("File tidak ditemukan")
    file_handle = default_storage.open(path, 'rb')
    download_name = doc.nama_file or os.path.basename(path)
    content_type, _ = mimetypes.guess_type(download_name)
    response = FileResponse(file_handle, content_type=content_type or 'application/octet-stream')
    response['Content-Disposition'] = f'attachment; filename="{download_name}"'
    return response

@custom_session_required
def preview_front_dokumen_pendukung(request, doc_id):
    doc = get_object_or_404(PbjDokumenPendukung, id=doc_id)
    path = str(doc.path_file or "").strip().lstrip('/').replace('media/', '', 1)
    if not default_storage.exists(path):
        raise Http404("File tidak ditemukan")
    file_handle = default_storage.open(path, 'rb')
    content_type, _ = mimetypes.guess_type(doc.nama_file or path)
    return FileResponse(file_handle, content_type=content_type or 'application/pdf')

@custom_session_required
def kirim_front_permohonan(request, id):
    if request.method == "POST":
        p = get_object_or_404(PbjSuratPermohonan, id=id)
        p.status_kelengkapan = "Baru - Diajukan PPK"
        p.save()
        messages.success(request, f"Permohonan {p.nomor_surat} berhasil dikirim ke UKPBJ")
    return redirect('index_front_permohonan')

# ======================================================================
# 9. UPLOAD REVISI - FIX FINAL (yang bikin klik ndak respon kemarin)
# ======================================================================
@custom_session_required
def upload_revisi_dokumen(request, id):
    dokumen = get_object_or_404(PbjDokumenPendukung, id=id)
    file_obj = request.FILES.get('file') # harus 'file' sesuai JS

    if not file_obj:
        return JsonResponse({'status': 'error', 'message': 'Tidak ada file yang diupload'}, status=400)
    if file_obj.size > 10 * 1024 * 1024:
        return JsonResponse({'status': 'error', 'message': 'File max 10MB'}, status=400)

    allowed = ['.pdf','.doc','.docx','.xls','.xlsx','.jpg','.png','.zip']
    ext = os.path.splitext(file_obj.name)[1].lower()
    if ext not in allowed:
        return JsonResponse({'status': 'error', 'message': f'Ekstensi {ext} tidak diizinkan'}, status=400)

    # hapus lama
    if dokumen.path_file and default_storage.exists(str(dokumen.path_file)):
        try:
            default_storage.delete(str(dokumen.path_file))
        except:
            pass

    filename = f"revisi_{dokumen.id}_{uuid.uuid4().hex[:8]}{ext}"
    saved_path = default_storage.save(os.path.join('dokumen/revisi', filename), file_obj)

    dokumen.path_file = saved_path
    dokumen.nama_file = file_obj.name
    dokumen.ukuran_file = file_obj.size
    dokumen.save()

    return JsonResponse({
        'status': 'success',
        'message': 'Revisi berhasil diupload',
        'nama_file': file_obj.name,
    })