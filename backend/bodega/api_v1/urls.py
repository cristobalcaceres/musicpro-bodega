from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from ..api_v0.views import LoginView
from . import views

urlpatterns = [
    path("auth/login/", LoginView.as_view(), name="v1-login"),
    path("auth/refresh/", TokenRefreshView.as_view(), name="v1-refresh"),
    path("productos/", views.productos_catalogo, name="v1-productos"),
    path("productos/stock/", views.producto_stock, name="v1-producto-stock"),
    path("solicitudes-productos/", views.solicitudes_productos, name="v1-solicitudes-productos"),
    path("solicitudes-productos/<int:pk>/", views.solicitud_detalle, name="v1-solicitud-detalle"),
]
