from django.urls import path
from . import views

urlpatterns = [
    path('categorias/',
         views.categoria_list,
         name='categoria_list'),

    path('categorias/nueva/',
         views.categoria_create,
         name='categoria_create'),

    path('categorias/<int:pk>/editar/',
         views.categoria_edit,
         name='categoria_edit'),

    path('categorias/<int:pk>/eliminar/',
         views.categoria_delete,
         name='categoria_delete'),
]
