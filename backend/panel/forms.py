from django import forms
from django.contrib.auth.models import Group, User
from django.contrib.auth.password_validation import validate_password
from django.forms import inlineformset_factory

from bodega.models import (
    Categoria,
    DetalleSolicitud,
    MovimientoStock,
    Producto,
    Proveedor,
    Solicitud,
    Sucursal,
)
from bodega.permissions import GRUPO_CONSULTA, GRUPO_OPERADOR


class CategoriaForm(forms.ModelForm):
    class Meta:
        model = Categoria
        fields = ["nombre", "descripcion"]


class ProveedorForm(forms.ModelForm):
    class Meta:
        model = Proveedor
        fields = ["rut", "nombre", "telefono", "email", "direccion", "activo"]


class ProductoForm(forms.ModelForm):
    class Meta:
        model = Producto
        fields = ["sku", "nombre", "descripcion", "categoria", "proveedor", "precio", "stock", "stock_minimo"]
        widgets = {"descripcion": forms.Textarea(attrs={"rows": 2})}

    def clean_sku(self):
        return self.cleaned_data["sku"].strip().upper()


class SucursalForm(forms.ModelForm):
    class Meta:
        model = Sucursal
        fields = ["nombre", "direccion", "telefono", "activa"]


class SolicitudForm(forms.ModelForm):
    class Meta:
        model = Solicitud
        fields = ["sucursal", "observacion"]


DetalleFormSet = inlineformset_factory(
    Solicitud,
    DetalleSolicitud,
    fields=["producto", "cantidad"],
    extra=3,
    min_num=1,
    validate_min=True,
    can_delete=False,
)


class MovimientoForm(forms.ModelForm):
    class Meta:
        model = MovimientoStock
        fields = ["producto", "tipo", "cantidad", "motivo"]

    def clean(self):
        datos = super().clean()
        producto, tipo, cantidad = datos.get("producto"), datos.get("tipo"), datos.get("cantidad")
        if producto and tipo == MovimientoStock.SALIDA and cantidad and cantidad > producto.stock:
            self.add_error("cantidad", f"Solo hay {producto.stock} unidades de {producto.sku}.")
        return datos


ROLES = [(GRUPO_OPERADOR, "Operador (puede modificar)"), (GRUPO_CONSULTA, "Consulta (solo lectura)")]


class UsuarioForm(forms.ModelForm):
    rol = forms.ChoiceField(choices=ROLES)
    password1 = forms.CharField(label="Contraseña", widget=forms.PasswordInput, required=False)
    password2 = forms.CharField(label="Repetir contraseña", widget=forms.PasswordInput, required=False)

    class Meta:
        model = User
        fields = ["username", "first_name", "last_name", "email", "is_active"]
        labels = {"username": "Usuario", "first_name": "Nombre", "last_name": "Apellido", "is_active": "Activo"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.es_nuevo = self.instance.pk is None
        if self.es_nuevo:
            self.fields["password1"].required = True
            self.fields["password2"].required = True
        else:
            grupo = self.instance.groups.filter(name__in=[GRUPO_OPERADOR, GRUPO_CONSULTA]).first()
            if grupo:
                self.fields["rol"].initial = grupo.name

    def clean(self):
        datos = super().clean()
        p1, p2 = datos.get("password1"), datos.get("password2")
        if p1 or p2:
            if p1 != p2:
                self.add_error("password2", "Las contraseñas no coinciden.")
            else:
                try:
                    validate_password(p1, self.instance)
                except forms.ValidationError as e:
                    self.add_error("password1", e)
        return datos

    def save(self, commit=True):
        usuario = super().save(commit=False)
        if self.cleaned_data.get("password1"):
            usuario.set_password(self.cleaned_data["password1"])
        usuario.save()
        usuario.groups.remove(*Group.objects.filter(name__in=[GRUPO_OPERADOR, GRUPO_CONSULTA]))
        usuario.groups.add(Group.objects.get_or_create(name=self.cleaned_data["rol"])[0])
        return usuario
