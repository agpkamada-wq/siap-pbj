# ======================================================================
# IMPORT - Versi Rapi & Bersih
# ======================================================================

# --- Standard Library ---
import mimetypes  # Untuk tebak content-type file saat download
import os         # Untuk olah nama file: ekstensi, basename, gabung path
import re         # Untuk regex: bersihkan karakter ilegal & ambil angka Rp
import traceback  # Untuk cetak error lengkap saat except
from datetime import datetime

# --- Django Core ---
from django.apps import apps
from django.conf import settings
from django.contrib import messages
from django.core.files.storage import default_storage
from django.core.mail import send_mail
from django.db import transaction
from django.db.models import Q
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

# --- Local App ---
from apcore.decorators import custom_session_required
from apcore.kompres import compress_file
from front_back.opd.models import PbjOpd
from front_back.permohonan.models import PbjDokumenPendukung, PbjSuratPermohonan
from front_back.ppk.models import PbjPpk
from front_back.rup.models import PbjRup
    
# Fungsi helper untuk mengambil model Ppk secara aman tanpa error import
def get_ppk_model():
    try:
        return apps.get_model("ppk", "Ppk")
    except LookupError:
        try:
            return apps.get_model("ppk", "pbj_ppk")  # Disesuaikan jika ada
        except LookupError:
            return None


# Fungsi helper untuk mengambil model PbjRup secara aman
def get_rup_model():
    try:
        return apps.get_model("rup", "PbjRup")
    except LookupError:
        try:
            return apps.get_model("rup", "pbj_rup")
        except LookupError:
            return None


@custom_session_required
def index_permohonan(request):
    """Menampilkan daftar permohonan tender dengan fitur pencarian"""
    search_query = request.GET.get("q", "")

    #permohonan_list = PbjSuratPermohonan.objects.all().order_by(
     #   "-tanggal_pengajuan", "-id"
  # )

    permohonan_list = PbjSuratPermohonan.objects.select_related('kd_rup', 'ppk').all()

    
    if search_query:
        permohonan_list = permohonan_list.filter(
            Q(nomor_surat__icontains=search_query)
            | Q(nama_paket__icontains=search_query)
            | Q(perihal__icontains=search_query)
            | Q(status_alur__icontains=search_query)
        )
    ppk_list = PbjPpk.objects.all()
    rup_list = PbjRup.objects.all()
    context = {
        "permohonan_list": permohonan_list,
        "search_query": search_query,
        'ppk_list': ppk_list,
        'rup_list': rup_list
    }
    return render(request, "permohonan/index_permohonan.html", context)


@custom_session_required
def detail_permohonan_tender(request, pk):
    """Menampilkan detail lengkap permohonan tender"""
    permohonan = get_object_or_404(PbjSuratPermohonan, pk=pk)
    context = {
        "permohonan": permohonan,
    }
    return render(request, "permohonan/detail.html", context)


@custom_session_required
def add_permohonan(request):
    if request.method == 'POST':

        #dari sini proses file jika igin di pakai ke aplikasi lain
        saved_file_paths = []
        try:
            with transaction.atomic():
                # Ambil data dari form POST
                nomor_surat = request.POST.get('nomor_surat')
                tanggal_surat = request.POST.get('tanggal_surat')
                ppk_id = request.POST.get('ppk_id')
                nama_paket = request.POST.get('nama_paket')
                pagu = request.POST.get('pagu')
                nama_satker = request.POST.get('nama_satker')
                
                # 1. AMBIL OBJEK PBJ-RUP BERDASARKAN ID DARI FORM
                kd_rup_id = request.POST.get('kd_rup')
                rup_instance = None
                kd_rup_code = ""
                
                if kd_rup_id:
                    rup_instance = PbjRup.objects.get(pk=kd_rup_id)
                    # Ambil teks kodenya untuk dipakai sebagai nama file (sesuaikan nama atributnya jika berbeda, misal .kode atau .nomor_rup)
                    kd_rup_code = str(rup_instance) # atau getattr(rup_instance, 'kode_rup', str(rup_instance))

                hps = request.POST.get('hps') or None
                status_alur = request.POST.get('status_alur')

                # Simpan data utama permohonan (Gunakan rup_instance yang berupa objek)
                permohonan_baru = PbjSuratPermohonan.objects.create(
                    nomor_surat=nomor_surat,
                    tanggal_surat=tanggal_surat,
                    ppk_id=ppk_id,
                    nama_paket=nama_paket,
                    nama_satker = nama_satker,
                    kd_rup=rup_instance,  # <-- Masukkan objek PbjRup di sini
                    pagu=pagu,
                    hps=hps,
                    status_alur=status_alur,
                )

                # Daftar dokumen lampiran
                daftar_dokumen = [
                    {'input_name': 'surat_permohonan', 'nama': 'Surat Permohonan Resmi', 'jenis': 'Surat Permohonan','jenis': 'status_rev'},
                    {'input_name': 'kak', 'nama': 'Kerangka Acuan Kerja (KAK) / Spesifikasi Teknis', 'jenis': 'KAK','jenis': 'status_rev'},
                    {'input_name': 'rab', 'nama': 'RAB / HPS', 'jenis': 'RAB/HPS','jenis': 'status_rev'},
                    {'input_name': 'dpa', 'nama': 'DPA', 'jenis': 'DPA','jenis': 'status_rev'},
                    {'input_name': 'lainnya', 'nama': 'LAINNYA', 'jenis': 'LAINNYA','jenis': 'status_rev'},
                  
                ]

                # Simpan file dan relasinya
                for doc in daftar_dokumen:
                    file_obj = request.FILES.get(doc['input_name'])
                    if file_obj:
                        filename = file_obj.name
                        extension = os.path.splitext(filename)[1].lstrip('.').lower()
                        
                        # 1. Panggil fungsi kompresi
                        file_obj = compress_file(file_obj, extension)
                        
                        # 2. Siapkan teks kode RUP yang bersih untuk nama folder & file
                        folder_name = "umum" # Folder default jika kosong
                        if kd_rup_code:
                            folder_name = kd_rup_code.replace('/', '_').replace('\\', '_').strip()
                            # Sisipkan juga di depan nama file agar makin rapi (opsional)
                            file_obj.name = f"{folder_name}_{file_obj.name}"
                        
                        filename = file_obj.name
                        file_size = file_obj.size
                        
                        # 3. BUAT FOLDER BERDASARKAN KODE RUP
                        # Hasil path: lampiran/65650547/nama_file.jpg
                        file_path = default_storage.save(f'lampiran/{folder_name}/{filename}', file_obj)
                        saved_file_paths.append(file_path)

                        PbjDokumenPendukung.objects.create(
                            surat_permohonan=permohonan_baru,
                            nama_dokumen=doc['nama'],
                            jenis_dokumen=doc['jenis'],
                            nama_file=filename,
                            path_file=file_path,
                            ekstensi=extension,
                            ukuran_file=file_size,
                            keterangan="Diunggah melalui form permohonan",
                            status_rev="0"                       )
                messages.success(request, "Permohonan dan dokumen pendukung berhasil disimpan!")
                return redirect('index_permohonan')

        except Exception as e:
            for f_path in saved_file_paths:
                if default_storage.exists(f_path):
                    default_storage.delete(f_path)

         #sampai atas batas kompres file dan uplaod kala mau di paaki tempat lain
         
            messages.error(request, f"Gagal menyimpan data atau mengunggah file: {str(e)}")
            return redirect('permohonan/add_permohonan')
            
 
    # --- BAGIAN METHOD GET ---
    rup_list = PbjRup.objects.filter(
        Q(metode_pengadaan__icontains='tender') | Q(metode_pengadaan__icontains='seleksi')
    )
    
    context = {
        'rup_list': rup_list,
        'ppk_list' : PbjPpk.objects.select_related('user', 'opd').all(),
    }
    return render(request, 'permohonan/add_permohonan.html', context)


@custom_session_required
def edit_permohonan(request, id):
    """Mengubah data permohonan tender yang sudah ada"""
    permohonan = get_object_or_404(PbjSuratPermohonan, pk=id)
    
    #PbjPpk = get_ppk_model()
    #ppk_list = PbjPpk.objects.all() if PbjPpk else []

    PbjRup= get_rup_model()
    rup_list = (
        PbjRup.objects.filter(
            Q(metode_pengadaan__icontains="Tender")
            | Q(metode_pengadaan__icontains="Seleksi")
        ).order_by("-tgl_tarik_data")
        if PbjRup
        else []
    )

    if request.method == "POST":
        try:
            permohonan.nomor_surat = request.POST.get("nomor_surat")
            permohonan.tanggal_surat = (
                request.POST.get("tanggal_surat") or None
            )
            permohonan.ppk_id = request.POST.get("id") or None
            #permohonan.perihal = request.POST.get("perihal")
            permohonan.nama_paket = request.POST.get("nama_paket")
            permohonan.pagu = request.POST.get("pagu") or 0
            permohonan.hps = request.POST.get("hps") or 0
            permohonan.uraian = request.POST.get("uraian")
            permohonan.status_alur = request.POST.get("status_alur")
          
            if (
                request.POST.get("status_alur")
                in ["Diverifikasi", "Disetujui", "Ditolak"]
                and not permohonan.tanggal_verifikasi_admin
            ):
                permohonan.tanggal_verifikasi_admin = datetime.now()

            permohonan.save()

            messages.success(
                request, "Data permohonan tender berhasil diperbarui."
            )
            return redirect("permohonan/index_permohonan")

        except Exception as e:
            messages.error(
                request, f"Terjadi kesalahan saat memperbarui data: {str(e)}"
            )
    ppk_list = PbjPpk.objects.select_related('user', 'opd').all()
    
    context = {
        "permohonan": permohonan,
        "ppk_list": ppk_list,
        "rup_list": rup_list,
    }
    return render(request, "permohonan/edit_permohonan.html", context)


@custom_session_required
def delete_permohonan(request, id):
    """Menghapus data permohonan tender"""
    permohonan = get_object_or_404(PbjSuratPermohonan, pk=id)
    try:
        permohonan.delete()
        messages.success(request, "Data permohonan tender berhasil dihapus.")
    except Exception as e:
        messages.error(
            request, f"Gagal menghapus data permohonan tender: {str(e)}"
        )

    return redirect("index_permohonan")


@custom_session_required
def detail_permohonan(request, id):
    permohonan = get_object_or_404(
        PbjSuratPermohonan.objects.select_related('ppk', 'kd_rup'), 
        pk=id
    )
    
    # ambil dokumen pendukung
    # kalau field FK nya surat_permohonan_id
    try:
        dokumen_list = PbjDokumenPendukung.objects.filter(surat_permohonan_id=id).order_by('-uploaded_at')
    except Exception:
        # fallback kalau nama field nya permohonan / pbj_surat_permohonan
        try:
            dokumen_list = PbjDokumenPendukung.objects.filter(permohonan_id=id).order_by('-uploaded_at')
        except Exception:
            dokumen_list = PbjDokumenPendukung.objects.filter(pbj_surat_permohonan_id=id).order_by('-uploaded_at')

    # pastikan status_kelengkapan ada default biar tidak None di template
    if not permohonan.status_kelengkapan:
        permohonan.status_kelengkapan = 'Baru/Diajukan'

    context = {
        'p': permohonan,
        'dokumen_list': dokumen_list,
    }
    return render(request, 'permohonan/detail_permohonan.html', context)



# ======================================================================
# 7. DOWNLOAD DOKUMEN
# ======================================================================
@custom_session_required
def download_dokumen_pendukung(request, doc_id):
    doc = get_object_or_404(PbjDokumenPendukung, id=doc_id) # Cari dokumen

    path = (doc.path_file or "").strip() # Ambil path
    if not path:
        raise Http404("Path file kosong") # Jika kosong 404

    if path.startswith('/'):
        path = path.lstrip('/')
    if path.startswith('media/'):
        path = path[6:]

    if not default_storage.exists(path): # Cek fisik
        raise Http404(f"File fisik tidak ditemukan: {path}")

    file_handle = default_storage.open(path, 'rb') # Buka file binary read

    download_name = doc.nama_file or os.path.basename(path) # Pakai nama asli biar bagus

    content_type, _ = mimetypes.guess_type(download_name) # Tebak tipe file
    if not content_type:
        content_type = 'application/octet-stream'

    response = FileResponse(file_handle, content_type=content_type) # Buat response file
    response['Content-Disposition'] = f'attachment; filename="{download_name}"' # Paksa download
    return response

# ======================================================================
# 8. PREVIEW DOKUMEN
# ======================================================================
@custom_session_required
def preview_dokumen_pendukung(request, doc_id):
    doc = get_object_or_404(PbjDokumenPendukung, id=doc_id) # Cari dokumen
    path = (doc.path_file or "").strip().lstrip('/').replace('media/', '', 1) # Normalisasi

    if not default_storage.exists(path): # Cek ada
        raise Http404("File tidak ditemukan")

    file_handle = default_storage.open(path, 'rb') # Buka file
    content_type, _ = mimetypes.guess_type(doc.nama_file or path) # Tebak tipe
    return FileResponse(file_handle, content_type=content_type or 'application/pdf') # Tampilkan inline di browser

def verifikasi_permohonan(request, id):
    p = get_object_or_404(PbjSuratPermohonan, id=id)
    p.status_kelengkapan = request.POST.get('status_kelengkapan')
    p.catatan_verifikasi = request.POST.get('catatan')
    p.status_alur = 'Diverifikasi' if p.status_kelengkapan == 'Lengkap' else 'Tidak Lengkap'
    p.save()
    messages.success(request, f'Verifikasi disimpan: {p.status_kelengkapan}')
    return redirect('detail_permohonan', id=id)

#def kirim_notifikasi_ppk(request, id):
    #p = get_object_or_404(PbjSuratPermohonan, id=id)
   # status = request.POST.get('status_kelengkapan')
   # pesan = request.POST.get('pesan')
    
   # # Simpan ke tabel notifikasi
   # Notifikasi.objects.create(
      #  permohonan=p, 
    #    penerima=p.ppk.nama,
      #  pesan=pesan,
     #   channel='email'
  #  )
    
    # Kirim email ke PPK (opsional)
  #  if p.ppk.email:
       # send_mail(
          #  subject=f'[E-Proc] Status {status} - {p.nomor_surat}',
          #  message=pesan,
           # from_email='eproc@pu.go.id',
           # recipient_list=[p.ppk.email],
          #  fail_silently=True
       # )
    
    # Jika pakai WA Gateway Fonnte / Wablas, tambahkan di sini
    
   # return JsonResponse({'status':'ok', 'message':'Terkirim', 'channel':'Email'})




@custom_session_required
def kirim_notifikasi_ppk(request, id):
    p = get_object_or_404(PbjSuratPermohonan, id=id)
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Method not allowed'}, status=405)

    status_front = (request.POST.get('status_kelengkapan') or '').strip()
    catatan = request.POST.get('catatan', '').strip()
    pesan = request.POST.get('pesan', '').strip()

    # Mapping - FIX INDENT + PAKAI Tidak Lengkap
    if status_front == 'Tidak Lengkap':
        status_db = 'Tidak Lengkap'
    elif status_front == 'Lengkap':
        status_db = 'Lengkap'
    elif status_front == 'Verifikasi':
        status_db = 'Verifikasi'
    elif status_front == 'Diajukan':
        status_db = 'Diajukan'
    elif status_front == 'Baru' or status_front == 'Baru/Diajukan':
        status_db = 'Diajukan'
    else:
        # fallback legacy Belum Lengkap -> Tidak Lengkap
        if status_front == 'Belum Lengkap':
            status_db = 'Tidak Lengkap'
        else:
            status_db = 'Diajukan'  # NULL / Baru Dikirim PPK

    # UPDATE LANGSUNG DI TABEL pbj_surat_permohonan - VARCHAR(20)
    PbjSuratPermohonan.objects.filter(id=id).update(
        status_kelengkapan=status_db,  # Tidak Lengkap = 13 huruf muat di VARCHAR(20)
        catatan_verifikasi=catatan
    )

    # TODO: kirim WA / Email ke PPK di sini pakai `pesan`
    # kirim_wa_ppk(p.ppk.no_hp, pesan)

    return JsonResponse({
        'status': 'ok',
        'id': id,
        'status_kelengkapan': status_db,
        'channel': 'DB Updated'
    })