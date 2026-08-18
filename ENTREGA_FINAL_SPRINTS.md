# Ferretería Lupe — Resultado Final de Sprints 0, 1, 2 y 3

Este directorio contiene el resultado acumulativo del proyecto **Ferretería Lupe — Sistema de Ventas e Inventario**, desarrollado tomando como referencia la metodología y el stack técnico del SGA de clase, pero adaptado al dominio comercial de una ferretería.

## Sprint 0 — Base del proyecto y trabajo colaborativo
- Estructura base del proyecto Django.
- Configuración del entorno y dependencias (`requirements.txt`).
- Repositorio Git/GitHub y flujo de trabajo por ramas.
- README y organización inicial del proyecto.
- Definición del dominio: ventas e inventario de una ferretería.

## Sprint 1 — Modelos y módulos base
- `CustomUser` basado en `AbstractUser`.
- Campo `rol` con roles ADMIN, VENDEDOR y CLIENTE.
- Modelos principales del negocio: categorías, productos, pedidos y detalles.
- Migraciones y administración de datos mediante Django ORM.
- CRUD adaptado al dominio de la ferretería.

## Sprint 2 — Interfaz y flujo comercial
- Bootstrap 5 y diseño responsive.
- Catálogo visual de productos con imágenes.
- Carrito y pedidos.
- Productos, categorías y gestión administrativa.
- Proveedores, órdenes de compra y movimientos de inventario.
- Borrado lógico/inactivación para registros importantes.

## Sprint 3 — Integración final
- Autenticación con Function-Based Views (FBV).
- Registro mediante `request.POST` y `CustomUser.objects.create_user()`.
- Login, logout, sesiones y `@login_required`.
- Control de acceso por roles.
- Gestión de usuarios desde la web.
- Caja / Punto de Venta (POS).
- Procesamiento de ventas y detalle de venta.
- Descuento automático de stock al vender.
- Recepción de órdenes de compra y aumento de stock.
- Relación `OneToOneField` entre Pedido y Venta.
- Dashboard y reportes.
- Filtros y exportación CSV.
- JavaScript vanilla para búsquedas, cálculos e interacciones.

## Flujo de venta
Cliente → Catálogo/POS → Pedido/Venta → Detalle de venta → Descuento de stock → Reportes.

## Flujo de abastecimiento
Proveedor → Orden de compra → Recepción → Aumento de stock → Movimiento de inventario.

## Restricciones respetadas
- Function-Based Views (FBV).
- Sin Django Forms / ModelForm.
- `CustomUser` con roles.
- `create_user()` para creación de usuarios.
- Control de acceso por autenticación y rol.
- JavaScript vanilla; sin React, Vue ni Angular.
- Registros importantes se inactivan/cambian de estado en vez de borrarse definitivamente.

## Ejecución
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py cargar_datos_demo
python manage.py runserver
```

Abrir: `http://127.0.0.1:8000/`

## Nota
Esta carpeta representa el **resultado final acumulativo**. Cada sprint construye sobre el anterior; por eso no se incluyen cuatro proyectos separados, sino una sola versión final que integra lo desarrollado durante todos los sprints.
