from django.core.management.base import BaseCommand

from core.models import Categoria, CustomUser, Producto, Proveedor


class Command(BaseCommand):
    help = 'Carga usuarios, categorías, productos y proveedores de prueba para Ferretería Lupe'

    def _usuario(self, username, password, rol, email='', superuser=False):
        usuario = CustomUser.objects.filter(username=username).first()
        if not usuario:
            # Restricción obligatoria: siempre create_user()/create_superuser(), nunca objects.create().
            if superuser:
                usuario = CustomUser.objects.create_superuser(
                    username=username,
                    password=password,
                    email=email,
                    rol=CustomUser.ROL_ADMIN,
                )
            else:
                usuario = CustomUser.objects.create_user(
                    username=username,
                    password=password,
                    email=email,
                    rol=rol,
                )
        else:
            usuario.rol = CustomUser.ROL_ADMIN if superuser else rol
            usuario.email = email or usuario.email
            usuario.is_active = True
            if superuser:
                usuario.is_staff = True
                usuario.is_superuser = True
            usuario.save()
        return usuario

    def handle(self, *args, **options):
        self._usuario('admin', 'admin1234', CustomUser.ROL_ADMIN, 'admin@ferreterialupe.com', superuser=True)
        self._usuario('vendedor1', 'vendedor1234', CustomUser.ROL_VENDEDOR, 'vendedor@ferreterialupe.com')
        self._usuario('cliente1', 'cliente1234', CustomUser.ROL_CLIENTE, 'cliente@ferreterialupe.com')

        herramientas, _ = Categoria.objects.get_or_create(nombre='Herramientas manuales', defaults={'descripcion': 'Martillos, destornilladores, llaves, etc.'})
        electricidad, _ = Categoria.objects.get_or_create(nombre='Electricidad', defaults={'descripcion': 'Cables, focos, interruptores, tomacorrientes'})
        pintura, _ = Categoria.objects.get_or_create(nombre='Pinturas y acabados', defaults={'descripcion': 'Pinturas, brochas, thinner'})
        construccion, _ = Categoria.objects.get_or_create(nombre='Materiales de construcción', defaults={'descripcion': 'Cemento, clavos, tornillos, tuberías'})

        productos = [
            (herramientas, 'Martillo de uña 16 oz', 28.00, 30, 'productos/martillo-una-16oz.png'),
            (herramientas, 'Juego de destornilladores (6 pzas)', 22.50, 25, 'productos/juego-destornilladores.png'),
            (herramientas, 'Llave stilson 12"', 45.00, 12, 'productos/llave-stilson-12.png'),
            (herramientas, 'Wincha 5m', 15.00, 40, 'productos/wincha-5m.png'),
            (electricidad, 'Cable eléctrico THW 12 AWG (metro)', 2.50, 300, 'productos/cable-thw-12awg.png'),
            (electricidad, 'Foco LED 9W', 8.00, 100, 'productos/foco-led-9w.png'),
            (electricidad, 'Interruptor simple', 6.50, 60, 'productos/interruptor-simple.png'),
            (electricidad, 'Tomacorriente doble', 9.00, 50, 'productos/tomacorriente-doble.png'),
            (pintura, 'Pintura látex blanco (galón)', 55.00, 20, 'productos/pintura-latex-blanco.png'),
            (pintura, 'Brocha 3 pulgadas', 7.00, 45, 'productos/brocha-3-pulgadas.png'),
            (pintura, 'Thinner (litro)', 12.00, 35, 'productos/thinner-litro.png'),
            (construccion, 'Cemento Sol (bolsa 42.5kg)', 32.00, 60, 'productos/cemento-sol-42-5kg.png'),
            (construccion, 'Clavos 3" (kg)', 6.00, 80, 'productos/clavos-3kg.png'),
            (construccion, 'Tornillos autorroscantes (caja x100)', 14.00, 40, 'productos/tornillos-caja100.png'),
            (construccion, 'Tubo PVC 1/2" (unidad 5m)', 11.50, 55, 'productos/tubo-pvc-media.png'),
        ]
        for categoria, nombre, precio, stock, imagen in productos:
            producto, _ = Producto.objects.get_or_create(nombre=nombre, defaults={
                'categoria': categoria,
                'precio': precio,
                'stock': stock,
                'imagen': imagen,
                'descripcion': f'{nombre} - producto disponible en Ferretería Lupe.',
                'activo': True,
            })
            if not producto.imagen:
                producto.imagen = imagen
                producto.save(update_fields=['imagen'])

        proveedores = [
            ('Distribuidora Ferretera del Norte', '20123456789', 'Carlos Ramírez', '987654321', 'ventas@ferreteranorte.pe'),
            ('Importaciones Acero Perú', '20456789123', 'Lucía Torres', '956123478', 'contacto@aceroperu.pe'),
            ('Pinturas y Acabados S.A.C.', '20789123456', 'Jorge Medina', '945678123', 'pedidos@pinturasyacabados.pe'),
        ]
        for nombre, ruc, contacto, telefono, email in proveedores:
            Proveedor.objects.get_or_create(nombre=nombre, defaults={
                'ruc': ruc,
                'contacto': contacto,
                'telefono': telefono,
                'email': email,
                'direccion': 'Lima, Perú',
                'activo': True,
            })

        self.stdout.write(self.style.SUCCESS(
            'Datos demo cargados:\n'
            '  admin / admin1234 (Administrador)\n'
            '  vendedor1 / vendedor1234 (Vendedor)\n'
            '  cliente1 / cliente1234 (Cliente)\n'
            '  4 categorías, 15 productos y 3 proveedores.'
        ))
