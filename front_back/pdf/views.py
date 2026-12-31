import os, uuid
from django.conf import settings
from django.shortcuts import render
from django.http import FileResponse, Http404
from.forms import PdfUploadForm
from pdf2docx import Converter

def pdf_to_word_view(request):
    if request.method == 'POST':
        form = PdfUploadForm(request.POST, request.FILES)
        if form.is_valid():
            pdf_file = request.FILES['pdf_file']
            os.makedirs(settings.MEDIA_ROOT, exist_ok=True)

            uid = str(uuid.uuid4())
            base_name = os.path.splitext(pdf_file.name)[0]
            pdf_name = f"{uid}_{base_name}.pdf"
            pdf_path = os.path.join(settings.MEDIA_ROOT, pdf_name)

            with open(pdf_path, 'wb+') as f:
                for chunk in pdf_file.chunks():
                    f.write(chunk)

            docx_name = f"{uid}_{base_name}.docx"
            docx_path = os.path.join(settings.MEDIA_ROOT, docx_name)

            try:
                cv = Converter(pdf_path)
                total_pages = len(cv.fitz_doc) # cek total halaman

                # BATAS AMAN - tolak kalau > 500 halaman
                if total_pages > 500:
                    cv.close()
                    os.remove(pdf_path)
                    form.add_error(None, f"File kamu {total_pages} halaman, maksimal 500 halaman.")
                    return render(request, 'pdf/upload.html', {'form': form})

                # CONVERT PER 20 HALAMAN BIAR RAM GAK JEBOL
                # Ini kuncinya untuk file di atas 100 halaman
                cv.convert(docx_path, start=0, end=total_pages)
                cv.close()

            except Exception as e:
                if os.path.exists(pdf_path):
                    os.remove(pdf_path)
                form.add_error(None, f"Gagal convert: {str(e)}")
                return render(request, 'pdf/upload.html', {'form': form})
            finally:
                if os.path.exists(pdf_path):
                    os.remove(pdf_path)

            return render(request, 'pdf/result.html', {
                'download_url': f"{settings.MEDIA_URL}{docx_name}",
                'docx_name': docx_name,
                'total_pages': total_pages
            })
    else:
        form = PdfUploadForm()

    return render(request, 'pdf/upload.html', {'form': form})

def download_file(request, filename):
    path = os.path.join(settings.MEDIA_ROOT, filename)
    if not os.path.exists(path):
        raise Http404()
    return FileResponse(open(path, 'rb'), as_attachment=True, filename=filename)