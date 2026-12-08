from django.urls import path
from . import views

app_name = 'cart'

urlpatterns = [
    path('', views.cart_detail, name='cart_detail'),
    path('agregar/<int:book_id>/', views.cart_add, name='cart_add'),
    path('actualizar/<int:item_id>/', views.cart_update_quantity, name='cart_update_quantity'),
    path('eliminar/<int:item_id>/', views.cart_remove, name='cart_remove'),
    path('confirmar/', views.cart_checkout, name='cart_checkout'),
]