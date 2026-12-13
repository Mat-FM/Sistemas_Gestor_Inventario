#!/usr/bin/env python3
"""Genera las tablas de las bitácoras de IA (capítulo 7) a partir de:

  - bitacoras-ia/entrega-3-borrador.md : filas de la Entrega 3 de Brayan, Luis y Mateo (tablas de las secciones 2, 2.1 y 4);
  - las filas de las Entregas 1, 2 y 4 transcritas aquí de los PDF de cada entrega y de los archivos de Mateo y Luis.

Uso: python3 generar_bitacoras.py <raíz del repositorio> <carpeta de salida>
Escribe `bit-e1.tex`, `bit-e2.tex`, `bit-e3-<integrante>.tex`, `bit-e4-<integrante>.tex` y `bit-resumen.tex` (conteos por integrante y nivel).
"""
import re
import sys
from collections import Counter
from pathlib import Path

RAIZ = Path(sys.argv[1]).resolve()
SAL = Path(sys.argv[2]).resolve()
SAL.mkdir(parents=True, exist_ok=True)

BRAYAN = "Brayan David Collazos Escobedo"
LUIS = "Luis Alejandro Saraza Marín"
MATEO = "Mateo Falla Muñoz"


# --------------------------------------------------------------------------- texto -> LaTeX
ESC = {"&": "\\&", "%": "\\%", "$": "\\$", "#": "\\#", "_": "\\_", "{": "\\{", "}": "\\}", "~": "\\textasciitilde{}", "^": "\\textasciicircum{}"}


def plano(t):
    t = t.replace("\\", "\\textbackslash{}")
    t = "".join(ESC.get(c, c) for c in t)
    t = t.replace("→", "$\\rightarrow$").replace("≈", "$\\approx$").replace("≥", "$\\geq$").replace("≤", "$\\leq$")
    t = re.sub(r"(?<=\d)\s%", "~\\%", t) if False else t
    return t


def codigo(t):
    # monoespaciado con puntos de corte tras / y _ para que no desborde la celda
    s = "".join(ESC.get(c, c) for c in t.replace("\\", "\\textbackslash{}"))
    s = s.replace("/", "/\\allowbreak{}").replace("\\_", "\\_\\allowbreak{}")
    return "\\cod{" + s + "}"


def inline(t):
    """Markdown mínimo (negrita, cursiva y código) a LaTeX."""
    partes = re.split(r"(`[^`]+`)", t)
    salida = []
    for p in partes:
        if p.startswith("`") and p.endswith("`") and len(p) > 2:
            salida.append(codigo(p[1:-1]))
        else:
            q = re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*)", p)
            for r in q:
                if r.startswith("**") and r.endswith("**") and len(r) > 4:
                    salida.append("\\textbf{" + plano(r[2:-2]) + "}")
                elif r.startswith("*") and r.endswith("*") and len(r) > 2:
                    salida.append("\\emph{" + plano(r[1:-1]) + "}")
                else:
                    salida.append(plano(r))
    return "".join(salida)


# --------------------------------------------------------------------------- lectura del borrador de la Entrega 3
def filas_md(texto, encabezado):
    """Filas de la primera tabla que sigue al encabezado dado (sin la fila de títulos ni la de guiones)."""
    i = texto.index(encabezado)
    lineas = texto[i:].splitlines()[1:]
    filas, dentro = [], False
    for l in lineas:
        if l.startswith("|"):
            dentro = True
            celdas = [c.strip() for c in re.split(r"(?<!\\)\|", l.strip().strip("|"))]
            filas.append(celdas)
        elif dentro:
            break
    return filas[2:]  # se omiten la cabecera y la fila |---|


def fecha_corta(f):
    return f.replace("/2026", "").strip()


borrador = (RAIZ / "bitacoras-ia/entrega-3-borrador.md").read_text(encoding="utf-8")
e3_brayan = [dict(fecha=c[0], integrante=BRAYAN, tarea=c[1], prompt=c[2], nivel=c[3], resultado=c[4]) for c in filas_md(borrador, "## 2. Registro de interacciones — Brayan")]
e3_luis = [dict(fecha=c[0], integrante=LUIS, tarea=c[1], prompt=c[2], nivel=c[3], resultado=c[4]) for c in filas_md(borrador, "## 2.1 Registro de interacciones — Luis")]
e3_mateo = [dict(fecha=c[0], integrante=MATEO, tarea=c[3], prompt=c[4], nivel=c[5], resultado=c[6]) for c in filas_md(borrador, "## 4. Registro de interacciones — Mateo")]

# --------------------------------------------------------------------------- Entrega 1 (PDF de la Entrega 1, p. 29-31)
e1 = [
    dict(fecha="25/09/2026", integrante=MATEO, herramienta="Claude", nivel="Medio",
         tarea="Selección y análisis de sistemas de inventario existentes.",
         prompt="Buscar tres sistemas de gestión de inventario del mercado, preferiblemente de código abierto; describir sus funcionalidades, fortalezas y debilidades; elaborar un cuadro comparativo de funcionalidades, arquitectura y experiencia de usuario, y redactar el análisis y las conclusiones del estado del arte.",
         resultado="Se conservaron las características de funcionamiento e implementación de los tres sistemas y se filtró la información demasiado técnica o poco relevante. Se aprendió a especificar mejor los requerimientos en los prompts y la importancia de verificar los resultados de la IA."),
    dict(fecha="25/09/2026", integrante=LUIS, herramienta="ChatGPT", nivel="Medio",
         tarea="Comparación entre arquitectura monolítica y de microservicios.",
         prompt="A partir del enunciado del proyecto, desarrollar la justificación técnica de los microservicios frente al monolito para el sistema, comparando escalabilidad, mantenibilidad, acoplamiento, despliegue independiente, trabajo en equipo y persistencia, de forma breve, con un cuadro comparativo y sin agregar información no respaldada por el documento.",
         resultado="Se tomó el cuadro comparativo con ajustes y se resumieron manualmente los párrafos. Se aprendió sobre los beneficios de los microservicios para un sistema con muchas funcionalidades y su relación con Docker y Kubernetes."),
    dict(fecha="25/09/2026", integrante=BRAYAN, herramienta="Claude", nivel="Medio",
         tarea="Requerimientos funcionales y no funcionales adicionales.",
         prompt="Proponer requerimientos funcionales y no funcionales adicionales a los del enunciado que sean alcanzables en un semestre, sin ser demasiado ambiciosos.",
         resultado="Se analizó la lista propuesta, se seleccionaron algunos requerimientos y se ajustó su alcance para hacerlos viables en el proyecto (RF15 a RF17 y RNF17 a RNF20)."),
    dict(fecha="27/09/2026", integrante=BRAYAN, herramienta="Gemini", nivel="Bajo",
         tarea="Definición del problema y del alcance.",
         prompt="A partir de los requerimientos del proyecto, crear una empresa ficticia ubicada en Manizales, con un problema por resolver y el alcance del sistema.",
         resultado="El caso propuesto se ajustaba al proyecto; se modificaron los objetivos del alcance que no tenían relación con los requerimientos o eran demasiado ambiciosos para un proyecto académico."),
    dict(fecha="27/09/2026", integrante=BRAYAN, herramienta="Claude", nivel="Medio",
         tarea="Revisión de cumplimiento de la entrega, verificación de fuentes, definición de la pila tecnológica y edición del documento en LaTeX.",
         prompt="Analizar el documento de la Entrega 1 frente al enunciado, verificar que todos los entregables estén cubiertos, proponer mejoras, especificar la pila tecnológica usando solo Laravel, Flask y Express, y generar el documento en LaTeX.",
         resultado="La revisión identificó referencias sin lista bibliográfica, requerimientos sin servicio responsable, requerimientos no funcionales sin métricas y una mención a facturación ajena al alcance. Al contrastar las fuentes se actualizaron las versiones de InvenTree y Part-DB y se retiraron afirmaciones no respaldadas. El equipo definió las tecnologías vistas en clase (MySQL y PostgreSQL, sin broker de mensajería), lo que llevó a adoptar el patrón Outbox para los eventos."),
    dict(fecha="24/10/2026", integrante=MATEO, herramienta="Claude", nivel="Medio",
         tarea="Refinamiento del documento de la Entrega 1: coherencia con el enunciado, formato APA 7, verificación de fuentes, simplificación del lenguaje, glosario de términos y retiro del microservicio de usuarios; cambio del API Gateway a Laravel, corrección de la tabla de contenido y conversión del documento a LaTeX.",
         prompt="Analizar el enunciado y la versión preliminar; verificar la coherencia con la entrega, el cumplimiento de APA 7 en citas y formato, y la validez de las fuentes; eliminar ambigüedades pensando en las próximas entregas; reducir los términos técnicos y explicar los necesarios en un glosario aparte; eliminar ms-usuarios y trasladar la gestión de usuarios al Gateway; consultar al equipo antes de cada decisión importante, sin rehacer el documento ni sobredimensionar el proyecto. Después: cambiar el API Gateway de Express a Laravel en todo el documento, corregir la tabla de contenido y pasar la última versión a LaTeX para facilitar su visualización.",
         resultado="La IA en su labor de apoyo presentó diversos aspectos que se salían de los requerimientos o de la idea principal del proyecto. Fue necesario guiarla y asegurarse de que no se saliera de los parámetros requeridos. Por decisión del equipo, el API Gateway pasó de Express a Laravel, y la IA ajustó la pila tecnológica, la estructura del repositorio y la Figura 1; además, corrigió la tabla de contenido, que mostraba números de página desactualizados y secciones eliminadas, y pasó el documento a LaTeX para que fuera más fácil de visualizar."),
]

# --------------------------------------------------------------------------- Entrega 2 (PDF de la Entrega 2, Tabla 15)
e2 = [
    dict(fecha="23/10/2026", integrante=BRAYAN, herramienta="Claude (Claude Code)", nivel="Bajo",
         tarea="Creación y mejora del diagrama de arquitectura de microservicios.",
         prompt="A partir de la Entrega 1 y del enunciado, generar el diagrama de arquitectura (componentes, comunicación, API Gateway propio y descubrimiento de servicios).",
         resultado="Al ser la IA una herramienta estructurada, y con la potencia actual de la misma, a la primera arrojó un diagrama de arquitectura viable. Para este tipo de tareas la IA funciona bien, siempre que se le ingrese una buena instrucción."),
    dict(fecha="24/10/2026", integrante=LUIS, herramienta="Claude (Claude Code)", nivel="Medio",
         tarea="Creación de los modelos de datos (modelo entidad-relación).",
         prompt="A partir de la Entrega 1 corregida y del enunciado, generar un modelo entidad-relación en notación de Chen por cada componente con base de datos.",
         resultado="Si bien la IA es capaz de generar todos los modelos de una vez, fue necesario pedirle los diagramas uno a uno, para mejor claridad y calidad. Tocó pedirle varias veces que los generara bien."),
    dict(fecha="25/10/2026", integrante=MATEO, herramienta="Claude (Claude Code)", nivel="Alto",
         tarea="Creación de los contratos de API.",
         prompt="A partir de la Entrega 1 corregida y del enunciado, así como de la arquitectura del sistema y de las bases de datos, generar los contratos de API.",
         resultado="Para una tarea tan grande, la IA no fue capaz de limitar el alcance sin una base concreta sobre la cual trabajar. Por esto se tuvieron que hacer múltiples intentos y correcciones para obtener el producto actual."),
    dict(fecha="25/10/2026", integrante=MATEO, herramienta="Claude (Claude Code)", nivel="Medio",
         tarea="Organización final del documento: retiro de la tabla de contenido, rediseño de la bitácora, verificación frente a los requerimientos y conversión a LaTeX.",
         prompt="Quitar el apartado de índices; organizar y mejorar el diseño de la bitácora de IA; comparar la validez de la solución con los requerimientos de la segunda entrega y su concordancia con la primera, y rediseñar el documento en formato LaTeX.",
         resultado="La IA retiró la tabla de contenido, organizó la bitácora según la plantilla del enunciado y pasó el documento a LaTeX. La comparación confirmó que la arquitectura, los modelos de datos y los contratos cubren los requerimientos RF01 a RF18 y concuerdan con la primera entrega, y señaló los entregables del enunciado que esta fase no desarrolla, para confirmarlos con el docente. Se aprendió que revisar el documento contra el enunciado antes de entregarlo evita dejar vacíos."),
]

# --------------------------------------------------------------------------- Entrega 4 — Mateo (PDF «Bitácora de uso de IA — Entrega 4», 12/12/2026)
e4_mateo = [
    dict(fecha="12/12/2026", integrante=MATEO, herramienta="Claude (Claude Code)", nivel="Alto",
         tarea="Optimización de ms-reportes y comparación antes/después.",
         prompt="¿Cómo sería el proceso para hacer la comparación entre el antes y el después de la optimización? Explícame esta parte y dime cómo vamos a proceder.",
         resultado="La IA me ayudó a identificar el error y a hacer validaciones rápidas sobre las correcciones que finalmente se hicieron. Además, me ayudó a pensar en situaciones probables y propuso estrategias para cumplir con los requisitos."),
    dict(fecha="12/12/2026", integrante=MATEO, herramienta="Claude (Claude Code)", nivel="Medio",
         tarea="Apoyo en el planteamiento y la corrección de las pruebas finales, y guía durante la corrida de las pruebas de rendimiento.",
         prompt="Avísame cuando termine la corrida final y revisa que los resultados correspondan a los datos.",
         resultado="La IA es una excelente maestra y guía a la hora de interpretar resultados e identificar posibles causas y problemas. Lo es más aún cuando ya se cuenta con una herramienta que, si bien sirve para lo mismo, entrega los resultados de una forma mucho más técnica y, en ocasiones, difícil de interpretar."),
    dict(fecha="12/12/2026", integrante=MATEO, herramienta="Claude (Claude Code)", nivel="Alto",
         tarea="Corrección de la prueba de autoescalado en Kubernetes.",
         prompt="¿La estrategia de Kubernetes actual está con el estilo de la clase y puede comprobarse como tal? Después: revisa las dos fallas de Kubernetes.",
         resultado="Para diagnosticar un fallo, primero es necesario establecer si se debe a la máquina o a un error de lógica, de código o de configuración. Por eso usé la IA para analizar la situación y determinar con certeza la fuente del problema antes de corregirlo."),
]

# --------------------------------------------------------------------------- Entrega 4 — Brayan (redactado con los mensajes y el trabajo reales del 12/12/2026)
e4_brayan = [
    dict(fecha="12/12/2026", integrante=BRAYAN, herramienta="Claude (Claude Code)", nivel="Bajo",
         tarea="Revisión del equipo para Kubernetes y explicación de qué es kind.",
         prompt="Analiza el MacBook y mira si está instalado correctamente el programa para Kubernetes, o si hay un software similar. Después: ¿cómo puedo usar kind?, ¿es lo mismo que Kubernetes?",
         resultado="Se comprobó qué herramientas había (kubectl y kind) y se explicó que kind no reemplaza a Kubernetes: ejecuta un clúster real de Kubernetes dentro de contenedores de Docker, útil para probar los manifiestos en un solo equipo. Aprendizaje: preguntar qué es una herramienta antes de usarla evita confundir «probar en kind» con «desplegar en un clúster real»."),
    dict(fecha="12/12/2026", integrante=BRAYAN, herramienta="Claude (Claude Code)", nivel="Medio",
         tarea="Llevar develop a main y comprobar que todo funcione, incluido Kubernetes (PR #40).",
         prompt="Sube los cambios a develop y después a main, y comprueba que todo esté funcionando y que k8s esté bien implementado. Después: ¿y los push pendientes?; entra a develop, sube todo a main, haz el PR, acéptalo y fusiona las ramas.",
         resultado="Se fusionó el PR #40 de forma que `main` quedó con el contenido de `develop` (una rama intermedia con una fusión que conserva el árbol de `develop`, para no arrastrar el conflicto de las carpetas de rendimiento y bitácoras) y la CI pasó 3 de 3. Las 67 pruebas de funcionamiento pasaron sobre una copia limpia, sobre la rama de la fusión y sobre la pila completa. En Kubernetes, la revisión estática de los 57 objetos fue correcta, pero la repetición en kind no concluyó: el sistema terminó el proceso del servidor de la API del clúster mientras otro programa saturaba el equipo. Aprendizaje: la IA distinguió un fallo del equipo de un defecto de los manifiestos, y por eso no se afirma «probado en Kubernetes» más allá de lo medido el 19/11."),
    dict(fecha="12/12/2026", integrante=BRAYAN, herramienta="Claude (Claude Code)", nivel="Bajo",
         tarea="Recorrido completo del sistema en el navegador, con todos los roles.",
         prompt="En general el proyecto funciona bien y todo se comunica e implementa bien, sin errores de consola. Levanta el proyecto y comprueba que todo funcione, mira la consola con cada prueba y verifica.",
         resultado="Con la pila levantada se recorrieron 22 pantallas del administrador, 11 del operador, 4 del vendedor y 7 del contador (todas respondieron 200, y las pantallas de administración respondieron 403 al operador, como debe ser), se descargaron los reportes en CSV y PDF y se registró una entrada de 5 unidades desde la interfaz (el stock pasó de 51 a 56). La consola no mostró errores reales, solo los 403 provocados a propósito y una sugerencia de Chrome sobre un campo de usuario oculto en el cambio de contraseña. Aprendizaje: «sin errores» hay que decir contra qué se miró: aquí, la consola del navegador y los códigos de respuesta."),
    dict(fecha="12/12/2026", integrante=BRAYAN, herramienta="Claude (Claude Code)", nivel="Alto",
         tarea="Mediciones de rendimiento de esta entrega: las 15 pruebas con su duración completa, comparación antes y después de la corrección del deadlock y experimento sobre el límite del Gateway.",
         prompt="Hazme a mí una prueba de rendimiento de 15 donde tenga carga de estrés y comparación de antes y después de optimizaciones. Respuesta a la pregunta de la IA sobre el alcance: solo medirlo en un experimento, sin cambiar el repositorio ni Kubernetes.",
         resultado="Se diseñó una campaña desatendida: pila nueva, las 15 pruebas completas, el mismo conjunto de tres pruebas con la imagen anterior y la actual del Gateway, y una repetición del estrés con los límites de Apache y MySQL subidos en un contenedor temporal. El guion cuenta las respuestas 500 y los deadlocks del registro de cada fase para no depender solo del p95. Se decidió con la IA tratar las diferencias de p95 con cautela porque la base crece entre mediciones, y presentar el experimento de límites como experimento. Aprendizaje: con la IA se pueden preparar y vigilar corridas de horas, pero qué se mide y qué se afirma lo decide quien firma el informe."),
    dict(fecha="12/12/2026", integrante=BRAYAN, herramienta="Claude (Claude Code)", nivel="Medio",
         tarea="Documento final de la Entrega 4 en LaTeX: documentación técnica, manual de instalación, documentación de la API, pruebas de rendimiento, bitácoras y reflexión.",
         prompt="En la carpeta docs, en entrega final, están los documentos de los otros dos integrantes: analízalos y haz un solo documento junto con los análisis que has hecho del proyecto (mi parte). Quiero documentación técnica completa (arquitectura final, manual de instalación y documentación de API, también en el README del proyecto), mi prueba de rendimiento de 15 con estrés y comparación antes y después, las bitácoras de IA de los integrantes y las mías, y una reflexión final, todo en un documento de LaTeX bien acomodado y organizado.",
         resultado="Las tablas de la API se generan desde `gateway_routes.php` y los OpenAPI, y las de rendimiento desde los CSV de Locust, para que el documento no se desfase del código. Al verificar se corrigieron afirmaciones de documentos previos (por ejemplo, que solo `ms-inventario` defendía los roles: ya lo hacían los seis servicios). Las bitácoras de Mateo y Luis se copian sin reinterpretarlas y los huecos se señalan. Aprendizaje: pedirle a la IA que verifique cada cifra contra la fuente (CI, OpenAPI, CSV) cuesta poco y evita arrastrar errores de un documento a otro."),
]


CORTO = {BRAYAN: "Brayan Collazos", LUIS: "Luis Saraza", MATEO: "Mateo Falla"}


# --------------------------------------------------------------------------- composición
def celda(t):
    t = t.strip()
    return inline(t) if t else "---"


def fila(d, con_integrante=True, con_herr=True):
    herr = d.get("herramienta", "Claude (Claude Code)")
    partes = [plano(d["fecha"].replace("–", "--")) if "–" in d["fecha"] else plano(d["fecha"])]
    if con_integrante:
        partes.append(plano(CORTO.get(d["integrante"], d["integrante"])))
    if con_herr:
        partes.append(plano(herr))
    partes += [celda(d["tarea"]), celda(d["prompt"]), plano(re.sub(r"\s*\(propuesto\)", "", d["nivel"]).strip()), celda(d["resultado"])]
    return " & ".join(partes) + "\\\\\n\\midrule\n"


def longtabla(filas, etiqueta, caption, con_integrante=True, con_herr=True):
    cols = ["p{0.062\\linewidth}"]
    cab = ["\\textbf{Fecha}"]
    if con_integrante:
        cols.append("p{0.068\\linewidth}")
        cab.append("\\textbf{Integrante}")
    if con_herr:
        cols.append("p{0.066\\linewidth}")
        cab.append("\\textbf{Herramienta}")
    cols += ["p{0.15\\linewidth}", "p{0.21\\linewidth}", "p{0.046\\linewidth}"]
    cab += ["\\textbf{Tarea o actividad apoyada}", "\\textbf{Prompt utilizado (resumen)}", "\\textbf{Nivel}"]
    usado = sum(float(c.split("{")[1].split("\\")[0]) for c in cols)
    cols.append(f"p{{{0.945 - usado:.3f}\\linewidth}}")
    cab.append("\\textbf{Resultado y aprendizaje}")
    encabezado = " & ".join(cab) + "\\\\\n\\midrule\n"
    s = "{\\scriptsize\\setlength{\\tabcolsep}{3pt}\\renewcommand{\\arraystretch}{1.12}\n"
    s += "\\begin{longtable}{@{}" + "".join(cols) + "@{}}\n"
    s += f"\\caption{{{caption}}}\\label{{{etiqueta}}}\\\\\n\\toprule\n{encabezado}\\endfirsthead\n\\toprule\n{encabezado}\\endhead\n"
    s += "\\bottomrule\n\\endlastfoot\n"
    s += "".join(fila(d, con_integrante, con_herr) for d in filas)
    s += "\\end{longtable}}\n"
    return s


def escribir(nombre, contenido):
    (SAL / nombre).write_text(contenido, encoding="utf-8")


def sin_herr(filas):
    return filas


escribir("bit-e1.tex", longtabla(e1, "tab:bit-e1", "Bitácora de la Entrega 1 (periodo 24/08/2026 a 01/10/2026; la última fila es de la revisión del 24/10)."))
escribir("bit-e2.tex", longtabla(e2, "tab:bit-e2", "Bitácora de la Entrega 2 (periodo 19/10/2026 a 26/10/2026)."))
escribir("bit-e3-brayan.tex", longtabla(e3_brayan, "tab:bit-e3-brayan", "Entrega 3: interacciones de Brayan David Collazos Escobedo (herramienta: Claude Code).", con_integrante=False, con_herr=False))
escribir("bit-e3-luis.tex", longtabla(e3_luis, "tab:bit-e3-luis", "Entrega 3: interacciones de Luis Alejandro Saraza Marín (herramienta: Claude Code).", con_integrante=False, con_herr=False))
escribir("bit-e3-mateo.tex", longtabla(e3_mateo, "tab:bit-e3-mateo", "Entrega 3: interacciones de Mateo Falla Muñoz (herramienta: Claude Code).", con_integrante=False, con_herr=False))
escribir("bit-e4-luis.tex", longtabla(e3_luis, "tab:bit-e4-luis", "Último registro de bitácora de Luis Alejandro Saraza Marín (documento bitacoras\\_Luis.pdf; filas del 12/11 al 21/11/2026, herramienta: Claude Code).", con_integrante=False, con_herr=False))
escribir("bit-e4-mateo.tex", longtabla(e4_mateo, "tab:bit-e4-mateo", "Entrega 4: interacciones de Mateo Falla Muñoz (herramienta: Claude Code).", con_integrante=False, con_herr=False))
escribir("bit-e4-brayan.tex", longtabla(e4_brayan, "tab:bit-e4-brayan", "Entrega 4: interacciones de Brayan David Collazos Escobedo (herramienta: Claude Code). El nivel de intervención se asignó a partir del historial de trabajo.", con_integrante=False, con_herr=False))

# --------------------------------------------------------------------------- resumen cuantitativo
conjuntos = {
    ("Entrega 1", "Mateo"): [d for d in e1 if d["integrante"] == MATEO], ("Entrega 1", "Luis"): [d for d in e1 if d["integrante"] == LUIS],
    ("Entrega 1", "Brayan"): [d for d in e1 if d["integrante"] == BRAYAN],
    ("Entrega 2", "Mateo"): [d for d in e2 if d["integrante"] == MATEO], ("Entrega 2", "Luis"): [d for d in e2 if d["integrante"] == LUIS],
    ("Entrega 2", "Brayan"): [d for d in e2 if d["integrante"] == BRAYAN],
    ("Entrega 3", "Mateo"): e3_mateo, ("Entrega 3", "Luis"): e3_luis, ("Entrega 3", "Brayan"): e3_brayan,
    ("Entrega 4", "Mateo"): e4_mateo, ("Entrega 4", "Luis"): [], ("Entrega 4", "Brayan"): e4_brayan,
}


def nivel_base(n):
    n = re.sub(r"\s*\(propuesto\)", "", n).strip()
    return n


filas_res = []
tot = Counter()
for fase in ("Entrega 1", "Entrega 2", "Entrega 3", "Entrega 4"):
    celdas = []
    for quien in ("Brayan", "Luis", "Mateo"):
        celdas.append(str(len(conjuntos[(fase, quien)])))
        tot[quien] += len(conjuntos[(fase, quien)])
    filas_res.append((fase, celdas))
niveles = Counter(nivel_base(d["nivel"]) for lista in conjuntos.values() for d in lista)
herramientas = Counter(d.get("herramienta", "Claude (Claude Code)").split(" (")[0] for lista in conjuntos.values() for d in lista)
total = sum(tot.values())

t = ["\\begin{table}[H]\\centering\\small",
     "\\caption{Interacciones registradas en la bitácora, por fase e integrante.}\\label{tab:bit-resumen}",
     "\\begin{tabular}{@{}lrrrr@{}}\\toprule \\textbf{Fase} & \\textbf{Brayan} & \\textbf{Luis} & \\textbf{Mateo} & \\textbf{Total}\\\\\\midrule"]
for fase, c in filas_res:
    t.append(f"{fase} & {c[0]} & {c[1]} & {c[2]} & {sum(int(x) for x in c)}\\\\")
t.append(f"\\midrule \\textbf{{Total}} & {tot['Brayan']} & {tot['Luis']} & {tot['Mateo']} & {total}\\\\")
t.append("\\bottomrule\\end{tabular}")
t.append("\\fuente{conteo de las filas transcritas en este capítulo. Las filas del último registro de Luis, reproducidas en la Entrega~4, se cuentan una sola vez, en la Entrega~3.}\\end{table}")
t.append("")
t.append("\\begin{table}[H]\\centering\\small")
t.append("\\caption{Nivel de intervención humana y herramienta de las interacciones registradas.}\\label{tab:bit-niveles}")
t.append("\\begin{tabular}{@{}lr@{\\hspace{2em}}lr@{}}\\toprule \\textbf{Nivel} & \\textbf{Filas} & \\textbf{Herramienta} & \\textbf{Filas}\\\\\\midrule")
niv = [(k, niveles.get(k, 0)) for k in ("Bajo", "Medio", "Alto")]
herr = herramientas.most_common()
for i in range(max(len(niv), len(herr))):
    a = niv[i] if i < len(niv) else ("", "")
    b = herr[i] if i < len(herr) else ("", "")
    t.append(f"{a[0]} & {a[1]} & {b[0]} & {b[1]}\\\\")
t.append("\\bottomrule\\end{tabular}\\end{table}")
escribir("bit-resumen.tex", "\n".join(t) + "\n")
print("filas:", {f"{k[0]} {k[1]}": len(v) for k, v in conjuntos.items()}, "total", total, "niveles", dict(niveles), "herramientas", dict(herramientas))
