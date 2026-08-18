# Ferretería Lupe — Sistema de Ventas (Django)

Proyecto académico de Programación Web II adaptado a una ferretería. Integra catálogo, pedidos web, Punto de Venta (POS), ventas, pagos, inventario, usuarios por roles, reportes y exportación CSV.

## Restricciones del curso cumplidas
- Proyecto propio de **Ferretería Lupe**, no una copia del SGA.
- **Solo Function-Based Views (FBVs)**.
- **Sin Django Forms** y sin Django REST Framework.
- JavaScript vanilla para la lógica del front-end; no usa React, Vue ni Angular.
- `CustomUser(AbstractUser)` con campo `rol` y `ROL_CHOICES`.
- `@login_required` en las vistas privadas; login y registro son los puntos públicos de entrada.
- Filtro por rol para Administrador, Vendedor y Cliente.
- Usuarios creados con `create_user()` / `create_superuser()`.
- Productos, proveedores, usuarios, pedidos y órdenes cambian de **estado**; las acciones de la web no borran permanentemente el historial.

## Roles
- **Cliente**: catálogo, carrito y sus propios pedidos.
- **Vendedor**: panel operativo, caja/POS, pedidos, ventas, productos y categorías.
- **Administrador**: todo lo anterior + usuarios, reportes, proveedores, órdenes de compra y movimientos de inventario.

## Instalación en Windows

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py cargar_datos_demo
python manage.py runserver
```

Abrir: `http://127.0.0.1:8000/`

## Usuarios demo
| Usuario | Contraseña | Rol |
|---|---|---|
| admin | admin1234 | Administrador |
| vendedor1 | vendedor1234 | Vendedor |
| cliente1 | cliente1234 | Cliente |

## Funcionalidades principales
1. Registro, login y logout con FBVs y `request.POST`.
2. `CustomUser` con roles `ADMIN`, `VENDEDOR` y `CLIENTE`.
3. Catálogo responsive con imágenes, búsqueda y ordenamiento con JavaScript.
4. Carrito por sesión y pedidos web.
5. Caja / Punto de Venta (POS) con carrito dinámico, total y vuelto en tiempo real.
6. Métodos de pago: efectivo, tarjeta, Yape, Plin y transferencia.
7. `Venta` + `DetalleVenta` con procesamiento transaccional.
8. `OneToOneField` entre `Venta` y `Pedido`: cada pedido puede generar como máximo una venta.
9. Descuento automático de stock y trazabilidad con `MovimientoInventario`.
10. Historial de ventas y comprobante imprimible.
11. Gestión de usuarios desde la web usando `create_user()`.
12. Productos y categorías procesados con `request.POST` directo.
13. Proveedores, órdenes de compra y recepción de mercadería.
14. Entradas, salidas y ajustes de inventario.
15. Dashboard con ventas del día/mes, pedidos pendientes y stock bajo.
16. Reportes por fechas y método de pago, gráficos y exportación CSV.
17. HTML5 semántico, Bootstrap 5, CSS3 y JavaScript vanilla.
18. Inactivación/reactivación en lugar de eliminación permanente desde la interfaz.

## Flujo de venta

### Pedido web
`Cliente → Carrito → Pedido pendiente → Vendedor cobra → Venta → Descuento de stock → Comprobante`

### Venta en mostrador
`Vendedor → Caja/POS → Productos → Pago → Venta → Descuento de stock → Comprobante`

## Estructura relevante
```text
core/
├── models.py                   # CustomUser, catálogo, pedidos, ventas e inventario
├── decorators.py               # filtro reutilizable por rol
├── views.py                    # únicamente FBVs
├── migrations/
│   └── 0001_initial.py         # incluye CustomUser desde la migración inicial
├── static/core/
│   ├── css/estilos.css
│   └── js/app.js
└── templates/core/
    ├── dashboard.html
    ├── punto_venta.html
    ├── ventas.html
    ├── usuarios.html
    └── ...
```

## Conceptos del curso aplicados
- HTML5 semántico y CSS3.
- Bootstrap 5 responsive.
- JavaScript para interacción del front-end.
- Autenticación, sesiones y autorización por roles.
- `OneToOneField`.
- Migraciones Django.
- ORM, filtros, agregaciones y reportes.
- Exportación CSV.
- Git/GitHub.
