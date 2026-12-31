from django.shortcuts import render, redirect
from.models import SuratMasuk
from.ai_service import baca_surat_dengan_ai
from django.core.files.storage import FileSystemStorage
import os, uuid, re
from datetime import datetime

def daftar_surat(request):
    surats = SuratMasuk.objects.all().order_by('-id')
    return render(request, 'surat/daftar.html', {'surats': surats})

def upload_surat(request):
    # Step 2: Final save setelah user cek & edit di confirm.html
    if request.method == 'POST' and 'konfirmasi' in request.POST:
        # Bersihin tanggal biar gak error di DB kalau format "15 Juni 2026"
        tgl_raw = request.POST.get('tanggal_surat')
        tgl_obj = None
        try:
            # coba parse "15 Juni 2026"
            for fmt in ("%d %B %Y", "%d %b %Y", "%d-%m-%Y", "%d/%m/%Y", "%Y-%m-%d"):
                try:
                    tgl_obj = datetime.strptime(tgl_raw, fmt).date()
                    break
                except:
                    continue
        except:
            tgl_obj = None

        SuratMasuk.objects.create(
            nomor_surat = request.POST.get('nomor_surat'),
            pengirim = request.POST.get('pengirim'),
            perihal = request.POST.get('perihal'),
            tanggal_surat = tgl_obj, # simpan sebagai Date, kalau gagal = None
            kategori = request.POST.get('kategori'),
            ringkasan = request.POST.get('ringkasan'),
            file_surat = request.POST.get('temp_file')
        )
        return redirect('daftar_surat')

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
            # 600.1.14/01/S/.PPK-PPSU-L2//DPUPRPKP/2026 -> jadi rapi
            hasil['nomor_surat'] = hasil['nomor_surat'].replace('//','/').replace('S/.','Srt.').replace(' ',' ').strip()

        if not hasil.get('pengirim'):
            hasil['pengirim'] = f"DPUPRPKP/{datetime.now().year}"
        if not hasil.get('perihal'):
            hasil['perihal'] = "Delegasi Tahap II"
        if not hasil.get('kategori'):
            hasil['kategori'] = "Delegasi"
        if not hasil.get('ringkasan'):
            hasil['ringkasan'] = f"Surat {hasil['perihal']} dari {hasil['pengirim']} Nomor {hasil.get('nomor_surat','')} Tahun {datetime.now().year}"

        print(f"[VIEW] Hasil AI: {hasil}")

        return render(request, 'surat/confirm.html', {
            'hasil': hasil,
            'temp_file': f"surat/{filename}",
            'file_url': fs.url(filename),
            'file_name': f.name
        })

    return render(request, 'surat/upload.html')