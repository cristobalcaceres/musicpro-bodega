import os
import sys

import pymysql

nombre = os.environ.get("DB_NAME", "bodega_musicpro")
try:
    con = pymysql.connect(
        host=os.environ.get("DB_HOST", "127.0.0.1"),
        port=int(os.environ.get("DB_PORT", "3306")),
        user=os.environ.get("DB_USER", "root"),
        password=os.environ.get("DB_PASSWORD", ""),
    )
except pymysql.MySQLError as e:
    print(f"No se pudo conectar a MySQL/MariaDB: {e}")
    print("Revisa que el servicio esté encendido (XAMPP/Laragon/MySQL) y el usuario/clave.")
    sys.exit(1)

with con.cursor() as cur:
    cur.execute("SELECT VERSION()")
    version = cur.fetchone()[0]
    print(f"Conectado a {version}")
    cur.execute(f"DROP DATABASE IF EXISTS `{nombre}`")
    cur.execute(
        f"CREATE DATABASE IF NOT EXISTS `{nombre}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
    )
print(f"Base de datos '{nombre}' lista.")
con.close()
