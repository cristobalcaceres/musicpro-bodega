from functools import wraps

from django.contrib import messages
from django.shortcuts import redirect

from bodega.permissions import GRUPO_CONSULTA, GRUPO_OPERADOR, en_grupo


def es_operador(user):
    return en_grupo(user, GRUPO_OPERADOR)


def es_lector(user):
    return en_grupo(user, GRUPO_OPERADOR, GRUPO_CONSULTA)


def es_administrador(user):
    return user.is_authenticated and user.is_superuser


def _exigir(prueba, mensaje):
    def decorador(vista):
        @wraps(vista)
        def envoltura(request, *args, **kwargs):
            if not prueba(request.user):
                messages.error(request, mensaje)
                return redirect("panel:inicio")
            return vista(request, *args, **kwargs)

        return envoltura

    return decorador


solo_lector = _exigir(es_lector, "Tu usuario no tiene acceso al panel de Bodega.")
solo_operador = _exigir(es_operador, "Acceso denegado: tu usuario solo puede consultar.")
solo_administrador = _exigir(es_administrador, "Acceso denegado: solo el administrador gestiona usuarios.")
