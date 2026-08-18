# Verificación de restricciones obligatorias

Esta versión de **Ferretería Lupe** fue ajustada para las restricciones del Sprint 3.

- **Proyecto propio:** temática Ferretería Lupe; no se entrega el SGA de ejemplo.
- **Solo FBVs:** `core/views.py` no contiene Class-Based Views.
- **Sin Django Forms / DRF:** no existe `core/forms.py`; los formularios HTML se procesan con `request.POST` y `request.FILES`.
- **Sin React, Vue o Angular:** las interacciones usan JavaScript vanilla; Bootstrap se usa para interfaz responsive.
- **CustomUser obligatorio:** `core/models.py` define `CustomUser(AbstractUser)` con `ROL_CHOICES` y campo `rol`.
- **@login_required:** todas las vistas privadas están protegidas. `login_view` y `registro_view` son las entradas públicas necesarias.
- **Filtro por rol:** `core/decorators.py` define `rol_requerido()` para Administrador/Vendedor/Cliente.
- **create_user():** registro y creación administrativa de usuarios usan `CustomUser.objects.create_user()`; el superusuario demo usa `create_superuser()`.
- **Sin eliminación permanente desde la web:** productos y proveedores se activan/inactivan; usuarios cambian `is_active`; pedidos y órdenes cambian de estado.
- **OneToOneField:** `Venta.pedido` garantiza que un pedido genere como máximo una venta.

## Comandos de verificación

```powershell
python manage.py check
python manage.py test core
```

Resultado esperado: `System check identified no issues` y todos los tests en `OK`.
