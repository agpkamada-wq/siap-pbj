from django.urls import path
from . import views

app_name = 'pdf'  # biar rapi

urlpatterns = [
    path('', views.pdf_to_word_view, name='pdf_to_word_view'),
    path('download/<str:filename>/', views.download_file, name='pdf_download'),
]