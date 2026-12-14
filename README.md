# Bodega Music Pro (Evaluaciones 3 y 4)

Sistema **Bodega** en Django con base de datos **MySQL** (WampServer).

| Parte | Dónde | Para qué |
|---|---|---|
| Panel web (E3) | `http://localhost:8000/` | Login con sesión, mantenedores, solicitudes, movimientos, usuarios y 20 reportes ORM. Sin Django Admin. |
| API interna v0 (E4) | `/api/v0/` | La usa el frontend React (CRUD de productos con JWT). |
| API externa v1 (E4) | `/api/v1/` | La usa la Sucursal MP Shop del compañero. |
| Frontend React (E4) | `http://localhost:5173/` | Consume `/api/v0/`. |

```
backend/
  config/        settings.py (MySQL), urls.py
  bodega/        modelos, API v0, API v1, integración con MP Shop, servicios de stock
  panel/         panel web E3: vistas con @login_required, formularios, plantillas, reportes.py
frontend/        React + Vite
```

## Inicio rápido (Windows)

1. Abrir **WampServer** y esperar el ícono verde.
2. Doble clic en **`EMPEZAR.bat`**. La primera vez instala todo y pregunta:
   - Base de datos: **Enter** (MySQL)
   - Usuario: **Enter** (root) · Clave: **Enter** (sin clave) · Puerto: **Enter** (3306)
3. Elegir el modo: **1** (dos PC, pide la IP del compañero) o **2** (todo en un PC).

## Usuarios

| Usuario | Contraseña | Puede |
|---|---|---|
| admin | Admin123! | Todo, incluida la mantención de usuarios |
| operador | Operador123! | Crear, editar y eliminar; aprobar y despachar solicitudes |
| consulta | Consulta123! | Solo ver (sirve para mostrar el acceso denegado) |
| sucursal_api | Sucursal123! | Usuario técnico de MP Shop para `/api/v1/` |

## Comandos manuales

```
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python scripts\crear_bd_mysql.py
python manage.py migrate
python manage.py poblar_datos
python manage.py runserver 0.0.0.0:8000
```

```
cd frontend
npm install
npm run dev
```

Variables de entorno opcionales: `DB_PASSWORD`, `DB_PORT`, `SUCURSAL_URL` (URL de MP Shop) y `DB_ENGINE=sqlite` para usar SQLite.

## Pruebas automáticas de la API

Con el backend encendido (y MP Shop, para los casos M):

```
python scripts\probar_api.py
```
