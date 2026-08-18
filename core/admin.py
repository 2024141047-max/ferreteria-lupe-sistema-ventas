from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import (
    Categoria,
    CustomUser,
    DetalleOrdenCompra,
    DetallePedido,
    DetalleVenta,
    MovimientoInventario,
    OrdenCompra,
    Pedido,
    Producto,
    Proveedor,
    Venta,
)


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ('Ferretería Lupe', {'fields': ('rol', 'telefono')}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Ferretería Lupe', {'fields': ('rol', 'telefono', 'email')}),
    )
    list_display = ('username', 'email', 'rol', 'is_active', 'is_staff')
    list_filter = ('rol', 'is_active', 'is_staff')


@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'descripcion')
    search_fields = ('nombre',)


@admin.register(Producto)
class ProductoAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'categoria', 'precio', 'stock', 'activo')
    list_filter = ('categoria', 'activo')
    search_fields = ('nombre',)


class DetallePedidoInline(admin.TabularInline):
    model = DetallePedido
    extra = 0


@admin.register(Pedido)
class PedidoAdmin(admin.ModelAdmin):
    list_display = ('id', 'cliente', 'fecha', 'estado', 'atendido_por')
    list_filter = ('estado',)
    inlines = [DetallePedidoInline]


class DetalleVentaInline(admin.TabularInline):
    model = DetalleVenta
    extra = 0
    readonly_fields = ('producto', 'cantidad', 'precio_unitario')


@admin.register(Venta)
class VentaAdmin(admin.ModelAdmin):
    list_display = ('id', 'fecha', 'cliente', 'vendedor', 'metodo_pago', 'total', 'pedido')
    list_filter = ('metodo_pago', 'fecha')
    search_fields = ('cliente__username', 'vendedor__username')
    inlines = [DetalleVentaInline]


@admin.register(Proveedor)
class ProveedorAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'ruc', 'contacto', 'telefono', 'activo')
    list_filter = ('activo',)
    search_fields = ('nombre', 'ruc')


class DetalleOrdenCompraInline(admin.TabularInline):
    model = DetalleOrdenCompra
    extra = 0


@admin.register(OrdenCompra)
class OrdenCompraAdmin(admin.ModelAdmin):
    list_display = ('id', 'proveedor', 'fecha', 'estado', 'creado_por')
    list_filter = ('estado',)
    inlines = [DetalleOrdenCompraInline]


@admin.register(MovimientoInventario)
class MovimientoInventarioAdmin(admin.ModelAdmin):
    list_display = ('producto', 'tipo', 'cantidad', 'stock_resultante', 'usuario', 'fecha')
    list_filter = ('tipo',)
    search_fields = ('producto__nombre',)
