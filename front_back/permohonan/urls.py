from django.urls import path
from .views import (
    index_permohonan,
    add_permohonan,
    edit_permohonan,
    delete_permohonan,
    detail_permohonan,
    download_dokumen_pendukung,
    preview_dokumen_pendukung,
    kirim_notifikasi_ppk,
    verifikasi_permohonan
    )

urlpatterns = [
    # Gunakan string kosong '' agar /user/ mengarah ke fungsi index
    path('', index_permohonan, name='dashboard_redirect'),
    path('index/', index_permohonan, name='index_permohonan'),
    path('add/', add_permohonan, name='add_permohonan'),
    path('edit/<int:id>/', edit_permohonan, name='edit_permohonan'),
    path('delete/<int:id>/', delete_permohonan, name='delete_permohonan'),
    path('detail/<int:id>/', detail_permohonan, name='detail_permohonan'),
    path('download/<int:doc_id>/', download_dokumen_pendukung, name='download_dokumen_pendukung'),
    path('preview/<int:doc_id>/',  preview_dokumen_pendukung, name='preview_dokumen_pendukung'),
    path('verifikasi_permohonan/<int:id>/verifikasi/', verifikasi_permohonan, name='verifikasi_permohonan'),
    path('kirim_notifikasi_ppk/<int:id>/notifikasi-ppk/', kirim_notifikasi_ppk, name='kirim_notifikasi_ppk'),
 
]