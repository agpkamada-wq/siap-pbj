from django.urls import path
from . import views

urlpatterns = [
    path('', views.daftar_surat, name='daftar_surat'),
    path('upload/', views.upload_surat, name='upload_surat'),
    path('daftar_surat/', views.daftar_surat, name='daftar_surat'),
]