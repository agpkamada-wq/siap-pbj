from django.urls import path
from .views import index_ppk,add_ppk,delete_ppk,edit_ppk

urlpatterns = [
    #path('', index_admin, name='index_admin'),
    path('', index_ppk, name='dashboard_redirect'),
    path('index/', index_ppk, name='index_ppk'),
    path('add/', add_ppk, name='add_ppk'),
    path('edit/<int:id>/', edit_ppk, name='edit_ppk'),
    path('delete/<int:id>/', delete_ppk, name='delete_ppk'),
    
]
