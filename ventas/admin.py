from django.contrib import admin
from .models import Venta


@admin.register(Venta)
class VentaAdmin(admin.ModelAdmin):
    list_display = ['cliente', 'producto', 'cantidad', 'fecha_venta', 'estado']
    list_filter = ['estado', 'producto__categoria']
    search_fields = ['cliente__username', 'producto__nombre']
