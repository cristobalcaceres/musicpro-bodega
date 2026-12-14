import os
import sys

import requests

BASE = os.environ.get("BODEGA_BASE", "http://127.0.0.1:8000")
resultados = []


def caso(id_, nombre, resp, esperado):
    ok = resp.status_code == esperado
    resultados.append(ok)
    print(f"[{'OK ' if ok else 'FALLA'}] {id_} {nombre}: esperado {esperado}, obtenido {resp.status_code}")
    if not ok:
        print("       ", resp.text[:300])
    return resp


def login(usuario, password, version="v0"):
    return requests.post(f"{BASE}/api/{version}/auth/login/", json={"username": usuario, "password": password})


def main():
    r = caso("P01", "Login válido", login("operador", "Operador123!"), 200)
    h = {"Authorization": f"Bearer {r.json()['access']}"}
    caso("P01b", "Login incorrecto", login("operador", "mala"), 401)
    caso("P02", "Sin token", requests.get(f"{BASE}/api/v0/productos/"), 401)
    caso("P03", "Token inválido", requests.get(f"{BASE}/api/v0/productos/", headers={"Authorization": "Bearer abc.def.ghi"}), 401)
    caso("P04", "Listar productos", requests.get(f"{BASE}/api/v0/productos/", headers=h), 200)
    caso("P05", "Producto inexistente", requests.get(f"{BASE}/api/v0/productos/9999/", headers=h), 404)

    nuevo = {"sku": "PRB-001", "nombre": "Producto de prueba", "categoria": "Accesorios", "precio": 10000, "stock": 5, "stock_minimo": 2}
    for p in requests.get(f"{BASE}/api/v0/productos/?q=PRB-001", headers=h).json():
        requests.delete(f"{BASE}/api/v0/productos/{p['id']}/", headers=h)

    r = caso("P06", "Crear producto", requests.post(f"{BASE}/api/v0/productos/", json=nuevo, headers=h), 201)
    pid = r.json()["id"]
    caso("P07", "Crear inválido", requests.post(f"{BASE}/api/v0/productos/", json={**nuevo, "precio": -5}, headers=h), 400)
    caso("P08", "Actualizar completo (PUT)",
         requests.put(f"{BASE}/api/v0/productos/{pid}/", json={**nuevo, "nombre": "Producto editado", "stock": 9}, headers=h), 200)
    caso("P09", "Actualizar parcial (PATCH)", requests.patch(f"{BASE}/api/v0/productos/{pid}/", json={"stock": 2}, headers=h), 200)
    tc = login("consulta", "Consulta123!").json()["access"]
    caso("P11", "Usuario sin permiso elimina",
         requests.delete(f"{BASE}/api/v0/productos/{pid}/", headers={"Authorization": f"Bearer {tc}"}), 403)
    caso("P10", "Eliminar producto", requests.delete(f"{BASE}/api/v0/productos/{pid}/", headers=h), 204)
    caso("P12", "Consultar sesión", requests.get(f"{BASE}/api/v0/auth/me/", headers=h), 200)

    ts = login("sucursal_api", "Sucursal123!", "v1").json()["access"]
    hs = {"Authorization": f"Bearer {ts}"}
    caso("S01", "Catálogo para la sucursal", requests.get(f"{BASE}/api/v1/productos/", headers=hs), 200)
    caso("S02", "Stock por SKU", requests.get(f"{BASE}/api/v1/productos/stock/?sku=GUI-001&cantidad=2", headers=hs), 200)
    caso("S03", "Stock sin SKU", requests.get(f"{BASE}/api/v1/productos/stock/", headers=hs), 400)
    caso("S04", "SKU inexistente", requests.get(f"{BASE}/api/v1/productos/stock/?sku=NOEXISTE", headers=hs), 404)
    caso("S05", "Usuario interno en API externa", requests.get(f"{BASE}/api/v1/productos/", headers=h), 403)
    caso("S06", "Sin token en API externa", requests.get(f"{BASE}/api/v1/productos/"), 401)
    caso("S07", "Solicitud con stock insuficiente",
         requests.post(f"{BASE}/api/v1/solicitudes-productos/", headers=hs,
                       json={"codigo_solicitud_sucursal": "SR-PRUEBA-X", "sucursal": "Casa Matriz",
                             "items": [{"sku": "BAT-001", "cantidad": 999}]}), 409)

    caso("M01", "Stock crítico de MP Shop", requests.get(f"{BASE}/api/v0/sucursal/stock-critico/", headers=h), 200)
    caso("M02", "Solicitudes de MP Shop", requests.get(f"{BASE}/api/v0/sucursal/solicitudes/", headers=h), 200)

    print(f"\n{sum(resultados)}/{len(resultados)} casos correctos")
    sys.exit(0 if all(resultados) else 1)


if __name__ == "__main__":
    main()
