from django.core.management.base import BaseCommand
from django.db import transaction

from catalogo.models import Categoria, Producto
from cuentas.models import CustomUser
from inventario.models import Proveedor, MovimientoStock
from ventas.models import Venta


class Command(BaseCommand):
    help = "Llena la base de datos con datos de ejemplo (categorias, productos, proveedores, movimientos, ventas)."

    def add_arguments(self, parser):
        parser.add_argument(
            '--reset',
            action='store_true',
            help='Borra los datos de ejemplo existentes antes de crearlos de nuevo.',
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if options['reset']:
            self.stdout.write('Borrando datos existentes de estos modulos...')
            Venta.objects.all().delete()
            MovimientoStock.objects.all().delete()
            Producto.objects.all().delete()
            Categoria.objects.all().delete()
            Proveedor.objects.all().delete()
            CustomUser.objects.filter(is_superuser=False).delete()

        # ── CATEGORIAS ──────────────────────────────────
        categorias_data = [
            ('HER01', 'Herramientas Manuales'),
            ('ELE01', 'Electricidad'),
            ('PIN01', 'Pinturas y Acabados'),
            ('FER01', 'Ferreteria General'),
            ('PLO01', 'Plomeria'),
        ]
        categorias = {}
        for codigo, nombre in categorias_data:
            categoria, _ = Categoria.objects.get_or_create(
                codigo=codigo, defaults={'nombre': nombre}
            )
            categorias[codigo] = categoria
        self.stdout.write(self.style.SUCCESS(f'{len(categorias)} categorias listas.'))

        # ── PRODUCTOS ───────────────────────────────────
        productos_data = [
            ('Martillo de una libra', 25.90, 40, 'HER01'),
            ('Destornillador plano 6"', 8.50, 60, 'HER01'),
            ('Juego de llaves mixtas', 65.00, 15, 'HER01'),
            ('Cable THW 12 AWG (metro)', 2.30, 300, 'ELE01'),
            ('Interruptor simple', 6.90, 80, 'ELE01'),
            ('Foco LED 9W', 9.90, 120, 'ELE01'),
            ('Pintura latex blanco (gal)', 55.00, 25, 'PIN01'),
            ('Brocha 3"', 7.50, 50, 'PIN01'),
            ('Clavos 2" (kg)', 6.00, 100, 'FER01'),
            ('Cinta metrica 5m', 12.90, 35, 'FER01'),
            ('Tubo PVC 1/2" (unidad)', 11.50, 70, 'PLO01'),
            ('Teflon (rollo)', 1.50, 200, 'PLO01'),
        ]
        productos = {}
        for nombre, precio, stock, cod_cat in productos_data:
            producto, _ = Producto.objects.get_or_create(
                nombre=nombre,
                defaults={
                    'precio': precio,
                    'stock': stock,
                    'categoria': categorias[cod_cat],
                }
            )
            productos[nombre] = producto
        self.stdout.write(self.style.SUCCESS(f'{len(productos)} productos listos.'))

        # ── PROVEEDORES ─────────────────────────────────
        proveedores_data = [
            ('Distribuidora Ferretera SAC', '20501234567', '014567890', 'ventas@ferretera.pe', 'Av. Argentina 1234, Lima', True),
            ('Importaciones Electricas Peru', '20605874231', '015678901', 'contacto@importelec.pe', 'Jr. Puno 456, Lima', True),
            ('Pinturas y Solventes del Sur', '20487123698', '016789012', 'info@pintusur.pe', 'Av. La Marina 789, Lima', True),
            ('Plomeria Total EIRL', '20398741256', '017890123', 'ventas@plomeriatotal.pe', 'Calle Los Olivos 321, Lima', False),
        ]
        proveedores = {}
        for nombre, ruc, tel, email, direccion, activo in proveedores_data:
            proveedor, _ = Proveedor.objects.get_or_create(
                ruc=ruc,
                defaults={
                    'nombre': nombre,
                    'telefono': tel,
                    'email': email,
                    'direccion': direccion,
                    'activo': activo,
                }
            )
            proveedores[nombre] = proveedor
        self.stdout.write(self.style.SUCCESS(f'{len(proveedores)} proveedores listos.'))

        # ── USUARIOS DE PRUEBA ──────────────────────────
        vendedor, created = CustomUser.objects.get_or_create(
            username='vendedor_demo',
            defaults={'rol': 'vendedor', 'email': 'vendedor@lupe.pe'}
        )
        if created:
            vendedor.set_password('demo1234')
            vendedor.save()

        cliente, created = CustomUser.objects.get_or_create(
            username='cliente_demo',
            defaults={'rol': 'cliente', 'email': 'cliente@lupe.pe'}
        )
        if created:
            cliente.set_password('demo1234')
            cliente.save()
        self.stdout.write(self.style.SUCCESS('Usuarios demo listos: vendedor_demo / cliente_demo (password: demo1234)'))

        # ── MOVIMIENTOS DE STOCK ────────────────────────
        movimientos_data = [
            ('Martillo de una libra', 'entrada', 20, 'Distribuidora Ferretera SAC', 'Reposicion de stock mensual'),
            ('Cable THW 12 AWG (metro)', 'entrada', 150, 'Importaciones Electricas Peru', 'Compra de lote grande'),
            ('Pintura latex blanco (gal)', 'entrada', 10, 'Pinturas y Solventes del Sur', 'Nuevo pedido temporada'),
            ('Destornillador plano 6"', 'salida', 5, None, 'Venta al por mayor - obra Los Pinos'),
            ('Foco LED 9W', 'salida', 12, None, 'Venta mostrador'),
        ]
        for nombre_prod, tipo, cantidad, nombre_prov, obs in movimientos_data:
            producto = productos[nombre_prod]
            proveedor = proveedores.get(nombre_prov) if nombre_prov else None

            ya_existe = MovimientoStock.objects.filter(
                producto=producto, tipo=tipo, cantidad=cantidad, observacion=obs
            ).exists()
            if ya_existe:
                continue

            MovimientoStock.objects.create(
                producto=producto,
                proveedor=proveedor,
                tipo=tipo,
                cantidad=cantidad,
                usuario=vendedor,
                observacion=obs,
            )
            if tipo == 'entrada':
                producto.stock += cantidad
            else:
                producto.stock -= cantidad
            producto.save()
        self.stdout.write(self.style.SUCCESS('Movimientos de stock de ejemplo registrados.'))

        # ── VENTAS ───────────────────────────────────────
        ventas_data = [
            ('Martillo de una libra', 2, 'entregada'),
            ('Foco LED 9W', 4, 'pendiente'),
            ('Cinta metrica 5m', 1, 'entregada'),
        ]
        for nombre_prod, cantidad, estado in ventas_data:
            producto = productos[nombre_prod]
            if not Venta.objects.filter(cliente=cliente, producto=producto, cantidad=cantidad).exists():
                Venta.objects.create(
                    cliente=cliente,
                    producto=producto,
                    cantidad=cantidad,
                    estado=estado,
                )
        self.stdout.write(self.style.SUCCESS('Ventas de ejemplo registradas.'))

        self.stdout.write(self.style.SUCCESS('\n✔ Datos de ejemplo cargados correctamente.'))
        self.stdout.write('Ahora puedes navegar a /catalogo/, /inventario/proveedores/, /inventario/movimientos/ y /ventas/ y ya veras datos reales.')
