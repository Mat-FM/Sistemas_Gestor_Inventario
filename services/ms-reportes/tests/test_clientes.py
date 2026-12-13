"""RNF18 en las llamadas a los demás servicios: tiempo de espera, reintentos y cortacircuitos."""

import pytest
import requests
from flask import g

from app.clients import base, catalogo, proveedores
from app.clients.base import ServicioNoDisponible, llamadas_rapidas
from tests.simulacion import Respuesta, paginado


def test_cada_intento_usa_el_tiempo_de_espera_configurado(app, servicios, monkeypatch):
    usados = []
    original = servicios.__call__

    def con_espera(metodo, url, timeout=None, **resto):
        usados.append(timeout)
        return original(metodo, url, timeout=timeout, **resto)

    servicios.responder("/categorias", [])
    monkeypatch.setattr(requests, "request", con_espera)

    catalogo.categorias()

    assert usados == [3.0]


def test_una_consulta_se_reintenta_ante_5xx_y_se_recupera(app, servicios, sin_esperas):
    respuestas = iter([Respuesta(502), Respuesta(503), Respuesta(200, [{"id_categoria": 1}])])
    servicios.responder("/categorias", lambda llamada: next(respuestas))

    assert catalogo.categorias() == [{"id_categoria": 1}]
    assert sin_esperas == [0.2, 0.4]


def test_un_4xx_no_se_reintenta(app, servicios):
    servicios.responder("/categorias", Respuesta(400, {}))

    with pytest.raises(ServicioNoDisponible):
        catalogo.categorias()
    assert len(servicios.llamadas) == 1


def test_un_envio_no_idempotente_no_se_reintenta(app, servicios):
    servicios.responder("/internas/proveedores/lote", requests.Timeout("tardó más de 3 s"))

    with pytest.raises(ServicioNoDisponible):
        proveedores.crear_proveedores([{"nit": "1"}])
    assert len(servicios.llamadas) == 1


def test_una_respuesta_sin_json_es_un_servicio_no_disponible(app, servicios):
    servicios.responder("/categorias", Respuesta(200))

    with pytest.raises(ServicioNoDisponible):
        catalogo.categorias()


def test_un_listado_paginado_con_otra_forma_es_un_servicio_no_disponible(app, servicios):
    servicios.responder("/productos", {"sin": "datos"})

    with pytest.raises(ServicioNoDisponible):
        catalogo.productos()


def test_el_cortacircuitos_se_abre_tras_5_fallos_y_se_cierra_al_volver_a_responder(app, servicios, reloj):
    caido = True
    servicios.responder("/internas/proveedores/lote",
                        lambda llamada: Respuesta(500) if caido else Respuesta(200, {"creados": 0, "rechazados": []}))

    for _ in range(5):
        with pytest.raises(ServicioNoDisponible):
            proveedores.crear_proveedores([])
    assert len(servicios.llamadas) == 5

    # Abierto: falla sin llamar.
    with pytest.raises(ServicioNoDisponible):
        proveedores.crear_proveedores([])
    assert len(servicios.llamadas) == 5

    # Pasados 30 s se vuelve a probar; si responde, el contador vuelve a 0.
    reloj.ahora += base.SEGUNDOS_ABIERTO + 1
    caido = False
    assert proveedores.crear_proveedores([]) == {"creados": 0, "rechazados": []}
    assert base._cortacircuitos["ms-proveedores"]["fallos"] == 0


def test_cada_servicio_tiene_su_propio_cortacircuitos(app, servicios):
    servicios.responder("/internas/proveedores/lote", Respuesta(500))
    servicios.responder("/categorias", [])
    for _ in range(5):
        with pytest.raises(ServicioNoDisponible):
            proveedores.crear_proveedores([])

    assert catalogo.categorias() == []


def test_las_llamadas_rapidas_se_intentan_una_vez_con_plazo_corto(app, servicios, sin_esperas):
    servicios.responder("/categorias", Respuesta(503))

    with llamadas_rapidas(1.0):
        with pytest.raises(ServicioNoDisponible):
            catalogo.categorias()

    assert [llamada["timeout"] for llamada in servicios.llamadas] == [1.0]
    assert sin_esperas == []


def test_fuera_de_las_llamadas_rapidas_vuelve_rnf18(app, servicios, sin_esperas):
    with llamadas_rapidas(1.0):
        pass
    servicios.responder("/categorias", Respuesta(503))

    with pytest.raises(ServicioNoDisponible):
        catalogo.categorias()

    assert len(servicios.llamadas) == 4
    assert sin_esperas == [0.2, 0.4, 0.8]


# ---------------- Entrega 4: páginas en paralelo y copia del catálogo para los reportes ----------------

PRODUCTOS_250 = [{"id_producto": i, "codigo": f"P{i}"} for i in range(1, 251)]


def test_un_listado_de_varias_paginas_llega_completo_y_en_orden(app, servicios):
    servicios.responder("/productos", lambda llamada: paginado(PRODUCTOS_250, llamada))

    assert catalogo.productos() == PRODUCTOS_250
    paginas = sorted(int(llamada["params"]["pagina"]) for llamada in servicios.llamadas)
    assert paginas == [1, 2, 3]
    assert all(llamada["params"]["por_pagina"] == 100 for llamada in servicios.llamadas)


def test_un_listado_de_una_sola_pagina_no_pide_mas(app, servicios):
    servicios.responder("/productos", lambda llamada: paginado(PRODUCTOS_250[:40], llamada))

    assert len(catalogo.productos()) == 40
    assert len(servicios.llamadas) == 1


def test_si_una_pagina_falla_falla_todo_el_listado(app, servicios):
    def respuesta(llamada):
        return Respuesta(500) if llamada["params"]["pagina"] == 3 else paginado(PRODUCTOS_250, llamada)

    servicios.responder("/productos", respuesta)

    with pytest.raises(ServicioNoDisponible):
        catalogo.productos()


def test_las_paginas_pedidas_en_paralelo_conservan_el_contexto_de_la_peticion(app, servicios):
    """Cada hilo reenvía el X-Request-Id y la identidad, y respeta el plazo corto del panel."""
    servicios.responder("/productos", lambda llamada: paginado(PRODUCTOS_250, llamada))

    with app.test_request_context(headers={"X-User-Id": "7", "X-User-Rol": "CONTADOR"}):
        g.request_id = "id-de-prueba"
        with llamadas_rapidas(1.0):
            catalogo.productos()

    assert len(servicios.llamadas) == 3
    for llamada in servicios.llamadas:
        assert llamada["headers"]["X-Request-Id"] == "id-de-prueba"
        assert llamada["headers"]["X-User-Id"] == "7" and llamada["headers"]["X-User-Rol"] == "CONTADOR"
        assert llamada["timeout"] == 1.0


def test_los_reportes_reutilizan_la_lista_de_productos_durante_su_vigencia(app, servicios, reloj):
    servicios.responder("/productos", lambda llamada: paginado(PRODUCTOS_250, llamada))

    assert catalogo.productos_para_reportes() == PRODUCTOS_250
    assert catalogo.productos_para_reportes() == PRODUCTOS_250
    assert len(servicios.llamadas) == 3  # una sola descarga (3 páginas)

    reloj.ahora += 31  # vencida (30 s por defecto): se descarga otra vez
    catalogo.productos_para_reportes()
    assert len(servicios.llamadas) == 6


def test_una_descarga_fallida_no_se_guarda(app, servicios):
    caido = True
    servicios.responder("/productos", lambda llamada: Respuesta(500) if caido else paginado(PRODUCTOS_250, llamada))

    with pytest.raises(ServicioNoDisponible):
        catalogo.productos_para_reportes()
    caido = False
    assert catalogo.productos_para_reportes() == PRODUCTOS_250


def test_la_importacion_siempre_ve_los_productos_del_momento(app, servicios):
    servicios.responder("/productos", lambda llamada: paginado(PRODUCTOS_250[:10], llamada))

    catalogo.productos_para_reportes()
    catalogo.productos()
    catalogo.productos()
    assert len(servicios.llamadas) == 3  # la copia no se usa fuera de los reportes


def test_con_vigencia_cero_no_se_guarda_copia(app, servicios):
    app.config["CATALOGO_CACHE_SEGUNDOS"] = 0
    servicios.responder("/productos", lambda llamada: paginado(PRODUCTOS_250[:10], llamada))

    catalogo.productos_para_reportes()
    catalogo.productos_para_reportes()
    assert len(servicios.llamadas) == 2
