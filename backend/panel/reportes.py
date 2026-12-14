from datetime import datetime, time, timedelta

from django.db.models import Count, F, Q, Sum
from django.utils import timezone
from django.utils.dateparse import parse_date

from bodega.models import (
    Categoria,
    DetalleSolicitud,
    MovimientoStock,
    Producto,
    Proveedor,
    Solicitud,
    Sucursal,
)


def clp(valor):
    return f"${(valor or 0):,.0f}".replace(",", ".")


def nombre(obj):
    return str(obj) if obj else "—"


def inicio_dia(fecha):
    return timezone.make_aware(datetime.combine(fecha, time.min))


def leer_parametros(get):
    hoy = timezone.localdate()

    def entero(clave):
        valor = get.get(clave, "")
        return int(valor) if valor.isdigit() else None

    desde = parse_date(get.get("desde", "") or "") or hoy - timedelta(days=30)
    hasta = parse_date(get.get("hasta", "") or "") or hoy
    return {
        "categoria": entero("categoria") or getattr(Categoria.objects.first(), "pk", None),
        "proveedor": entero("proveedor") or getattr(Proveedor.objects.first(), "pk", None),
        "sucursal": entero("sucursal") or getattr(Sucursal.objects.first(), "pk", None),
        "solicitud": entero("solicitud") or getattr(Solicitud.objects.first(), "pk", None),
        "desde": desde,
        "hasta": hasta,
    }


def rango(p):
    return inicio_dia(p["desde"]), inicio_dia(p["hasta"] + timedelta(days=1))


def filas_productos(qs):
    return (
        ["SKU", "Producto", "Categoría", "Proveedor", "Precio", "Stock"],
        [[x.sku, x.nombre, nombre(x.categoria), nombre(x.proveedor), clp(x.precio), x.stock] for x in qs],
    )


def productos_base():
    return Producto.objects.select_related("categoria", "proveedor")


def r01(p):
    return filas_productos(productos_base().order_by("nombre"))


def r02(p):
    return filas_productos(productos_base().filter(categoria_id=p["categoria"]))


def r03(p):
    qs = productos_base().filter(stock__lt=F("stock_minimo")).order_by("stock")
    return (
        ["SKU", "Producto", "Stock", "Stock mínimo", "Faltan"],
        [[x.sku, x.nombre, x.stock, x.stock_minimo, x.stock_minimo - x.stock] for x in qs],
    )


def r04(p):
    return filas_productos(productos_base().order_by("-precio")[:10])


def r05(p):
    qs = Categoria.objects.annotate(total=Count("productos")).order_by("-total", "nombre")
    return ["Categoría", "Productos"], [[x.nombre, x.total] for x in qs]


def r06(p):
    return filas_productos(productos_base().filter(proveedor_id=p["proveedor"]))


def r07(p):
    qs = (
        Solicitud.objects.filter(sucursal_id=p["sucursal"])
        .annotate(unidades=Sum("detalles__cantidad"))
        .order_by("-fecha")
    )
    return (
        ["Código", "Fecha", "Estado", "Unidades"],
        [[x.codigo, timezone.localtime(x.fecha).strftime("%d-%m-%Y"), x.get_estado_display(), x.unidades or 0] for x in qs],
    )


def r08(p):
    qs = DetalleSolicitud.objects.filter(solicitud_id=p["solicitud"]).select_related("producto")
    return (
        ["SKU", "Producto", "Cantidad", "Precio unitario", "Subtotal"],
        [[d.producto.sku, d.producto.nombre, d.cantidad, clp(d.producto.precio), clp(d.cantidad * d.producto.precio)] for d in qs],
    )


def r09(p):
    conteo = dict(Solicitud.objects.values_list("estado").annotate(total=Count("id")))
    return ["Estado", "Solicitudes"], [[etiqueta, conteo.get(clave, 0)] for clave, etiqueta in Solicitud.ESTADOS]


def r10(p):
    desde, hasta = rango(p)
    qs = (
        Solicitud.objects.filter(fecha__gte=desde, fecha__lt=hasta)
        .select_related("sucursal")
        .annotate(unidades=Sum("detalles__cantidad"))
        .order_by("fecha")
    )
    return (
        ["Código", "Fecha", "Sucursal", "Estado", "Unidades"],
        [[x.codigo, timezone.localtime(x.fecha).strftime("%d-%m-%Y"), x.sucursal.nombre, x.get_estado_display(), x.unidades or 0] for x in qs],
    )


def r11(p):
    qs = (
        Sucursal.objects.annotate(unidades=Sum("solicitudes__detalles__cantidad"))
        .filter(unidades__gt=0)
        .order_by("-unidades")[:5]
    )
    return ["Sucursal", "Unidades solicitadas"], [[x.nombre, x.unidades] for x in qs]


def r12(p):
    qs = (
        Producto.objects.annotate(unidades=Sum("detalles_solicitud__cantidad"))
        .filter(unidades__gt=0)
        .order_by("-unidades")[:10]
    )
    return ["SKU", "Producto", "Unidades solicitadas"], [[x.sku, x.nombre, x.unidades] for x in qs]


def r13(p):
    qs = Proveedor.objects.annotate(distintos=Count("productos", distinct=True)).order_by("-distintos", "nombre")
    return ["Proveedor", "Productos distintos"], [[x.nombre, x.distintos] for x in qs]


def r14(p):
    total = Producto.objects.aggregate(total=Sum(F("precio") * F("stock")))["total"]
    unidades = Producto.objects.aggregate(total=Sum("stock"))["total"]
    return ["Unidades en bodega", "Valor total del inventario"], [[unidades or 0, clp(total)]]


def r15(p):
    return filas_productos(productos_base().filter(detalles_solicitud__isnull=True))


def r16(p):
    desde = timezone.now() - timedelta(days=30)
    qs = (
        MovimientoStock.objects.filter(tipo=MovimientoStock.SALIDA, fecha__gte=desde)
        .values("producto__sku", "producto__nombre")
        .annotate(unidades=Sum("cantidad"))
        .order_by("-unidades")
    )
    return ["SKU", "Producto", "Unidades que salieron"], [[x["producto__sku"], x["producto__nombre"], x["unidades"]] for x in qs]


def r17(p):
    qs = (
        Sucursal.objects.annotate(pendientes=Count("solicitudes", filter=Q(solicitudes__estado=Solicitud.PENDIENTE)))
        .filter(pendientes__gt=0)
        .order_by("-pendientes")
    )
    return ["Sucursal", "Solicitudes pendientes"], [[x.nombre, x.pendientes] for x in qs]


def r18(p):
    qs = Categoria.objects.annotate(valor=Sum(F("productos__precio") * F("productos__stock"))).order_by("-valor")
    return ["Categoría", "Valor del inventario"], [[x.nombre, clp(x.valor)] for x in qs]


def r19(p):
    unidades = DetalleSolicitud.objects.aggregate(total=Sum("cantidad"))["total"] or 0
    solicitudes = Solicitud.objects.filter(detalles__isnull=False).distinct().count()
    promedio = round(unidades / solicitudes, 2) if solicitudes else 0
    return ["Unidades solicitadas", "Solicitudes", "Promedio por solicitud"], [[unidades, solicitudes, promedio]]


def r20(p):
    desde, hasta = rango(p)
    en_rango = Q(detalles_solicitud__solicitud__fecha__gte=desde, detalles_solicitud__solicitud__fecha__lt=hasta)
    qs = (
        Producto.objects.annotate(unidades=Sum("detalles_solicitud__cantidad", filter=en_rango))
        .filter(unidades__gt=0)
        .order_by("-unidades")[:5]
    )
    return ["SKU", "Producto", "Unidades en el período"], [[x.sku, x.nombre, x.unidades] for x in qs]


REPORTES = [
    (1, "Básico", "¿Cuáles son todos los productos registrados en la bodega?", [], r01),
    (2, "Básico", "¿Qué productos pertenecen a una categoría seleccionada?", ["categoria"], r02),
    (3, "Básico", "¿Cuáles son los productos cuyo stock está por debajo del mínimo establecido?", [], r03),
    (4, "Básico", "¿Cuáles son los 10 productos con mayor precio?", [], r04),
    (5, "Básico", "¿Cuántos productos existen registrados por categoría?", [], r05),
    (6, "Intermedio", "¿Qué productos suministra un proveedor seleccionado?", ["proveedor"], r06),
    (7, "Intermedio", "¿Cuáles son las solicitudes realizadas por una sucursal específica?", ["sucursal"], r07),
    (8, "Intermedio", "¿Qué productos y cantidades contiene una solicitud seleccionada?", ["solicitud"], r08),
    (9, "Intermedio", "¿Cuántas solicitudes se encuentran pendientes, aprobadas, rechazadas o despachadas?", [], r09),
    (10, "Intermedio", "¿Cuáles son las solicitudes realizadas durante un rango de fechas?", ["fechas"], r10),
    (11, "Intermedio", "¿Cuáles son las cinco sucursales que han solicitado la mayor cantidad de productos?", [], r11),
    (12, "Intermedio", "¿Cuáles son los productos más solicitados por las sucursales?", [], r12),
    (13, "Avanzado", "¿Qué proveedor suministra la mayor cantidad de productos diferentes?", [], r13),
    (14, "Avanzado", "¿Cuál es el valor total del inventario, calculado según precio y stock de cada producto?", [], r14),
    (15, "Avanzado", "¿Qué productos no han sido solicitados por ninguna sucursal?", [], r15),
    (16, "Avanzado", "¿Cuántas unidades de cada producto han salido de la bodega durante el último mes?", [], r16),
    (17, "Avanzado", "¿Qué sucursales tienen solicitudes pendientes de atención?", [], r17),
    (18, "Análisis", "¿Qué categoría concentra el mayor valor económico del inventario?", [], r18),
    (19, "Análisis", "¿Cuál es el promedio de productos solicitados por solicitud, considerando las cantidades de cada detalle?", [], r19),
    (20, "Análisis", "¿Cuáles son los cinco productos con mayor cantidad de unidades solicitadas durante un período seleccionado?", ["fechas"], r20),
]


def ejecutar(numero, parametros):
    num, nivel, pregunta, necesita, funcion = REPORTES[numero - 1]
    columnas, filas = funcion(parametros)
    return {"numero": num, "nivel": nivel, "pregunta": pregunta, "necesita": necesita, "columnas": columnas, "filas": filas}
