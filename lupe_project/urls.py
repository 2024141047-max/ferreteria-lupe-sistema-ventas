from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('catalogo/', include('catalogo.urls')),
    path('ventas/', include('ventas.urls')),
    path('inventario/', include('inventario.urls')),
]
