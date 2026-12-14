from rest_framework.permissions import SAFE_METHODS, BasePermission

GRUPO_OPERADOR = "operador_bodega"
GRUPO_CONSULTA = "consulta_bodega"
GRUPO_SUCURSAL = "sistema_sucursal"


def en_grupo(user, *grupos):
    if not user or not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    return user.groups.filter(name__in=grupos).exists()


def rol_de(user):
    if user.is_superuser:
        return "administrador"
    for grupo, rol in (
        (GRUPO_OPERADOR, "operador"),
        (GRUPO_CONSULTA, "consulta"),
        (GRUPO_SUCURSAL, "sistema_sucursal"),
    ):
        if user.groups.filter(name=grupo).exists():
            return rol
    return "sin_rol"


class EsUsuarioInternoBodega(BasePermission):
    message = "No tienes permisos para realizar esta acción en Bodega."

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return en_grupo(request.user, GRUPO_OPERADOR, GRUPO_CONSULTA)
        return en_grupo(request.user, GRUPO_OPERADOR)


class EsSistemaSucursal(BasePermission):
    message = "Este servicio solo está disponible para el sistema Sucursal."

    def has_permission(self, request, view):
        return en_grupo(request.user, GRUPO_SUCURSAL)
