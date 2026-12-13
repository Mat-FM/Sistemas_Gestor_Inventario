#!/usr/bin/env python3
"""Convierte los resultados de las pruebas de rendimiento de Brayan (CSV de Locust) en tablas, datos de gráficas y macros de LaTeX.

Uso:
  python3 generar_rendimiento.py <performance-tests/brayan-collazos> <carpeta con los CSV> <carpeta de salida> [--cmp <carpeta con comparacion-*>]

- <carpeta con los CSV>: la `results/` de la campaña completa (o su copia).
- --cmp: la carpeta que contiene `comparacion-antes/`, `comparacion-despues/` y `comparacion-limites/` (por defecto, la misma).
Escribe en la carpeta de salida: tablas `.tex`, series `.csv` para pgfplots y `rend-datos.tex` con macros (\\newcommand) con las cifras
que cita el texto del capítulo; el capítulo define valores provisionales con \\providecommand, así que compila aunque falte algo.
"""
import argparse
import csv
import json
import statistics
import sys
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("perf")
ap.add_argument("resultados")
ap.add_argument("salida")
ap.add_argument("--cmp", default=None)
args = ap.parse_args()

PERF = Path(args.perf).resolve()
RES = Path(args.resultados).resolve()
SAL = Path(args.salida).resolve()
CMP = Path(args.cmp).resolve() if args.cmp else RES
SAL.mkdir(parents=True, exist_ok=True)

sys.path.insert(0, str(PERF))
import resumen  # noqa: E402  (código del propio repositorio)
from escenarios import ESCENARIOS  # noqa: E402

resumen.RESULTADOS = RES
MACROS = {}
AVISOS = []


TIP = {"carga": "carga", "estres": "estrés", "capacidad": "capac."}
VIA = {"gateway": "Gateway", "directo": "directo"}


def fmt(n, dec=0):
    """Número con separador de miles de espacio fino y coma decimal (es-CO)."""
    s = f"{n:,.{dec}f}".replace(",", "\u202f").replace(".", ",")
    return s


DIGITOS = str.maketrans("0123456789", "abcdefghij")


def sin_digitos(nombre):
    """LaTeX no admite dígitos en el nombre de una macro: G02 pasa a Gaac."""
    return nombre.translate(DIGITOS)


def macro(nombre, valor):
    MACROS[sin_digitos(nombre)] = valor


def esc(t):
    return str(t).replace("&", "\\&").replace("%", "\\%").replace("_", "\\_").replace("#", "\\#")


def csv_total(carpeta, id_):
    filas = resumen.leer_csv(carpeta / f"{id_}_stats.csv")
    return next((f for f in filas if f["Name"] == "Aggregated"), None)


def hist(carpeta, id_):
    filas = [f for f in resumen.leer_csv(carpeta / f"{id_}_stats_history.csv") if f["Name"] == "Aggregated"]
    return [f for f in filas if (resumen.numero(f, "Requests/s") or 0) > 0 and resumen.numero(f, "95%")]


def n(fila, col):
    return resumen.numero(fila, col) or 0


def fila_resultado(total):
    pet, err = n(total, "Request Count"), n(total, "Failure Count")
    return {
        "pet": pet, "err": err, "pct": (err / pet * 100) if pet else 0,
        "med": n(total, "Median Response Time"), "p95": n(total, "95%"), "p99": n(total, "99%"),
        "max": n(total, "Max Response Time"), "rps": n(total, "Requests/s"),
    }


# --------------------------------------------------------------------------- tabla de las 15 pruebas
def tabla15():
    filas, tot_pet, tot_err = [], 0, 0
    obligatorias = []
    for e in ESCENARIOS:
        t = csv_total(RES, e["id"])
        if not t:
            AVISOS.append(f"sin resultados de {e['id']}")
            continue
        r = fila_resultado(t)
        tot_pet += r["pet"]
        tot_err += r["err"]
        via = (RES / f"{e['id']}.via").read_text().strip() if (RES / f"{e['id']}.via").exists() else ("directo" if e["id"].startswith("I") else "gateway")
        veredicto = resumen.veredicto(e, t)
        if e["obligatorio"]:
            obligatorias.append(r["p95"])
        filas.append((e, r, via, veredicto))
    orden = {"carga": 0, "estres": 1, "capacidad": 2}
    lineas = [
        "{\\scriptsize\\setlength{\\tabcolsep}{3.2pt}",
        "\\begin{longtable}{@{}p{3.45cm}lllrrrrrrl@{}}",
        "\\caption{Resultados de las 15 pruebas de Brayan Collazos (campaña completa, duración definida de cada prueba).}\\label{tab:rend-brayan}\\\\",
        "\\toprule \\textbf{Prueba} & \\textbf{Tip.} & \\textbf{Vía} & \\textbf{Pet.} & \\textbf{Err.} & \\textbf{Med.} & \\textbf{p95} & \\textbf{p99} & \\textbf{Máx.} & \\textbf{Pet./s} & \\textbf{Resultado}\\\\\\midrule",
        "\\endfirsthead",
        "\\toprule \\textbf{Prueba} & \\textbf{Tip.} & \\textbf{Vía} & \\textbf{Pet.} & \\textbf{Err.} & \\textbf{Med.} & \\textbf{p95} & \\textbf{p99} & \\textbf{Máx.} & \\textbf{Pet./s} & \\textbf{Resultado}\\\\\\midrule",
        "\\endhead",
        "\\bottomrule \\multicolumn{11}{p{16.2cm}}{\\emph{Tiempos en ms. Err.: peticiones con error (porcentaje). CUMPLE marca las siete consultas obligatorias de RNF06; «dentro» las pruebas de referencia que también quedan bajo 2~s y 1~\\% de errores. E01 aplica una rampa de usuarios: su máximo refleja usuarios que esperan turno (sección~\\ref{sec:estres}).}}\\\\",
        "\\endlastfoot",
    ]
    for e, r, via, v in filas:
        corto = {"CUMPLE": "CUMPLE", "dentro del umbral": "dentro", "NO CUMPLE": "NO CUMPLE", "fuera del umbral": "fuera", "SIN DATOS": "sin datos"}.get(v, v)
        lineas.append(
            f"\\texttt{{{e['id']}}} {esc(e['clase'])} & {TIP.get(e['tipologia'], e['tipologia'])} & {VIA.get(via, via)} & {fmt(r['pet'])} & {fmt(r['err'])} ({fmt(r['pct'], 2)}\\,\\%) & "
            f"{fmt(r['med'])} & {fmt(r['p95'])} & {fmt(r['p99'])} & {fmt(r['max'])} & {fmt(r['rps'], 1)} & {corto}\\\\")
    lineas.append("\\end{longtable}}")
    (SAL / "rend-tabla15.tex").write_text("\n".join(lineas) + "\n", encoding="utf-8")
    macro("TotalPeticiones", fmt(tot_pet))
    macro("TotalErrores", fmt(tot_err))
    if obligatorias:
        macro("PTresMinObligatorias", fmt(min(obligatorias)))
        macro("PTresMaxObligatorias", fmt(max(obligatorias)))
        macro("NumObligatoriasCumplen", str(len(obligatorias)))
    # parámetros
    p = ["{\\small\\begin{longtable}{@{}lp{9.0cm}rrr@{}}",
         "\\caption{Parámetros de cada prueba (carga, estrés y capacidad según la guía del taller).}\\label{tab:rend-parametros}\\\\",
         "\\toprule \\textbf{ID} & \\textbf{Qué ejercita} & \\textbf{Usuarios} & \\textbf{Ingreso/s} & \\textbf{Duración}\\\\\\midrule\\endfirsthead",
         "\\toprule \\textbf{ID} & \\textbf{Qué ejercita} & \\textbf{Usuarios} & \\textbf{Ingreso/s} & \\textbf{Duración}\\\\\\midrule\\endhead\\bottomrule\\endlastfoot"]
    for e in ESCENARIOS:
        p.append(f"\\texttt{{{e['id']}}} & {esc(e['descripcion'])} & {e['usuarios']} & {e['tasa']} & {esc(e['duracion'].replace('m', ' min'))}\\\\")
    p.append("\\end{longtable}}")
    (SAL / "rend-parametros.tex").write_text("\n".join(p) + "\n", encoding="utf-8")


# --------------------------------------------------------------------------- estrés E01
def suavizar(valores, ventana=10):
    return [sum(valores[max(0, i - ventana + 1):i + 1]) / len(valores[max(0, i - ventana + 1):i + 1]) for i in range(len(valores))]


def estres():
    filas = hist(RES, "E01")
    t = csv_total(RES, "E01")
    if not filas or not t:
        AVISOS.append("sin historial de E01")
        return
    t0 = n(filas[0], "Timestamp")
    rps = [n(f, "Requests/s") for f in filas]
    suave = suavizar(rps)
    tope = max(suave)
    i = next(i for i, v in enumerate(suave) if v >= 0.95 * tope)
    usuarios_meseta = n(filas[i], "User Count")
    max_usuarios = max(n(f, "User Count") for f in filas)
    with (SAL / "rend-e01.csv").open("w", encoding="utf-8") as f:
        f.write("t,usuarios,rps,p95\n")
        for k, fila in enumerate(filas):
            if k % 2 == 0:
                f.write(f"{n(fila, 'Timestamp') - t0:.0f},{n(fila, 'User Count'):.0f},{suave[k]:.2f},{n(fila, '95%'):.0f}\n")
    r = fila_resultado(t)
    macro("EUsuariosMax", fmt(max_usuarios))
    macro("EMesetaUsuarios", fmt(usuarios_meseta))
    macro("EMesetaRps", fmt(suave[i], 1))
    macro("EMesetaSegundos", fmt(n(filas[i], "Timestamp") - t0))
    macro("ERpsMax", fmt(max(suave), 1))
    macro("EPeticiones", fmt(r["pet"]))
    macro("EErrores", fmt(r["err"]))
    macro("EPTres", fmt(r["p95"]))
    macro("EMaxMs", fmt(r["max"]))
    macro("EMaxSeg", fmt(r["max"] / 1000))
    macro("EPuntoDeQuiebre", "no se quebró" if "No se quebró" in resumen.punto_de_quiebre(filas) else "se quebró")
    macro("EMesetaSegundosInt", str(int(n(filas[i], "Timestamp") - t0)))
    macro("EMesetaX", str(int(usuarios_meseta)))


# --------------------------------------------------------------------------- capacidad S01
def capacidad():
    filas = hist(RES, "S01")
    t = csv_total(RES, "S01")
    if not filas or not t:
        AVISOS.append("sin historial de S01")
        return
    usuarios = max(n(f, "User Count") for f in filas)
    meseta = [f for f in filas if n(f, "User Count") >= usuarios]
    decimo = max(len(meseta) // 10, 1)
    ini, fin = meseta[:decimo], meseta[-decimo:]
    p_i, p_f = resumen.promedio(ini, "95%"), resumen.promedio(fin, "95%")
    r_i, r_f = resumen.promedio(ini, "Requests/s"), resumen.promedio(fin, "Requests/s")
    r = fila_resultado(t)
    macro("SUsuarios", fmt(usuarios))
    macro("SPeticiones", fmt(r["pet"]))
    macro("SErrores", fmt(r["err"]))
    macro("SPTres", fmt(r["p95"]))
    macro("SMaxSegCap", fmt(r["max"] / 1000, 1))
    macro("SPInicio", fmt(p_i))
    macro("SPFinal", fmt(p_f))
    macro("SRpsInicio", fmt(r_i, 1))
    macro("SRpsFinal", fmt(r_f, 1))
    cambio = (p_f - p_i) / p_i * 100 if p_i else 0
    macro("SCambioP", f"{cambio:+.0f}".replace("+", "+").replace(".", ","))
    macro("SLectura", "estable" if abs(cambio) < 20 else ("se degrada con el tiempo" if cambio > 0 else "mejora con el tiempo"))
    # serie por minuto
    t0 = n(filas[0], "Timestamp")
    por_min = {}
    for f in filas:
        por_min.setdefault(int((n(f, "Timestamp") - t0) // 60), []).append(f)
    # lectura robusta: medianas por minuto (un tramo ruidoso no es una tendencia) y picos
    import statistics
    serie = {m: (resumen.promedio(v, "95%"), resumen.promedio(v, "Requests/s")) for m, v in por_min.items()}
    minutos = sorted(m for m in serie if m >= 5 and m < max(serie))  # sin la rampa ni el minuto parcial final
    if len(minutos) >= 10:
        mitad = len(minutos) // 2
        med_a = statistics.median(serie[m][0] for m in minutos[:mitad])
        med_b = statistics.median(serie[m][0] for m in minutos[mitad:])
        macro("SMedA", fmt(med_a))
        macro("SMedB", fmt(med_b))
        macro("SMinutosPrimera", f"{minutos[0]}--{minutos[mitad - 1]}")
        macro("SMinutosSegunda", f"{minutos[mitad]}--{minutos[-1]}")
        picos = [m for m in minutos if serie[m][0] > 3 * med_a]
        macro("SPicos", str(len(picos)))
        macro("SMinutosTotal", str(len(minutos)))
        macro("SPicoMax", fmt(max(serie[m][0] for m in minutos)))
        macro("SPrimerPico", str(picos[0]) if picos else "---")
        rps_tipico = statistics.median(serie[m][1] for m in minutos)
        macro("SRpsTipico", fmt(rps_tipico, 1))
        # peor ventana de 4 minutos seguidos
        ventanas = [(sum(serie[m][0] for m in range(a, a + 4)) / 4, a) for a in minutos if all(m in serie for m in range(a, a + 4))]
        if ventanas:
            p_v, a = max(ventanas)
            macro("SPeorVentana", f"{a}--{a + 3}")
            macro("SPeorVentanaP95", fmt(p_v))
            macro("SPeorVentanaRps", fmt(sum(serie[m][1] for m in range(a, a + 4)) / 4, 1))
            # contraste con contenedores que la mezcla no usa (compras, proveedores y reportes)
            import datetime as dt
            t_ini = n(filas[0], "Timestamp")
            ociosos = {"db-ms-compras", "db-ms-reportes", "db-ms-proveedores"}
            dentro, fuera = [], []
            for r_ in resumen.leer_csv(RES / "recursos.csv"):
                nombre = r_["contenedor"].replace("gi-prueba-", "").rsplit("-1", 1)[0]
                if nombre not in ociosos:
                    continue
                tt = dt.datetime.fromisoformat(r_["momento"]).timestamp()
                m = int((tt - t_ini) // 60)
                if m < 5 or m > max(serie) - 1:
                    continue
                (dentro if a <= m <= a + 3 else fuera).append(float(r_["cpu"].rstrip("%") or 0))
            if dentro and fuera:
                macro("SOciososVentana", fmt(statistics.mean(dentro), 1))
                macro("SOciososResto", fmt(statistics.mean(fuera), 1))
    with (SAL / "rend-s01.csv").open("w", encoding="utf-8") as f:
        f.write("minuto,p95,rps\n")
        for m in sorted(por_min):
            f.write(f"{m},{resumen.promedio(por_min[m], '95%'):.0f},{resumen.promedio(por_min[m], 'Requests/s'):.1f}\n")


# --------------------------------------------------------------------------- recursos
def memoria_legible(texto):
    """«651.6MiB» pasa a «651,6 MiB»."""
    import re
    m = re.match(r"([0-9.]+)\s*([A-Za-z]+)", texto)
    return f"{m.group(1).replace('.', ',')} {m.group(2)}" if m else texto


def recursos():
    filas = resumen.leer_csv(RES / "recursos.csv")
    if not filas:
        AVISOS.append("sin recursos.csv")
        return
    por = resumen.muestras_de_recursos(filas)
    res = []
    for nombre, m in por.items():
        cpus = sorted(c for c, _ in m)
        res.append((nombre, statistics.median(cpus), max(cpus), max(m, key=lambda x: x[0])[1].split(" / ")[0]))
    res.sort(key=lambda r: -r[1])
    corto = lambda s: s.replace("gi-prueba-", "").replace("-1", "")
    l = ["\\begin{table}[H]\\centering\\small",
         "\\caption{CPU y memoria de los contenedores con más uso durante toda la campaña (100~\\% equivale a un núcleo; sin las muestras imposibles que \\cod{docker stats} da al crear o destruir un contenedor).}\\label{tab:rend-recursos}",
         "\\begin{tabular}{@{}lrrr@{}}\\toprule \\textbf{Contenedor} & \\textbf{CPU mediana (\\%)} & \\textbf{CPU máx. (\\%)} & \\textbf{Memoria en el pico}\\\\\\midrule"]
    for nombre, med, mx, mem in res[:9]:
        l.append(f"\\texttt{{{esc(corto(nombre))}}} & {fmt(med, 1)} & {fmt(mx, 1)} & {esc(memoria_legible(mem))}\\\\")
    l.append("\\bottomrule\\end{tabular}\\end{table}")
    (SAL / "rend-recursos.tex").write_text("\n".join(l) + "\n", encoding="utf-8")
    gw = next((r for r in res if r[0].endswith("api-gateway-1")), None)
    if gw:
        macro("GwCpuMediana", fmt(gw[1], 0))
        macro("GwCpuMax", fmt(gw[2], 0))


# --------------------------------------------------------------------------- comparación antes / después
def comparar():
    antes, despues = CMP / "comparacion-antes", CMP / "comparacion-despues"
    if not (antes.exists() and despues.exists()):
        AVISOS.append("sin comparacion-antes/despues")
        return
    for id_ in ("G02", "M01", "E01"):
        base = csv_total(RES, id_)
        if base:
            macro(f"Base{id_}P95", fmt(fila_resultado(base)["p95"]))
    pruebas = [("G02", "G02 (usuarios y roles, 50 usuarios, 5 min)"), ("M01", "M01 (carga mixta, 50 usuarios, 10 min)"),
               ("E01", "E01 (estrés hasta 300 usuarios, 5 min)")]
    l = ["{\\small\\begin{longtable}{@{}p{3.2cm}lrrr@{}}",
         "\\caption{Comparación antes y después de la corrección del \\emph{deadlock} del contador de límite del Gateway, sobre la misma pila, una fase tras otra (la base de datos crece entre las dos).}\\label{tab:rend-antes-despues}\\\\",
         "\\toprule \\textbf{Prueba} & \\textbf{Métrica} & \\textbf{Antes} & \\textbf{Después} & \\textbf{Cambio}\\\\\\midrule\\endfirsthead",
         "\\toprule \\textbf{Prueba} & \\textbf{Métrica} & \\textbf{Antes} & \\textbf{Después} & \\textbf{Cambio}\\\\\\midrule\\endhead\\bottomrule\\endlastfoot"]
    for id_, titulo in pruebas:
        a, d = csv_total(antes, id_), csv_total(despues, id_)
        if not a or not d:
            continue
        ra, rd = fila_resultado(a), fila_resultado(d)
        def cam(x, y, dec=0):
            if not x:
                return "---"
            return f"{(y - x) / x * 100:+.0f}\\,\\%".replace(".", ",")
        l.append(f"\\multirow{{6}}{{3.1cm}}{{{esc(titulo)}}} & Peticiones & {fmt(ra['pet'])} & {fmt(rd['pet'])} & {cam(ra['pet'], rd['pet'])}\\\\")
        l.append(f" & Errores & {fmt(ra['err'])} ({fmt(ra['pct'], 2)}\\,\\%) & {fmt(rd['err'])} ({fmt(rd['pct'], 2)}\\,\\%) & ---\\\\")
        l.append(f" & Mediana (ms) & {fmt(ra['med'])} & {fmt(rd['med'])} & {cam(ra['med'], rd['med'])}\\\\")
        l.append(f" & p95 (ms) & {fmt(ra['p95'])} & {fmt(rd['p95'])} & {cam(ra['p95'], rd['p95'])}\\\\")
        l.append(f" & p99 (ms) & {fmt(ra['p99'])} & {fmt(rd['p99'])} & {cam(ra['p99'], rd['p99'])}\\\\")
        l.append(f" & Peticiones/s & {fmt(ra['rps'], 1)} & {fmt(rd['rps'], 1)} & {cam(ra['rps'], rd['rps'])}\\\\\\midrule")
        macro(f"Ant{id_}P95", fmt(ra["p95"]))
        macro(f"Des{id_}P95", fmt(rd["p95"]))
        macro(f"Ant{id_}Err", fmt(ra["err"]))
        macro(f"Des{id_}Err", fmt(rd["err"]))
        macro(f"Ant{id_}Pet", fmt(ra["pet"]))
        macro(f"Des{id_}Pet", fmt(rd["pet"]))
        macro(f"Ant{id_}Rps", fmt(ra["rps"], 1))
        macro(f"Des{id_}Rps", fmt(rd["rps"], 1))
    l.append("\\end{longtable}}")
    (SAL / "rend-antes-despues.tex").write_text("\n".join(l) + "\n", encoding="utf-8")
    # deadlocks
    da = (antes / "deadlocks.json")
    dd = (despues / "deadlocks.json")
    if da.exists() and dd.exists():
        a, d = json.loads(da.read_text()), json.loads(dd.read_text())
        for clave, nombre in (("respuestas_500", "R500"), ("deadlocks_sin_resolver", "DeadSin"), ("reintentos", "Reint")):
            macro(f"Ant{nombre}", fmt(a.get(clave, 0)))
            macro(f"Des{nombre}", fmt(d.get(clave, 0)))
        t = ["\\begin{table}[H]\\centering\\small",
             "\\caption{Lo que muestra el registro del Gateway durante las tres pruebas de cada fase (G02, M01 y E01).}\\label{tab:rend-deadlocks}",
             "\\begin{tabular}{@{}p{8.2cm}rr@{}}\\toprule \\textbf{Indicador del registro} & \\textbf{Antes} & \\textbf{Después}\\\\\\midrule",
             f"Respuestas \\texttt{{500}} (\\texttt{{ERROR\\_INTERNO}}) & {fmt(a['respuestas_500'])} & {fmt(d['respuestas_500'])}\\\\",
             f"Errores \\texttt{{1213 Deadlock}} que llegaron a la petición & {fmt(a['deadlocks_sin_resolver'])} & {fmt(d['deadlocks_sin_resolver'])}\\\\",
             f"Avisos \\texttt{{deadlock\\_reintentado}} (el reintento los resolvió) & {fmt(a['reintentos'])} & {fmt(d['reintentos'])}\\\\",
             "\\bottomrule\\end{tabular}\\end{table}"]
        (SAL / "rend-deadlocks.tex").write_text("\n".join(t) + "\n", encoding="utf-8")
    else:
        AVISOS.append("sin deadlocks.json en antes/despues")


# --------------------------------------------------------------------------- experimento de límites
def limites():
    base, subido = CMP / "comparacion-despues", CMP / "comparacion-limites"
    if not (base.exists() and subido.exists()):
        AVISOS.append("sin comparacion-limites")
        return
    out, series = {}, {}
    for nombre, carpeta in (("normal", base), ("subido", subido)):
        filas, t = hist(carpeta, "E01"), csv_total(carpeta, "E01")
        if not filas or not t:
            return
        t0 = n(filas[0], "Timestamp")
        rps = suavizar([n(f, "Requests/s") for f in filas])
        tope = max(rps)
        i = next(i for i, v in enumerate(rps) if v >= 0.95 * tope)
        with (SAL / f"lim-e01-{nombre}.csv").open("w", encoding="utf-8") as f:
            f.write("t,usuarios,rps\n")
            for k, fila in enumerate(filas):
                if k % 2 == 0:
                    f.write(f"{n(fila, 'Timestamp') - t0:.0f},{n(fila, 'User Count'):.0f},{rps[k]:.2f}\n")
        out[nombre] = (fila_resultado(t), n(filas[i], "User Count"), rps[i], tope, max(n(f, "User Count") for f in filas))
        series[nombre] = [(n(fila, "Timestamp") - t0, n(fila, "User Count"), rps[k]) for k, fila in enumerate(filas) if k % 2 == 0]
    (r1, u1, v1, t1, m1), (r2, u2, v2, t2, m2) = out["normal"], out["subido"]
    def sostenido(serie):
        tope_u = max(u for _, u, _ in serie)
        pts = [r for _, u, r in serie if u >= tope_u]
        med = statistics.median(pts)
        resto = [r for r in pts if r <= 1.4 * med]
        return statistics.mean(resto), 2 * (len(pts) - len(resto))
    import statistics
    (s1, g1), (s2, g2) = sostenido(series["normal"]), sostenido(series["subido"])
    l = ["\\begin{table}[H]\\centering\\small",
         "\\caption{E01 con los límites normales y con Apache y MySQL subidos (experimento, no un cambio del repositorio).}\\label{tab:rend-limites}",
         "\\begin{tabular}{@{}p{6.4cm}rr@{}}\\toprule \\textbf{Métrica} & \\textbf{Límites normales} & \\textbf{Límites subidos}\\\\\\midrule",
         f"Procesos de Apache / conexiones de MySQL & 150 / 151 & 300 / 600\\\\",
         f"Ritmo sostenido con {fmt(m1)} usuarios (pet./s) & {fmt(s1, 1)} & {fmt(s2, 1)}\\\\",
         f"Máximo en una ráfaga (pet./s, media de 10 s) & {fmt(t1, 1)} & {fmt(t2, 1)}\\\\",
         f"Segundos por encima de 1,4 veces el ritmo sostenido & {fmt(g1)} & {fmt(g2)}\\\\",
         f"Peticiones completadas & {fmt(r1['pet'])} & {fmt(r2['pet'])}\\\\",
         f"Errores & {fmt(r1['err'])} ({fmt(r1['pct'], 2)}\\,\\%) & {fmt(r2['err'])} ({fmt(r2['pct'], 2)}\\,\\%)\\\\",
         f"p95 (ms) & {fmt(r1['p95'])} & {fmt(r2['p95'])}\\\\",
         f"Petición más lenta (s) & {fmt(r1['max'] / 1000, 1)} & {fmt(r2['max'] / 1000, 1)}\\\\",
         "\\bottomrule\\end{tabular}\\end{table}"]
    (SAL / "rend-limites.tex").write_text("\n".join(l) + "\n", encoding="utf-8")
    macro("LimMesetaRpsNormal", fmt(v1, 1))
    macro("LimMesetaRpsSubido", fmt(v2, 1))
    macro("LimMesetaUsrNormal", fmt(u1))
    macro("LimMesetaUsrSubido", fmt(u2))
    macro("LimErrSubido", fmt(r2["err"]))
    macro("LimErrPctSubido", fmt(r2["pct"], 2))
    macro("LimMaxSegSubido", fmt(r2["max"] / 1000, 1))
    macro("LimMaxSegNormal", fmt(r1["max"] / 1000, 1))
    macro("LimMaxRpsNormal", fmt(t1, 1))
    macro("LimMaxRpsSubido", fmt(t2, 1))
    macro("LimSostNormal", fmt(s1, 1))
    macro("LimSostSubido", fmt(s2, 1))
    macro("LimRafagaSeg", fmt(g2))
    macro("LimP99Normal", fmt(r1["p99"] / 1000, 1))
    macro("LimP99Subido", fmt(r2["p99"] / 1000, 1))
    macro("LimMedNormal", fmt(r1["med"]))
    macro("LimMedSubido", fmt(r2["med"]))
    macro("LimPetNormal", fmt(r1["pet"]))
    macro("LimPetSubido", fmt(r2["pet"]))
    macro("LimP95Normal", fmt(r1["p95"]))
    macro("LimP95Subido", fmt(r2["p95"]))
    macro("LimMasPet", fmt((r2["pet"] / r1["pet"] - 1) * 100))


def entorno():
    for e in ESCENARIOS:
        p = RES / f"{e['id']}.params.json"
        if p.exists():
            d = json.loads(p.read_text(encoding="utf-8"))
            ver = d.get("locust_version") or d.get("locust") or ""
            if ver:
                macro("LocustVersion", esc(ver))
                break


tabla15()
estres()
capacidad()
recursos()
comparar()
limites()
entorno()

(SAL / "rend-datos.tex").write_text(
    "% Generado por herramientas/generar_rendimiento.py: no editar a mano.\n" +
    "".join(f"\\providecommand{{\\{k}}}{{}}\\renewcommand{{\\{k}}}{{{v}}}\n" for k, v in sorted(MACROS.items())), encoding="utf-8")
# Valores de reserva para que el documento compile aunque falte una parte de la campaña (se ven marcados).
NUMERICOS = {"EMesetaSegundosInt": "0", "ERpsMax": "1", "EMesetaX": "0"}
USADOS = ["TotalPeticiones", "TotalErrores", "PTresMinObligatorias", "PTresMaxObligatorias", "EUsuariosMax", "EMesetaUsuarios", "EMesetaRps",
          "EMesetaSegundos", "EPeticiones", "EErrores", "EPTres", "EMaxSeg", "EPuntoDeQuiebre", "SUsuarios", "SPeticiones", "SErrores", "SPTres",
          "SPInicio", "SPFinal", "AntR500", "DesR500", "AntDeadSin", "DesDeadSin", "AntReint", "DesReint", "AntM01Err", "AntE01Err", "AntG02P95", "DesG02P95", "AntM01P95", "DesM01P95", "AntE01P95", "DesE01P95", "BaseG02P95", "BaseM01P95", "BaseE01P95", "LimSostNormal", "LimSostSubido", "LimRafagaSeg", "LimP99Normal", "LimP99Subido", "LimMedNormal", "LimMedSubido", "LimPetNormal", "LimPetSubido", "LimP95Normal", "LimP95Subido", "LimMasPet", "LimMaxSegNormal", "LimMaxSegSubido", "LimMaxRpsSubido", "SMaxSegCap", "SMedA", "SMedB", "SMinutosPrimera", "SMinutosSegunda", "SPicos", "SMinutosTotal", "SPicoMax", "SPrimerPico", "SRpsTipico", "SPeorVentana", "SPeorVentanaP95", "SPeorVentanaRps", "SOciososVentana", "SOciososResto", "SRpsInicio", "SRpsFinal", "SCambioP", "SLectura", "GwCpuMediana", "GwCpuMax"] + list(NUMERICOS)
(SAL / "rend-pendientes.tex").write_text(
    "% Generado por herramientas/generar_rendimiento.py: valores de reserva (\\providecommand no pisa los reales).\n" +
    "".join(f"\\providecommand{{\\{sin_digitos(k)}}}{{{NUMERICOS.get(k, chr(92) + 'textbf{[pendiente]}')}}}\n" for k in USADOS), encoding="utf-8")
(SAL / "rend-nombres.txt").write_text("\n".join(sorted(MACROS)) + "\n", encoding="utf-8")
for a in AVISOS:
    print("AVISO:", a, file=sys.stderr)
print(f"{len(MACROS)} macros; archivos en {SAL}")
