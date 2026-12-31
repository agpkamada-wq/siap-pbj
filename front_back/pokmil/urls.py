from django.urls import path
from .views import (
    index_pokmil,
    add_pokmil,
    edit_pokmil,
    delete_pokmil,
    detail_pokmil,
    kirim_review,
    batal_kirim_review,
    dashboard_pokmil,
    cetak_spt
    )

urlpatterns = [
    # Gunakan string kosong '' agar /user/ mengarah ke fungsi index
    path('', index_pokmil, name='dashboard_redirect'),
    path('index/', index_pokmil, name='index_pokmil'),
    path('add/', add_pokmil, name='add_pokmil'),
    path('edit/<int:id>/', edit_pokmil, name='edit_pokmil'),
    path('delete/<int:id>/', delete_pokmil, name='delete_pokmil'),
    path('detail/<int:id>/', detail_pokmil, name='detail_pokmil'),
    path('kirim/<int:id>/', kirim_review, name='kirim_review'),
    path('batal-kirim/<int:id>/', batal_kirim_review, name='batal_kirim_review'),
    path('dashboard_pokmil', dashboard_pokmil, name='dashboard_pokmil'),
    path('<int:id>/spt/', cetak_spt, name='cetak_spt'),
 
]