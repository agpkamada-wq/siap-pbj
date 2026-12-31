from django.urls import path
from .views import (
    index_profilusaha,
    add_profilusaha,
    edit_profilusaha,
    delete_profilusaha,
    )

urlpatterns = [
    # Gunakan string kosong '' agar /user/ mengarah ke fungsi index
    path('', index_profilusaha, name='dashboard_redirect'),
    path('index/', index_profilusaha, name='index_profilusaha'),
    path('add/', add_profilusaha, name='add_profilusaha'),
    path('edit/<int:profilusaha_id>/', edit_profilusaha, name='edit_profilusaha'),
    path('delete/<int:profilusaha_id>/', delete_profilusaha, name='delete_profilusaha'),
 
]