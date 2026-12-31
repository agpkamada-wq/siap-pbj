from django.urls import path
from .views import (
    index_dashboard_ppk,
    edit_dashboard_ppk,
   
    )


urlpatterns = [
    # Gunakan string kosong '' agar /user/ mengarah ke fungsi index
    path('', index_dashboard_ppk, name='dashboard_redirect'),
    path('index_dashboard_ppk', index_dashboard_ppk, name='index_dashboard_ppk'),
    #path('index/', index_dashboard_ppk, name='index_dashboard_ppk'),
    path('edit_dashboard_ppk/<int:id>/', edit_dashboard_ppk, name='edit_dashboard_ppk'),
    
 ]

