from django.db import transaction
from django.db.models import F
from django.utils import timezone

from .integraciones.sucursal_client import SucursalClient
from .models import MovimientoStock, Producto, Solicitud


class OperacionError(Exception):
    def __init__(self, mensaje, status=409, detalle=None):
        super().__init__(mensaje)
        self.mensaje = mensaje
        self.status = status
        self.detalle = detalle

    def como_json(self):
        datos = {"error": self.mensaje, "codigo": self.status}
        if self.detalle:
            datos["detalle"] = self.detalle
        return datos


def registrar_movimiento(producto, tipo, cantidad, motivo="", usuario=None, solicitud=None):
    with transaction.atomic():
        producto = Producto.objects.select_for_update().get(pk=producto.pk)
        if tipo == MovimientoStock.SALIDA:
            if producto.stock < cantidad:
                raise OperacionError(
                    f"Stock insuficiente de {producto.sku}: hay {producto.stock} y se piden {cantidad}."
                )
            Producto.objects.filter(pk=producto.pk).update(stock=F("stock") - cantidad)
        else:
            Producto.objects.filter(pk=producto.pk).update(stock=F("stock") + cantidad)
        return MovimientoStock.objects.create(
            producto=producto,
            tipo=tipo,
            cantidad=cantidad,
            motivo=motivo,
            usuario=usuario,
            solicitud=solicitud,
        )


def aprobar(solicitud):
    if solicitud.estado != Solicitud.PENDIENTE:
        raise OperacionError(f"La solicitud {solicitud.codigo} está {solicitud.estado}; solo se aprueban pendientes.")
    solicitud.estado = Solicitud.APROBADA
    solicitud.save(update_fields=["estado"])


def rechazar(solicitud):
    if solicitud.estado not in (Solicitud.PENDIENTE, Solicitud.APROBADA):
        raise OperacionError(f"La solicitud {solicitud.codigo} está {solicitud.estado}; no se puede rechazar.")
    solicitud.estado = Solicitud.RECHAZADA
    solicitud.save(update_fields=["estado"])


def despachar(solicitud, transportista="", usuario=None):
    if solicitud.estado not in (Solicitud.PENDIENTE, Solicitud.APROBADA):
        raise OperacionError(f"La solicitud {solicitud.codigo} está {solicitud.estado}; no se puede despachar.")

    respuesta = {}
    with transaction.atomic():
        detalles = list(solicitud.detalles.select_related("producto"))
        faltantes = {
            d.producto.sku: f"Stock {d.producto.stock}, se piden {d.cantidad}."
            for d in detalles
            if d.producto.stock < d.cantidad
        }
        if faltantes:
            raise OperacionError("Stock insuficiente para despachar.", detalle={"items": faltantes})

        for d in detalles:
            registrar_movimiento(
                d.producto,
                MovimientoStock.SALIDA,
                d.cantidad,
                motivo=f"Despacho {solicitud.codigo} a {solicitud.sucursal}",
                usuario=usuario,
                solicitud=solicitud,
            )

        solicitud.estado = Solicitud.DESPACHADA
        solicitud.numero_despacho = f"DSP-{timezone.now():%y%m%d%H%M}-{solicitud.pk:03d}"
        solicitud.transportista = transportista
        solicitud.despachado_en = timezone.now()

        if solicitud.referencia_sucursal:
            respuesta = SucursalClient().enviar_aviso_despacho(
                codigo_solicitud=solicitud.referencia_sucursal,
                numero_despacho=solicitud.numero_despacho,
                transportista=transportista,
                items=[{"sku": d.producto.sku, "cantidad": d.cantidad} for d in detalles],
            )
            solicitud.respuesta_sucursal = str(respuesta.get("mensaje", "Aviso recibido"))[:255]
        solicitud.save()
    return respuesta
