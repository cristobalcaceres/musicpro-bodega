from datetime import timedelta

from django.contrib.auth.models import Group, User
from django.core.management.base import BaseCommand
from django.utils import timezone

from bodega.models import (
    Categoria,
    DetalleSolicitud,
    MovimientoStock,
    Producto,
    Proveedor,
    Solicitud,
    Sucursal,
)
from bodega.permissions import GRUPO_CONSULTA, GRUPO_OPERADOR, GRUPO_SUCURSAL

USUARIOS = [
    ("operador", "Operador123!", GRUPO_OPERADOR, "Olivia", "Operadora"),
    ("consulta", "Consulta123!", GRUPO_CONSULTA, "Carlos", "Consulta"),
    ("sucursal_api", "Sucursal123!", GRUPO_SUCURSAL, "Sistema", "MP Shop"),
]

CATEGORIAS = [
    ("Guitarras", "Guitarras eléctricas y acústicas"),
    ("Bajos", "Bajos eléctricos"),
    ("Teclados", "Teclados y pianos digitales"),
    ("Percusión", "Baterías y percusión"),
    ("Amplificación", "Amplificadores y parlantes"),
    ("Accesorios", "Cuerdas, afinadores y otros"),
    ("DJ", "Controladores y equipos para DJ"),
]

PROVEEDORES = [
    ("76.123.456-7", "Distribuidora Musical Andes", "+56 2 2345 6789", "ventas@musicalandes.cl"),
    ("77.234.567-8", "Importadora Sonido Sur", "+56 2 2456 7890", "contacto@sonidosur.cl"),
    ("78.345.678-9", "Accesorios Pro Chile", "+56 2 2567 8901", "pedidos@accesoriospro.cl"),
]

PRODUCTOS = [
    ("GUI-001", "Guitarra eléctrica Stratocaster", "Guitarras", 0, 649990, 8, 3),
    ("GUI-002", "Guitarra acústica Yamaha F310", "Guitarras", 0, 159990, 15, 5),
    ("BAJ-001", "Bajo eléctrico 4 cuerdas Jazz Bass", "Bajos", 1, 589990, 5, 3),
    ("TEC-001", "Teclado digital 61 teclas", "Teclados", 1, 249990, 12, 4),
    ("BAT-001", "Batería acústica 5 cuerpos", "Percusión", 1, 799990, 2, 3),
    ("AMP-001", "Amplificador de guitarra 40W", "Amplificación", 0, 219990, 10, 4),
    ("ACC-001", "Juego de cuerdas guitarra eléctrica 10-46", "Accesorios", 2, 8990, 120, 30),
    ("ACC-002", "Afinador cromático de pinza", "Accesorios", 2, 12990, 40, 10),
    ("MP-E1-0001", "Guitarra Eléctrica SG Roja", "Guitarras", 0, 289990, 20, 3),
    ("MP-E1-0002", "Bajo Eléctrico 4 Cuerdas", "Bajos", 1, 259990, 20, 3),
    ("MP-E1-0003", "Batería Electrónica Compacta", "Percusión", 1, 349990, 15, 3),
    ("MP-E1-0004", "Ukelele Concert Natural", "Guitarras", 0, 45990, 30, 5),
    ("MP-E1-0005", "Amplificador de Guitarra 40W", "Amplificación", 0, 119990, 20, 4),
    ("MP-E1-0006", "Audífonos de Estudio Profesionales", "Accesorios", 2, 39990, 40, 10),
    ("MP-E1-0007", "Controlador DJ 2 Canales", "DJ", 1, 199990, 15, 3),
    ("MP-E1-0008", "Set de Cuerdas para Guitarra Acústica", "Accesorios", 2, 8990, 100, 30),
]

SUCURSALES = [
    ("Casa Matriz", "Av. Providencia 1234, Santiago"),
    ("Sucursal Centro", "Ahumada 250, Santiago"),
    ("Sucursal Maipú", "Av. Pajaritos 3030, Maipú"),
    ("Sucursal Viña del Mar", "Av. Valparaíso 500, Viña del Mar"),
]

SOLICITUDES = [
    (1, 55, Solicitud.DESPACHADA, [("GUI-001", 2), ("ACC-001", 20)]),
    (2, 40, Solicitud.DESPACHADA, [("GUI-002", 3), ("AMP-001", 1)]),
    (0, 25, Solicitud.DESPACHADA, [("TEC-001", 2), ("ACC-001", 15), ("ACC-002", 5)]),
    (3, 18, Solicitud.RECHAZADA, [("BAT-001", 2)]),
    (1, 12, Solicitud.APROBADA, [("GUI-002", 2), ("ACC-001", 10)]),
    (2, 6, Solicitud.PENDIENTE, [("BAJ-001", 1), ("AMP-001", 2)]),
    (3, 3, Solicitud.PENDIENTE, [("TEC-001", 1), ("ACC-002", 3)]),
    (0, 1, Solicitud.PENDIENTE, [("GUI-001", 1)]),
]


class Command(BaseCommand):
    help = "Pobla la base de datos con datos de prueba."

    def handle(self, *args, **opts):
        for nombre in (GRUPO_OPERADOR, GRUPO_CONSULTA, GRUPO_SUCURSAL):
            Group.objects.get_or_create(name=nombre)

        if not User.objects.filter(username="admin").exists():
            User.objects.create_superuser("admin", "admin@musicpro.cl", "Admin123!", first_name="Administrador")

        for username, password, grupo, nombre, apellido in USUARIOS:
            user, creado = User.objects.get_or_create(
                username=username, defaults={"first_name": nombre, "last_name": apellido}
            )
            if creado:
                user.set_password(password)
                user.save()
            user.groups.add(Group.objects.get(name=grupo))

        categorias = {}
        for nombre, descripcion in CATEGORIAS:
            categorias[nombre], _ = Categoria.objects.get_or_create(nombre=nombre, defaults={"descripcion": descripcion})

        proveedores = []
        for rut, nombre, telefono, email in PROVEEDORES:
            proveedor, _ = Proveedor.objects.get_or_create(
                rut=rut, defaults={"nombre": nombre, "telefono": telefono, "email": email}
            )
            proveedores.append(proveedor)

        for sku, nombre, cat, prov, precio, stock, minimo in PRODUCTOS:
            Producto.objects.get_or_create(
                sku=sku,
                defaults={
                    "nombre": nombre,
                    "categoria": categorias[cat],
                    "proveedor": proveedores[prov],
                    "precio": precio,
                    "stock": stock,
                    "stock_minimo": minimo,
                },
            )

        sucursales = []
        for nombre, direccion in SUCURSALES:
            sucursal, _ = Sucursal.objects.get_or_create(nombre=nombre, defaults={"direccion": direccion})
            sucursales.append(sucursal)

        if not MovimientoStock.objects.exists():
            ahora = timezone.now()
            admin = User.objects.get(username="admin")
            for producto in Producto.objects.all():
                MovimientoStock.objects.create(
                    producto=producto,
                    tipo=MovimientoStock.ENTRADA,
                    cantidad=producto.stock + 20,
                    fecha=ahora - timedelta(days=70),
                    motivo="Stock inicial",
                    usuario=admin,
                )
            for indice, dias, estado, items in SOLICITUDES:
                fecha = ahora - timedelta(days=dias)
                solicitud = Solicitud.objects.create(
                    sucursal=sucursales[indice], fecha=fecha, estado=estado, registrado_por=admin
                )
                for sku, cantidad in items:
                    producto = Producto.objects.get(sku=sku)
                    DetalleSolicitud.objects.create(solicitud=solicitud, producto=producto, cantidad=cantidad)
                    if estado == Solicitud.DESPACHADA:
                        MovimientoStock.objects.create(
                            producto=producto,
                            tipo=MovimientoStock.SALIDA,
                            cantidad=cantidad,
                            fecha=fecha + timedelta(days=1),
                            motivo=f"Despacho {solicitud.codigo} a {solicitud.sucursal}",
                            solicitud=solicitud,
                            usuario=admin,
                        )
                if estado == Solicitud.DESPACHADA:
                    solicitud.numero_despacho = f"DSP-SEED-{solicitud.pk:03d}"
                    solicitud.transportista = "Transporte Music Pro"
                    solicitud.despachado_en = fecha + timedelta(days=1)
                    solicitud.save()

        self.stdout.write(self.style.SUCCESS("Datos de prueba listos."))
        self.stdout.write(
            "Usuarios: admin/Admin123!  operador/Operador123!  consulta/Consulta123!  sucursal_api/Sucursal123!"
        )
