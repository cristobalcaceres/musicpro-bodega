from .decoradores import es_administrador, es_operador


def permisos(request):
    if not request.user.is_authenticated:
        return {}
    return {"es_operador": es_operador(request.user), "es_administrador": es_administrador(request.user)}
