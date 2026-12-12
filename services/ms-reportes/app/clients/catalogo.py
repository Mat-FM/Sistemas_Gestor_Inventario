"""Llamadas a ms-catalogo (llamadas 6 y 7 de la Entrega 2)."""

import threading
import time

from flask import current_app

from app.clients.base import ClienteServicio

_cliente = ClienteServicio("ms-catalogo", "MS_CATALOGO_URL")

# Copia de la lista de productos para los reportes y el panel: la lista y hasta cuándo vale (reloj monotónico). Vive en la memoria del
# proceso, así que cada proceso de gunicorn lleva la suya.
_copia: dict = {"productos": None, "hasta": 0.0}
_candado = threading.Lock()


def categorias() -> list[dict]:
    """Todas las categorías y subcategorías, en una lista simple (GET /categorias no se pagina)."""
    return _cliente.get("/categorias")


def productos() -> list[dict]:
    """Todos los productos, pidiendo las páginas de 100 en 100. Siempre del momento: la usa la importación, que necesita ver los
    productos recién creados."""
    return _cliente.todas_las_paginas("/productos")


def productos_para_reportes() -> list[dict]:
    """La lista de productos para los reportes y el panel, reutilizada durante CATALOGO_CACHE_SEGUNDOS (Entrega 4).

    Cada reporte recorre todo el catálogo: con 15 000 productos son 150 páginas por petición, y con 50 usuarios ms-catalogo no da abasto.
    Los nombres, códigos y precios cambian poco, así que se reutilizan unos segundos; el stock (ms-inventario) siempre es del momento.
    Una sola petición a la vez la descarga: las demás esperan y usan la misma copia. Si la descarga falla no se guarda nada."""
    segundos = current_app.config["CATALOGO_CACHE_SEGUNDOS"]
    if segundos <= 0:
        return productos()
    with _candado:
        if _copia["productos"] is None or time.monotonic() >= _copia["hasta"]:
            _copia["productos"] = productos()
            _copia["hasta"] = time.monotonic() + segundos
        return list(_copia["productos"])


def reiniciar_copia() -> None:
    """Olvida la lista guardada. Lo usan las pruebas."""
    with _candado:
        _copia["productos"], _copia["hasta"] = None, 0.0


def crear_productos(filas: list[dict]) -> dict:
    """Carga masiva interna. No se reintenta: repetirla rechazaría como duplicadas las filas ya creadas."""
    return _cliente.post("/internas/productos/lote", {"filas": filas})
