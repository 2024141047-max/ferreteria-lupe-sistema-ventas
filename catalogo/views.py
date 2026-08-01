from django.shortcuts import render, get_object_or_404, redirect
from .models import Categoria


# ── LISTAR ──────────────────────────────────────────────
def categoria_list(request):
    """Muestra todas las categorias registradas."""
    categorias = Categoria.objects.all()
    return render(request, 'catalogo/categoria_list.html',
                  {'categorias': categorias})


# ── CREAR ───────────────────────────────────────────────
def categoria_create(request):
    """Muestra el formulario (GET) y guarda la nueva categoria (POST)."""
    if request.method == 'POST':
        nombre = request.POST['nombre']
        codigo = request.POST['codigo']
        Categoria.objects.create(nombre=nombre, codigo=codigo)
        return redirect('categoria_list')
    return render(request, 'catalogo/categoria_form.html')


# ── EDITAR ──────────────────────────────────────────────
def categoria_edit(request, pk):
    """Carga la categoria por PK (GET) y guarda los cambios (POST)."""
    categoria = get_object_or_404(Categoria, pk=pk)
    if request.method == 'POST':
        categoria.nombre = request.POST['nombre']
        categoria.codigo = request.POST['codigo']
        categoria.save()
        return redirect('categoria_list')
    return render(request, 'catalogo/categoria_form.html',
                  {'categoria': categoria})


# ── ELIMINAR ────────────────────────────────────────────
def categoria_delete(request, pk):
    """Pide confirmacion (GET) y elimina la categoria (POST)."""
    categoria = get_object_or_404(Categoria, pk=pk)
    if request.method == 'POST':
        categoria.delete()
        return redirect('categoria_list')
    return render(request, 'catalogo/categoria_confirm_delete.html',
                  {'categoria': categoria})
