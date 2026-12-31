from django.urls import path
from .views import (
    index_front_permohonan,
    add_front_permohonan,
    edit_front_permohonan,
    delete_front_permohonan,
    detail_front_permohonan,
    delete_front_dokumen_pendukung,
    download_front_dokumen_pendukung,
    preview_front_dokumen_pendukung,
    kirim_front_permohonan,
    upload_revisi_dokumen
    )

urlpatterns = [
    # Gunakan string kosong '' agar /user/ mengarah ke fungsi index
    path('', index_front_permohonan, name='dashboard_redirect'),
    path('index/', index_front_permohonan, name='index_front_permohonan'),
    path('add/', add_front_permohonan, name='add_front_permohonan'),
    path('edit/<int:id>/', edit_front_permohonan, name='edit_front_permohonan'),
    path('delete/<int:id>/', delete_front_permohonan, name='delete_front_permohonan'),
    path('detail/<int:id>/', detail_front_permohonan, name='detail_front_permohonan'),
    path('delete_front_dokumen_pendukung/<int:doc_id>/', delete_front_dokumen_pendukung, name='delete_front_dokumen_pendukung'),
    path('download/<int:doc_id>/', download_front_dokumen_pendukung, name='download_front_dokumen_pendukung'),
    path('preview/<int:doc_id>/',  preview_front_dokumen_pendukung, name='preview_front_dokumen_pendukung'),
    path('permohonan/kirim/<int:id>/', kirim_front_permohonan, name='kirim_front_permohonan'),
    path(' upload_revisi_dokumen/<int:id>/',  upload_revisi_dokumen, name=' upload_revisi_dokumen'),
   
 
]