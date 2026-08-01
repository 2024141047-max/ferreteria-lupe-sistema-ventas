from django.urls import path
from . import views

urlpatterns = [
    # Proveedores
    path('proveedores/',
         views.proveedor_list,
         name='proveedor_list'),

    path('proveedores/nuevo/',
         views.proveedor_create,
         name='proveedor_create'),

    path('proveedores/<int:pk>/editar/',
         views.proveedor_edit,
         name='proveedor_edit'),

    path('proveedores/<int:pk>/eliminar/',
         views.proveedor_delete,
         name='proveedor_delete'),

    # Movimientos de stock
    path('movimientos/',
         views.movimiento_list,
         name='movimiento_list'),

    path('movimientos/nuevo/',
         views.movimiento_create,
         name='movimiento_create'),

    path('movimientos/<int:pk>/eliminar/',
         views.movimiento_delete,
         name='movimiento_delete'),
]
