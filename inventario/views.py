from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from .models import Proveedor, MovimientoStock
from catalogo.models import Producto


# ══════════════════════════════════════════════════════════
# PROVEEDORES
# ══════════════════════════════════════════════════════════

# ── LISTAR ──────────────────────────────────────────────
def proveedor_list(request):
    """Muestra todos los proveedores registrados."""
    proveedores = Proveedor.objects.all()
    return render(request, 'inventario/proveedor_list.html',
                  {'proveedores': proveedores})


# ── CREAR ───────────────────────────────────────────────
def proveedor_create(request):
    """Muestra el formulario (GET) y guarda el nuevo proveedor (POST)."""
    if request.method == 'POST':
        Proveedor.objects.create(
            nombre=request.POST['nombre'],
            ruc=request.POST['ruc'],
            telefono=request.POST.get('telefono', ''),
            email=request.POST.get('email', ''),
            direccion=request.POST.get('direccion', ''),
            activo='activo' in request.POST,
        )
        return redirect('proveedor_list')
    return render(request, 'inventario/proveedor_form.html')


# ── EDITAR ──────────────────────────────────────────────
def proveedor_edit(request, pk):
    """Carga el proveedor por PK (GET) y guarda los cambios (POST)."""
    proveedor = get_object_or_404(Proveedor, pk=pk)
    if request.method == 'POST':
        proveedor.nombre = request.POST['nombre']
        proveedor.ruc = request.POST['ruc']
        proveedor.telefono = request.POST.get('telefono', '')
        proveedor.email = request.POST.get('email', '')
        proveedor.direccion = request.POST.get('direccion', '')
        proveedor.activo = 'activo' in request.POST
        proveedor.save()
        return redirect('proveedor_list')
    return render(request, 'inventario/proveedor_form.html',
                  {'proveedor': proveedor})


# ── ELIMINAR ────────────────────────────────────────────
def proveedor_delete(request, pk):
    """Pide confirmacion (GET) y elimina el proveedor (POST)."""
    proveedor = get_object_or_404(Proveedor, pk=pk)
    if request.method == 'POST':
        proveedor.delete()
        return redirect('proveedor_list')
    return render(request, 'inventario/proveedor_confirm_delete.html',
                  {'proveedor': proveedor})


# ══════════════════════════════════════════════════════════
# MOVIMIENTOS DE STOCK
# ══════════════════════════════════════════════════════════

# ── LISTAR ──────────────────────────────────────────────
def movimiento_list(request):
    """Muestra todos los movimientos de stock registrados."""
    movimientos = MovimientoStock.objects.select_related(
        'producto', 'proveedor', 'usuario'
    ).all()
    return render(request, 'inventario/movimiento_list.html',
                  {'movimientos': movimientos})


# ── CREAR ───────────────────────────────────────────────
def movimiento_create(request):
    """Registra un movimiento de stock y actualiza el stock del producto."""
    if request.method == 'POST':
        producto = get_object_or_404(Producto, pk=request.POST['producto'])
        tipo = request.POST['tipo']
        cantidad = int(request.POST['cantidad'])
        proveedor_id = request.POST.get('proveedor') or None

        if tipo == 'salida' and cantidad > producto.stock:
            messages.error(
                request,
                f"No hay stock suficiente. Stock actual de "
                f"{producto.nombre}: {producto.stock}."
            )
            proveedores = Proveedor.objects.filter(activo=True)
            productos = Producto.objects.all()
            return render(request, 'inventario/movimiento_form.html', {
                'proveedores': proveedores,
                'productos': productos,
            })

        MovimientoStock.objects.create(
            producto=producto,
            proveedor_id=proveedor_id if tipo == 'entrada' else None,
            tipo=tipo,
            cantidad=cantidad,
            usuario=request.user if request.user.is_authenticated else None,
            observacion=request.POST.get('observacion', ''),
        )

        if tipo == 'entrada':
            producto.stock += cantidad
        else:
            producto.stock -= cantidad
        producto.save()

        return redirect('movimiento_list')

    proveedores = Proveedor.objects.filter(activo=True)
    productos = Producto.objects.all()
    return render(request, 'inventario/movimiento_form.html', {
        'proveedores': proveedores,
        'productos': productos,
    })


# ── ELIMINAR ────────────────────────────────────────────
def movimiento_delete(request, pk):
    """Pide confirmacion (GET) y elimina el movimiento revirtiendo el stock (POST)."""
    movimiento = get_object_or_404(MovimientoStock, pk=pk)
    if request.method == 'POST':
        producto = movimiento.producto
        if movimiento.tipo == 'entrada':
            producto.stock -= movimiento.cantidad
        else:
            producto.stock += movimiento.cantidad
        producto.save()
        movimiento.delete()
        return redirect('movimiento_list')
    return render(request, 'inventario/movimiento_confirm_delete.html',
                  {'movimiento': movimiento})
