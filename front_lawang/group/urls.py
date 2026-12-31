from django.urls import path
from .views import (
    index_group,
    add_group,
    edit_group,
    delete_group,
    )

urlpatterns = [
    # Gunakan string kosong '' agar /user/ mengarah ke fungsi index
    path('', index_group, name='dashboard_redirect'),
    path('index/', index_group, name='index_group'),
    path('add/', add_group, name='add_group'),
    path('edit/<int:group_id>/', edit_group, name='edit_group'),
    path('delete/<int:group_id>/', delete_group, name='delete_group'),
]