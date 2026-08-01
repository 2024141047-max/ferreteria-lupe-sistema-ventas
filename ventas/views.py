from django.shortcuts import render, get_object_or_404, redirect
from .models import Venta
from catalogo.models import Producto
from cuentas.models import CustomUser


# ── LISTAR ──────────────────────────────────────────────
def venta_list(request):
    """Muestra todas las ventas registradas."""
    ventas = Venta.objects.all()
    return render(request, 'ventas/venta_list.html',
                  {'ventas': ventas})


# ── CREAR ───────────────────────────────────────────────
def venta_create(request):
    """Registra una nueva venta."""
    if request.method == 'POST':
        cliente_id = request.POST['cliente']
        producto_id = request.POST['producto']
        cantidad = request.POST['cantidad']
        Venta.objects.create(
            cliente_id=cliente_id,
            producto_id=producto_id,
            cantidad=cantidad,
        )
        return redirect('venta_list')
    clientes = CustomUser.objects.filter(rol='cliente')
    productos = Producto.objects.all()
    return render(request, 'ventas/venta_form.html', {
        'clientes': clientes,
        'productos': productos,
    })


# ── ELIMINAR ────────────────────────────────────────────
def venta_delete(request, pk):
    """Confirma y elimina la venta."""
    venta = get_object_or_404(Venta, pk=pk)
    if request.method == 'POST':
        venta.delete()
        return redirect('venta_list')
    return render(request, 'ventas/venta_confirm_delete.html',
                  {'venta': venta})
