from django.urls import path
from .views import (
    index_permission,
    add_permission,
    edit_permission,
    delete_permission,
    )

urlpatterns = [
    # Gunakan string kosong '' agar /user/ mengarah ke fungsi index
    path('', index_permission, name='dashboard_redirect'),
    path('index/', index_permission, name='index_permission'),
    path('add/', add_permission, name='add_permission'),
    path('edit/<int:permission_id>/', edit_permission, name='edit_permission'),
    path('delete/<int:permission_id>/', delete_permission, name='delete_permission'),
   

 
]