# Resultados de las pruebas de rendimiento — Luis Saraza (ms-compras y ms-notificaciones)

Generado el 2026-12-12 20:30 con Locust 2.31.8.

Entorno: Intel Core Ultra 5 225H (14 hilos), 15 GB de RAM, Linux 7.0. Pila Docker Compose aislada y nueva (proyecto gi-prueba, límites del Gateway subidos); Locust en el mismo equipo.

Estado de la API: los listados de ms-compras (órdenes y devoluciones) y de ms-notificaciones **paginan** (`?pagina&por_pagina`, 20 por defecto). Las rutas `/internas/notificaciones` (N04, N05 y los avisos de la mezcla) van siempre directo a ms-notificaciones: el Gateway no las publica.

Criterio RNF06: p95 < 2000 ms y errores < 1 %. Las pruebas de referencia se comparan con el mismo umbral, pero RNF06 solo obliga a las consultas. Un estado distinto del esperado (por ejemplo, un 409 en vez de un 201, o un aviso que no responde 202) cuenta como error.

| Prueba | Tipología | Qué ejercita | Vía | Peticiones | Errores | Mediana (ms) | p95 (ms) | p99 (ms) | Máx. (ms) | Peticiones/s | Resultado |
|---|---|---|---|---|---|---|---|---|---|---|---|
| C01 ListadoOrdenes | carga | consulta | gateway | 644 | 0 (0.00%) | 46 | 78 | 680 | 1682 | 26.8 | CUMPLE |
| C02 FiltrosOrdenes | carga | consulta | gateway | 573 | 0 (0.00%) | 45 | 110 | 170 | 187 | 23.9 | CUMPLE |
| C03 DetalleYRecepciones | carga | consulta | gateway | 588 | 0 (0.00%) | 45 | 79 | 150 | 166 | 24.5 | CUMPLE |
| C04 ListadoDevoluciones | carga | consulta | gateway | 586 | 0 (0.00%) | 43 | 110 | 190 | 191 | 24.4 | CUMPLE |
| N01 ListadoNotificaciones | carga | consulta | gateway | 638 | 0 (0.00%) | 44 | 69 | 89 | 114 | 26.6 | CUMPLE |
| N02 FiltrosNotificaciones | carga | consulta | gateway | 741 | 0 (0.00%) | 43 | 67 | 100 | 463 | 30.9 | CUMPLE |
| N03 PreferenciasYConfiguracion | carga | consulta | gateway | 649 | 0 (0.00%) | 42 | 64 | 96 | 895 | 27.1 | CUMPLE |
| M01 CargaMixta | carga | mezcla | gateway | 1020 | 0 (0.00%) | 43 | 75 | 180 | 241 | 26.0 | dentro del umbral |
| E01 EstresMixto | estres | mezcla | gateway | 6169 | 0 (0.00%) | 44 | 61 | 74 | 27584 | 58.5 | dentro del umbral |
| S01 CapacidadMixta | capacidad | mezcla | gateway | 6627 | 0 (0.00%) | 44 | 61 | 79 | 185 | 66.6 | dentro del umbral |
| C05 CrearOrdenes | carga | escritura | gateway | 485 | 0 (0.00%) | 47 | 77 | 100 | 114 | 25.5 | dentro del umbral |
| C06 CicloCompleto | carga | integracion | gateway | 703 | 0 (0.00%) | 51 | 120 | 140 | 185 | 37.0 | dentro del umbral |
| C07 RecepcionesConcurrentes | carga | contencion | gateway | 324 | 0 (0.00%) | 200 | 430 | 570 | 634 | 17.1 | dentro del umbral |
| N04 AvisosInternos | carga | escritura | directo (ruta interna) | 487 | 0 (0.00%) | 8 | 23 | 52 | 59 | 25.6 | dentro del umbral |
| N05 AvisosDuplicados | carga | contencion | directo (ruta interna) | 561 | 0 (0.00%) | 7 | 60 | 110 | 110 | 29.5 | dentro del umbral |

## Parámetros de cada escenario

| Prueba | Usuarios | Spawn rate (usuarios/s) | Duración | Host |
|---|---|---|---|---|
| C01 | 50 | 5 | 25s | http://api-gateway:8000 |
| C02 | 50 | 5 | 25s | http://api-gateway:8000 |
| C03 | 50 | 5 | 25s | http://api-gateway:8000 |
| C04 | 50 | 5 | 25s | http://api-gateway:8000 |
| N01 | 50 | 5 | 25s | http://api-gateway:8000 |
| N02 | 50 | 5 | 25s | http://api-gateway:8000 |
| N03 | 50 | 5 | 25s | http://api-gateway:8000 |
| M01 | 50 | 5 | 40s | http://api-gateway:8000 |
| E01 | 300 | 2 | 100s | http://api-gateway:8000 |
| S01 | 117 | 5 | 100s | http://api-gateway:8000 |
| C05 | 50 | 5 | 20s | http://api-gateway:8000 |
| C06 | 20 | 2 | 20s | http://api-gateway:8000 |
| C07 | 30 | 10 | 20s | http://api-gateway:8000 |
| N04 | 50 | 5 | 20s | http://ms-notificaciones:5000 |
| N05 | 50 | 10 | 20s | http://ms-notificaciones:5000 |

## Estrés (E01): meseta y punto de quiebre

**Meseta desde 168 usuarios y ~94 peticiones/s** (media móvil de 10 s; máximo 98.4/s). El ~70 % de esos usuarios, 118, es la carga para S01 (PERF_CAPACIDAD_USUARIOS).

**No se quebró**: llegó a 198 usuarios y 99.2 peticiones/s sin salir del umbral de forma sostenida.

## Capacidad (S01): tendencia en el tiempo con 117 usuarios

| Tramo | p95 medio (ms) | Peticiones/s | Errores |
|---|---|---|---|
| Primer 10 % de la meseta | 60 | 65.3 | 0.00% |
| Último 10 % de la meseta | 58 | 75.3 | 0.00% |

Cambio del p95: -3% → **estable** (se toma como estable un cambio menor del 20 %).

## CPU y memoria de los contenedores

| Contenedor | CPU máx. (%) | Memoria en ese momento |
|---|---|---|
| gi-prueba-api-gateway-1 | 293.7 | 402.2MiB / 15.06GiB |
| gi-prueba-db-api-gateway-1 | 74.2 | 577.8MiB / 15.06GiB |
| gi-prueba-ms-compras-1 | 54.9 | 117MiB / 15.06GiB |
| gi-prueba-ms-notificaciones-1 | 52.5 | 87.47MiB / 15.06GiB |
| gi-prueba-ms-inventario-1 | 37.3 | 69.04MiB / 15.06GiB |
| gi-prueba-ms-reportes-1 | 36.2 | 210.3MiB / 15.06GiB |
| gi-prueba-ms-catalogo-1 | 33.4 | 51.94MiB / 15.06GiB |
| gi-prueba-db-ms-compras-1 | 27.7 | 51.48MiB / 15.06GiB |
| gi-prueba-db-ms-notificaciones-1 | 17.6 | 37.96MiB / 15.06GiB |
| gi-prueba-db-ms-inventario-1 | 16.9 | 95.75MiB / 15.06GiB |
| gi-prueba-web-client-1 | 15.1 | 36.15MiB / 15.06GiB |
| gi-prueba-db-ms-reportes-1 | 14.7 | 29.6MiB / 15.06GiB |
| gi-prueba-db-ms-proveedores-1 | 13.9 | 443.4MiB / 15.06GiB |
| gi-prueba-ms-proveedores-1 | 13.7 | 36.75MiB / 15.06GiB |
| gi-prueba-db-ms-catalogo-1 | 13.3 | 444.5MiB / 15.06GiB |

## Detalle por operación

### C01 — Listado paginado de órdenes de compra (GET /ordenes-compra)

| Operación | Peticiones | Errores | p95 (ms) |
|---|---|---|---|
| `GET GET /ordenes-compra` | 644 | 0 | 78 |

### C02 — Órdenes filtradas por estado, por bodega y proveedor, y por rango de fechas

| Operación | Peticiones | Errores | p95 (ms) |
|---|---|---|---|
| `GET GET /ordenes-compra?estado` | 277 | 0 | 120 |
| `GET GET /ordenes-compra?fecha_desde&fecha_hasta` | 94 | 0 | 74 |
| `GET GET /ordenes-compra?id_bodega_destino&id_proveedor` | 202 | 0 | 120 |

### C03 — Una orden con sus líneas y recepciones, y las recepciones de una orden (GET /ordenes-compra/{id} y /recepciones)

| Operación | Peticiones | Errores | p95 (ms) |
|---|---|---|---|
| `GET GET /ordenes-compra/{id}` | 382 | 0 | 83 |
| `GET GET /ordenes-compra/{id}/recepciones` | 206 | 0 | 72 |

### C04 — Devoluciones a proveedor, todas y por proveedor (GET /devoluciones-proveedor)

| Operación | Peticiones | Errores | p95 (ms) |
|---|---|---|---|
| `GET GET /devoluciones-proveedor` | 377 | 0 | 120 |
| `GET GET /devoluciones-proveedor?id_proveedor` | 209 | 0 | 87 |

### N01 — Notificaciones del rol del usuario, primera y otras páginas (GET /notificaciones)

| Operación | Peticiones | Errores | p95 (ms) |
|---|---|---|---|
| `GET GET /notificaciones` | 480 | 0 | 68 |
| `GET GET /notificaciones?pagina` | 158 | 0 | 73 |

### N02 — Notificaciones sin leer y por tipo, y marcar una como leída (?leida, ?tipo, POST /leida)

| Operación | Peticiones | Errores | p95 (ms) |
|---|---|---|---|
| `GET GET /notificaciones?leida=false` | 368 | 0 | 70 |
| `GET GET /notificaciones?tipo` | 269 | 0 | 68 |
| `POST POST /notificaciones/{id}/leida` | 104 | 0 | 59 |

### N03 — Preferencia de correo (ver y guardar) y configuración de alertas

| Operación | Peticiones | Errores | p95 (ms) |
|---|---|---|---|
| `GET GET /configuracion-alertas` | 170 | 0 | 68 |
| `GET GET /preferencias/mia` | 332 | 0 | 58 |
| `PUT PUT /preferencias/mia` | 147 | 0 | 75 |

### M01 — Carga: ~86 % GET y ~14 % POST sobre ms-compras y ms-notificaciones, 50 usuarios en meseta

| Operación | Peticiones | Errores | p95 (ms) |
|---|---|---|---|
| `GET GET /devoluciones-proveedor` | 49 | 0 | 68 |
| `GET GET /notificaciones` | 149 | 0 | 73 |
| `GET GET /notificaciones?leida=false` | 95 | 0 | 88 |
| `GET GET /ordenes-compra` | 181 | 0 | 120 |
| `GET GET /ordenes-compra/{id}` | 126 | 0 | 84 |
| `GET GET /ordenes-compra/{id}/recepciones` | 118 | 0 | 66 |
| `GET GET /ordenes-compra?estado` | 102 | 0 | 160 |
| `GET GET /preferencias/mia` | 49 | 0 | 59 |
| `POST POST /internas/notificaciones` | 48 | 0 | 13 |
| `POST POST /ordenes-compra` | 103 | 0 | 75 |

### E01 — Estrés: la misma mezcla con una rampa hasta 300 usuarios (2 por segundo), para hallar el quiebre y la meseta

| Operación | Peticiones | Errores | p95 (ms) |
|---|---|---|---|
| `GET GET /devoluciones-proveedor` | 273 | 0 | 59 |
| `GET GET /notificaciones` | 865 | 0 | 61 |
| `GET GET /notificaciones?leida=false` | 545 | 0 | 60 |
| `GET GET /ordenes-compra` | 1228 | 0 | 58 |
| `GET GET /ordenes-compra/{id}` | 923 | 0 | 60 |
| `GET GET /ordenes-compra/{id}/recepciones` | 570 | 0 | 60 |
| `GET GET /ordenes-compra?estado` | 601 | 0 | 61 |
| `GET GET /preferencias/mia` | 301 | 0 | 63 |
| `POST POST /internas/notificaciones` | 295 | 0 | 19 |
| `POST POST /ordenes-compra` | 568 | 0 | 66 |

### S01 — Capacidad (soak): la misma mezcla con 117 usuarios durante 60 min, para ver la tendencia en el tiempo

| Operación | Peticiones | Errores | p95 (ms) |
|---|---|---|---|
| `GET GET /devoluciones-proveedor` | 326 | 0 | 60 |
| `GET GET /notificaciones` | 949 | 0 | 61 |
| `GET GET /notificaciones?leida=false` | 628 | 0 | 62 |
| `GET GET /ordenes-compra` | 1303 | 0 | 60 |
| `GET GET /ordenes-compra/{id}` | 954 | 0 | 59 |
| `GET GET /ordenes-compra/{id}/recepciones` | 623 | 0 | 58 |
| `GET GET /ordenes-compra?estado` | 587 | 0 | 63 |
| `GET GET /preferencias/mia` | 322 | 0 | 62 |
| `POST POST /internas/notificaciones` | 328 | 0 | 16 |
| `POST POST /ordenes-compra` | 607 | 0 | 64 |

### C05 — Creación de órdenes a la vez (POST /ordenes-compra): número consecutivo sin repetir

| Operación | Peticiones | Errores | p95 (ms) |
|---|---|---|---|
| `POST POST /ordenes-compra` | 485 | 0 | 77 |

### C06 — Crear → enviar → recibir con lote → consultar: compras llama a inventario (y este a catálogo) y avisa a notificaciones

| Operación | Peticiones | Errores | p95 (ms) |
|---|---|---|---|
| `POST C06 1. POST /ordenes-compra` | 176 | 0 | 76 |
| `PATCH C06 2. PATCH /ordenes-compra/{id}/estado` | 176 | 0 | 72 |
| `POST C06 3. POST /ordenes-compra/{id}/recepciones` | 176 | 0 | 140 |
| `GET C06 4. GET /ordenes-compra/{id}` | 175 | 0 | 60 |

### C07 — Recepciones simultáneas sobre la MISMA orden (candado por orden en PostgreSQL)

| Operación | Peticiones | Errores | p95 (ms) |
|---|---|---|---|
| `POST POST /ordenes-compra/{id}/recepciones (misma orden)` | 324 | 0 | 430 |

### N04 — Avisos internos nuevos de inventario (STOCK_BAJO) y compras (ORDEN_RECIBIDA) (POST /internas/notificaciones)

| Operación | Peticiones | Errores | p95 (ms) |
|---|---|---|---|
| `POST POST /internas/notificaciones` | 487 | 0 | 23 |

### N05 — Avisos repetidos para 5 productos: el índice único no deja duplicar alertas sin leer

| Operación | Peticiones | Errores | p95 (ms) |
|---|---|---|---|
| `POST POST /internas/notificaciones (repetido)` | 561 | 0 | 60 |
