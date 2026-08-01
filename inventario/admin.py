from django.contrib import admin
from .models import Proveedor, MovimientoStock


@admin.register(Proveedor)
class ProveedorAdmin(admin.ModelAdmin):
    list_display = ['nombre', 'ruc', 'telefono', 'email', 'activo']
    list_filter = ['activo']
    search_fields = ['nombre', 'ruc']


@admin.register(MovimientoStock)
class MovimientoStockAdmin(admin.ModelAdmin):
    list_display = ['fecha', 'producto', 'tipo', 'cantidad', 'proveedor', 'usuario']
    list_filter = ['tipo', 'fecha']
    search_fields = ['producto__nombre']
