from django.urls import include, path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView

from . import views

router = DefaultRouter()
router.register("productos", views.ProductoViewSet, basename="producto")
router.register("categorias", views.CategoriaViewSet, basename="categoria")
router.register("proveedores", views.ProveedorViewSet, basename="proveedor")
router.register("solicitudes-sucursal", views.SolicitudSucursalViewSet, basename="solicitud-sucursal")

urlpatterns = [
    path("auth/login/", views.LoginView.as_view(), name="v0-login"),
    path("auth/refresh/", TokenRefreshView.as_view(), name="v0-refresh"),
    path("auth/me/", views.me, name="v0-me"),
    path("sucursal/solicitudes/", views.sucursal_solicitudes, name="v0-sucursal-solicitudes"),
    path("sucursal/stock-critico/", views.sucursal_stock_critico, name="v0-sucursal-stock-critico"),
    path("", include(router.urls)),
]
