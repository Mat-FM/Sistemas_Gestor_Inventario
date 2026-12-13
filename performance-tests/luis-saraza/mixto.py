"""Pruebas M01 (carga), E01 (estrés) y S01 (capacidad): la MISMA mezcla de operaciones sobre ms-compras y ms-notificaciones, como pide la
guía del taller: GET predominante (~85 %) y POST minoritario (~15 %). Solo cambia cuántos usuarios, a qué ritmo entran y cuánto dura
(escenarios.py). Es la misma idea de las mezclas de Brayan y Mateo, con las operaciones de estos dos servicios.

Las escrituras son órdenes nuevas (sin recibirlas, para no llenar ms-inventario de movimientos) y avisos internos de orden recibida.
"""
import random

from locust import task

import comun
import compras
import notificaciones
from comun import UsuarioBase, orden_base, una_vez


class UsuarioMixto(UsuarioBase):
    abstract = True
    host = comun.host_de("compras")

    def on_start(self):
        super().on_start()
        datos = una_vez("compras-consultas", compras._datos_de_consulta)
        self.ordenes, self.con_recepciones = datos["ordenes"], datos["con_recepciones"]
        una_vez("notificaciones-sembradas", notificaciones._sembrar_notificaciones)

    # ---------- GET (18 de 21, ~86 %) ----------

    @task(4)
    def listar_ordenes(self):
        self.pedir("GET", f"/ordenes-compra?pagina={random.randint(1, 2)}&por_pagina=20", "GET /ordenes-compra", servicio="compras")

    @task(3)
    def detalle_orden(self):
        self.pedir("GET", f"/ordenes-compra/{random.choice(self.ordenes)}", "GET /ordenes-compra/{id}", servicio="compras")

    @task(2)
    def ordenes_por_estado(self):
        self.pedir("GET", f"/ordenes-compra?estado={random.choice(compras.ESTADOS)}", "GET /ordenes-compra?estado", servicio="compras")

    @task(2)
    def recepciones(self):
        self.pedir("GET", f"/ordenes-compra/{random.choice(self.con_recepciones)}/recepciones", "GET /ordenes-compra/{id}/recepciones",
                   servicio="compras")

    @task(1)
    def devoluciones(self):
        self.pedir("GET", "/devoluciones-proveedor", "GET /devoluciones-proveedor", servicio="compras")

    @task(3)
    def notificaciones(self):
        self.pedir("GET", "/notificaciones", "GET /notificaciones", servicio="notificaciones")

    @task(2)
    def sin_leer(self):
        self.pedir("GET", "/notificaciones?leida=false&por_pagina=20", "GET /notificaciones?leida=false", servicio="notificaciones")

    @task(1)
    def preferencia(self):
        self.pedir("GET", "/preferencias/mia", "GET /preferencias/mia", servicio="notificaciones")

    # ---------- POST (3 de 21, ~14 %) ----------

    @task(2)
    def crear_orden(self):
        self.pedir("POST", "/ordenes-compra", "POST /ordenes-compra", esperados=(201,), servicio="compras",
                   json=orden_base(cantidad=random.randint(1, 50)))

    @task(1)
    def aviso_orden_recibida(self):
        self.aviso_interno({"tipo": "ORDEN_RECIBIDA", "mensaje": "La orden OC-PERF se recibió completa.", "id_bodega": comun.ID_BODEGA})


class CargaMixta(UsuarioMixto):
    """M01: 50 usuarios en meseta, el comportamiento nominal frente a RNF06."""


class EstresMixto(UsuarioMixto):
    """E01: una rampa agresiva hasta 300 usuarios, para hallar el punto de quiebre y la meseta de rendimiento."""


class CapacidadMixta(UsuarioMixto):
    """S01: una carga cercana al máximo estable (~70 % de la meseta de E01), sostenida 60 min, para ver la tendencia en el tiempo."""
