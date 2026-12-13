"""Las 15 pruebas de rendimiento de Luis Saraza sobre ms-compras (C01 a C07) y ms-notificaciones (N01 a N05), más la mezcla de los dos con
las tipologías de la guía del taller: carga (M01), estrés (E01) y capacidad (S01).

- `tipologia`: la de la guía del taller (carga, estres o capacidad).
- `tipo`: qué ejercita (consulta, escritura, integracion, contencion, mezcla).
- `obligatorio`: True si verifica RNF06 (Entrega 1): las consultas responden en menos de 2 s en el percentil 95 y con menos de 1 % de
  errores, con 50 usuarios durante 5 minutos. Las demás se comparan con el mismo umbral, pero son de referencia.
- `historial`: guarda el historial segundo a segundo de Locust; resumen.py lo usa para el quiebre y la meseta (E01) y la tendencia (S01).
- `interna`: la ruta es /internas/... y va directo al servicio aunque se corra por el Gateway (el Gateway no la publica).

ORDEN: las consultas y la mezcla primero; las escrituras al final, porque agrandan las tablas (órdenes, movimientos, alertas). E01 va antes
de S01: S01 se corre con ~70 % de los usuarios de la meseta de E01 (PERF_CAPACIDAD_USUARIOS).
"""
import os

USUARIOS_CAPACIDAD = int(os.environ.get("PERF_CAPACIDAD_USUARIOS", "60"))

ESCENARIOS = [
    # ---------------- Consultas (RNF06) ----------------
    {"id": "C01", "archivo": "compras.py", "clase": "ListadoOrdenes", "tipologia": "carga", "tipo": "consulta", "obligatorio": True,
     "usuarios": 50, "tasa": 5, "duracion": "5m",
     "descripcion": "Listado paginado de órdenes de compra (GET /ordenes-compra)"},
    {"id": "C02", "archivo": "compras.py", "clase": "FiltrosOrdenes", "tipologia": "carga", "tipo": "consulta", "obligatorio": True,
     "usuarios": 50, "tasa": 5, "duracion": "5m",
     "descripcion": "Órdenes filtradas por estado, por bodega y proveedor, y por rango de fechas"},
    {"id": "C03", "archivo": "compras.py", "clase": "DetalleYRecepciones", "tipologia": "carga", "tipo": "consulta", "obligatorio": True,
     "usuarios": 50, "tasa": 5, "duracion": "5m",
     "descripcion": "Una orden con sus líneas y recepciones, y las recepciones de una orden (GET /ordenes-compra/{id} y /recepciones)"},
    {"id": "C04", "archivo": "compras.py", "clase": "ListadoDevoluciones", "tipologia": "carga", "tipo": "consulta", "obligatorio": True,
     "usuarios": 50, "tasa": 5, "duracion": "5m",
     "descripcion": "Devoluciones a proveedor, todas y por proveedor (GET /devoluciones-proveedor)"},
    {"id": "N01", "archivo": "notificaciones.py", "clase": "ListadoNotificaciones", "tipologia": "carga", "tipo": "consulta", "obligatorio": True,
     "usuarios": 50, "tasa": 5, "duracion": "5m",
     "descripcion": "Notificaciones del rol del usuario, primera y otras páginas (GET /notificaciones)"},
    {"id": "N02", "archivo": "notificaciones.py", "clase": "FiltrosNotificaciones", "tipologia": "carga", "tipo": "consulta", "obligatorio": True,
     "usuarios": 50, "tasa": 5, "duracion": "5m",
     "descripcion": "Notificaciones sin leer y por tipo, y marcar una como leída (?leida, ?tipo, POST /leida)"},
    {"id": "N03", "archivo": "notificaciones.py", "clase": "PreferenciasYConfiguracion", "tipologia": "carga", "tipo": "consulta",
     "obligatorio": True, "usuarios": 50, "tasa": 5, "duracion": "5m",
     "descripcion": "Preferencia de correo (ver y guardar) y configuración de alertas"},
    # ---------------- Mezcla de los dos servicios: tipologías de la guía del taller ----------------
    {"id": "M01", "archivo": "mixto.py", "clase": "CargaMixta", "tipologia": "carga", "tipo": "mezcla", "obligatorio": False,
     "usuarios": 50, "tasa": 5, "duracion": "10m", "historial": True,
     "descripcion": "Carga: ~86 % GET y ~14 % POST sobre ms-compras y ms-notificaciones, 50 usuarios en meseta"},
    {"id": "E01", "archivo": "mixto.py", "clase": "EstresMixto", "tipologia": "estres", "tipo": "mezcla", "obligatorio": False,
     "usuarios": 300, "tasa": 2, "duracion": "5m", "historial": True,
     "descripcion": "Estrés: la misma mezcla con una rampa hasta 300 usuarios (2 por segundo), para hallar el quiebre y la meseta"},
    {"id": "S01", "archivo": "mixto.py", "clase": "CapacidadMixta", "tipologia": "capacidad", "tipo": "mezcla", "obligatorio": False,
     "usuarios": USUARIOS_CAPACIDAD, "tasa": 5, "duracion": "60m", "historial": True,
     "descripcion": f"Capacidad (soak): la misma mezcla con {USUARIOS_CAPACIDAD} usuarios durante 60 min, para ver la tendencia en el tiempo"},
    # ---------------- Escrituras (agrandan los datos: van al final) ----------------
    {"id": "C05", "archivo": "compras.py", "clase": "CrearOrdenes", "tipologia": "carga", "tipo": "escritura", "obligatorio": False,
     "usuarios": 50, "tasa": 5, "duracion": "5m",
     "descripcion": "Creación de órdenes a la vez (POST /ordenes-compra): número consecutivo sin repetir"},
    {"id": "C06", "archivo": "compras.py", "clase": "CicloCompleto", "tipologia": "carga", "tipo": "integracion", "obligatorio": False,
     "usuarios": 20, "tasa": 2, "duracion": "5m",
     "descripcion": "Crear → enviar → recibir con lote → consultar: compras llama a inventario (y este a catálogo) y avisa a notificaciones"},
    {"id": "C07", "archivo": "compras.py", "clase": "RecepcionesConcurrentes", "tipologia": "carga", "tipo": "contencion", "obligatorio": False,
     "usuarios": 30, "tasa": 10, "duracion": "3m",
     "descripcion": "Recepciones simultáneas sobre la MISMA orden (candado por orden en PostgreSQL)"},
    {"id": "N04", "archivo": "notificaciones.py", "clase": "AvisosInternos", "tipologia": "carga", "tipo": "escritura", "obligatorio": False,
     "usuarios": 50, "tasa": 5, "duracion": "5m", "interna": True,
     "descripcion": "Avisos internos nuevos de inventario (STOCK_BAJO) y compras (ORDEN_RECIBIDA) (POST /internas/notificaciones)"},
    {"id": "N05", "archivo": "notificaciones.py", "clase": "AvisosDuplicados", "tipologia": "carga", "tipo": "contencion", "obligatorio": False,
     "usuarios": 50, "tasa": 10, "duracion": "3m", "interna": True,
     "descripcion": "Avisos repetidos para 5 productos: el índice único no deja duplicar alertas sin leer"},
]
