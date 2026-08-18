from functools import wraps

from django.contrib import messages
from django.shortcuts import redirect


def rol_requerido(*roles):
    """Autoriza una FBV según el campo rol de CustomUser."""
    def decorador(vista):
        @wraps(vista)
        def envoltura(request, *args, **kwargs):
            if request.user.is_superuser or request.user.rol in roles:
                return vista(request, *args, **kwargs)
            messages.error(request, 'No tienes permisos para acceder a esta sección.')
            return redirect('catalogo')
        return envoltura
    return decorador
