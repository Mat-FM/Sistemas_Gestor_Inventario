#!/usr/bin/env python3
"""Genera las tablas de la documentación de la API (capítulo 4) a partir de las fuentes del repositorio.

Fuentes (así el documento no se desfasa del código):
  - api-gateway/config/gateway_routes.php  -> método, ruta pública y roles de las 66 reglas reenviadas;
  - api-gateway/openapi.yaml               -> las 12 operaciones que atiende el propio Gateway;
  - services/<servicio>/openapi.*          -> descripción y códigos de respuesta de cada operación.

Uso (PyYAML es lo único que hace falta):
  python3 generar_api.py <raíz del repositorio> <carpeta de salida>
"""
import json
import re
import sys
from pathlib import Path

import yaml

RAIZ = Path(sys.argv[1]).resolve()
SALIDA = Path(sys.argv[2]).resolve()

ROLES = {"ADM": "ADM", "OPE": "OPE", "VEN": "VEN", "CON": "CON"}
SERVICIOS = [
    ("ms-catalogo", "ms-catalogo (Laravel)", "services/ms-catalogo/openapi.yaml", "Tabla 7"),
    ("ms-proveedores", "ms-proveedores (Laravel)", "services/ms-proveedores/openapi.yaml", "Tabla 8"),
    ("ms-inventario", "ms-inventario (Express)", "services/ms-inventario/openapi.yaml", "Tabla 9"),
    ("ms-compras", "ms-compras (Express)", "services/ms-compras/openapi.yaml", "Tabla 10"),
    ("ms-notificaciones", "ms-notificaciones (Flask)", "services/ms-notificaciones/openapi.json", "Tabla 11"),
    ("ms-reportes", "ms-reportes (Flask)", "services/ms-reportes/openapi.yaml", "Tabla 12"),
]
# Roles de las 12 operaciones propias del Gateway (Tabla 6 de la Entrega 2).
PROPIAS = {
    ("POST", "/api/auth/login"): "Público",
    ("POST", "/api/auth/logout"): "Autenticado",
    ("GET", "/api/auth/me"): "Autenticado",
    ("PUT", "/api/auth/contrasena"): "Autenticado",
}


def cargar(ruta):
    return yaml.safe_load((RAIZ / ruta).read_text(encoding="utf-8"))


def esc(texto):
    """Escapa un texto corrido para LaTeX."""
    texto = str(texto).replace("\\", "\\textbackslash{}")
    for a, b in {"&": "\\&", "%": "\\%", "$": "\\$", "#": "\\#", "_": "\\_", "{": "\\{", "}": "\\}", "~": "\\textasciitilde{}", "^": "\\textasciicircum{}"}.items():
        texto = texto.replace(a, b)
    return texto


def ruta_tt(ruta):
    """Ruta en monoespaciada, con puntos de corte tras cada barra."""
    cuerpo = esc(ruta).replace("/", "/\\allowbreak{}")
    return "\\texttt{" + cuerpo + "}"


def normalizar(ruta):
    return re.sub(r"\{[^}]+\}", "{}", ruta)


def reglas_del_gateway():
    texto = (RAIZ / "api-gateway/config/gateway_routes.php").read_text(encoding="utf-8")
    patron = re.compile(r"\['metodo' => '(\w+)', 'ruta' => '([^']+)', 'servicio' => '([\w-]+)', 'roles' => (\[[^\]]*\]|Roles::TODOS)\]")
    reglas = []
    for metodo, ruta, servicio, roles in patron.findall(texto):
        if roles == "Roles::TODOS":
            lista = "Todos"
        else:
            lista = ", ".join(ROLES[r] for r in re.findall(r"Roles::(\w+)", roles))
        reglas.append((servicio, metodo, "/" + ruta, lista))
    return reglas


def codigos_de_error(operacion):
    cods = [c for c in operacion.get("responses", {}) if str(c).startswith(("4", "5")) and str(c) not in ("401", "500")]
    return ", ".join(sorted(str(c) for c in cods)) or "—"


def encabezado(titulo, etiqueta, nota):
    return (
        f"\\begin{{longtable}}{{@{{}}p{{1.35cm}}p{{5.35cm}}p{{1.75cm}}p{{5.2cm}}p{{2.2cm}}@{{}}}}\n"
        f"\\caption{{{titulo}}}\\label{{{etiqueta}}}\\\\\n\\toprule\n"
        "\\textbf{Método} & \\textbf{Ruta pública} & \\textbf{Roles} & \\textbf{Qué hace} & \\textbf{Errores}\\\\\n\\midrule\n\\endfirsthead\n"
        "\\toprule\n\\textbf{Método} & \\textbf{Ruta pública} & \\textbf{Roles} & \\textbf{Qué hace} & \\textbf{Errores}\\\\\n\\midrule\n\\endhead\n"
        f"\\midrule\n\\multicolumn{{5}}{{r}}{{\\footnotesize\\emph{{continúa en la página siguiente}}}}\\\\\n\\endfoot\n"
        f"\\bottomrule\n\\multicolumn{{5}}{{p{{16.4cm}}}}{{\\footnotesize\\emph{{{nota}}}}}\\\\\n\\endlastfoot\n"
    )


def main():
    SALIDA.mkdir(parents=True, exist_ok=True)
    reglas = reglas_del_gateway()
    por_servicio = {}
    for servicio, metodo, ruta, roles in reglas:
        por_servicio.setdefault(servicio, []).append((metodo, ruta, roles))

    cuentas = {"reglas": len(reglas)}
    salida = []

    # --- Gateway (operaciones propias) ---
    gw = cargar("api-gateway/openapi.yaml")
    filas = []
    for ruta, ops in gw["paths"].items():
        for metodo, op in ops.items():
            if metodo not in ("get", "post", "put", "patch", "delete"):
                continue
            if not ruta.startswith("/api"):
                continue
            metodo = metodo.upper()
            roles = PROPIAS.get((metodo, ruta), "ADM")
            filas.append((metodo, ruta, roles, op.get("summary", ""), codigos_de_error(op)))
    cuentas["gateway_propias"] = len(filas)
    t = encabezado("Operaciones que atiende el propio API Gateway (Tabla 6 de la Entrega 2).", "tab:api-gateway",
                   "ADM: administrador. «Autenticado»: cualquier usuario con sesión. Los códigos 401 y 500 pueden darse en toda ruta y no se repiten.")
    for metodo, ruta, roles, resumen, errores in filas:
        t += f"{metodo} & {ruta_tt(ruta)} & {esc(roles)} & {esc(resumen)} & {esc(errores)}\\\\\n"
    t += "\\end{longtable}\n"
    salida.append(("gateway", t))

    # --- Microservicios ---
    internas = []
    for clave, titulo, ruta_spec, tabla in SERVICIOS:
        spec = cargar(ruta_spec)
        indice = {}
        for ruta, ops in spec["paths"].items():
            for metodo, op in ops.items():
                if metodo in ("get", "post", "put", "patch", "delete"):
                    indice[(metodo.upper(), normalizar(ruta))] = op
                    if ruta.startswith("/internas"):
                        internas.append((clave, metodo.upper(), ruta, op.get("summary", "")))
        t = encabezado(f"Rutas públicas de {titulo} ({tabla} de la Entrega 2).", f"tab:api-{clave}",
                       "Ruta pública = prefijo /api + ruta interna del servicio. Roles: ADM administrador, OPE operador de bodega, VEN vendedor, CON contador.")
        faltan = []
        for metodo, ruta, roles in por_servicio.get(clave, []):
            op = indice.get((metodo, normalizar("/" + ruta.lstrip("/"))))
            if op is None:
                faltan.append((metodo, ruta))
                resumen, errores = "(sin descripción en el OpenAPI)", "—"
            else:
                resumen, errores = op.get("summary", ""), codigos_de_error(op)
            t += f"{metodo} & {ruta_tt('/api' + ruta)} & {esc(roles)} & {esc(resumen)} & {esc(errores)}\\\\\n"
        t += "\\end{longtable}\n"
        cuentas[clave] = len(por_servicio.get(clave, []))
        if faltan:
            print(f"AVISO {clave}: sin entrada en el OpenAPI: {faltan}", file=sys.stderr)
        salida.append((clave, t))

    # --- Rutas internas ---
    t = ("\\begin{longtable}{@{}p{2.8cm}p{1.4cm}p{6.2cm}p{6cm}@{}}\n\\caption{Rutas internas, que solo llaman otros servicios y que el Gateway no publica.}\\label{tab:api-internas}\\\\\n\\toprule\n"
         "\\textbf{Servicio} & \\textbf{Método} & \\textbf{Ruta interna} & \\textbf{Qué hace}\\\\\n\\midrule\n\\endfirsthead\n"
         "\\toprule\n\\textbf{Servicio} & \\textbf{Método} & \\textbf{Ruta interna} & \\textbf{Qué hace}\\\\\n\\midrule\n\\endhead\n\\bottomrule\n\\endlastfoot\n")
    for servicio, metodo, ruta, resumen in internas:
        t += f"\\texttt{{{esc(servicio)}}} & {metodo} & {ruta_tt(ruta)} & {esc(resumen)}\\\\\n"
    t += "\\end{longtable}\n"
    cuentas["internas"] = len(internas)
    salida.append(("internas", t))

    for nombre, contenido in salida:
        (SALIDA / f"api-{nombre}.tex").write_text(contenido, encoding="utf-8")

    # Totales de operaciones documentadas en cada OpenAPI (para el texto del capítulo)
    totales = {}
    for clave, _t, ruta_spec, _tab in SERVICIOS + [("api-gateway", "", "api-gateway/openapi.yaml", "")]:
        spec = cargar(ruta_spec)
        totales[clave] = sum(1 for ops in spec["paths"].values() for m in ops if m in ("get", "post", "put", "patch", "delete"))
    cuentas["operaciones_openapi"] = totales
    (SALIDA / "cuentas.json").write_text(json.dumps(cuentas, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(cuentas, ensure_ascii=False))


main()
