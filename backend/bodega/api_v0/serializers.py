from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from ..models import Categoria, Producto, Proveedor
from ..permissions import rol_de


class LoginSerializer(TokenObtainPairSerializer):
    def validate(self, attrs):
        datos = super().validate(attrs)
        datos["usuario"] = {"id": self.user.id, "username": self.user.username, "rol": rol_de(self.user)}
        return datos


class CategoriaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Categoria
        fields = ["id", "nombre"]


class ProveedorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Proveedor
        fields = ["id", "nombre"]


class ProductoSerializer(serializers.ModelSerializer):
    categoria = serializers.SlugRelatedField(
        slug_field="nombre", queryset=Categoria.objects.all(), allow_null=True, required=False
    )
    proveedor = serializers.SlugRelatedField(
        slug_field="nombre", queryset=Proveedor.objects.all(), allow_null=True, required=False
    )

    class Meta:
        model = Producto
        fields = [
            "id", "sku", "nombre", "descripcion", "categoria", "proveedor",
            "precio", "stock", "stock_minimo", "actualizado",
        ]
        read_only_fields = ["id", "actualizado"]

    def validate_sku(self, valor):
        valor = valor.strip().upper()
        if len(valor) < 3:
            raise serializers.ValidationError("El SKU debe tener al menos 3 caracteres.")
        return valor

    def validate_nombre(self, valor):
        if not valor.strip():
            raise serializers.ValidationError("El nombre es obligatorio.")
        return valor.strip()

    def validate_precio(self, valor):
        if valor <= 0:
            raise serializers.ValidationError("El precio debe ser mayor a 0.")
        return valor
