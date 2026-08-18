from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from .models import Categoria, CustomUser, DetalleVenta, Pedido, Producto, Proveedor, Venta


class CustomUserTest(TestCase):
    def test_custom_user_tiene_rol_y_password_hasheada(self):
        user = CustomUser.objects.create_user(
            username='cliente_test',
            password='ClaveSegura123!',
            rol=CustomUser.ROL_CLIENTE,
        )
        self.assertEqual(user.rol, CustomUser.ROL_CLIENTE)
        self.assertTrue(user.check_password('ClaveSegura123!'))
        self.assertNotEqual(user.password, 'ClaveSegura123!')


class ControlAccesoTest(TestCase):
    def setUp(self):
        self.cliente = CustomUser.objects.create_user(
            username='cliente', password='ClaveSegura123!', rol=CustomUser.ROL_CLIENTE
        )
        self.vendedor = CustomUser.objects.create_user(
            username='vendedor', password='ClaveSegura123!', rol=CustomUser.ROL_VENDEDOR
        )

    def test_catalogo_requiere_login(self):
        response = self.client.get(reverse('catalogo'))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('login'), response.url)

    def test_cliente_no_entra_al_pos(self):
        self.client.login(username='cliente', password='ClaveSegura123!')
        response = self.client.get(reverse('punto_venta'))
        self.assertRedirects(response, reverse('catalogo'))


class InactivacionTest(TestCase):
    def setUp(self):
        self.vendedor = CustomUser.objects.create_user(
            username='vendedor2', password='ClaveSegura123!', rol=CustomUser.ROL_VENDEDOR
        )
        self.admin = CustomUser.objects.create_user(
            username='admin2', password='ClaveSegura123!', rol=CustomUser.ROL_ADMIN
        )
        self.categoria = Categoria.objects.create(nombre='Prueba')
        self.producto = Producto.objects.create(
            categoria=self.categoria, nombre='Martillo test', precio=Decimal('10.00'), stock=5
        )
        self.proveedor = Proveedor.objects.create(nombre='Proveedor test')

    def test_producto_se_inactiva_sin_borrarse(self):
        self.client.login(username='vendedor2', password='ClaveSegura123!')
        self.client.post(reverse('cambiar_estado_producto', args=[self.producto.id]))
        self.producto.refresh_from_db()
        self.assertFalse(self.producto.activo)
        self.assertTrue(Producto.objects.filter(pk=self.producto.pk).exists())

    def test_proveedor_se_inactiva_sin_borrarse(self):
        self.client.login(username='admin2', password='ClaveSegura123!')
        self.client.post(reverse('cambiar_estado_proveedor', args=[self.proveedor.id]))
        self.proveedor.refresh_from_db()
        self.assertFalse(self.proveedor.activo)
        self.assertTrue(Proveedor.objects.filter(pk=self.proveedor.pk).exists())


class ModeloVentaTest(TestCase):
    def setUp(self):
        self.vendedor = CustomUser.objects.create_user(
            username='vendedor_test', password='ClaveSegura123!', rol=CustomUser.ROL_VENDEDOR
        )
        self.cliente = CustomUser.objects.create_user(
            username='cliente_test2', password='ClaveSegura123!', rol=CustomUser.ROL_CLIENTE
        )
        categoria = Categoria.objects.create(nombre='Prueba venta')
        self.producto = Producto.objects.create(
            categoria=categoria, nombre='Martillo venta', precio=Decimal('10.00'), stock=5
        )

    def test_pedido_solo_puede_tener_una_venta(self):
        pedido = Pedido.objects.create(cliente=self.cliente)
        Venta.objects.create(pedido=pedido, cliente=self.cliente, vendedor=self.vendedor, total=Decimal('10.00'))
        with self.assertRaises(Exception):
            Venta.objects.create(pedido=pedido, cliente=self.cliente, vendedor=self.vendedor, total=Decimal('10.00'))

    def test_subtotal_detalle_venta(self):
        venta = Venta.objects.create(cliente=self.cliente, vendedor=self.vendedor, total=Decimal('20.00'))
        detalle = DetalleVenta.objects.create(
            venta=venta, producto=self.producto, cantidad=2, precio_unitario=Decimal('10.00')
        )
        self.assertEqual(detalle.subtotal, Decimal('20.00'))
