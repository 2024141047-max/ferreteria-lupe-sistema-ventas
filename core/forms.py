from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from django.forms import inlineformset_factory

from .models import (
    Producto, Categoria, Proveedor, OrdenCompra, DetalleOrdenCompra,
    MovimientoInventario, Perfil,
)


class RegistroForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']


class ProductoForm(forms.ModelForm):
    class Meta:
        model = Producto
        fields = ['categoria', 'nombre', 'descripcion', 'precio', 'stock', 'imagen', 'activo']
        widgets = {
            'descripcion': forms.Textarea(attrs={'rows': 3}),
        }


class CategoriaForm(forms.ModelForm):
    class Meta:
        model = Categoria
        fields = ['nombre', 'descripcion']


# ---------- Gestión de usuarios (Sprint 3 adaptado a Ferretería Lupe) ----------

class UsuarioAdminCreateForm(UserCreationForm):
    email = forms.EmailField(required=True)
    first_name = forms.CharField(label='Nombres', required=False)
    last_name = forms.CharField(label='Apellidos', required=False)
    rol = forms.ChoiceField(choices=Perfil.ROLES)
    telefono = forms.CharField(required=False)

    class Meta:
        model = User
        fields = [
            'username', 'first_name', 'last_name', 'email',
            'rol', 'telefono', 'password1', 'password2',
        ]

    def save(self, commit=True):
        user = super().save(commit=commit)
        if commit:
            perfil, _ = Perfil.objects.get_or_create(user=user)
            perfil.rol = self.cleaned_data['rol']
            perfil.telefono = self.cleaned_data.get('telefono', '')
            perfil.save()
        return user


class UsuarioAdminEditForm(forms.ModelForm):
    rol = forms.ChoiceField(choices=Perfil.ROLES)
    telefono = forms.CharField(required=False)

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email', 'is_active']
        labels = {'is_active': 'Usuario activo'}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            perfil, _ = Perfil.objects.get_or_create(user=self.instance)
            self.fields['rol'].initial = perfil.rol
            self.fields['telefono'].initial = perfil.telefono

    def save(self, commit=True):
        user = super().save(commit=commit)
        if commit:
            perfil, _ = Perfil.objects.get_or_create(user=user)
            perfil.rol = self.cleaned_data['rol']
            perfil.telefono = self.cleaned_data.get('telefono', '')
            perfil.save()
        return user


# ---------- Inventario ----------

class ProveedorForm(forms.ModelForm):
    class Meta:
        model = Proveedor
        fields = ['nombre', 'ruc', 'contacto', 'telefono', 'email', 'direccion', 'activo']


class OrdenCompraForm(forms.ModelForm):
    class Meta:
        model = OrdenCompra
        fields = ['proveedor', 'notas']
        widgets = {
            'notas': forms.TextInput(attrs={'placeholder': 'Opcional'}),
        }
        labels = {'proveedor': 'Proveedor'}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['proveedor'].queryset = Proveedor.objects.filter(activo=True)


DetalleOrdenCompraFormSet = inlineformset_factory(
    OrdenCompra,
    DetalleOrdenCompra,
    fields=['producto', 'cantidad', 'precio_unitario'],
    extra=3,
    can_delete=True,
    min_num=1,
    validate_min=True,
)


class MovimientoInventarioForm(forms.ModelForm):
    class Meta:
        model = MovimientoInventario
        fields = ['producto', 'tipo', 'cantidad', 'motivo']
        widgets = {
            'motivo': forms.TextInput(attrs={'placeholder': 'Ej: Merma, conteo físico, devolución de cliente...'}),
        }

    def clean(self):
        cleaned = super().clean()
        tipo = cleaned.get('tipo')
        cantidad = cleaned.get('cantidad')
        producto = cleaned.get('producto')

        if cantidad is None or tipo is None:
            return cleaned

        if tipo in (MovimientoInventario.TIPO_ENTRADA, MovimientoInventario.TIPO_SALIDA) and cantidad <= 0:
            raise forms.ValidationError('La cantidad debe ser mayor a cero para entradas y salidas.')

        if tipo == MovimientoInventario.TIPO_AJUSTE and cantidad == 0:
            raise forms.ValidationError('La cantidad de un ajuste no puede ser cero.')

        if producto and tipo == MovimientoInventario.TIPO_SALIDA and cantidad > producto.stock:
            raise forms.ValidationError(
                f'No hay stock suficiente. Stock actual de "{producto.nombre}": {producto.stock}.'
            )

        if producto and tipo == MovimientoInventario.TIPO_AJUSTE and cantidad < 0 and abs(cantidad) > producto.stock:
            raise forms.ValidationError(
                f'El ajuste dejaría el stock en negativo. Stock actual de "{producto.nombre}": {producto.stock}.'
            )

        return cleaned
