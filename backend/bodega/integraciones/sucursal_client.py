import logging

import requests
from django.conf import settings
from django.core.cache import cache

logger = logging.getLogger("bodega")
CLAVE_CACHE_TOKEN = "sucursal_access_token"


class SucursalError(Exception):

    def __init__(self, mensaje, status=502, codigo_externo=None, detalle=None):
        super().__init__(mensaje)
        self.mensaje = mensaje
        self.status = status
        self.codigo_externo = codigo_externo
        self.detalle = detalle

    def como_json(self):
        datos = {"error": self.mensaje, "codigo": self.status, "sistema_externo": "Sucursal MP Shop"}
        if self.codigo_externo:
            datos["codigo_externo"] = self.codigo_externo
        if self.detalle:
            datos["detalle"] = self.detalle
        return datos


class SucursalClient:
    def __init__(self):
        conf = settings.SUCURSAL_API
        self.base_url = conf["BASE_URL"]
        self.login_path = conf["LOGIN_PATH"]
        self.usuario = conf["USUARIO"]
        self.password = conf["PASSWORD"]
        self.timeout = conf["TIMEOUT"]

    def _obtener_token(self, forzar=False):
        token = None if forzar else cache.get(CLAVE_CACHE_TOKEN)
        if token:
            return token
        try:
            r = requests.post(
                self.base_url + self.login_path,
                json={"username": self.usuario, "password": self.password},
                timeout=self.timeout,
            )
        except requests.RequestException as e:
            logger.warning("La sucursal no responde al login: %s", e)
            raise SucursalError("El sistema de la Sucursal no está disponible.", status=503)
        if r.status_code != 200:
            raise SucursalError("La Sucursal rechazó las credenciales de Bodega.", codigo_externo=r.status_code)
        token = (r.json() or {}).get("access")
        if not token:
            raise SucursalError("La Sucursal no entregó un token de acceso.")
        cache.set(CLAVE_CACHE_TOKEN, token, timeout=4 * 60)
        return token

    def _solicitar(self, metodo, ruta, json=None, params=None):
        for intento in (1, 2):
            token = self._obtener_token(forzar=(intento == 2))
            try:
                r = requests.request(
                    metodo, self.base_url + ruta, json=json, params=params,
                    headers={"Authorization": f"Bearer {token}"}, timeout=self.timeout,
                )
            except requests.RequestException as e:
                logger.warning("Error de red con la Sucursal (%s %s): %s", metodo, ruta, e)
                raise SucursalError("El sistema de la Sucursal no está disponible.", status=503)
            if r.status_code == 401 and intento == 1:
                continue
            return self._procesar(r)
        return None

    def _procesar(self, r):
        try:
            datos = r.json() if r.content else {}
        except ValueError:
            datos = {}
        if 200 <= r.status_code < 300:
            return datos
        if r.status_code == 401:
            raise SucursalError("La Sucursal rechazó el token de Bodega (401).", codigo_externo=401)
        if r.status_code == 403:
            raise SucursalError("La Sucursal no autoriza a Bodega para este servicio (403).", codigo_externo=403)
        if r.status_code in (400, 404, 409):
            mensaje = datos.get("error") if isinstance(datos, dict) else None
            raise SucursalError(
                mensaje or "La Sucursal rechazó la solicitud.",
                status=r.status_code, codigo_externo=r.status_code,
                detalle=datos.get("detalle") if isinstance(datos, dict) else None,
            )
        raise SucursalError("Error en el sistema de la Sucursal.", codigo_externo=r.status_code)

    def solicitudes_reposicion(self, estado=None):
        return self._solicitar("GET", "/api/v1/solicitudes-reposicion/", params={"estado": estado} if estado else None)

    def stock_critico(self, umbral=None):
        return self._solicitar("GET", "/api/v1/productos/stock-critico/", params={"umbral": umbral} if umbral else None)

    def enviar_aviso_despacho(self, codigo_solicitud, numero_despacho, transportista, items, observacion=""):
        return self._solicitar(
            "POST",
            "/api/v1/avisos-despacho/",
            json={
                "codigo_solicitud": codigo_solicitud,
                "numero_despacho": numero_despacho,
                "transportista": transportista,
                "observacion": observacion,
                "items": items,
            },
        )
