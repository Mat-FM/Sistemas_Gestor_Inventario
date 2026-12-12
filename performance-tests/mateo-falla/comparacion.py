"""Comparación antes/después de una optimización de ms-reportes (Entrega 4: «comparación antes/después de optimizaciones»).

El problema que se mide: ms-reportes recorre TODO el catálogo en cada reporte, pidiendo las páginas de ms-catalogo una tras otra, así que
su tiempo crece con el número de productos (ver «Lo que mostraron» en README.md). Por eso la comparación se hace con un catálogo grande
y con las tres pruebas de consulta de reportes (R01, R02 y R03), que son las que lo recorren.

Uso (dentro del contenedor de Locust, igual que ejecutar.py; ver README):
    python comparacion.py antes      # crea el catálogo grande si falta y corre R01-R03 -> results/comparacion-antes/
    python comparacion.py despues    # lo mismo con la imagen optimizada -> results/comparacion-despues/
    python comparacion.py informe    # escribe COMPARACION.md con las dos mediciones

Para que la comparación sea válida, entre «antes» y «despues» solo cambia la imagen de ms-reportes: la misma pila, los mismos datos,
el mismo equipo, los mismos usuarios y la misma duración. Variables: PERF_COMPARACION_PRODUCTOS (tamaño del catálogo, por defecto 15000)
y PERF_COMPARACION_VERSION (qué versión de ms-reportes se mide; se anota en el informe).
"""
import csv
import json
import os
import sys
from datetime import datetime
from pathlib import Path

import requests

import comun
import ejecutar
from escenarios import ESCENARIOS

AQUI = Path(__file__).resolve().parent
PRUEBAS = ["R01", "R02", "R03"]
PRODUCTOS = int(os.environ.get("PERF_COMPARACION_PRODUCTOS", "15000"))
FILAS_POR_LOTE = 100
P95_MAXIMO_MS = 2000
ERRORES_MAXIMO = 0.01


def total_de_productos():
    return comun.preparar("catalogo", "GET", "/productos?por_pagina=1")["meta"]["total"]


def catalogo_grande():
    """Completa el catálogo hasta PRODUCTOS con la carga masiva interna (la misma de K04). No cuenta en la medición."""
    actuales = total_de_productos()
    if actuales >= PRODUCTOS:
        return actuales
    corrida = comun.sufijo()
    categoria = comun.preparar("catalogo", "POST", "/categorias", json={"nombre": f"PERF comparación {corrida}"})["id_categoria"]
    faltan = PRODUCTOS - actuales
    for inicio in range(0, faltan, FILAS_POR_LOTE):
        filas = [{"codigo": f"CMP-{corrida}-{i}", "nombre": f"Producto de comparación {i}", "descripcion": None, "id_categoria": categoria,
                  "unidad_medida": "UNIDAD", "precio": 1000 + i} for i in range(inicio, min(inicio + FILAS_POR_LOTE, faltan))]
        respuesta = requests.post(comun.url_interna("catalogo", "/internas/productos/lote"), json={"filas": filas},
                                  timeout=comun.TIEMPO_PREPARACION_S)
        if respuesta.status_code >= 400 or respuesta.json().get("creados") != len(filas):
            raise RuntimeError(f"La carga del catálogo falló: {respuesta.status_code} {respuesta.text[:200]}")
    return total_de_productos()


def medir(fase):
    carpeta = AQUI / "results" / f"comparacion-{fase}"
    carpeta.mkdir(parents=True, exist_ok=True)
    productos = catalogo_grande()
    print(f"Catálogo: {productos} productos", flush=True)
    ejecutar.RESULTADOS = carpeta  # el mismo ejecutor de las 15 pruebas, guardando en la carpeta de esta fase
    for escenario in (e for e in ESCENARIOS if e["id"] in PRUEBAS):
        ejecutar.correr(escenario, rapido=False)
    datos = {"fecha": datetime.now().strftime("%Y-%m-%d %H:%M"), "productos": productos,
             "version": os.environ.get("PERF_COMPARACION_VERSION", "sin declarar"), "entorno": os.environ.get("PERF_ENTORNO", "sin declarar")}
    (carpeta / "fase.json").write_text(json.dumps(datos, ensure_ascii=False), encoding="utf-8")


def total(fase, prueba):
    archivo = AQUI / "results" / f"comparacion-{fase}" / f"{prueba}_stats.csv"
    if not archivo.exists():
        return None
    with archivo.open(encoding="utf-8") as f:
        return next((fila for fila in csv.DictReader(f) if fila["Name"] == "Aggregated"), None)


def cifras(fila):
    peticiones = float(fila["Request Count"])
    return {"peticiones": int(peticiones), "errores": float(fila["Failure Count"]) / peticiones * 100 if peticiones else 0.0,
            "mediana": float(fila["Median Response Time"]), "p95": float(fila["95%"]), "p99": float(fila["99%"]),
            "rps": float(fila["Requests/s"])}


def cambio(antes, despues, mas_es_mejor=False):
    if antes == 0:
        return "—"
    porcentaje = (despues - antes) / antes * 100
    mejora = porcentaje > 0 if mas_es_mejor else porcentaje < 0
    return f"{porcentaje:+.0f} %" + (" ✔" if mejora and abs(porcentaje) >= 5 else "")


def informe():
    fases = {f: json.loads((AQUI / "results" / f"comparacion-{f}" / "fase.json").read_text(encoding="utf-8")) for f in ("antes", "despues")}
    lineas = [
        "# Comparación antes/después de la optimización de ms-reportes — Mateo Falla", "",
        "Generado con `comparacion.py`. Pruebas de consulta de reportes R01, R02 y R03 (50 usuarios, 5/s, 5 min, por el Gateway) sobre un "
        "**catálogo grande**, donde ms-reportes debe recorrer todas las páginas de ms-catalogo en cada reporte. Entre las dos mediciones "
        "solo cambia la imagen de ms-reportes.", "",
        "| | Antes | Después |", "|---|---|---|",
        f"| Fecha | {fases['antes']['fecha']} | {fases['despues']['fecha']} |",
        f"| Versión de ms-reportes | {fases['antes']['version']} | {fases['despues']['version']} |",
        f"| Productos en el catálogo | {fases['antes']['productos']} | {fases['despues']['productos']} |",
        f"| Entorno | {fases['antes']['entorno']} | {fases['despues']['entorno']} |", "",
        "Criterio RNF06: p95 < 2000 ms y errores < 1 %.", "",
        "| Prueba | Métrica | Antes | Después | Cambio |", "|---|---|---|---|---|",
    ]
    for prueba in PRUEBAS:
        a, d = total("antes", prueba), total("despues", prueba)
        if not a or not d:
            lineas.append(f"| {prueba} | sin datos | | | |")
            continue
        a, d = cifras(a), cifras(d)
        cumple = lambda c: "CUMPLE" if c["p95"] < P95_MAXIMO_MS and c["errores"] < ERRORES_MAXIMO * 100 else "NO CUMPLE"
        filas = [
            ("Peticiones", f"{a['peticiones']}", f"{d['peticiones']}", cambio(a["peticiones"], d["peticiones"], mas_es_mejor=True)),
            ("Errores", f"{a['errores']:.2f} %", f"{d['errores']:.2f} %", "—"),
            ("Mediana (ms)", f"{a['mediana']:.0f}", f"{d['mediana']:.0f}", cambio(a["mediana"], d["mediana"])),
            ("p95 (ms)", f"{a['p95']:.0f}", f"{d['p95']:.0f}", cambio(a["p95"], d["p95"])),
            ("p99 (ms)", f"{a['p99']:.0f}", f"{d['p99']:.0f}", cambio(a["p99"], d["p99"])),
            ("Peticiones/s", f"{a['rps']:.1f}", f"{d['rps']:.1f}", cambio(a["rps"], d["rps"], mas_es_mejor=True)),
            ("RNF06", cumple(a), cumple(d), ""),
        ]
        for i, (metrica, x, y, z) in enumerate(filas):
            lineas.append(f"| {prueba if i == 0 else ''} | {metrica} | {x} | {y} | {z} |")
    (AQUI / "COMPARACION.md").write_text("\n".join(lineas) + "\n", encoding="utf-8")
    print("COMPARACION.md escrito")


if __name__ == "__main__":
    fase = sys.argv[1] if len(sys.argv) > 1 else ""
    if fase in ("antes", "despues"):
        medir(fase)
    elif fase == "informe":
        informe()
    else:
        sys.exit("Uso: python comparacion.py antes|despues|informe")
