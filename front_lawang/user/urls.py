from django.urls import path
from . import views
#from .views import index_user, add_user, edit_user, delete_user,custom_logout_view

# Gunakan titik dua (..) untuk naik satu tingkat ke folder 'lawang', lalu masuk ke folder 'permission'
#from ..permission.view import index_permission
    
urlpatterns = [
    # Gunakan string kosong '' agar /user/ mengarah ke fungsi index
    #path('', index_user, name='dashboard_redirect'),
    #path('index/', index_user, name='index_user'),
    #path('add/', add_user, name='add_user'),
    #path('edit/<int:user_id>/', edit_user, name='edit_user'),
    #path('delete/<int:user_id>/', delete_user, name='delete_user'),
    #path('logout/', custom_logout_view, name='logout'),

    #path('user/', views.index_user, name='index_user'),
    path('index/', views.index_user, name='index_user'),
    path('add/', views.add_user, name='add_user'),
    path('edit/<int:user_id>/', views.edit_user, name='edit_user'),
    path('delete/<int:user_id>/', views.delete_user, name='delete_user'),
    path('logout/', views.custom_logout_view, name='logout'),
    #path('admin-pokja/', views.index_admin, name='index_admin'),
  
]