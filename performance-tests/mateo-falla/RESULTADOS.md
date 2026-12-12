# Resultados de las pruebas de rendimiento — Mateo Falla (ms-catalogo, ms-proveedores y ms-reportes)

Generado el 2026-12-12 21:44 con Locust 2.31.8.

Entorno: AMD Ryzen 9 270 (16 hilos), 14 GB RAM, Linux; pila Docker Compose aislada (smoke-tests --conservar) con los límites del Gateway subidos; Locust en el mismo equipo

Estado de la API: los listados de ms-catalogo y ms-proveedores **paginan** (`?pagina&por_pagina`, 20 por defecto, máximo 100). ms-reportes no pagina sus reportes: los calcula recorriendo **todo** el catálogo y los saldos (de 100 en 100) en cada petición, y limita el kardex a `KARDEX_MAX_FILAS`.

Criterio RNF06: p95 < 2000 ms y errores < 1 %. Las pruebas de referencia se comparan con el mismo umbral, pero RNF06 solo obliga a las consultas. Un estado inesperado o un cuerpo que no cumple lo esperado (por ejemplo, una importación que no queda PROCESADA) cuenta como error.

| Prueba | Tipología | Qué ejercita | Vía | Peticiones | Errores | Mediana (ms) | p95 (ms) | p99 (ms) | Máx. (ms) | Peticiones/s | Resultado |
|---|---|---|---|---|---|---|---|---|---|---|---|
| R01 ExistenciasYValorizacion | carga | consulta | gateway | 9652 | 0 (0.00%) | 21 | 28 | 34 | 156 | 32.3 | CUMPLE |
| R02 RotacionEIndicadores | carga | consulta | gateway | 9562 | 0 (0.00%) | 34 | 46 | 54 | 201 | 31.9 | CUMPLE |
| R03 KardexFiltrado | carga | consulta | gateway | 9597 | 0 (0.00%) | 26 | 39 | 47 | 99 | 32.1 | CUMPLE |
| R04 DescargasCsvYPdf | carga | exportacion | gateway | 3311 | 0 (0.00%) | 33 | 210 | 400 | 992 | 18.5 | dentro del umbral |
| R05 ImportacionStockInicial | carga | importacion | gateway | 1082 | 0 (0.00%) | 99 | 140 | 180 | 251 | 6.0 | dentro del umbral |
| K01 ListadoYProducto | carga | consulta | gateway | 9642 | 0 (0.00%) | 26 | 40 | 46 | 2653 | 32.2 | CUMPLE |
| K02 BusquedaYCategorias | carga | consulta | gateway | 9684 | 0 (0.00%) | 27 | 42 | 47 | 77 | 32.4 | CUMPLE |
| K03 FiltroPorProveedor | carga | consulta | gateway | 9578 | 0 (0.00%) | 36 | 50 | 61 | 461 | 32.0 | CUMPLE |
| P01 ListadoProveedores | carga | consulta | gateway | 9557 | 0 (0.00%) | 27 | 42 | 49 | 325 | 31.9 | CUMPLE |
| P02 ProveedorConSusProductos | carga | consulta | gateway | 9582 | 0 (0.00%) | 26 | 39 | 45 | 92 | 32.0 | CUMPLE |
| M01 CargaMixta | carga | mezcla | gateway | 19253 | 0 (0.00%) | 29 | 78 | 110 | 1176 | 32.1 | dentro del umbral |
| E01 EstresMixto | estres | mezcla | gateway | 26191 | 0 (0.00%) | 20 | 48 | 76000 | 143764 | 85.4 | dentro del umbral |
| S01 CapacidadMixta | capacidad | mezcla | gateway | 280092 | 0 (0.00%) | 24 | 98 | 170 | 2443 | 77.8 | dentro del umbral |
| P03 AltaYAsociacion | carga | escritura | gateway | 37020 | 0 (0.00%) | 21 | 26 | 31 | 109 | 123.7 | dentro del umbral |
| K04 LoteInterno | carga | lote | directo (ruta interna) | 980 | 0 (0.00%) | 290 | 360 | 380 | 411 | 5.5 | dentro del umbral |

## Parámetros de cada escenario

| Prueba | Usuarios | Spawn rate (usuarios/s) | Duración | Host |
|---|---|---|---|---|
| R01 | 50 | 5 | 5m | http://api-gateway:8000 |
| R02 | 50 | 5 | 5m | http://api-gateway:8000 |
| R03 | 50 | 5 | 5m | http://api-gateway:8000 |
| R04 | 30 | 5 | 3m | http://api-gateway:8000 |
| R05 | 10 | 2 | 3m | http://api-gateway:8000 |
| K01 | 50 | 5 | 5m | http://api-gateway:8000 |
| K02 | 50 | 5 | 5m | http://api-gateway:8000 |
| K03 | 50 | 5 | 5m | http://api-gateway:8000 |
| P01 | 50 | 5 | 5m | http://api-gateway:8000 |
| P02 | 50 | 5 | 5m | http://api-gateway:8000 |
| M01 | 50 | 5 | 10m | http://api-gateway:8000 |
| E01 | 300 | 2 | 5m | http://api-gateway:8000 |
| S01 | 120 | 5 | 60m | http://api-gateway:8000 |
| P03 | 50 | 5 | 5m | http://api-gateway:8000 |
| K04 | 10 | 2 | 3m | http://ms-catalogo:8000 |

## Estrés (E01): punto de quiebre

**No se quebró**: llegó a 300 usuarios y 102.5 peticiones/s sin salir del umbral de forma sostenida.

**Meseta de rendimiento a los 76 s, con 172 usuarios y 96.9 peticiones/s**: desde ahí las peticiones por segundo no crecen aunque lleguen hasta 300 usuarios. Los 128 de más esperan turno sin completar peticiones (no cuentan en el p95 ni en los errores); la petición más lenta tardó 144 s. La capacidad (S01) se calibra al ~70 % de esta meseta (120 usuarios).

## Capacidad (S01): tendencia en el tiempo con 120 usuarios

| Tramo | p95 medio (ms) | Peticiones/s | Errores |
|---|---|---|---|
| Primer 10 % de la meseta | 65 | 78.3 | 0.00% |
| Último 10 % de la meseta | 153 | 77.6 | 0.00% |

Cambio del p95: +135% → **se degrada con el tiempo** (se toma como estable un cambio menor del 20 %).

## CPU y memoria de los contenedores

| Contenedor | CPU mediana (%) | CPU máx. (%) | Memoria en el pico |
|---|---|---|---|
| gi-prueba-api-gateway-1 | 69.9 | 168.4 | 439.8MiB / 14.41GiB |
| gi-prueba-ms-catalogo-1 | 36.4 | 140.0 | 61.93MiB / 14.41GiB |
| gi-prueba-ms-reportes-1 | 23.2 | 255.8 | 309.6MiB / 14.41GiB |
| gi-prueba-ms-proveedores-1 | 19.4 | 108.2 | 56.3MiB / 14.41GiB |
| gi-prueba-db-api-gateway-1 | 17.8 | 36.9 | 494.8MiB / 14.41GiB |
| gi-prueba-db-ms-inventario-1 | 12.6 | 415.3 | 137MiB / 14.41GiB |
| gi-prueba-ms-inventario-1 | 11.6 | 83.7 | 83.63MiB / 14.41GiB |
| gi-prueba-db-ms-catalogo-1 | 5.2 | 55.4 | 449.3MiB / 14.41GiB |
| gi-prueba-db-ms-proveedores-1 | 4.8 | 23.2 | 455.6MiB / 14.41GiB |
| gi-prueba-ms-compras-1 | 0.4 | 5.3 | 22.61MiB / 14.41GiB |
| gi-prueba-db-ms-reportes-1 | 0.3 | 13.9 | 31.71MiB / 14.41GiB |
| gi-prueba-db-ms-compras-1 | 0.3 | 10.3 | 24.14MiB / 14.41GiB |
| gi-prueba-ms-notificaciones-1 | 0.0 | 33.5 | 53.35MiB / 14.41GiB |
| gi-prueba-web-client-1 | 0.0 | 9.4 | 53.68MiB / 14.41GiB |
| gi-prueba-db-ms-notificaciones-1 | 0.0 | 9.8 | 21.63MiB / 14.41GiB |

## Detalle por operación

### R01 — Existencias por producto y bodega, y valorización (GET /reportes/existencias y /reportes/valorizacion)

| Operación | Peticiones | Errores | p95 (ms) |
|---|---|---|---|
| `GET GET /reportes/existencias` | 4789 | 0 | 28 |
| `GET GET /reportes/valorizacion` | 4863 | 0 | 26 |

### R02 — Rotación de 30 días y panel de indicadores (GET /reportes/rotacion y /indicadores)

| Operación | Peticiones | Errores | p95 (ms) |
|---|---|---|---|
| `GET GET /indicadores` | 4852 | 0 | 48 |
| `GET GET /reportes/rotacion` | 4710 | 0 | 32 |

### R03 — Kardex de un producto, con y sin periodo (GET /reportes/kardex)

| Operación | Peticiones | Errores | p95 (ms) |
|---|---|---|---|
| `GET GET /reportes/kardex?id_producto` | 7280 | 0 | 39 |
| `GET GET /reportes/kardex?id_producto&fechas` | 2317 | 0 | 39 |

### R04 — Los reportes como archivo: CSV de existencias y de kardex, y PDF de valorización

| Operación | Peticiones | Errores | p95 (ms) |
|---|---|---|---|
| `GET GET /reportes/existencias?formato=csv` | 1654 | 0 | 160 |
| `GET GET /reportes/kardex?formato=csv` | 1128 | 0 | 100 |
| `GET GET /reportes/valorizacion?formato=pdf` | 529 | 0 | 400 |

### R05 — Importación masiva de STOCK_INICIAL de 10 filas (POST /importaciones): lee, convierte con catálogo e inventario y envía

| Operación | Peticiones | Errores | p95 (ms) |
|---|---|---|---|
| `POST POST /importaciones (STOCK_INICIAL)` | 1082 | 0 | 140 |

### K01 — Listado paginado de productos y un producto (GET /productos y /productos/{id})

| Operación | Peticiones | Errores | p95 (ms) |
|---|---|---|---|
| `GET GET /productos` | 5814 | 0 | 41 |
| `GET GET /productos/{id}` | 3828 | 0 | 39 |

### K02 — Búsqueda por nombre, código y categoría (con subcategorías), árbol de categorías y una categoría

| Operación | Peticiones | Errores | p95 (ms) |
|---|---|---|---|
| `GET GET /categorias/{id}` | 1083 | 0 | 39 |
| `GET GET /categorias?arbol` | 1100 | 0 | 41 |
| `GET GET /productos?codigo` | 2203 | 0 | 41 |
| `GET GET /productos?id_categoria&estado` | 2154 | 0 | 44 |
| `GET GET /productos?nombre` | 3144 | 0 | 41 |

### K03 — Filtro por proveedor (GET /productos?id_proveedor): ms-catalogo consulta a ms-proveedores en cada petición (RNF18)

| Operación | Peticiones | Errores | p95 (ms) |
|---|---|---|---|
| `GET GET /productos?id_proveedor` | 9578 | 0 | 50 |

### P01 — Listado, por razón social y por producto (GET /proveedores)

| Operación | Peticiones | Errores | p95 (ms) |
|---|---|---|---|
| `GET GET /proveedores` | 4846 | 0 | 41 |
| `GET GET /proveedores?id_producto` | 1573 | 0 | 41 |
| `GET GET /proveedores?razon_social&estado` | 3138 | 0 | 43 |

### P02 — Un proveedor y sus productos asociados (GET /proveedores/{id} y /proveedores/{id}/productos)

| Operación | Peticiones | Errores | p95 (ms) |
|---|---|---|---|
| `GET GET /proveedores/{id}` | 4809 | 0 | 39 |
| `GET GET /proveedores/{id}/productos` | 4773 | 0 | 40 |

### M01 — Carga: ~85 % GET y ~15 % POST sobre los tres servicios, 50 usuarios en meseta

| Operación | Peticiones | Errores | p95 (ms) |
|---|---|---|---|
| `GET GET /indicadores` | 896 | 0 | 110 |
| `GET GET /productos` | 3702 | 0 | 39 |
| `GET GET /productos/{id}` | 2681 | 0 | 36 |
| `GET GET /productos?id_proveedor` | 1827 | 0 | 55 |
| `GET GET /productos?nombre` | 1848 | 0 | 39 |
| `GET GET /proveedores` | 1816 | 0 | 39 |
| `GET GET /proveedores/{id}/productos` | 1930 | 0 | 40 |
| `GET GET /reportes/existencias` | 889 | 0 | 53 |
| `GET GET /reportes/kardex?id_producto` | 971 | 0 | 46 |
| `POST POST /importaciones (STOCK_INICIAL)` | 857 | 0 | 130 |
| `POST POST /proveedores` | 1836 | 0 | 43 |

### E01 — Estrés: la misma mezcla con una rampa hasta 300 usuarios (2 por segundo), para hallar el punto de quiebre

| Operación | Peticiones | Errores | p95 (ms) |
|---|---|---|---|
| `GET GET /indicadores` | 1223 | 0 | 40 |
| `GET GET /productos` | 5001 | 0 | 26 |
| `GET GET /productos/{id}` | 3791 | 0 | 24 |
| `GET GET /productos?id_proveedor` | 2389 | 0 | 34 |
| `GET GET /productos?nombre` | 2383 | 0 | 25 |
| `GET GET /proveedores` | 2554 | 0 | 25 |
| `GET GET /proveedores/{id}/productos` | 2488 | 0 | 25 |
| `GET GET /reportes/existencias` | 1258 | 0 | 26 |
| `GET GET /reportes/kardex?id_producto` | 1247 | 0 | 36 |
| `POST POST /importaciones (STOCK_INICIAL)` | 1327 | 0 | 69 |
| `POST POST /proveedores` | 2530 | 0 | 27 |

### S01 — Capacidad (soak): la misma mezcla con 120 usuarios durante 60 min, para ver la tendencia en el tiempo

| Operación | Peticiones | Errores | p95 (ms) |
|---|---|---|---|
| `GET GET /indicadores` | 13482 | 0 | 190 |
| `GET GET /productos` | 53311 | 0 | 33 |
| `GET GET /productos/{id}` | 40012 | 0 | 31 |
| `GET GET /productos?id_proveedor` | 26904 | 0 | 45 |
| `GET GET /productos?nombre` | 26522 | 0 | 32 |
| `GET GET /proveedores` | 26652 | 0 | 35 |
| `GET GET /proveedores/{id}/productos` | 26527 | 0 | 32 |
| `GET GET /reportes/existencias` | 13027 | 0 | 67 |
| `GET GET /reportes/kardex?id_producto` | 13563 | 0 | 200 |
| `POST POST /importaciones (STOCK_INICIAL)` | 13319 | 0 | 160 |
| `POST POST /proveedores` | 26773 | 0 | 35 |

### P03 — Alta de proveedores (NIT único) y asociación de 3 productos a cada uno

| Operación | Peticiones | Errores | p95 (ms) |
|---|---|---|---|
| `POST POST /proveedores` | 9255 | 0 | 26 |
| `POST POST /proveedores/{id}/productos` | 27765 | 0 | 26 |

### K04 — Carga masiva interna de productos, 100 filas por petición (POST /internas/productos/lote, siempre directo)

| Operación | Peticiones | Errores | p95 (ms) |
|---|---|---|---|
| `POST POST /internas/productos/lote (100 filas)` | 980 | 0 | 360 |

## Interpretación

Esta sección se escribió a mano a partir de los datos de arriba. Si se vuelve a correr `resumen.py`, se reemplaza el archivo y hay que agregarla de nuevo.

- **Las 15 pruebas quedan dentro del umbral y no hubo ni un error en 444 783 peticiones.** Las ocho consultas obligatorias cumplen RNF06 con holgura: su p95 va de 28 a 50 ms, contra un límite de 2 000 ms. La corrida se hizo con ms-reportes ya optimizado (páginas en paralelo y copia del catálogo); el antes y el después de esa optimización están en [COMPARACION.md](COMPARACION.md).
- **Estrés (E01): no se quebró, pero sí tocó techo.** Con el criterio de RNF06 nunca salió del umbral de forma sostenida. El rendimiento, en cambio, se estanca a los 172 usuarios y unas 97 peticiones/s. Desde ahí los usuarios que siguen llegando esperan turno: el p95 de las peticiones que sí se completan sigue bajo (48 ms), pero el p99 sube a 76 s y la más lenta tarda 144 s. El límite práctico del sistema en este equipo es esa meseta, no los 300 usuarios. El contenedor que más CPU usa es el Gateway (mediana del 70 %, picos del 168 %), por donde pasan todas las peticiones.
- **Capacidad (S01): sin errores durante 60 minutos con 120 usuarios (el 70 % de la meseta), pero el p95 sube de 65 a 153 ms.** La subida no se debe a una fuga, sino a que **los datos crecen**:
  - S01 hizo 13 319 importaciones de stock inicial y dejó unos 167 000 movimientos en ms-inventario.
  - Las operaciones que leen movimientos se vuelven más lentas entre el primer 20 % y el último 10 % de la prueba: el kardex pasa de 57 a 261 ms, los indicadores de 102 a 248 ms y la importación de 95 a 213 ms.
  - Las que no dependen de los movimientos se mantienen: el listado de productos pasa de 36 a 37 ms.
  - La memoria de ms-reportes pasa de 244 a 300 MiB y la de ms-inventario de 80 a 84 MiB, sin una tendencia que haga pensar en una fuga. La del Gateway pasa de 186 a 372 MiB.
  - Aun así, el peor p95 queda un orden de magnitud por debajo de los 2 s.
- **Valores sueltos:** K01 tuvo una petición de 2,6 s y S01 una de 2,4 s entre miles. Su p99 es de 46 y 170 ms, así que no afectan el criterio.
- **Mejora posible:** si los datos siguieran creciendo, el siguiente punto a atender serían las consultas de movimientos en ms-inventario, que usan el kardex y los indicadores: un índice o un límite por periodo.
