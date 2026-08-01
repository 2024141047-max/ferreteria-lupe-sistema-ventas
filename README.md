# Sistema Ferreteria Lupe

## Sprint Goal
El equipo tiene el entorno configurado, el repositorio Git Flow activo,
y los modulos de Cuentas (cuentas), Catalogo (catalogo) y Ventas (ventas)
funcionando con Bootstrap 5.

## Stack Tecnologico
- Python 3.12+ (compatible con 3.10 – 3.14) | Django 5.2 LTS | DRF 3.17+
- Bootstrap 5 | SQLite (dev)

## Como ejecutar el proyecto localmente
```bash
git clone <URL-DE-TU-REPO>
cd ferreterialupe-sprint2-unh
python -m venv venv
venv\Scripts\activate    # Windows
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py seed_demo
python manage.py runserver
```

`seed_demo` llena la base de datos con categorias, productos, proveedores,
movimientos de stock y ventas de ejemplo, para poder probar el sistema sin
cargar datos a mano. Se puede correr varias veces sin duplicar datos, y con
`python manage.py seed_demo --reset` se borran y se regeneran desde cero.
Tambien crea dos usuarios de prueba: `vendedor_demo` y `cliente_demo`
(password: `demo1234`).

Navegar a:
- http://127.0.0.1:8000/admin/
- http://127.0.0.1:8000/catalogo/categorias/
- http://127.0.0.1:8000/ventas/
- http://127.0.0.1:8000/inventario/proveedores/
- http://127.0.0.1:8000/inventario/movimientos/

## Modulos implementados
- **cuentas**: CustomUser con campo `rol` (cliente/vendedor/admin)
- **catalogo**: CRUD de Categorias y Productos (FK a Categoria)
- **ventas**: Venta de productos a clientes (2 FK), estado pendiente/entregada/cancelada
- **inventario**: CRUD de Proveedores y registro de Movimientos de stock
  (entrada/salida). Cada movimiento actualiza automaticamente el `stock`
  del Producto relacionado; una salida no puede exceder el stock
  disponible, y al eliminar un movimiento el stock se revierte.
