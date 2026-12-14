from rest_framework import serializers

from ..models import Producto, Solicitud


class ProductoCatalogoSerializer(serializers.ModelSerializer):
    categoria = serializers.SerializerMethodField()

    class Meta:
        model = Producto
        fields = ["sku", "nombre", "categoria", "precio", "stock"]

    def get_categoria(self, obj):
        return obj.categoria.nombre if obj.categoria else ""


class ItemSolicitudSerializer(serializers.Serializer):
    sku = serializers.CharField(max_length=20)
    cantidad = serializers.IntegerField(min_value=1, max_value=1000)

    def validate_sku(self, valor):
        return valor.strip().upper()


class SolicitudEntradaSerializer(serializers.Serializer):
    codigo_solicitud_sucursal = serializers.CharField(max_length=30)
    sucursal = serializers.CharField(max_length=120)
    observacion = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
    items = ItemSolicitudSerializer(many=True, allow_empty=False)

    def validate_codigo_solicitud_sucursal(self, valor):
        valor = valor.strip().upper()
        if Solicitud.objects.filter(referencia_sucursal=valor).exists():
            raise serializers.ValidationError("Esta solicitud de la sucursal ya fue registrada.")
        return valor

    def validate_items(self, valor):
        skus = [i["sku"] for i in valor]
        if len(skus) != len(set(skus)):
            raise serializers.ValidationError("Hay SKU repetidos.")
        return valor


class SolicitudSerializer(serializers.ModelSerializer):
    sucursal = serializers.CharField(source="sucursal.nombre")
    creado = serializers.DateTimeField(source="fecha")
    items = serializers.SerializerMethodField()

    class Meta:
        model = Solicitud
        fields = [
            "id", "codigo", "sucursal", "referencia_sucursal", "estado", "observacion",
            "numero_despacho", "transportista", "creado", "despachado_en", "items",
        ]

    def get_items(self, obj):
        return [
            {"sku": d.producto.sku, "nombre": d.producto.nombre, "cantidad": d.cantidad}
            for d in obj.detalles.select_related("producto")
        ]
