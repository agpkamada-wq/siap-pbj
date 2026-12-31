from django.urls import path
from. import views

urlpatterns = [
    path('', views.index_front_surat, name='dashboard_redirect'),
    path('index/', views.index_front_surat, name='index_front_surat'),
    path('add/', views.add_front_surat, name='add_front_surat'),
    path('confirm_front_surat/<int:pk>/', views.confirm_front_surat, name='confirm_front_surat'),
    #path('confirm_front_surat/', views.confirm_front_surat, name='confirm_front_surat_no_pk'),
]