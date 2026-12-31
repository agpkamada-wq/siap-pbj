from django.urls import path
from .views import upload_surat  # Pastikan mengimpor view yang tepat

urlpatterns = [
    # URL untuk mengakses form upload surat (misal: /satker/upload/)
    path('upload/', upload_surat, name='upload_surat'),
]