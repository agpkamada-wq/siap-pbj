from django.contrib import admin
from django.urls import path, include
from front_lawang.user.views import custom_lawang_view, custom_logout_view
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path("", custom_lawang_view, name="custom_lawang_view"),
    path("lawang/", custom_lawang_view, name="lawang"),
    path("logout/", custom_logout_view, name="logout"),
    path("user/", include("front_lawang.user.urls")),
    path("permission/", include("front_lawang.permission.urls")),
    path("profilusaha/", include("front_lawang.profilusaha.urls")),
    path("group/", include("front_lawang.group.urls")),

    path("opd/", include("front_back.opd.urls")),
    path("pegawai/", include("front_back.pegawai.urls")),
    path("ppk/", include("front_back.ppk.urls")),
    path("rup/", include("front_back.rup.urls")),
    path("permohonan/", include("front_back.permohonan.urls")),
    path("pokmil/", include("front_back.pokmil.urls")),

    path("file/", include("front_back.file.urls")),
    path("pdf/", include("front_back.pdf.urls")),

    path("front_ppk/", include("front_end.front_ppk.urls")),
    path("front_rup/", include("front_end.front_rup.urls")),
    path("front_permohonan/", include("front_end.front_permohonan.urls")),
    path("surat/", include("front_end.surat.urls")),
    path("front_surat/", include("front_end.front_surat.urls")),
    path("front_pokmil/", include("front_end.front_pokmil.urls")),
    #path("front_reviewppk/", include("front_end.front_reviewppk.urls")),
   
    ]

# INI KUNCI BIAR /media/ BISA DIBUKA PAS DEBUG=True
if settings.DEBUG:    
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)    
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)