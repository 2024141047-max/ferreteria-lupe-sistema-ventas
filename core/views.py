import csv
import json
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Avg, Count, F, Q, Sum
from django.db.models.functions import TruncDate
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.dateparse import parse_date

from .decorators import rol_requerido
from .models import (
    Categoria,
    CustomUser,
    DetalleOrdenCompra,
    DetallePedido,
    DetalleVenta,
    MovimientoInventario,
    OrdenCompra,
    Pedido,
    Producto,
    Proveedor,
    Venta,
)


# -----------------------------------------------------------------------------
# Autenticación — SOLO Function-Based Views (FBVs), sin Django Forms.
# login/registro son las únicas vistas que, por definición, deben ser públicas.
# -----------------------------------------------------------------------------

def login_view(request):
    if request.user.is_authenticated:
        return redirect('catalogo')

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        user = authenticate(request, username=username, password=password)
        if user is not None and user.is_active:
            login(request, user)
            messages.success(request, f'Bienvenido, {user.username}.')
            siguiente = request.GET.get('next') or request.POST.get('next')
            if siguiente and siguiente.startswith('/'):
                return redirect(siguiente)
            return redirect('catalogo')
        messages.error(request, 'Usuario o contraseña incorrectos.')

    return render(request, 'core/login.html')


def registro_view(request):
    if request.user.is_authenticated:
        return redirect('catalogo')

    valores = {}
    if request.method == 'POST':
        valores = {
            'username': request.POST.get('username', '').strip(),
            'first_name': request.POST.get('first_name', '').strip(),
            'last_name': request.POST.get('last_name', '').strip(),
            'email': request.POST.get('email', '').strip(),
            'telefono': request.POST.get('telefono', '').strip(),
        }
        password1 = request.POST.get('password1', '')
        password2 = request.POST.get('password2', '')

        if not valores['username']:
            messages.error(request, 'El usuario es obligatorio.')
        elif CustomUser.objects.filter(username__iexact=valores['username']).exists():
            messages.error(request, 'Ese nombre de usuario ya existe.')
        elif password1 != password2:
            messages.error(request, 'Las contraseñas no coinciden.')
        else:
            try:
                validate_password(password1)
                usuario = CustomUser.objects.create_user(
                    username=valores['username'],
                    password=password1,
                    email=valores['email'],
                    first_name=valores['first_name'],
                    last_name=valores['last_name'],
                    telefono=valores['telefono'],
                    rol=CustomUser.ROL_CLIENTE,
                )
                messages.success(request, f'Cuenta "{usuario.username}" creada. Ya puedes iniciar sesión.')
                return redirect('login')
            except ValidationError as exc:
                for error in exc.messages:
                    messages.error(request, error)
            except IntegrityError:
                messages.error(request, 'No se pudo crear la cuenta. Revisa los datos.')

    return render(request, 'core/registro.html', {'valores': valores})


@login_required
def logout_view(request):
    if request.method == 'POST':
        logout(request)
        messages.success(request, 'Sesión cerrada correctamente.')
        return redirect('login')
    return redirect('catalogo')


# -----------------------------------------------------------------------------
# Catálogo y carrito
# -----------------------------------------------------------------------------

@login_required
def catalogo(request):
    categorias = Categoria.objects.all()
    categoria_id = request.GET.get('categoria')
    productos = Producto.objects.filter(activo=True).select_related('categoria')
    if categoria_id:
        productos = productos.filter(categoria_id=categoria_id)
    return render(request, 'core/catalogo.html', {
        'productos': productos,
        'categorias': categorias,
        'categoria_id': categoria_id,
    })


def _get_carrito(request):
    return request.session.setdefault('carrito', {})


@login_required
def agregar_al_carrito(request, producto_id):
    if request.method != 'POST':
        return redirect('catalogo')

    producto = get_object_or_404(Producto, pk=producto_id, activo=True)
    carrito = _get_carrito(request)
    try:
        cantidad = max(1, int(request.POST.get('cantidad', 1)))
    except (TypeError, ValueError):
        cantidad = 1

    actual = int(carrito.get(str(producto_id), 0))
    nueva_cantidad = actual + cantidad
    if nueva_cantidad > producto.stock:
        messages.warning(request, f'Solo hay {producto.stock} unidades disponibles de "{producto.nombre}".')
        return redirect(request.POST.get('next') or 'catalogo')

    carrito[str(producto_id)] = nueva_cantidad
    request.session.modified = True
    messages.success(request, f'"{producto.nombre}" agregado al carrito.')
    return redirect(request.POST.get('next') or 'catalogo')


@login_required
def ver_carrito(request):
    carrito = _get_carrito(request)
    items = []
    total = Decimal('0')
    for producto_id, cantidad in list(carrito.items()):
        producto = Producto.objects.filter(pk=producto_id, activo=True).first()
        if producto:
            cantidad = int(cantidad)
            subtotal = producto.precio * cantidad
            total += subtotal
            items.append({'producto': producto, 'cantidad': cantidad, 'subtotal': subtotal})
        else:
            carrito.pop(producto_id, None)
            request.session.modified = True
    return render(request, 'core/carrito.html', {'items': items, 'total': total})


@login_required
def actualizar_carrito(request, producto_id):
    if request.method != 'POST':
        return redirect('carrito')
    producto = get_object_or_404(Producto, pk=producto_id, activo=True)
    carrito = _get_carrito(request)
    try:
        cantidad = int(request.POST.get('cantidad', 1))
    except (TypeError, ValueError):
        cantidad = 1

    if cantidad <= 0:
        carrito.pop(str(producto_id), None)
    elif cantidad > producto.stock:
        carrito[str(producto_id)] = producto.stock
        messages.warning(request, f'Se ajustó la cantidad al stock disponible ({producto.stock}).')
    else:
        carrito[str(producto_id)] = cantidad
    request.session.modified = True
    return redirect('carrito')


@login_required
def quitar_del_carrito(request, producto_id):
    if request.method == 'POST':
        carrito = _get_carrito(request)
        carrito.pop(str(producto_id), None)
        request.session.modified = True
    return redirect('carrito')


@login_required
def confirmar_pedido(request):
    """Registra un pedido. El stock se descuenta recién al procesar la venta."""
    if request.method != 'POST':
        return redirect('carrito')

    carrito = _get_carrito(request)
    if not carrito:
        messages.warning(request, 'Tu carrito está vacío.')
        return redirect('catalogo')

    productos_validos = []
    for producto_id, cantidad in carrito.items():
        producto = Producto.objects.filter(pk=producto_id, activo=True).first()
        cantidad = int(cantidad)
        if not producto:
            messages.error(request, 'Uno de los productos ya no está disponible.')
            return redirect('carrito')
        if cantidad <= 0 or cantidad > producto.stock:
            messages.error(request, f'No hay stock suficiente de "{producto.nombre}". Disponible: {producto.stock}.')
            return redirect('carrito')
        productos_validos.append((producto, cantidad))

    with transaction.atomic():
        pedido = Pedido.objects.create(cliente=request.user)
        for producto, cantidad in productos_validos:
            DetallePedido.objects.create(
                pedido=pedido,
                producto=producto,
                cantidad=cantidad,
                precio_unitario=producto.precio,
            )

    request.session['carrito'] = {}
    request.session.modified = True
    messages.success(request, f'Pedido #{pedido.id} registrado. Un vendedor procesará la venta y el pago.')
    return redirect('mis_pedidos')


@login_required
def mis_pedidos(request):
    pedidos = Pedido.objects.filter(cliente=request.user).prefetch_related('detalles__producto')
    return render(request, 'core/mis_pedidos.html', {'pedidos': pedidos})


# -----------------------------------------------------------------------------
# Dashboard / Pedidos — filtro obligatorio por rol
# -----------------------------------------------------------------------------

@login_required
@rol_requerido(CustomUser.ROL_ADMIN, CustomUser.ROL_VENDEDOR)
def dashboard(request):
    hoy = timezone.localdate()
    inicio_mes = hoy.replace(day=1)
    ventas_hoy = Venta.objects.filter(fecha__date=hoy)
    ventas_mes = Venta.objects.filter(fecha__date__gte=inicio_mes)
    return render(request, 'core/dashboard.html', {
        'ventas_hoy': ventas_hoy.aggregate(t=Sum('total'))['t'] or 0,
        'ventas_hoy_count': ventas_hoy.count(),
        'ventas_mes': ventas_mes.aggregate(t=Sum('total'))['t'] or 0,
        'pedidos_pendientes': Pedido.objects.filter(estado=Pedido.ESTADO_PENDIENTE).count(),
        'stock_bajo': Producto.objects.filter(activo=True, stock__lte=5).order_by('stock', 'nombre')[:8],
        'ventas_recientes': Venta.objects.select_related('cliente', 'vendedor').all()[:8],
        'pedidos_recientes': Pedido.objects.select_related('cliente').all()[:6],
    })


@login_required
@rol_requerido(CustomUser.ROL_ADMIN, CustomUser.ROL_VENDEDOR)
def panel_pedidos(request):
    pedidos = Pedido.objects.select_related('cliente', 'atendido_por').prefetch_related('detalles__producto').all()
    estado = request.GET.get('estado')
    if estado:
        pedidos = pedidos.filter(estado=estado)
    return render(request, 'core/panel_pedidos.html', {'pedidos': pedidos, 'estados': Pedido.ESTADOS})


@login_required
@rol_requerido(CustomUser.ROL_ADMIN, CustomUser.ROL_VENDEDOR)
def actualizar_estado_pedido(request, pedido_id):
    pedido = get_object_or_404(Pedido, pk=pedido_id)
    if request.method == 'POST':
        nuevo_estado = request.POST.get('estado')
        estados_validos = {valor for valor, _ in Pedido.ESTADOS}
        if nuevo_estado not in estados_validos:
            messages.error(request, 'Estado no válido.')
        elif nuevo_estado == Pedido.ESTADO_COMPLETADO and not hasattr(pedido, 'venta'):
            messages.warning(request, 'Para completar el pedido primero debes procesar la venta y el pago.')
            return redirect('procesar_venta_pedido', pedido_id=pedido.id)
        else:
            pedido.estado = nuevo_estado
            pedido.atendido_por = request.user
            pedido.save(update_fields=['estado', 'atendido_por'])
            messages.success(request, f'Pedido #{pedido.id} actualizado sin eliminar el historial.')
    return redirect('panel_pedidos')


# -----------------------------------------------------------------------------
# Ventas / Punto de venta
# -----------------------------------------------------------------------------

def _decimal(valor, default='0'):
    try:
        return Decimal(str(valor or default))
    except (InvalidOperation, TypeError, ValueError):
        return Decimal(default)


def _registrar_movimiento(producto, tipo, cantidad, motivo, usuario, orden_compra=None):
    if tipo == MovimientoInventario.TIPO_SALIDA:
        if cantidad > producto.stock:
            raise ValueError(f'Stock insuficiente para {producto.nombre}.')
        producto.stock -= cantidad
    else:
        nuevo_stock = producto.stock + cantidad
        if nuevo_stock < 0:
            raise ValueError(f'El movimiento dejaría stock negativo para {producto.nombre}.')
        producto.stock = nuevo_stock
    producto.save(update_fields=['stock'])
    return MovimientoInventario.objects.create(
        producto=producto,
        tipo=tipo,
        cantidad=cantidad,
        motivo=motivo,
        stock_resultante=producto.stock,
        usuario=usuario,
        orden_compra=orden_compra,
    )


def _validar_pago(metodo, monto_pagado, total):
    metodos = {valor for valor, _ in Venta.METODOS_PAGO}
    if metodo not in metodos:
        raise ValueError('Método de pago no válido.')
    if metodo == Venta.METODO_EFECTIVO:
        if monto_pagado < total:
            raise ValueError('El monto recibido es menor que el total de la venta.')
        return monto_pagado, monto_pagado - total
    return total, Decimal('0')


@login_required
@rol_requerido(CustomUser.ROL_ADMIN, CustomUser.ROL_VENDEDOR)
def punto_venta(request):
    productos = Producto.objects.filter(activo=True, stock__gt=0).select_related('categoria').order_by('nombre')
    clientes = CustomUser.objects.filter(is_active=True, rol=CustomUser.ROL_CLIENTE).order_by('username')

    if request.method == 'POST':
        try:
            carrito = json.loads(request.POST.get('carrito_json', '[]'))
        except json.JSONDecodeError:
            carrito = []
        if not carrito:
            messages.error(request, 'Agrega al menos un producto a la venta.')
            return render(request, 'core/punto_venta.html', {'productos': productos, 'clientes': clientes})

        metodo = request.POST.get('metodo_pago', Venta.METODO_EFECTIVO)
        monto_pagado = _decimal(request.POST.get('monto_pagado'))
        cliente_id = request.POST.get('cliente') or None
        notas = request.POST.get('notas', '').strip()[:255]

        try:
            with transaction.atomic():
                venta = Venta.objects.create(
                    cliente_id=cliente_id,
                    vendedor=request.user,
                    metodo_pago=metodo,
                    total=0,
                    monto_pagado=0,
                    vuelto=0,
                    notas=notas,
                )
                total = Decimal('0')
                ids_vistos = set()
                for item in carrito:
                    producto_id = int(item.get('id'))
                    cantidad = int(item.get('cantidad', 0))
                    if producto_id in ids_vistos:
                        raise ValueError('Hay un producto duplicado en el carrito de venta.')
                    ids_vistos.add(producto_id)
                    if cantidad <= 0:
                        raise ValueError('La cantidad debe ser mayor a cero.')
                    producto = Producto.objects.select_for_update().get(pk=producto_id, activo=True)
                    if cantidad > producto.stock:
                        raise ValueError(f'Stock insuficiente para "{producto.nombre}". Disponible: {producto.stock}.')
                    DetalleVenta.objects.create(
                        venta=venta,
                        producto=producto,
                        cantidad=cantidad,
                        precio_unitario=producto.precio,
                    )
                    total += producto.precio * cantidad
                    _registrar_movimiento(
                        producto,
                        MovimientoInventario.TIPO_SALIDA,
                        cantidad,
                        f'Venta directa #{venta.id}',
                        request.user,
                    )
                monto_final, vuelto = _validar_pago(metodo, monto_pagado, total)
                venta.total = total
                venta.monto_pagado = monto_final
                venta.vuelto = vuelto
                venta.save(update_fields=['total', 'monto_pagado', 'vuelto'])
            messages.success(request, f'Venta #{venta.id} procesada correctamente.')
            return redirect('detalle_venta', venta_id=venta.id)
        except (ValueError, Producto.DoesNotExist, TypeError) as exc:
            messages.error(request, str(exc))

    return render(request, 'core/punto_venta.html', {'productos': productos, 'clientes': clientes})


@login_required
@rol_requerido(CustomUser.ROL_ADMIN, CustomUser.ROL_VENDEDOR)
def procesar_venta_pedido(request, pedido_id):
    pedido = get_object_or_404(
        Pedido.objects.select_related('cliente').prefetch_related('detalles__producto'),
        pk=pedido_id,
    )
    if hasattr(pedido, 'venta'):
        messages.info(request, f'El pedido #{pedido.id} ya fue procesado como venta.')
        return redirect('detalle_venta', venta_id=pedido.venta.id)
    if pedido.estado == Pedido.ESTADO_CANCELADO:
        messages.error(request, 'No se puede cobrar un pedido cancelado.')
        return redirect('panel_pedidos')

    if request.method == 'POST':
        metodo = request.POST.get('metodo_pago', Venta.METODO_EFECTIVO)
        monto_pagado = _decimal(request.POST.get('monto_pagado'))
        notas = request.POST.get('notas', '').strip()[:255]
        try:
            with transaction.atomic():
                pedido_bloqueado = Pedido.objects.select_for_update().get(pk=pedido.id)
                if Venta.objects.filter(pedido=pedido_bloqueado).exists():
                    raise ValueError('Este pedido ya tiene una venta asociada.')
                detalles = list(pedido.detalles.select_related('producto'))
                if not detalles:
                    raise ValueError('El pedido no tiene productos.')
                total = sum((d.subtotal for d in detalles), Decimal('0'))
                monto_final, vuelto = _validar_pago(metodo, monto_pagado, total)
                venta = Venta.objects.create(
                    pedido=pedido_bloqueado,
                    cliente=pedido.cliente,
                    vendedor=request.user,
                    metodo_pago=metodo,
                    total=total,
                    monto_pagado=monto_final,
                    vuelto=vuelto,
                    notas=notas,
                )
                for detalle in detalles:
                    producto = Producto.objects.select_for_update().get(pk=detalle.producto_id, activo=True)
                    if detalle.cantidad > producto.stock:
                        raise ValueError(f'Stock insuficiente para "{producto.nombre}". Disponible: {producto.stock}.')
                    DetalleVenta.objects.create(
                        venta=venta,
                        producto=producto,
                        cantidad=detalle.cantidad,
                        precio_unitario=detalle.precio_unitario,
                    )
                    _registrar_movimiento(
                        producto,
                        MovimientoInventario.TIPO_SALIDA,
                        detalle.cantidad,
                        f'Venta #{venta.id} proveniente del pedido #{pedido.id}',
                        request.user,
                    )
                pedido_bloqueado.estado = Pedido.ESTADO_COMPLETADO
                pedido_bloqueado.atendido_por = request.user
                pedido_bloqueado.save(update_fields=['estado', 'atendido_por'])
            messages.success(request, f'Pedido #{pedido.id} cobrado como venta #{venta.id}.')
            return redirect('detalle_venta', venta_id=venta.id)
        except (ValueError, Producto.DoesNotExist) as exc:
            messages.error(request, str(exc))

    return render(request, 'core/procesar_venta_pedido.html', {'pedido': pedido, 'metodos_pago': Venta.METODOS_PAGO})


def _filtrar_ventas(request):
    ventas = Venta.objects.select_related('cliente', 'vendedor', 'pedido').prefetch_related('detalles__producto').all()
    desde = parse_date(request.GET.get('desde', ''))
    hasta = parse_date(request.GET.get('hasta', ''))
    metodo = request.GET.get('metodo', '')
    q = request.GET.get('q', '').strip()
    if desde:
        ventas = ventas.filter(fecha__date__gte=desde)
    if hasta:
        ventas = ventas.filter(fecha__date__lte=hasta)
    if metodo:
        ventas = ventas.filter(metodo_pago=metodo)
    if q:
        consulta = Q(cliente__username__icontains=q) | Q(vendedor__username__icontains=q)
        if q.isdigit():
            consulta |= Q(id=int(q)) | Q(pedido_id=int(q))
        ventas = ventas.filter(consulta)
    return ventas, desde, hasta, metodo, q


@login_required
@rol_requerido(CustomUser.ROL_ADMIN, CustomUser.ROL_VENDEDOR)
def lista_ventas(request):
    ventas, desde, hasta, metodo, q = _filtrar_ventas(request)
    return render(request, 'core/ventas.html', {
        'ventas': ventas,
        'metodos_pago': Venta.METODOS_PAGO,
        'desde': desde,
        'hasta': hasta,
        'metodo': metodo,
        'q': q,
        'total_filtrado': ventas.aggregate(t=Sum('total'))['t'] or 0,
    })


@login_required
@rol_requerido(CustomUser.ROL_ADMIN, CustomUser.ROL_VENDEDOR)
def detalle_venta(request, venta_id):
    venta = get_object_or_404(
        Venta.objects.select_related('cliente', 'vendedor', 'pedido').prefetch_related('detalles__producto'),
        pk=venta_id,
    )
    return render(request, 'core/venta_detalle.html', {'venta': venta})


@login_required
@rol_requerido(CustomUser.ROL_ADMIN, CustomUser.ROL_VENDEDOR)
def exportar_ventas_csv(request):
    ventas, _, _, _, _ = _filtrar_ventas(request)
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = 'attachment; filename="ventas_ferreteria_lupe.csv"'
    response.write('\ufeff')
    writer = csv.writer(response)
    writer.writerow(['Venta', 'Fecha', 'Cliente', 'Vendedor', 'Método de pago', 'Total', 'Pedido'])
    for venta in ventas:
        writer.writerow([
            venta.id,
            timezone.localtime(venta.fecha).strftime('%d/%m/%Y %H:%M'),
            venta.cliente_nombre,
            venta.vendedor.username if venta.vendedor else '',
            venta.get_metodo_pago_display(),
            venta.total,
            venta.pedido_id or '',
        ])
    return response


# -----------------------------------------------------------------------------
# Productos / categorías — request.POST directo, sin Forms
# -----------------------------------------------------------------------------

def _datos_producto(request):
    nombre = request.POST.get('nombre', '').strip()
    descripcion = request.POST.get('descripcion', '').strip()
    categoria_id = request.POST.get('categoria') or None
    precio = _decimal(request.POST.get('precio'), '-1')
    try:
        stock = int(request.POST.get('stock', 0))
    except (TypeError, ValueError):
        stock = -1
    activo = request.POST.get('activo') == 'on'
    if not nombre:
        raise ValueError('El nombre es obligatorio.')
    if precio < 0:
        raise ValueError('El precio debe ser un número válido mayor o igual a cero.')
    if stock < 0:
        raise ValueError('El stock debe ser un entero mayor o igual a cero.')
    categoria = Categoria.objects.filter(pk=categoria_id).first() if categoria_id else None
    return nombre, descripcion, categoria, precio, stock, activo


@login_required
@rol_requerido(CustomUser.ROL_ADMIN, CustomUser.ROL_VENDEDOR)
def lista_productos_admin(request):
    productos = Producto.objects.select_related('categoria').all()
    return render(request, 'core/productos_admin.html', {'productos': productos})


@login_required
@rol_requerido(CustomUser.ROL_ADMIN, CustomUser.ROL_VENDEDOR)
def crear_producto(request):
    if request.method == 'POST':
        try:
            nombre, descripcion, categoria, precio, stock, activo = _datos_producto(request)
            Producto.objects.create(
                nombre=nombre,
                descripcion=descripcion,
                categoria=categoria,
                precio=precio,
                stock=stock,
                activo=activo,
                imagen=request.FILES.get('imagen'),
            )
            messages.success(request, 'Producto creado.')
            return redirect('productos_admin')
        except ValueError as exc:
            messages.error(request, str(exc))
    return render(request, 'core/producto_form.html', {
        'accion': 'Crear',
        'categorias': Categoria.objects.all(),
        'producto': None,
    })


@login_required
@rol_requerido(CustomUser.ROL_ADMIN, CustomUser.ROL_VENDEDOR)
def editar_producto(request, producto_id):
    producto = get_object_or_404(Producto, pk=producto_id)
    if request.method == 'POST':
        try:
            nombre, descripcion, categoria, precio, stock, activo = _datos_producto(request)
            producto.nombre = nombre
            producto.descripcion = descripcion
            producto.categoria = categoria
            producto.precio = precio
            producto.stock = stock
            producto.activo = activo
            nueva_imagen = request.FILES.get('imagen')
            if nueva_imagen:
                producto.imagen = nueva_imagen
            producto.save()
            messages.success(request, 'Producto actualizado.')
            return redirect('productos_admin')
        except ValueError as exc:
            messages.error(request, str(exc))
    return render(request, 'core/producto_form.html', {
        'accion': 'Editar',
        'categorias': Categoria.objects.all(),
        'producto': producto,
    })


@login_required
@rol_requerido(CustomUser.ROL_ADMIN, CustomUser.ROL_VENDEDOR)
def cambiar_estado_producto(request, producto_id):
    producto = get_object_or_404(Producto, pk=producto_id)
    if request.method == 'POST':
        producto.activo = not producto.activo
        producto.save(update_fields=['activo'])
        estado = 'activado' if producto.activo else 'inactivado'
        messages.success(request, f'Producto "{producto.nombre}" {estado}. El registro se conserva.')
    return redirect('productos_admin')


@login_required
@rol_requerido(CustomUser.ROL_ADMIN, CustomUser.ROL_VENDEDOR)
def gestion_categorias(request):
    if request.method == 'POST':
        nombre = request.POST.get('nombre', '').strip()
        descripcion = request.POST.get('descripcion', '').strip()[:255]
        if not nombre:
            messages.error(request, 'El nombre de la categoría es obligatorio.')
        elif Categoria.objects.filter(nombre__iexact=nombre).exists():
            messages.error(request, 'Ya existe una categoría con ese nombre.')
        else:
            Categoria.objects.create(nombre=nombre, descripcion=descripcion)
            messages.success(request, 'Categoría creada.')
            return redirect('categorias')
    return render(request, 'core/categorias.html', {'categorias': Categoria.objects.all()})


# -----------------------------------------------------------------------------
# Usuarios — CustomUser + create_user(), con request.POST directo
# -----------------------------------------------------------------------------

@login_required
@rol_requerido(CustomUser.ROL_ADMIN)
def lista_usuarios(request):
    usuarios = CustomUser.objects.order_by('username')
    q = request.GET.get('q', '').strip()
    rol = request.GET.get('rol', '')
    if q:
        usuarios = usuarios.filter(
            Q(username__icontains=q) | Q(email__icontains=q) |
            Q(first_name__icontains=q) | Q(last_name__icontains=q)
        )
    if rol:
        usuarios = usuarios.filter(rol=rol)
    return render(request, 'core/usuarios.html', {
        'usuarios': usuarios,
        'roles': CustomUser.ROL_CHOICES,
        'q': q,
        'rol': rol,
    })


@login_required
@rol_requerido(CustomUser.ROL_ADMIN)
def crear_usuario(request):
    valores = {}
    if request.method == 'POST':
        valores = {
            'username': request.POST.get('username', '').strip(),
            'first_name': request.POST.get('first_name', '').strip(),
            'last_name': request.POST.get('last_name', '').strip(),
            'email': request.POST.get('email', '').strip(),
            'telefono': request.POST.get('telefono', '').strip(),
            'rol': request.POST.get('rol', CustomUser.ROL_CLIENTE),
        }
        password = request.POST.get('password', '')
        if valores['rol'] not in {r for r, _ in CustomUser.ROL_CHOICES}:
            messages.error(request, 'Rol no válido.')
        elif not valores['username']:
            messages.error(request, 'El username es obligatorio.')
        elif CustomUser.objects.filter(username__iexact=valores['username']).exists():
            messages.error(request, 'Ese username ya existe.')
        else:
            try:
                validate_password(password)
                usuario = CustomUser.objects.create_user(
                    username=valores['username'],
                    password=password,
                    first_name=valores['first_name'],
                    last_name=valores['last_name'],
                    email=valores['email'],
                    telefono=valores['telefono'],
                    rol=valores['rol'],
                )
                messages.success(request, f'Usuario "{usuario.username}" creado con create_user().')
                return redirect('usuarios')
            except ValidationError as exc:
                for error in exc.messages:
                    messages.error(request, error)
    return render(request, 'core/usuario_form.html', {
        'accion': 'Crear',
        'roles': CustomUser.ROL_CHOICES,
        'valores': valores,
        'usuario_editado': None,
    })


@login_required
@rol_requerido(CustomUser.ROL_ADMIN)
def editar_usuario(request, usuario_id):
    usuario = get_object_or_404(CustomUser, pk=usuario_id)
    if request.method == 'POST':
        rol = request.POST.get('rol', usuario.rol)
        if rol not in {r for r, _ in CustomUser.ROL_CHOICES}:
            messages.error(request, 'Rol no válido.')
        else:
            usuario.first_name = request.POST.get('first_name', '').strip()
            usuario.last_name = request.POST.get('last_name', '').strip()
            usuario.email = request.POST.get('email', '').strip()
            usuario.telefono = request.POST.get('telefono', '').strip()
            usuario.rol = rol
            # Nunca se elimina: esta acción cambia is_active.
            usuario.is_active = request.POST.get('is_active') == 'on'
            nueva_password = request.POST.get('password', '')
            try:
                if nueva_password:
                    validate_password(nueva_password, user=usuario)
                    usuario.set_password(nueva_password)
                usuario.save()
                messages.success(request, f'Usuario "{usuario.username}" actualizado sin eliminar el registro.')
                return redirect('usuarios')
            except ValidationError as exc:
                for error in exc.messages:
                    messages.error(request, error)
    return render(request, 'core/usuario_form.html', {
        'accion': 'Editar',
        'roles': CustomUser.ROL_CHOICES,
        'usuario_editado': usuario,
        'valores': {},
    })


# -----------------------------------------------------------------------------
# Reportes — filtro ORM + CSV
# -----------------------------------------------------------------------------

@login_required
@rol_requerido(CustomUser.ROL_ADMIN)
def reportes(request):
    hoy = timezone.localdate()
    desde = parse_date(request.GET.get('desde', '')) or (hoy - timedelta(days=30))
    hasta = parse_date(request.GET.get('hasta', '')) or hoy
    metodo = request.GET.get('metodo', '')
    ventas = Venta.objects.filter(fecha__date__range=(desde, hasta))
    if metodo:
        ventas = ventas.filter(metodo_pago=metodo)

    ventas_por_dia = (
        ventas.annotate(dia=TruncDate('fecha'))
        .values('dia')
        .annotate(total=Sum('total'), cantidad=Count('id'))
        .order_by('dia')
    )
    top_productos = (
        DetalleVenta.objects.filter(venta__in=ventas)
        .values('producto__nombre')
        .annotate(cantidad_vendida=Sum('cantidad'), ingresos=Sum(F('cantidad') * F('precio_unitario')))
        .order_by('-cantidad_vendida')[:7]
    )
    ventas_por_metodo = ventas.values('metodo_pago').annotate(total=Sum('total'), cantidad=Count('id')).order_by('-total')
    total_general = ventas.aggregate(t=Sum('total'))['t'] or 0
    promedio = ventas.aggregate(p=Avg('total'))['p'] or 0
    unidades = DetalleVenta.objects.filter(venta__in=ventas).aggregate(t=Sum('cantidad'))['t'] or 0

    def convertir(valor):
        if isinstance(valor, Decimal):
            return float(valor)
        if isinstance(valor, date):
            return valor.strftime('%d/%m')
        return valor

    def serializar(lista):
        return json.dumps([{k: convertir(v) for k, v in fila.items()} for fila in lista])

    return render(request, 'core/reportes.html', {
        'ventas_por_dia': serializar(ventas_por_dia),
        'top_productos': serializar(top_productos),
        'ventas_por_metodo': serializar(ventas_por_metodo),
        'total_general': total_general,
        'cantidad_ventas': ventas.count(),
        'ticket_promedio': promedio,
        'unidades_vendidas': unidades,
        'stock_bajo': Producto.objects.filter(activo=True, stock__lte=5).count(),
        'ventas_tabla': ventas.select_related('cliente', 'vendedor')[:50],
        'desde': desde,
        'hasta': hasta,
        'metodo': metodo,
        'metodos_pago': Venta.METODOS_PAGO,
    })


# -----------------------------------------------------------------------------
# Inventario — Admin, sin Django Forms y sin borrado permanente
# -----------------------------------------------------------------------------

def _guardar_datos_proveedor(proveedor, request):
    nombre = request.POST.get('nombre', '').strip()
    if not nombre:
        raise ValueError('El nombre del proveedor es obligatorio.')
    proveedor.nombre = nombre
    proveedor.ruc = request.POST.get('ruc', '').strip()[:20]
    proveedor.contacto = request.POST.get('contacto', '').strip()[:120]
    proveedor.telefono = request.POST.get('telefono', '').strip()[:20]
    proveedor.email = request.POST.get('email', '').strip()
    proveedor.direccion = request.POST.get('direccion', '').strip()[:255]
    proveedor.activo = request.POST.get('activo') == 'on'
    proveedor.save()
    return proveedor


@login_required
@rol_requerido(CustomUser.ROL_ADMIN)
def lista_proveedores(request):
    if request.method == 'POST':
        try:
            proveedor = Proveedor()
            _guardar_datos_proveedor(proveedor, request)
            messages.success(request, 'Proveedor registrado.')
            return redirect('proveedores')
        except ValueError as exc:
            messages.error(request, str(exc))
    return render(request, 'core/proveedores.html', {'proveedores': Proveedor.objects.all()})


@login_required
@rol_requerido(CustomUser.ROL_ADMIN)
def editar_proveedor(request, proveedor_id):
    proveedor = get_object_or_404(Proveedor, pk=proveedor_id)
    if request.method == 'POST':
        try:
            _guardar_datos_proveedor(proveedor, request)
            messages.success(request, 'Proveedor actualizado.')
            return redirect('proveedores')
        except ValueError as exc:
            messages.error(request, str(exc))
    return render(request, 'core/proveedor_form.html', {'proveedor': proveedor})


@login_required
@rol_requerido(CustomUser.ROL_ADMIN)
def cambiar_estado_proveedor(request, proveedor_id):
    proveedor = get_object_or_404(Proveedor, pk=proveedor_id)
    if request.method == 'POST':
        proveedor.activo = not proveedor.activo
        proveedor.save(update_fields=['activo'])
        estado = 'activado' if proveedor.activo else 'inactivado'
        messages.success(request, f'Proveedor "{proveedor.nombre}" {estado}. El historial se conserva.')
    return redirect('proveedores')


@login_required
@rol_requerido(CustomUser.ROL_ADMIN)
def lista_ordenes_compra(request):
    ordenes = OrdenCompra.objects.select_related('proveedor').all()
    estado = request.GET.get('estado')
    if estado:
        ordenes = ordenes.filter(estado=estado)
    return render(request, 'core/ordenes_compra.html', {'ordenes': ordenes, 'estados': OrdenCompra.ESTADOS})


@login_required
@rol_requerido(CustomUser.ROL_ADMIN)
def crear_orden_compra(request):
    proveedores = Proveedor.objects.filter(activo=True)
    productos = Producto.objects.filter(activo=True).order_by('nombre')
    if request.method == 'POST':
        proveedor = Proveedor.objects.filter(pk=request.POST.get('proveedor'), activo=True).first()
        ids = request.POST.getlist('producto')
        cantidades = request.POST.getlist('cantidad')
        precios = request.POST.getlist('precio_unitario')
        detalles = []
        try:
            if not proveedor:
                raise ValueError('Selecciona un proveedor activo.')
            vistos = set()
            for producto_id, cantidad_raw, precio_raw in zip(ids, cantidades, precios):
                if not producto_id:
                    continue
                producto = Producto.objects.filter(pk=producto_id, activo=True).first()
                if not producto:
                    raise ValueError('Uno de los productos seleccionados no existe o está inactivo.')
                if producto.id in vistos:
                    raise ValueError(f'El producto "{producto.nombre}" está repetido en la orden.')
                vistos.add(producto.id)
                cantidad = int(cantidad_raw)
                precio = _decimal(precio_raw, '-1')
                if cantidad <= 0 or precio < 0:
                    raise ValueError('Cantidad y precio deben ser valores válidos.')
                detalles.append((producto, cantidad, precio))
            if not detalles:
                raise ValueError('Agrega al menos un producto a la orden.')
            with transaction.atomic():
                orden = OrdenCompra.objects.create(
                    proveedor=proveedor,
                    notas=request.POST.get('notas', '').strip()[:255],
                    creado_por=request.user,
                )
                for producto, cantidad, precio in detalles:
                    DetalleOrdenCompra.objects.create(
                        orden=orden,
                        producto=producto,
                        cantidad=cantidad,
                        precio_unitario=precio,
                    )
            messages.success(request, f'Orden de compra #{orden.id} creada.')
            return redirect('detalle_orden_compra', orden_id=orden.id)
        except (ValueError, TypeError) as exc:
            messages.error(request, str(exc))
    return render(request, 'core/orden_compra_form.html', {
        'proveedores': proveedores,
        'productos': productos,
    })


@login_required
@rol_requerido(CustomUser.ROL_ADMIN)
def detalle_orden_compra(request, orden_id):
    orden = get_object_or_404(OrdenCompra.objects.select_related('proveedor'), pk=orden_id)
    return render(request, 'core/orden_compra_detalle.html', {'orden': orden})


@login_required
@rol_requerido(CustomUser.ROL_ADMIN)
def recibir_orden_compra(request, orden_id):
    orden = get_object_or_404(OrdenCompra, pk=orden_id)
    if request.method == 'POST' and orden.estado == OrdenCompra.ESTADO_PENDIENTE:
        with transaction.atomic():
            for detalle in orden.detalles.select_related('producto'):
                producto = Producto.objects.select_for_update().get(pk=detalle.producto_id)
                _registrar_movimiento(
                    producto=producto,
                    tipo=MovimientoInventario.TIPO_ENTRADA,
                    cantidad=detalle.cantidad,
                    motivo=f'Recepción de orden de compra #{orden.id}',
                    usuario=request.user,
                    orden_compra=orden,
                )
            orden.estado = OrdenCompra.ESTADO_RECIBIDA
            orden.fecha_recepcion = timezone.now()
            orden.save(update_fields=['estado', 'fecha_recepcion'])
        messages.success(request, f'Orden de compra #{orden.id} recibida. Stock actualizado.')
    return redirect('detalle_orden_compra', orden_id=orden.id)


@login_required
@rol_requerido(CustomUser.ROL_ADMIN)
def cancelar_orden_compra(request, orden_id):
    orden = get_object_or_404(OrdenCompra, pk=orden_id)
    if request.method == 'POST' and orden.estado == OrdenCompra.ESTADO_PENDIENTE:
        orden.estado = OrdenCompra.ESTADO_CANCELADA
        orden.save(update_fields=['estado'])
        messages.success(request, f'Orden de compra #{orden.id} cancelada. El registro se conserva.')
    return redirect('detalle_orden_compra', orden_id=orden.id)


@login_required
@rol_requerido(CustomUser.ROL_ADMIN)
def lista_movimientos(request):
    movimientos = MovimientoInventario.objects.select_related('producto', 'usuario').all()
    producto_id = request.GET.get('producto')
    if producto_id:
        movimientos = movimientos.filter(producto_id=producto_id)
    return render(request, 'core/movimientos.html', {
        'movimientos': movimientos,
        'productos': Producto.objects.all(),
        'producto_id': producto_id,
    })


@login_required
@rol_requerido(CustomUser.ROL_ADMIN)
def registrar_movimiento(request):
    productos = Producto.objects.filter(activo=True).order_by('nombre')
    if request.method == 'POST':
        producto = Producto.objects.filter(pk=request.POST.get('producto'), activo=True).first()
        tipo = request.POST.get('tipo', '')
        motivo = request.POST.get('motivo', '').strip()[:255]
        try:
            cantidad = int(request.POST.get('cantidad', 0))
            if not producto:
                raise ValueError('Selecciona un producto activo.')
            if tipo not in {v for v, _ in MovimientoInventario.TIPOS}:
                raise ValueError('Tipo de movimiento no válido.')
            if tipo in (MovimientoInventario.TIPO_ENTRADA, MovimientoInventario.TIPO_SALIDA) and cantidad <= 0:
                raise ValueError('La cantidad debe ser mayor a cero para entradas y salidas.')
            if tipo == MovimientoInventario.TIPO_AJUSTE and cantidad == 0:
                raise ValueError('La cantidad de un ajuste no puede ser cero.')
            with transaction.atomic():
                producto_bloqueado = Producto.objects.select_for_update().get(pk=producto.pk)
                _registrar_movimiento(
                    producto=producto_bloqueado,
                    tipo=tipo,
                    cantidad=cantidad,
                    motivo=motivo,
                    usuario=request.user,
                )
            messages.success(request, 'Movimiento de inventario registrado.')
            return redirect('movimientos')
        except (ValueError, TypeError) as exc:
            messages.error(request, str(exc))
    return render(request, 'core/movimiento_form.html', {
        'productos': productos,
        'tipos': MovimientoInventario.TIPOS,
    })
