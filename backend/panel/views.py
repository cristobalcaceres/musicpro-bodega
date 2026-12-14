from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import F, ProtectedError, Q, Sum
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from bodega.integraciones.sucursal_client import SucursalError
from bodega.models import Categoria, MovimientoStock, Producto, Proveedor, Solicitud, Sucursal
from bodega.permissions import rol_de
from bodega.servicios import OperacionError, aprobar, despachar, rechazar, registrar_movimiento

from . import reportes as rep
from .decoradores import es_lector, solo_administrador, solo_lector, solo_operador
from .forms import (
    CategoriaForm,
    DetalleFormSet,
    MovimientoForm,
    ProductoForm,
    ProveedorForm,
    SolicitudForm,
    SucursalForm,
    UsuarioForm,
)


def clp(valor):
    return f"${valor:,.0f}".replace(",", ".")


ENTIDADES = {
    "categorias": {
        "modelo": Categoria,
        "form": CategoriaForm,
        "titulo": "Categorías",
        "singular": "categoría",
        "buscar": ["nombre"],
        "columnas": [
            ("Nombre", lambda o: o.nombre),
            ("Descripción", lambda o: o.descripcion),
            ("Productos", lambda o: o.productos.count()),
        ],
    },
    "proveedores": {
        "modelo": Proveedor,
        "form": ProveedorForm,
        "titulo": "Proveedores",
        "singular": "proveedor",
        "buscar": ["nombre", "rut"],
        "columnas": [
            ("RUT", lambda o: o.rut),
            ("Nombre", lambda o: o.nombre),
            ("Teléfono", lambda o: o.telefono),
            ("Email", lambda o: o.email),
            ("Activo", lambda o: "Sí" if o.activo else "No"),
        ],
    },
    "productos": {
        "modelo": Producto,
        "form": ProductoForm,
        "titulo": "Productos",
        "singular": "producto",
        "buscar": ["nombre", "sku"],
        "relacionados": ["categoria", "proveedor"],
        "critica": lambda o: o.stock_critico,
        "columnas": [
            ("SKU", lambda o: o.sku),
            ("Nombre", lambda o: o.nombre),
            ("Categoría", lambda o: o.categoria or "—"),
            ("Proveedor", lambda o: o.proveedor or "—"),
            ("Precio", lambda o: clp(o.precio)),
            ("Stock", lambda o: o.stock),
            ("Mínimo", lambda o: o.stock_minimo),
        ],
    },
    "sucursales": {
        "modelo": Sucursal,
        "form": SucursalForm,
        "titulo": "Sucursales",
        "singular": "sucursal",
        "buscar": ["nombre"],
        "columnas": [
            ("Nombre", lambda o: o.nombre),
            ("Dirección", lambda o: o.direccion),
            ("Teléfono", lambda o: o.telefono),
            ("Activa", lambda o: "Sí" if o.activa else "No"),
        ],
    },
}


def obtener_entidad(entidad):
    if entidad not in ENTIDADES:
        raise Http404("Sección no encontrada")
    return ENTIDADES[entidad]


@login_required
def inicio(request):
    if not es_lector(request.user):
        logout(request)
        messages.error(request, "Ese usuario no tiene acceso al panel de Bodega.")
        return redirect("panel:login")
    contexto = {
        "total_productos": Producto.objects.count(),
        "criticos": Producto.objects.filter(stock__lt=F("stock_minimo")).count(),
        "pendientes": Solicitud.objects.filter(estado=Solicitud.PENDIENTE).count(),
        "valor_inventario": clp(Producto.objects.aggregate(total=Sum(F("precio") * F("stock")))["total"] or 0),
        "ultimas_solicitudes": Solicitud.objects.select_related("sucursal")[:5],
        "ultimos_movimientos": MovimientoStock.objects.select_related("producto")[:5],
        "rol": rol_de(request.user),
    }
    return render(request, "panel/inicio.html", contexto)


@login_required
@solo_lector
def lista(request, entidad):
    conf = obtener_entidad(entidad)
    qs = conf["modelo"].objects.all()
    if conf.get("relacionados"):
        qs = qs.select_related(*conf["relacionados"])
    q = request.GET.get("q", "").strip()
    if q:
        filtro = Q()
        for campo in conf["buscar"]:
            filtro |= Q(**{f"{campo}__icontains": q})
        qs = qs.filter(filtro)
    critica = conf.get("critica", lambda o: False)
    filas = [{"obj": o, "valores": [f(o) for _, f in conf["columnas"]], "critica": critica(o)} for o in qs]
    return render(
        request,
        "panel/lista.html",
        {"conf": conf, "entidad": entidad, "filas": filas, "columnas": [c for c, _ in conf["columnas"]], "q": q},
    )


@login_required
@solo_operador
def crear(request, entidad):
    conf = obtener_entidad(entidad)
    form = conf["form"](request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Registro creado correctamente.")
        return redirect("panel:lista", entidad=entidad)
    return render(request, "panel/form.html", {"form": form, "titulo": f"Nuevo {conf['singular']}", "volver": entidad})


@login_required
@solo_operador
def editar(request, entidad, pk):
    conf = obtener_entidad(entidad)
    objeto = get_object_or_404(conf["modelo"], pk=pk)
    form = conf["form"](request.POST or None, instance=objeto)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, f"Cambios guardados en {objeto}.")
        return redirect("panel:lista", entidad=entidad)
    return render(request, "panel/form.html", {"form": form, "titulo": f"Editar {objeto}", "volver": entidad})


@login_required
@solo_operador
def eliminar(request, entidad, pk):
    conf = obtener_entidad(entidad)
    objeto = get_object_or_404(conf["modelo"], pk=pk)
    if request.method == "POST":
        try:
            objeto.delete()
            messages.success(request, f"Se eliminó {objeto}.")
        except ProtectedError:
            messages.error(request, f"No se puede eliminar {objeto} porque tiene registros asociados.")
        return redirect("panel:lista", entidad=entidad)
    return render(request, "panel/confirmar.html", {"objeto": objeto, "volver": entidad})


@login_required
@solo_lector
def solicitudes(request):
    qs = Solicitud.objects.select_related("sucursal").annotate(unidades=Sum("detalles__cantidad"))
    estado = request.GET.get("estado", "")
    sucursal = request.GET.get("sucursal", "")
    if estado:
        qs = qs.filter(estado=estado)
    if sucursal:
        qs = qs.filter(sucursal_id=sucursal)
    return render(
        request,
        "panel/solicitudes.html",
        {
            "solicitudes": qs,
            "estados": Solicitud.ESTADOS,
            "sucursales": Sucursal.objects.all(),
            "estado": estado,
            "sucursal": sucursal,
        },
    )


@login_required
@solo_operador
def solicitud_crear(request):
    form = SolicitudForm(request.POST or None)
    formset = DetalleFormSet(request.POST or None)
    if request.method == "POST" and form.is_valid() and formset.is_valid():
        with transaction.atomic():
            solicitud = form.save(commit=False)
            solicitud.registrado_por = request.user
            solicitud.save()
            formset.instance = solicitud
            formset.save()
        messages.success(request, f"Solicitud {solicitud.codigo} creada.")
        return redirect("panel:solicitud_detalle", pk=solicitud.pk)
    return render(request, "panel/solicitud_form.html", {"form": form, "formset": formset})


@login_required
@solo_lector
def solicitud_detalle(request, pk):
    solicitud = get_object_or_404(Solicitud.objects.select_related("sucursal"), pk=pk)
    return render(
        request,
        "panel/solicitud_detalle.html",
        {
            "solicitud": solicitud,
            "detalles": solicitud.detalles.select_related("producto"),
            "movimientos": solicitud.movimientos.select_related("producto"),
        },
    )


@login_required
@solo_operador
@require_POST
def solicitud_accion(request, pk, accion):
    solicitud = get_object_or_404(Solicitud, pk=pk)
    try:
        if accion == "aprobar":
            aprobar(solicitud)
            messages.success(request, f"Solicitud {solicitud.codigo} aprobada.")
        elif accion == "rechazar":
            rechazar(solicitud)
            messages.success(request, f"Solicitud {solicitud.codigo} rechazada.")
        elif accion == "despachar":
            despachar(solicitud, request.POST.get("transportista", "").strip()[:120], request.user)
            messages.success(request, f"Solicitud {solicitud.codigo} despachada; el stock fue descontado.")
        else:
            raise Http404("Acción no válida")
    except (OperacionError, SucursalError) as e:
        messages.error(request, e.mensaje)
    return redirect("panel:solicitud_detalle", pk=pk)


@login_required
@solo_lector
def movimientos(request):
    qs = MovimientoStock.objects.select_related("producto", "usuario", "solicitud")
    tipo = request.GET.get("tipo", "")
    producto = request.GET.get("producto", "")
    if tipo:
        qs = qs.filter(tipo=tipo)
    if producto:
        qs = qs.filter(producto_id=producto)
    return render(
        request,
        "panel/movimientos.html",
        {
            "movimientos": qs[:200],
            "tipos": MovimientoStock.TIPOS,
            "productos": Producto.objects.all(),
            "tipo": tipo,
            "producto": producto,
        },
    )


@login_required
@solo_operador
def movimiento_crear(request):
    form = MovimientoForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        datos = form.cleaned_data
        try:
            registrar_movimiento(datos["producto"], datos["tipo"], datos["cantidad"], datos["motivo"], request.user)
            messages.success(request, "Movimiento registrado y stock actualizado.")
            return redirect("panel:movimientos")
        except OperacionError as e:
            form.add_error("cantidad", e.mensaje)
    return render(request, "panel/form.html", {"form": form, "titulo": "Nuevo movimiento de stock", "volver_url": "panel:movimientos"})


@login_required
@solo_administrador
def usuarios(request):
    lista_usuarios = User.objects.order_by("username").prefetch_related("groups")
    filas = [{"u": u, "rol": rol_de(u)} for u in lista_usuarios]
    return render(request, "panel/usuarios.html", {"filas": filas})


@login_required
@solo_administrador
def usuario_crear(request):
    form = UsuarioForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        usuario = form.save()
        messages.success(request, f"Usuario {usuario.username} creado.")
        return redirect("panel:usuarios")
    return render(request, "panel/form.html", {"form": form, "titulo": "Nuevo usuario", "volver_url": "panel:usuarios"})


@login_required
@solo_administrador
def usuario_editar(request, pk):
    usuario = get_object_or_404(User, pk=pk)
    if usuario.is_superuser:
        messages.error(request, "El administrador no se edita desde aquí.")
        return redirect("panel:usuarios")
    form = UsuarioForm(request.POST or None, instance=usuario)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, f"Usuario {usuario.username} actualizado.")
        return redirect("panel:usuarios")
    return render(
        request,
        "panel/form.html",
        {"form": form, "titulo": f"Editar usuario {usuario.username}", "volver_url": "panel:usuarios",
         "ayuda": "Deja la contraseña en blanco para mantener la actual."},
    )


@login_required
@solo_administrador
@require_POST
def usuario_estado(request, pk):
    usuario = get_object_or_404(User, pk=pk)
    if usuario == request.user or usuario.is_superuser:
        messages.error(request, "No puedes desactivar al administrador.")
    else:
        usuario.is_active = not usuario.is_active
        usuario.save(update_fields=["is_active"])
        messages.success(request, f"Usuario {usuario.username} {'activado' if usuario.is_active else 'desactivado'}.")
    return redirect("panel:usuarios")


@login_required
@solo_lector
def reportes(request):
    numero = request.GET.get("n", "1")
    numero = int(numero) if numero.isdigit() and 1 <= int(numero) <= len(rep.REPORTES) else 1
    parametros = rep.leer_parametros(request.GET)
    reporte = rep.ejecutar(numero, parametros)
    return render(
        request,
        "panel/reportes.html",
        {
            "reportes": rep.REPORTES,
            "numero": numero,
            "reporte": reporte,
            "p": parametros,
            "categorias": Categoria.objects.all(),
            "proveedores": Proveedor.objects.all(),
            "sucursales": Sucursal.objects.all(),
            "solicitudes_lista": Solicitud.objects.select_related("sucursal")[:100],
        },
    )
