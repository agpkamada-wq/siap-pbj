from django.urls import path
from .views import (
    index_admin,
    index_opd
   
    )

urlpatterns = [
    # Mengarahkan rute utama /user/kategori/ ke index_kategori
    path('', index_admin, name='index_admin'),
    # Memperbaiki tanda kutip penutup pada name='index_kategori'
    path('index/', index_opd, name='index_opd'),
        
]
   