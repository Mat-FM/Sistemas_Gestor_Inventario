"""Comparación antes/después de una optimización del Gateway (Entrega 4: «comparación antes/después de optimizaciones»).

El problema que se mide: el límite de peticiones del Gateway guarda su contador en la tabla `cache` de MySQL (`CACHE_STORE=database`, para que
las réplicas lo compartan: RNF05). Cuando varias peticiones crean a la vez la misma clave, MySQL aborta una con `SQLSTATE 1213 Deadlock found`
y el Gateway respondía `500 ERROR_INTERNO` a una petición válida. El arreglo (PR #33, `DatabaseStoreConReintento`) reintenta el contador.

Se mide con tres pruebas de las 15 (las que más peticiones concurrentes hacen contra ese contador): G02 (el Gateway con su base, sin otro
servicio de por medio), M01 (la mezcla, 50 usuarios) y E01 (la mezcla con la rampa de estrés hasta 300 usuarios).

Uso (dentro del contenedor de Locust, igual que ejecutar.py; ver README):
    python comparacion.py antes      # corre G02, M01 y E01 con el Gateway ANTERIOR al arreglo -> results/comparacion-antes/
    python comparacion.py despues    # lo mismo con el Gateway actual -> results/comparacion-despues/
    python comparacion.py limites    # solo E01, con Apache y MySQL con los topes subidos (experimento, no cambia el repositorio) -> results/comparacion-limites/
    python comparacion.py informe    # escribe COMPARACION.md con las mediciones

Para que la comparación sea válida, entre «antes» y «despues» solo cambia la imagen del Gateway: la misma pila, el mismo equipo, los mismos
usuarios, el mismo ritmo de llegada y la misma duración. Variables: PERF_COMPARACION_VERSION (qué versión del Gateway se mide; se anota en
el informe). Si existe `results/comparacion-<fase>/deadlocks.json` (o, si no existe, lo calcula de `gateway.log`, el registro del Gateway que guarda la campaña), el informe
también cuenta los deadlocks reales y las respuestas 500.

Segundo experimento (`limites`): el Gateway atiende como máximo ~150 usuarios a la vez porque Apache (`mpm_prefork`) llega a sus 150 procesos
y MySQL admite 151 conexiones. Se repite E01 en una copia temporal con los dos topes subidos (Apache a 300 y MySQL a 600) y se compara con
el E01 normal de la medición «despues». No es una optimización aplicada al repositorio: es la medición que sustenta la recomendación.
"""
import csv
import json
import os
import sys
from datetime import datetime
from pathlib import Path

import ejecutar
import resumen
from escenarios import ESCENARIOS

AQUI = Path(__file__).resolve().parent
PRUEBAS = ["G02", "M01", "E01"]
PRUEBAS_POR_FASE = {"antes": PRUEBAS, "despues": PRUEBAS, "limites": ["E01"]}
P95_MAXIMO_MS = 2000
ERRORES_MAXIMO = 0.01


def medir(fase):
    carpeta = AQUI / "results" / f"comparacion-{fase}"
    carpeta.mkdir(parents=True, exist_ok=True)
    ejecutar.RESULTADOS = carpeta  # el mismo ejecutor de las 15 pruebas, guardando en la carpeta de esta fase
    for escenario in (e for e in ESCENARIOS if e["id"] in PRUEBAS_POR_FASE[fase]):
        ejecutar.correr(escenario, rapido=False)
    datos = {"fecha": datetime.now().strftime("%Y-%m-%d %H:%M"), "version": os.environ.get("PERF_COMPARACION_VERSION", "sin declarar"),
             "entorno": os.environ.get("PERF_ENTORNO", "sin declarar")}
    (carpeta / "fase.json").write_text(json.dumps(datos, ensure_ascii=False), encoding="utf-8")


def leer_csv(archivo):
    if not archivo.exists():
        return []
    with archivo.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def total(fase, prueba):
    filas = leer_csv(AQUI / "results" / f"comparacion-{fase}" / f"{prueba}_stats.csv")
    return next((fila for fila in filas if fila["Name"] == "Aggregated"), None)


def cifras(fila):
    peticiones = float(fila["Request Count"])
    return {"peticiones": int(peticiones), "fallos": int(float(fila["Failure Count"])),
            "errores": float(fila["Failure Count"]) / peticiones * 100 if peticiones else 0.0,
            "mediana": float(fila["Median Response Time"]), "p95": float(fila["95%"]), "p99": float(fila["99%"]),
            "maximo": float(fila["Max Response Time"]), "rps": float(fila["Requests/s"])}


def cambio(antes, despues, mas_es_mejor=False):
    if antes == 0:
        return "—"
    porcentaje = (despues - antes) / antes * 100
    mejora = porcentaje > 0 if mas_es_mejor else porcentaje < 0
    return f"{porcentaje:+.0f} %" + (" ✔" if mejora and abs(porcentaje) >= 5 else "")


def contar_registro(archivo):
    """Cuenta en el registro JSON del Gateway (`docker logs`) las respuestas 500, los deadlocks que llegaron al cliente y los reintentados.

    - `respuestas_500`: líneas `peticion` con `estado` 500.
    - `reintentos`: avisos `deadlock_reintentado` (el arreglo reintentó la escritura del contador).
    - `deadlocks_sin_resolver`: errores «Deadlock found» (1213) que NO son un aviso de reintento: el error llegó hasta la petición. Se
      busca el texto del error y no el número 1213 suelto, que aparece por casualidad en identificadores y fechas.
    """
    cuentas = {"respuestas_500": 0, "deadlocks_sin_resolver": 0, "reintentos": 0}
    for linea in archivo.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            dato = json.loads(linea)
        except ValueError:
            dato = None
        if not isinstance(dato, dict):  # línea que no es JSON (p. ej. un error de PHP o de Apache)
            if "Deadlock found" in linea:
                cuentas["deadlocks_sin_resolver"] += 1
            continue
        mensaje = dato.get("message")
        contexto = dato.get("context") if isinstance(dato.get("context"), dict) else {}
        if mensaje == "deadlock_reintentado":
            cuentas["reintentos"] += 1
        elif mensaje == "peticion":
            if contexto.get("estado") == 500:
                cuentas["respuestas_500"] += 1
        elif isinstance(mensaje, str) and "Deadlock found" in mensaje:
            cuentas["deadlocks_sin_resolver"] += 1
    return cuentas


def deadlocks(fase):
    """Cuentas de la fase: de `deadlocks.json` si existe y, si no, calculadas del `gateway.log` que dejó la campaña."""
    carpeta = AQUI / "results" / f"comparacion-{fase}"
    archivo = carpeta / "deadlocks.json"
    if archivo.exists():
        return json.loads(archivo.read_text(encoding="utf-8"))
    registro = carpeta / "gateway.log"
    if not registro.exists():
        return None
    cuentas = contar_registro(registro)
    archivo.write_text(json.dumps(cuentas), encoding="utf-8")
    return cuentas


def historial_de(fase, prueba):
    filas = [f for f in leer_csv(AQUI / "results" / f"comparacion-{fase}" / f"{prueba}_stats_history.csv") if f["Name"] == "Aggregated"]
    return [f for f in filas if (resumen.numero(f, "Requests/s") or 0) > 0 and resumen.numero(f, "95%")]


def seccion_limites():
    """E01 normal (la medición «despues») frente a E01 con Apache y MySQL con los topes subidos."""
    base, subido = total("despues", "E01"), total("limites", "E01")
    if not base or not subido:
        return []
    filas = {"normal": historial_de("despues", "E01"), "subido": historial_de("limites", "E01")}
    a, d = cifras(base), cifras(subido)
    usuarios = {k: max((resumen.numero(f, "User Count") or 0) for f in v) if v else 0 for k, v in filas.items()}
    pico = {k: max((resumen.numero(f, "Requests/s") or 0) for f in v) if v else 0 for k, v in filas.items()}
    lineas = ["", "## Experimento: subir los topes de Apache y MySQL (no aplicado al repositorio)", "",
              "E01 (rampa hasta 300 usuarios, 5 min) con los topes normales (Apache 150 procesos, MySQL 151 conexiones) frente a una copia "
              "temporal con Apache en 300 procesos (`ServerLimit` y `MaxRequestWorkers`) y MySQL en 600 conexiones.", "",
              "| Métrica | Topes normales | Topes subidos | Cambio |", "|---|---|---|---|",
              f"| Peticiones | {a['peticiones']} | {d['peticiones']} | {cambio(a['peticiones'], d['peticiones'], mas_es_mejor=True)} |",
              f"| Errores | {a['fallos']} ({a['errores']:.3f} %) | {d['fallos']} ({d['errores']:.3f} %) | — |",
              f"| Mediana (ms) | {a['mediana']:.0f} | {d['mediana']:.0f} | {cambio(a['mediana'], d['mediana'])} |",
              f"| p95 (ms) | {a['p95']:.0f} | {d['p95']:.0f} | {cambio(a['p95'], d['p95'])} |",
              f"| p99 (ms) | {a['p99']:.0f} | {d['p99']:.0f} | {cambio(a['p99'], d['p99'])} |",
              f"| Petición más lenta (ms) | {a['maximo']:.0f} | {d['maximo']:.0f} | {cambio(a['maximo'], d['maximo'])} |",
              f"| Peticiones/s (promedio) | {a['rps']:.1f} | {d['rps']:.1f} | {cambio(a['rps'], d['rps'], mas_es_mejor=True)} |",
              f"| Peticiones/s (pico) | {pico['normal']:.1f} | {pico['subido']:.1f} | {cambio(pico['normal'], pico['subido'], mas_es_mejor=True)} |",
              f"| Usuarios alcanzados | {usuarios['normal']:.0f} | {usuarios['subido']:.0f} | — |", ""]
    for etiqueta, clave, fila in (("Topes normales", "normal", a), ("Topes subidos", "subido", d)):
        mesa = resumen.meseta_de_rendimiento(filas[clave], fila["maximo"]) if filas[clave] else ""
        lineas.append(f"- **{etiqueta}**: {mesa or 'sin meseta: las peticiones por segundo siguieron creciendo con los usuarios.'}")
    return lineas


def informe():
    fases = {f: json.loads((AQUI / "results" / f"comparacion-{f}" / "fase.json").read_text(encoding="utf-8")) for f in ("antes", "despues")}
    lineas = [
        "# Comparación antes/después del arreglo de los deadlocks del Gateway — Brayan Collazos", "",
        "Generado con `comparacion.py`. Pruebas G02 (Gateway con su base MySQL, 50 usuarios, 5 min), M01 (mezcla, 50 usuarios, 10 min) y E01 "
        "(mezcla con rampa de estrés hasta 300 usuarios, 5 min), todas por el Gateway. Entre las dos mediciones solo cambia la imagen del "
        "Gateway: **antes** es la versión anterior al PR #33 y **después** la actual, con `DatabaseStoreConReintento`.", "",
        "| | Antes | Después |", "|---|---|---|",
        f"| Fecha | {fases['antes']['fecha']} | {fases['despues']['fecha']} |",
        f"| Versión del Gateway | {fases['antes']['version']} | {fases['despues']['version']} |",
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
            ("Errores (500)", f"{a['fallos']} ({a['errores']:.3f} %)", f"{d['fallos']} ({d['errores']:.3f} %)", "—"),
            ("Mediana (ms)", f"{a['mediana']:.0f}", f"{d['mediana']:.0f}", cambio(a["mediana"], d["mediana"])),
            ("p95 (ms)", f"{a['p95']:.0f}", f"{d['p95']:.0f}", cambio(a["p95"], d["p95"])),
            ("p99 (ms)", f"{a['p99']:.0f}", f"{d['p99']:.0f}", cambio(a["p99"], d["p99"])),
            ("Máximo (ms)", f"{a['maximo']:.0f}", f"{d['maximo']:.0f}", cambio(a["maximo"], d["maximo"])),
            ("Peticiones/s", f"{a['rps']:.1f}", f"{d['rps']:.1f}", cambio(a["rps"], d["rps"], mas_es_mejor=True)),
            ("RNF06", cumple(a), cumple(d), ""),
        ]
        for i, (metrica, x, y, z) in enumerate(filas):
            lineas.append(f"| {prueba if i == 0 else ''} | {metrica} | {x} | {y} | {z} |")
    antes, despues = deadlocks("antes"), deadlocks("despues")
    if antes and despues:
        lineas += ["", "## Lo que dicen los registros del Gateway", "",
                   "| | Antes | Después |", "|---|---|---|",
                   f"| Respuestas 500 (`ERROR_INTERNO`) | {antes['respuestas_500']} | {despues['respuestas_500']} |",
                   f"| `1213 Deadlock found` sin resolver | {antes['deadlocks_sin_resolver']} | {despues['deadlocks_sin_resolver']} |",
                   f"| Deadlocks reintentados (`deadlock_reintentado`) | {antes['reintentos']} | {despues['reintentos']} |"]
    lineas += seccion_limites()
    (AQUI / "COMPARACION.md").write_text("\n".join(lineas) + "\n", encoding="utf-8")
    print("COMPARACION.md escrito")


if __name__ == "__main__":
    fase = sys.argv[1] if len(sys.argv) > 1 else ""
    if fase in PRUEBAS_POR_FASE:
        medir(fase)
    elif fase == "informe":
        informe()
    else:
        sys.exit("Uso: python comparacion.py antes|despues|limites|informe")
