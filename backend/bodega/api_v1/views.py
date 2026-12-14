from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from ..models import DetalleSolicitud, Producto, Solicitud, Sucursal
from ..permissions import EsSistemaSucursal
from .serializers import ProductoCatalogoSerializer, SolicitudEntradaSerializer, SolicitudSerializer


@api_view(["GET"])
@permission_classes([EsSistemaSucursal])
def productos_catalogo(request):
    qs = Producto.objects.select_related("categoria")
    q = request.query_params.get("q", "").strip()
    if q:
        qs = qs.filter(Q(nombre__icontains=q) | Q(sku__icontains=q))
    categoria = request.query_params.get("categoria", "").strip()
    if categoria:
        qs = qs.filter(categoria__nombre__iexact=categoria)
    datos = ProductoCatalogoSerializer(qs, many=True).data
    return Response({"total": len(datos), "productos": datos})


@api_view(["GET"])
@permission_classes([EsSistemaSucursal])
def producto_stock(request):
    sku = request.query_params.get("sku", "").strip().upper()
    if not sku:
        return Response(
            {"error": "Debes indicar el parámetro sku.", "codigo": 400, "detalle": {"sku": ["Requerido."]}},
            status=status.HTTP_400_BAD_REQUEST,
        )
    producto = get_object_or_404(Producto, sku=sku)
    datos = ProductoCatalogoSerializer(producto).data
    cantidad = request.query_params.get("cantidad", "")
    if cantidad.isdigit():
        datos["cantidad_solicitada"] = int(cantidad)
        datos["alcanza"] = producto.stock >= int(cantidad)
    return Response(datos)


@api_view(["POST"])
@permission_classes([EsSistemaSucursal])
def solicitudes_productos(request):
    entrada = SolicitudEntradaSerializer(data=request.data)
    entrada.is_valid(raise_exception=True)
    datos = entrada.validated_data

    productos = {p.sku: p for p in Producto.objects.filter(sku__in=[i["sku"] for i in datos["items"]])}
    inexistentes = [i["sku"] for i in datos["items"] if i["sku"] not in productos]
    if inexistentes:
        return Response(
            {"error": "Hay productos que no existen en Bodega.", "codigo": 404, "detalle": {"skus": inexistentes}},
            status=status.HTTP_404_NOT_FOUND,
        )
    sin_stock = {
        i["sku"]: f"Disponible {productos[i['sku']].stock}, se piden {i['cantidad']}."
        for i in datos["items"]
        if productos[i["sku"]].stock < i["cantidad"]
    }
    if sin_stock:
        return Response(
            {"error": "Stock insuficiente en Bodega.", "codigo": 409, "detalle": {"items": sin_stock}},
            status=status.HTTP_409_CONFLICT,
        )

    with transaction.atomic():
        sucursal, _ = Sucursal.objects.get_or_create(nombre=datos["sucursal"].strip())
        solicitud = Solicitud.objects.create(
            sucursal=sucursal,
            referencia_sucursal=datos["codigo_solicitud_sucursal"],
            observacion=datos["observacion"],
            registrado_por=request.user,
        )
        for i in datos["items"]:
            DetalleSolicitud.objects.create(solicitud=solicitud, producto=productos[i["sku"]], cantidad=i["cantidad"])

    respuesta = SolicitudSerializer(solicitud).data
    respuesta["mensaje"] = "Solicitud registrada en Bodega."
    return Response(respuesta, status=status.HTTP_201_CREATED)


@api_view(["GET"])
@permission_classes([EsSistemaSucursal])
def solicitud_detalle(request, pk):
    solicitud = get_object_or_404(Solicitud, pk=pk)
    return Response(SolicitudSerializer(solicitud).data)
