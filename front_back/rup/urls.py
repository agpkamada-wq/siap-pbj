from django.urls import path
#from .views import index_rup,add_rup,delete_rup,edit_rup
from .views import index_rup,add_sinkronisasi_api

urlpatterns = [
    #path('', index_admin, name='index_admin'),
    path('', index_rup, name='dashboard_redirect'),
    path('index/', index_rup, name='index_rup'),
    path('add_sinkronisasi_api,/', add_sinkronisasi_api, name='add_sinkronisasi_api'),
    #path('add/', add_rup, name='add_rup'),
    #path('edit/<int:id>/', edit_rup, name='edit_rup'),
    #path('delete/<int:id>/', delete_rup, name='delete_rup'),
    
]
