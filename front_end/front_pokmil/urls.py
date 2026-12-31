from django.urls import path
from .views import (
    index_front_pokmil,
    detail_front_pokmil,
    edit_front_pokmil,
    kirim_review,
    batal_kirim_review,
    dashboard_pokmil,
    cetak_spt,
    update_status_dokumen,
    upload_revisi_dokumen,
    simpan_review_dokumen,  # <-- TAMBAH INI
)

urlpatterns = [
    path('', index_front_pokmil, name='dashboard_redirect'),
    path('index/', index_front_pokmil, name='index_front_pokmil'),
    path('detail/<int:id>/', detail_front_pokmil, name='detail_front_pokmil'),
    path('edit/<int:id>/', edit_front_pokmil, name='edit_front_pokmil'),
    path('kirim/<int:id>/', kirim_review, name='kirim_review'),
    path('batal-kirim/<int:id>/', batal_kirim_review, name='batal_kirim_review'),
    path('dashboard_pokmil', dashboard_pokmil, name='dashboard_pokmil'),
    path('<int:id>/spt/', cetak_spt, name='cetak_spt'),
    path('dokumen/<int:dokumen_id>/update-status/', update_status_dokumen, name='update_status_dokumen'),
    path('dokumen/<int:dokumen_id>/upload-revisi/', upload_revisi_dokumen, name='upload_revisi_dokumen'),

    # FIX ERROR NoReverseMatch - TAMBAH INI
    path('review/simpan/<int:surat_id>/', simpan_review_dokumen, name='simpan_review_dokumen'),
]