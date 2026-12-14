import logging

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler

logger = logging.getLogger("bodega")

MENSAJES = {
    400: "Los datos enviados no son válidos.",
    401: "No autenticado o token inválido/expirado.",
    403: "No tienes permisos para realizar esta acción.",
    404: "El recurso solicitado no existe.",
    405: "Método HTTP no permitido en este endpoint.",
}


def manejador_errores(exc, context):
    respuesta = exception_handler(exc, context)

    if respuesta is None:
        logger.exception("Error interno no controlado", exc_info=exc)
        return Response(
            {"error": "Error interno del servidor. Intenta nuevamente.", "codigo": 500},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    datos = respuesta.data
    codigo = respuesta.status_code
    if isinstance(datos, dict) and set(datos.keys()) <= {"detail", "code", "messages"}:
        mensaje = str(datos.get("detail", MENSAJES.get(codigo, "Error")))
        detalle = None
    else:
        mensaje = MENSAJES.get(codigo, "Error en la solicitud.")
        detalle = datos

    respuesta.data = {"error": mensaje, "codigo": codigo}
    if detalle is not None:
        respuesta.data["detalle"] = detalle
    return respuesta
