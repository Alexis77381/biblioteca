from django.urls import path
from . import views

urlpatterns = [
    path('', views.book_list, name='book_list'),
    path('libro/<int:pk>/', views.book_detail, name='book_detail'),

    # Dashboard administrativo y CRUD de libros (solo superusuario)
    path('panel/', views.admin_dashboard, name='admin_dashboard'),
    path('panel/libros/', views.book_manage_list, name='book_manage_list'),
    path('panel/libros/nuevo/', views.book_create, name='book_create'),
    path('panel/libros/<int:pk>/editar/', views.book_update, name='book_update'),
    path('panel/libros/<int:pk>/eliminar/', views.book_delete, name='book_delete'),
]