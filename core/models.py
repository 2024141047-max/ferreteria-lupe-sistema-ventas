from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models import Sum, F


class CustomUser(AbstractUser):
    """Usuario del sistema con rol obligatorio, según las restricciones del Sprint 3."""

    ROL_ADMIN = 'ADMIN'
    ROL_VENDEDOR = 'VENDEDOR'
    ROL_CLIENTE = 'CLIENTE'
    ROL_CHOICES = [
        (ROL_ADMIN, 'Administrador'),
        (ROL_VENDEDOR, 'Vendedor'),
        (ROL_CLIENTE, 'Cliente'),
    ]

    rol = models.CharField(max_length=10, choices=ROL_CHOICES, default=ROL_CLIENTE)
    telefono = models.CharField(max_length=20, blank=True)

    def __str__(self):
        return f'{self.username} ({self.get_rol_display()})'

    @property
    def es_admin(self):
        return self.is_superuser or self.rol == self.ROL_ADMIN

    @property
    def es_vendedor(self):
        return self.es_admin or self.rol == self.ROL_VENDEDOR


class Categoria(models.Model):
    nombre = models.CharField(max_length=80, unique=True)
    descripcion = models.CharField(max_length=255, blank=True)

    class Meta:
        verbose_name_plural = 'Categorías'
        ordering = ['nombre']

    def __str__(self):
        return self.nombre


class Producto(models.Model):
    categoria = models.ForeignKey(Categoria, on_delete=models.SET_NULL, null=True, related_name='productos')
    nombre = models.CharField(max_length=120)
    descripcion = models.TextField(blank=True)
    precio = models.DecimalField(max_digits=10, decimal_places=2)
    stock = models.PositiveIntegerField(default=0)
    imagen = models.ImageField(upload_to='productos/', blank=True, null=True)
    activo = models.BooleanField(default=True)
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['nombre']

    def __str__(self):
        return self.nombre

    @property
    def disponible(self):
        return self.activo and self.stock > 0


class Pedido(models.Model):
    ESTADO_PENDIENTE = 'PENDIENTE'
    ESTADO_PROCESO = 'EN_PROCESO'
    ESTADO_COMPLETADO = 'COMPLETADO'
    ESTADO_CANCELADO = 'CANCELADO'
    ESTADOS = [
        (ESTADO_PENDIENTE, 'Pendiente'),
        (ESTADO_PROCESO, 'En proceso'),
        (ESTADO_COMPLETADO, 'Completado'),
        (ESTADO_CANCELADO, 'Cancelado'),
    ]

    cliente = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='pedidos')
    fecha = models.DateTimeField(auto_now_add=True)
    estado = models.CharField(max_length=12, choices=ESTADOS, default=ESTADO_PENDIENTE)
    atendido_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='pedidos_atendidos',
    )

    class Meta:
        ordering = ['-fecha']

    def __str__(self):
        return f'Pedido #{self.id} - {self.cliente.username}'

    @property
    def total(self):
        agregado = self.detalles.aggregate(t=Sum(F('cantidad') * F('precio_unitario')))
        return agregado['t'] or 0


class DetallePedido(models.Model):
    pedido = models.ForeignKey(Pedido, on_delete=models.CASCADE, related_name='detalles')
    producto = models.ForeignKey(Producto, on_delete=models.PROTECT)
    cantidad = models.PositiveIntegerField(default=1)
    precio_unitario = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f'{self.cantidad} x {self.producto.nombre}'

    @property
    def subtotal(self):
        return self.cantidad * self.precio_unitario


class Proveedor(models.Model):
    nombre = models.CharField(max_length=150)
    ruc = models.CharField('RUC', max_length=20, blank=True)
    contacto = models.CharField('Persona de contacto', max_length=120, blank=True)
    telefono = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    direccion = models.CharField(max_length=255, blank=True)
    activo = models.BooleanField(default=True)
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['nombre']

    def __str__(self):
        return self.nombre


class OrdenCompra(models.Model):
    ESTADO_PENDIENTE = 'PENDIENTE'
    ESTADO_RECIBIDA = 'RECIBIDA'
    ESTADO_CANCELADA = 'CANCELADA'
    ESTADOS = [
        (ESTADO_PENDIENTE, 'Pendiente'),
        (ESTADO_RECIBIDA, 'Recibida'),
        (ESTADO_CANCELADA, 'Cancelada'),
    ]

    proveedor = models.ForeignKey(Proveedor, on_delete=models.PROTECT, related_name='ordenes_compra')
    fecha = models.DateTimeField(auto_now_add=True)
    fecha_recepcion = models.DateTimeField(null=True, blank=True)
    estado = models.CharField(max_length=10, choices=ESTADOS, default=ESTADO_PENDIENTE)
    notas = models.CharField(max_length=255, blank=True)
    creado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='ordenes_compra_creadas',
    )

    class Meta:
        ordering = ['-fecha']
        verbose_name = 'Orden de compra'
        verbose_name_plural = 'Órdenes de compra'

    def __str__(self):
        return f'OC #{self.id} - {self.proveedor.nombre}'

    @property
    def total(self):
        agregado = self.detalles.aggregate(t=Sum(F('cantidad') * F('precio_unitario')))
        return agregado['t'] or 0


class DetalleOrdenCompra(models.Model):
    orden = models.ForeignKey(OrdenCompra, on_delete=models.CASCADE, related_name='detalles')
    producto = models.ForeignKey(Producto, on_delete=models.PROTECT)
    cantidad = models.PositiveIntegerField(default=1)
    precio_unitario = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f'{self.cantidad} x {self.producto.nombre}'

    @property
    def subtotal(self):
        return self.cantidad * self.precio_unitario


class MovimientoInventario(models.Model):
    TIPO_ENTRADA = 'ENTRADA'
    TIPO_SALIDA = 'SALIDA'
    TIPO_AJUSTE = 'AJUSTE'
    TIPOS = [
        (TIPO_ENTRADA, 'Entrada'),
        (TIPO_SALIDA, 'Salida'),
        (TIPO_AJUSTE, 'Ajuste'),
    ]

    producto = models.ForeignKey(Producto, on_delete=models.PROTECT, related_name='movimientos')
    tipo = models.CharField(max_length=10, choices=TIPOS)
    cantidad = models.IntegerField(help_text='Positivo para entradas/ajustes que suman, negativo para ajustes que restan.')
    motivo = models.CharField(max_length=255, blank=True)
    stock_resultante = models.PositiveIntegerField()
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='movimientos_registrados',
    )
    orden_compra = models.ForeignKey(
        OrdenCompra,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='movimientos',
    )
    fecha = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-fecha']
        verbose_name = 'Movimiento de inventario'
        verbose_name_plural = 'Movimientos de inventario'

    def __str__(self):
        return f'{self.get_tipo_display()} de {self.cantidad} - {self.producto.nombre}'


class Venta(models.Model):
    METODO_EFECTIVO = 'EFECTIVO'
    METODO_TARJETA = 'TARJETA'
    METODO_YAPE = 'YAPE'
    METODO_PLIN = 'PLIN'
    METODO_TRANSFERENCIA = 'TRANSFERENCIA'
    METODOS_PAGO = [
        (METODO_EFECTIVO, 'Efectivo'),
        (METODO_TARJETA, 'Tarjeta'),
        (METODO_YAPE, 'Yape'),
        (METODO_PLIN, 'Plin'),
        (METODO_TRANSFERENCIA, 'Transferencia'),
    ]

    # OneToOneField: un pedido puede convertirse como máximo en una venta.
    pedido = models.OneToOneField(
        Pedido,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='venta',
    )
    cliente = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='ventas_como_cliente',
    )
    vendedor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='ventas_realizadas',
    )
    fecha = models.DateTimeField(auto_now_add=True)
    metodo_pago = models.CharField(max_length=15, choices=METODOS_PAGO, default=METODO_EFECTIVO)
    total = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    monto_pagado = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    vuelto = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    notas = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ['-fecha']

    def __str__(self):
        return f'Venta #{self.id} - S/ {self.total}'

    @property
    def cliente_nombre(self):
        return (self.cliente.get_full_name() or self.cliente.username) if self.cliente else 'Cliente general'


class DetalleVenta(models.Model):
    venta = models.ForeignKey(Venta, on_delete=models.CASCADE, related_name='detalles')
    producto = models.ForeignKey(Producto, on_delete=models.PROTECT, related_name='detalles_venta')
    cantidad = models.PositiveIntegerField(default=1)
    precio_unitario = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f'{self.cantidad} x {self.producto.nombre}'

    @property
    def subtotal(self):
        return self.cantidad * self.precio_unitario
