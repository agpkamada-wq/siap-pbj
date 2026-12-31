# nama_app/forms.py
from django import forms
from .models import Surat

class SuratUploadForm(forms.ModelForm):
    class Meta:
        model = Surat
        fields = ['kode_rup', 'kode_unik', 'tgl_file', 'file_surat']
        widgets = {
            'kode_rup': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Masukkan Kode RUP'}),
            #'kode_unik': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Masukkan Kode Unik'}),
            'tgl_file': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'file_surat': forms.FileInput(attrs={'class': 'form-control'}),
        }