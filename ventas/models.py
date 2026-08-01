from django.db import models
from django.conf import settings
from catalogo.models import Producto


class Venta(models.Model):
    """Vincula un cliente con un producto comprado."""

    ESTADO_CHOICES = [
        ('pendiente', 'Pendiente'),
        ('entregada', 'Entregada'),
        ('cancelada', 'Cancelada'),
    ]

    cliente = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='ventas'
    )
    producto = models.ForeignKey(
        Producto,
        on_delete=models.CASCADE,
        related_name='ventas'
    )
    cantidad = models.PositiveIntegerField(default=1)
    fecha_venta = models.DateField(auto_now_add=True)
    estado = models.CharField(
        max_length=10,
        choices=ESTADO_CHOICES,
        default='pendiente'
    )

    def __str__(self):
        return f"{self.cliente.username} - {self.producto.nombre}"

    @property
    def total(self):
        return self.cantidad * self.producto.precio

    class Meta:
        verbose_name_plural = 'Ventas'
