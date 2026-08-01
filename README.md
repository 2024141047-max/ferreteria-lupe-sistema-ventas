# Sistema Ferreteria Lupe

## Sprint Goal
El equipo tiene el entorno configurado, el repositorio Git Flow activo,
y los modulos de Cuentas (cuentas), Catalogo (catalogo) y Ventas (ventas)
funcionando con Bootstrap 5.

## Stack Tecnologico
- Python 3.12+ | Django 5.1 | DRF 3.17+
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
python manage.py runserver
```

Navegar a:
- http://127.0.0.1:8000/admin/
- http://127.0.0.1:8000/catalogo/categorias/
- http://127.0.0.1:8000/ventas/

## Modulos implementados
- **cuentas**: CustomUser con campo `rol` (cliente/vendedor/admin)
- **catalogo**: CRUD de Categorias y Productos (FK a Categoria)
- **ventas**: Venta de productos a clientes (2 FK), estado pendiente/entregada/cancelada
