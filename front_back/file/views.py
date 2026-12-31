# nama_app/views.py
from django.shortcuts import render, redirect
from .forms import SuratUploadForm

def upload_surat(request):
    if request.method == 'POST':
        form = SuratUploadForm(request.POST, request.FILES)
        if form.is_valid():
            form.save() # Otomatis merubah nama, menyusun folder, & kompresi file!
            return redirect('form_input') # Sesuaikan dengan nama url list/index Anda
    else:
        form = SuratUploadForm()
    
    context = {'form': form}
    return render(request, 'file/form_input.html', context)