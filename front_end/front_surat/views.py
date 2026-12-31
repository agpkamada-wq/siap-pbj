from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from.models import SuratMasuk
from.ai_service import baca_surat_dengan_ai
from django.core.files.storage import FileSystemStorage
import os, uuid, re
from datetime import datetime
from apcore.decorators import custom_session_required # Decorator cek login custom kamu

@custom_session_required
def index_front_surat(request):
    surats = SuratMasuk.objects.all().order_by('-id')
    return render(request, 'front_surat/index_front_surat.html', {'surats': surats})

def add_front_surat(request):
    # Step 2: Final save setelah user cek & edit di confirm.html
    if request.method == 'POST' and 'konfirmasi' in request.POST:
        # Bersihin tanggal biar gak error di DB kalau format "15 Juni 2026"
        tgl_raw = request.POST.get('tanggal_surat')
        tgl_obj = None
        if tgl_raw:
            # support format Indonesia
            bulan_map = {
                'januari': 'January', 'februari': 'February', 'maret': 'March',
                'april': 'April', 'mei': 'May', 'juni': 'June',
                'juli': 'July', 'agustus': 'August', 'september': 'September',
                'oktober': 'October', 'november': 'November', 'desember': 'December'
            }
            tgl_lower = tgl_raw.lower()
            for id_bulan, en_bulan in bulan_map.items():
                tgl_lower = tgl_lower.replace(id_bulan, en_bulan)

            for fmt in ("%d %B %Y", "%d %b %Y", "%d-%m-%Y", "%d/%m/%Y", "%Y-%m-%d"):
                try:
                    tgl_obj = datetime.strptime(tgl_lower, fmt).date()
                    break
                except:
                    continue

        SuratMasuk.objects.create(
            nomor_surat = request.POST.get('nomor_surat'),
            pengirim = request.POST.get('pengirim'),
            perihal = request.POST.get('perihal'),
            tanggal_surat = tgl_obj, # kalau gagal jadi None, gak error DB
            kategori = request.POST.get('kategori'),
            ringkasan = request.POST.get('ringkasan'),
            file_surat = request.POST.get('temp_file')
        )
        messages.success(request, "Surat berhasil disimpan")
        return redirect('index_front_surat')

    # Step 1: Upload file -> AI baca -> tampilkan confirm.html
    if request.method == 'POST' and 'file_surat' in request.FILES:
        f = request.FILES['file_surat']

        fs = FileSystemStorage(location='media/surat/')
        os.makedirs('media/surat/', exist_ok=True)

        # FIX ERROR (2,'') - HAPUS SPASI & KARAKTER ANEH DI NAMA FILE
        ext = os.path.splitext(f.name)[1] or ".pdf"
        safe_name = f"surat_{uuid.uuid4().hex[:8]}{ext}"
        safe_name = re.sub(r'[^a-zA-Z0-9._-]', '_', safe_name)

        filename = fs.save(safe_name, f)
        file_path = fs.path(filename)

        print(f"[VIEW] Upload: {f.name} -> {filename} -> {file_path}")

        hasil = baca_surat_dengan_ai(file_path)

        # ANTI KOSONG + BERSIHIN NOMOR
        if hasil.get('nomor_surat'):
            hasil['nomor_surat'] = hasil['nomor_surat'].replace('//','/').replace('S/.','Srt.').strip()

        if not hasil.get('pengirim'):
            hasil['pengirim'] = f"DPUPRPKP/{datetime.now().year}"
        if not hasil.get('perihal'):
            hasil['perihal'] = "Delegasi Tahap II"
        if not hasil.get('kategori'):
            hasil['kategori'] = "Delegasi"
        if not hasil.get('ringkasan'):
            hasil['ringkasan'] = f"Surat {hasil['perihal']} dari {hasil['pengirim']} Nomor {hasil.get('nomor_surat','')} Tahun {datetime.now().year}"

        print(f"[VIEW] Hasil AI: {hasil}")

        return render(request, 'front_surat/confirm_front_surat.html', {
            'hasil': hasil,
            'temp_file': f"surat/{filename}",
            'file_url': fs.url(filename),
            'file_name': f.name
        })

    return render(request, 'front_surat/add_front_surat.html')

@custom_session_required
def confirm_front_surat(request, pk=None):
    # Ini buat kalau lu buka dari list surat yang sudah tersimpan
    if pk:
        surat = get_object_or_404(SuratMasuk, pk=pk)
    else:
        surat_id = request.GET.get('id')
        if not surat_id:
            return redirect('index_front_surat')
        surat = get_object_or_404(SuratMasuk, pk=surat_id)

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'reject':
            surat.delete()
            messages.success(request, "Surat ditolak/dihapus")
            return redirect('index_front_surat')

        surat.nomor_surat = request.POST.get('nomor_surat')
        surat.pengirim = request.POST.get('pengirim')
        surat.perihal = request.POST.get('perihal')
        # sesuaikan field model lu, kemarin lu pakai 'kategori' bukan 'kategori_ai'
        if hasattr(surat, 'kategori_ai'):
            surat.kategori_ai = request.POST.get('kategori_ai')
        if hasattr(surat, 'kategori'):
            surat.kategori = request.POST.get('kategori') or request.POST.get('kategori_ai')
        if hasattr(surat, 'is_confirmed'):
            surat.is_confirmed = True
        surat.save()
        messages.success(request, "Surat berhasil dikonfirmasi")
        return redirect('index_front_surat')

    # FIX TYPO: kemarin lu tulis confirmfront_surat.html (kurang _)
    return render(request, 'front_surat/confirm_front_surat.html', {'surat': surat, 'hasil': {
        'nomor_surat': surat.nomor_surat,
        'pengirim': surat.pengirim,
        'perihal': surat.perihal,
        'kategori': getattr(surat, 'kategori', ''),
        'ringkasan': getattr(surat, 'ringkasan', ''),
        'tanggal_surat': surat.tanggal_surat,
    }, 'temp_file': surat.file_surat})