from django.db.models import Q
from rest_framework import mixins, viewsets
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.views import TokenObtainPairView

from ..api_v1.serializers import SolicitudSerializer
from ..integraciones.sucursal_client import SucursalClient, SucursalError
from ..models import Categoria, Producto, Proveedor, Solicitud
from ..permissions import GRUPO_OPERADOR, EsUsuarioInternoBodega, en_grupo, rol_de
from ..servicios import OperacionError, despachar
from .serializers import CategoriaSerializer, LoginSerializer, ProductoSerializer, ProveedorSerializer


class LoginView(TokenObtainPairView):
    serializer_class = LoginSerializer
    permission_classes = [AllowAny]
    authentication_classes = []


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def me(request):
    u = request.user
    return Response(
        {
            "id": u.id,
            "username": u.username,
            "rol": rol_de(u),
            "puede_editar": en_grupo(u, GRUPO_OPERADOR),
        }
    )


class ProductoViewSet(viewsets.ModelViewSet):
    serializer_class = ProductoSerializer
    permission_classes = [EsUsuarioInternoBodega]

    def get_queryset(self):
        qs = Producto.objects.select_related("categoria", "proveedor")
        q = self.request.query_params.get("q")
        if q:
            qs = qs.filter(Q(nombre__icontains=q) | Q(sku__icontains=q))
        return qs


class CategoriaViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    serializer_class = CategoriaSerializer
    permission_classes = [EsUsuarioInternoBodega]
    queryset = Categoria.objects.all()


class ProveedorViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    serializer_class = ProveedorSerializer
    permission_classes = [EsUsuarioInternoBodega]
    queryset = Proveedor.objects.filter(activo=True)


class SolicitudSucursalViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    serializer_class = SolicitudSerializer
    permission_classes = [EsUsuarioInternoBodega]

    def get_queryset(self):
        qs = Solicitud.objects.filter(referencia_sucursal__isnull=False).select_related("sucursal")
        estado = self.request.query_params.get("estado")
        return qs.filter(estado=estado.upper()) if estado else qs

    @action(detail=True, methods=["post"])
    def despachar(self, request, pk=None):
        solicitud = self.get_object()
        try:
            respuesta = despachar(
                solicitud,
                transportista=str(request.data.get("transportista", ""))[:120],
                usuario=request.user,
            )
        except (OperacionError, SucursalError) as e:
            return Response(e.como_json(), status=e.status)
        solicitud.refresh_from_db()
        datos = self.get_serializer(solicitud).data
        datos["respuesta_sucursal"] = respuesta
        return Response(datos)


@api_view(["GET"])
@permission_classes([EsUsuarioInternoBodega])
def sucursal_solicitudes(request):
    try:
        return Response(SucursalClient().solicitudes_reposicion(request.query_params.get("estado")))
    except SucursalError as e:
        return Response(e.como_json(), status=e.status)


@api_view(["GET"])
@permission_classes([EsUsuarioInternoBodega])
def sucursal_stock_critico(request):
    try:
        datos = SucursalClient().stock_critico(request.query_params.get("umbral"))
    except SucursalError as e:
        return Response(e.como_json(), status=e.status)
    productos = datos.get("productos", []) if isinstance(datos, dict) else []
    en_bodega = dict(Producto.objects.filter(sku__in=[p.get("sku") for p in productos]).values_list("sku", "stock"))
    for p in productos:
        p["stock_bodega"] = en_bodega.get(p.get("sku"))
        p["podemos_abastecer"] = (en_bodega.get(p.get("sku")) or 0) >= p.get("cantidad_sugerida", 0)
    return Response(datos)
