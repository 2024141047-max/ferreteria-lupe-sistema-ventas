from django.urls import path
from . import views

urlpatterns = [
    # Autenticación — FBV
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('registro/', views.registro_view, name='registro'),

    # Catálogo y carrito
    path('', views.catalogo, name='catalogo'),
    path('carrito/', views.ver_carrito, name='carrito'),
    path('carrito/agregar/<int:producto_id>/', views.agregar_al_carrito, name='agregar_al_carrito'),
    path('carrito/actualizar/<int:producto_id>/', views.actualizar_carrito, name='actualizar_carrito'),
    path('carrito/quitar/<int:producto_id>/', views.quitar_del_carrito, name='quitar_del_carrito'),
    path('carrito/confirmar/', views.confirmar_pedido, name='confirmar_pedido'),
    path('mis-pedidos/', views.mis_pedidos, name='mis_pedidos'),

    # Dashboard / pedidos
    path('panel/', views.dashboard, name='dashboard'),
    path('panel/pedidos/', views.panel_pedidos, name='panel_pedidos'),
    path('panel/pedidos/<int:pedido_id>/estado/', views.actualizar_estado_pedido, name='actualizar_estado_pedido'),
    path('panel/pedidos/<int:pedido_id>/procesar-venta/', views.procesar_venta_pedido, name='procesar_venta_pedido'),

    # Ventas / caja
    path('panel/caja/', views.punto_venta, name='punto_venta'),
    path('panel/ventas/', views.lista_ventas, name='ventas'),
    path('panel/ventas/exportar/', views.exportar_ventas_csv, name='exportar_ventas_csv'),
    path('panel/ventas/<int:venta_id>/', views.detalle_venta, name='detalle_venta'),

    # Productos y categorías
    path('panel/productos/', views.lista_productos_admin, name='productos_admin'),
    path('panel/productos/crear/', views.crear_producto, name='crear_producto'),
    path('panel/productos/<int:producto_id>/editar/', views.editar_producto, name='editar_producto'),
    path('panel/productos/<int:producto_id>/estado/', views.cambiar_estado_producto, name='cambiar_estado_producto'),
    path('panel/categorias/', views.gestion_categorias, name='categorias'),

    # Usuarios
    path('panel/usuarios/', views.lista_usuarios, name='usuarios'),
    path('panel/usuarios/crear/', views.crear_usuario, name='crear_usuario'),
    path('panel/usuarios/<int:usuario_id>/editar/', views.editar_usuario, name='editar_usuario'),

    # Reportes
    path('panel/reportes/', views.reportes, name='reportes'),

    # Inventario
    path('panel/proveedores/', views.lista_proveedores, name='proveedores'),
    path('panel/proveedores/<int:proveedor_id>/editar/', views.editar_proveedor, name='editar_proveedor'),
    path('panel/proveedores/<int:proveedor_id>/estado/', views.cambiar_estado_proveedor, name='cambiar_estado_proveedor'),

    path('panel/ordenes-compra/', views.lista_ordenes_compra, name='ordenes_compra'),
    path('panel/ordenes-compra/crear/', views.crear_orden_compra, name='crear_orden_compra'),
    path('panel/ordenes-compra/<int:orden_id>/', views.detalle_orden_compra, name='detalle_orden_compra'),
    path('panel/ordenes-compra/<int:orden_id>/recibir/', views.recibir_orden_compra, name='recibir_orden_compra'),
    path('panel/ordenes-compra/<int:orden_id>/cancelar/', views.cancelar_orden_compra, name='cancelar_orden_compra'),

    path('panel/inventario/movimientos/', views.lista_movimientos, name='movimientos'),
    path('panel/inventario/movimientos/registrar/', views.registrar_movimiento, name='registrar_movimiento'),
]
