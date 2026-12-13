"""Base de las llamadas a los demás servicios. Aplica RNF18, igual que ms-catalogo con ms-proveedores:

- Cada intento espera como máximo CALL_TIMEOUT_SECONDS (3 s), salvo la carga inicial de ms-inventario, que tiene un
  plazo proporcional a sus filas (ver app/clients/inventario.py).
- Solo las operaciones que no se duplican al repetirse se reintentan (las consultas y la carga inicial de
  ms-inventario, que lleva Idempotency-Key), hasta 3 veces, con esperas de 0,2, 0,4 y 0,8 s, ante un fallo de
  conexión o un error 5xx.
- Cortacircuitos: tras 5 llamadas fallidas seguidas a un servicio, durante 30 s no se le llama y se falla de
  inmediato. Después se vuelve a probar: si falla, se abre otra vez; si responde, el contador vuelve a 0.

El estado del cortacircuitos vive en la memoria del proceso, así que cada copia del servicio lleva el suyo.

Excepción: dentro de `llamadas_rapidas()` cada llamada se intenta una sola vez y con un plazo corto. La usa el panel de indicadores, que
debe responder antes de los 3 s del Gateway con lo que tenga aunque un servicio esté lento o caído.
"""

import contextvars
import logging
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager

import requests
from flask import current_app, g, has_request_context, request

from app.errores import ApiError
from app.registro import CABECERA

ESPERAS_REINTENTO = (0.2, 0.4, 0.8)
FALLOS_PARA_ABRIR = 5
SEGUNDOS_ABIERTO = 30
PAGINAS_EN_PARALELO = 8  # páginas de un listado que se piden a la vez (ver todas_las_paginas)

log = logging.getLogger(__name__)

# Por servicio: fallos seguidos y hasta cuándo está abierto (reloj monotónico).
_cortacircuitos: dict[str, dict] = {}

# Plazo de las llamadas rápidas (None: llamadas normales, con RNF18 completo). Es una variable de contexto: cada hilo de gunicorn
# atiende su propia petición y no ve el plazo de las demás.
_plazo_rapido: contextvars.ContextVar[float | None] = contextvars.ContextVar("plazo_rapido", default=None)


@contextmanager
def llamadas_rapidas(espera: float):
    """Dentro del bloque, cada llamada a otro servicio se intenta UNA sola vez y espera como máximo `espera` segundos.

    El Gateway espera como máximo 3 s por toda la respuesta. Con los reintentos de RNF18, un servicio lento (por ejemplo, ms-compras con
    su base caída tarda 5 s en responder 503) haría que el Gateway cortara antes de que el panel de indicadores respondiera con lo que sí
    tiene. Un fallo dentro del bloque cuenta igual para el cortacircuitos."""
    marca = _plazo_rapido.set(espera)
    try:
        yield
    finally:
        _plazo_rapido.reset(marca)


class ServicioNoDisponible(ApiError):
    """El servicio no respondió, respondió con un error 5xx, dio una respuesta no válida o el cortacircuitos está
    abierto. Si nadie la atrapa, responde 503 SERVICIO_NO_DISPONIBLE (los reportes); la importación la atrapa
    para guardarse como FALLIDA."""

    def __init__(self, servicio: str):
        super().__init__(503, "SERVICIO_NO_DISPONIBLE", f"{servicio} no responde. Intente de nuevo más tarde.")
        self.servicio = servicio


class DemasiadosElementos(Exception):
    """El listado tiene más elementos de los que se aceptan traer (ver `maximo` en todas_las_paginas)."""

    def __init__(self, total: int, maximo: int):
        super().__init__(f"{total} elementos, máximo {maximo}")
        self.total = total
        self.maximo = maximo


class ClienteServicio:
    def __init__(self, servicio: str, clave_url: str):
        self.servicio = servicio
        self.clave_url = clave_url

    def get(self, ruta: str, params: dict | None = None):
        """Consulta: se reintenta. Devuelve el JSON de una respuesta 200."""
        return self._json(self._llamar("GET", ruta, reintentar=True, params=params))

    def todas_las_paginas(self, ruta: str, params: dict | None = None, por_pagina: int = 100,
                          maximo: int | None = None) -> list:
        """Pide un listado paginado {datos, meta} y devuelve todos sus elementos, en orden. Con `maximo`, si el total que
        informa la primera página lo supera se lanza DemasiadosElementos sin pedir las demás.

        La primera página dice cuántas hay; las demás se piden a la vez, de PAGINAS_EN_PARALELO en PAGINAS_EN_PARALELO
        (Entrega 4: con un catálogo de 15 000 productos son 150 páginas, que en fila tardaban más que los 3 s del Gateway).
        Si alguna falla, falla todo el listado."""
        params = {**(params or {}), "por_pagina": por_pagina}
        primera = self.get(ruta, params={**params, "pagina": 1})
        todos = self._datos(primera, ruta)
        try:
            total = int(primera["meta"]["total"])
        except (KeyError, TypeError, ValueError):
            raise self._no_valida(ruta)
        if maximo is not None and total > maximo:
            raise DemasiadosElementos(total, maximo)
        restantes = range(2, -(-total // por_pagina) + 1)  # división redondeando hacia arriba
        if not restantes:
            return todos

        def pagina(numero: int) -> list:
            return self._datos(self.get(ruta, params={**params, "pagina": numero}), ruta)

        # Cada hilo corre con una copia del contexto de esta petición: la aplicación de Flask, el X-Request-Id, la identidad que
        # reenvía y, en el panel, el plazo de llamadas_rapidas.
        with ThreadPoolExecutor(max_workers=min(PAGINAS_EN_PARALELO, len(restantes))) as grupo:
            futuras = [grupo.submit(contextvars.copy_context().run, pagina, numero) for numero in restantes]
            try:
                for futura in futuras:
                    todos.extend(futura.result())
            except Exception:
                for futura in futuras:
                    futura.cancel()
                raise
        return todos

    def _datos(self, respuesta, ruta: str) -> list:
        try:
            datos = respuesta["datos"]
        except (KeyError, TypeError):
            raise self._no_valida(ruta)
        if not isinstance(datos, list):
            raise self._no_valida(ruta)
        return datos

    def _no_valida(self, ruta: str) -> "ServicioNoDisponible":
        log.error("respuesta_no_valida", extra={"contexto": {"destino": self.servicio, "ruta": ruta}})
        return ServicioNoDisponible(self.servicio)

    def post(self, ruta: str, cuerpo: dict, cabeceras: dict | None = None, reintentar: bool = False,
             espera: float | None = None):
        """Envío: solo se reintenta si el destino no lo duplica (reintentar=True). Devuelve el JSON de una respuesta 200.
        `espera` cambia el tiempo máximo de cada intento solo para esta llamada (por defecto CALL_TIMEOUT_SECONDS)."""
        return self._json(self._llamar("POST", ruta, reintentar=reintentar, json=cuerpo, headers=cabeceras or {},
                                       espera=espera))

    def _llamar(self, metodo: str, ruta: str, reintentar: bool, headers: dict | None = None,
                espera: float | None = None, **opciones):
        estado = _cortacircuitos.setdefault(self.servicio, {"fallos": 0, "abierto_hasta": 0.0})
        if time.monotonic() < estado["abierto_hasta"]:
            raise ServicioNoDisponible(self.servicio)

        url = current_app.config[self.clave_url].rstrip("/") + ruta
        cabeceras = dict(headers or {})
        # El mismo identificador de la petición, para seguirla en los registros de los dos servicios (RNF10).
        if has_request_context() and "request_id" in g:
            cabeceras[CABECERA] = g.request_id
        # La identidad que puso el Gateway se reenvía tal cual: ms-inventario la exige en toda escritura (X-User-Id con su rol).
        if has_request_context():
            for nombre in ("X-User-Id", "X-User-Rol"):
                if request.headers.get(nombre):
                    cabeceras[nombre] = request.headers[nombre]

        espera = espera or current_app.config["CALL_TIMEOUT_SECONDS"]
        rapido = _plazo_rapido.get()
        if rapido is not None:
            espera, reintentar = min(espera, rapido), False
        intentos = 1 + len(ESPERAS_REINTENTO) if reintentar else 1
        respuesta = None
        for intento in range(intentos):
            if intento > 0:
                time.sleep(ESPERAS_REINTENTO[intento - 1])
            try:
                respuesta = requests.request(metodo, url, headers=cabeceras, timeout=espera, **opciones)
            except requests.RequestException:
                respuesta = None
            # Un 4xx no se reintenta: repetir la misma petición daría el mismo resultado.
            if respuesta is not None and respuesta.status_code < 500:
                break

        if respuesta is None or respuesta.status_code >= 500:
            self._registrar_fallo(estado, None if respuesta is None else respuesta.status_code)
            raise ServicioNoDisponible(self.servicio)

        estado["fallos"] = 0
        return respuesta

    def _json(self, respuesta: requests.Response):
        """Solo una respuesta 200 con JSON es válida; cualquier otra cosa se trata como servicio no disponible."""
        try:
            if respuesta.status_code == 200:
                return respuesta.json()
        except ValueError:
            pass
        log.error("respuesta_no_valida", extra={"contexto": {"destino": self.servicio, "estado": respuesta.status_code}})
        raise ServicioNoDisponible(self.servicio)

    def _registrar_fallo(self, estado: dict, codigo: int | None) -> None:
        estado["fallos"] += 1
        log.error("servicio_no_disponible", extra={"contexto": {
            "destino": self.servicio, "estado": codigo, "fallos_seguidos": estado["fallos"]}})
        if estado["fallos"] >= FALLOS_PARA_ABRIR:
            estado["abierto_hasta"] = time.monotonic() + SEGUNDOS_ABIERTO
            log.warning("cortacircuitos_abierto", extra={"contexto": {
                "destino": self.servicio, "segundos": SEGUNDOS_ABIERTO}})


def reiniciar_cortacircuitos() -> None:
    """Deja todos los cortacircuitos cerrados. Lo usan las pruebas."""
    _cortacircuitos.clear()
