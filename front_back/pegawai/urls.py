from django.urls import path
from .views import index_pegawai,add_pegawai,delete_pegawai,edit_pegawai

urlpatterns = [
    #path('', index_admin, name='index_admin'),
    path('', index_pegawai, name='dashboard_redirect'),
    path('index/', index_pegawai, name='index_pegawai'),
    path('add/', add_pegawai, name='add_pegawai'),
    path('edit/<int:id>/', edit_pegawai, name='edit_pegawai'),
    path('delete/<int:id>/', delete_pegawai, name='delete_pegawai'),
    
]
