from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

app_name = "panel"

urlpatterns = [
    path(
        "login/",
        auth_views.LoginView.as_view(template_name="panel/login.html", redirect_authenticated_user=True),
        name="login",
    ),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("", views.inicio, name="inicio"),
    path("solicitudes/", views.solicitudes, name="solicitudes"),
    path("solicitudes/nueva/", views.solicitud_crear, name="solicitud_crear"),
    path("solicitudes/<int:pk>/", views.solicitud_detalle, name="solicitud_detalle"),
    path("solicitudes/<int:pk>/<str:accion>/", views.solicitud_accion, name="solicitud_accion"),
    path("movimientos/", views.movimientos, name="movimientos"),
    path("movimientos/nuevo/", views.movimiento_crear, name="movimiento_crear"),
    path("usuarios/", views.usuarios, name="usuarios"),
    path("usuarios/nuevo/", views.usuario_crear, name="usuario_crear"),
    path("usuarios/<int:pk>/editar/", views.usuario_editar, name="usuario_editar"),
    path("usuarios/<int:pk>/estado/", views.usuario_estado, name="usuario_estado"),
    path("reportes/", views.reportes, name="reportes"),
    path("<slug:entidad>/", views.lista, name="lista"),
    path("<slug:entidad>/nuevo/", views.crear, name="crear"),
    path("<slug:entidad>/<int:pk>/editar/", views.editar, name="editar"),
    path("<slug:entidad>/<int:pk>/eliminar/", views.eliminar, name="eliminar"),
]
