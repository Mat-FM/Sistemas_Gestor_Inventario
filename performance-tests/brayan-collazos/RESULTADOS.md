# Resultados de las pruebas de rendimiento — Brayan Collazos (API Gateway y ms-inventario)

Generado el 2026-12-13 00:34 con Locust 2.31.8.

Entorno: MacBook Apple M5 Pro, 24 GB de RAM, macOS; Docker Desktop con 15 CPU y 7,7 GiB; pila Docker Compose nueva (proyecto gi-prueba) con el código de develop (eef0236); Locust en un contenedor de la misma red; campaña del 12 al 13 de diciembre de 2026

Estado de la API: los listados del Gateway (usuarios) y de ms-inventario (saldos, kardex, lotes y bodegas) y de ms-catalogo **paginan** (`?pagina&por_pagina`, 20 por defecto, máximo 100); `/categorias` devuelve el árbol completo, sin paginar. Las pruebas G y la mezcla (M01, E01 y S01) van siempre por el Gateway, con una sola cuenta de administrador y los límites de peticiones del Gateway subidos (RNF19) para medir el Gateway y no el limitador.

Criterio RNF06: p95 < 2000 ms y errores < 1 %. Las pruebas de referencia se comparan con el mismo umbral, pero RNF06 solo obliga a las consultas. Un estado inesperado o un cuerpo que no cumple lo esperado (un listado vacío o sin `meta`, un movimiento sin `id_movimiento`, un reintento que devuelve otro movimiento) cuenta como error.

| Prueba | Tipología | Qué ejercita | Vía | Peticiones | Errores | Mediana (ms) | p95 (ms) | p99 (ms) | Máx. (ms) | Peticiones/s | Resultado |
|---|---|---|---|---|---|---|---|---|---|---|---|
| G01 SaludDelGateway | carga | consulta | gateway | 9792 | 0 (0.00%) | 5 | 8 | 10 | 2569 | 32.7 | CUMPLE |
| G02 UsuariosYRoles | carga | consulta | gateway | 9759 | 0 (0.00%) | 8 | 12 | 16 | 185 | 32.6 | CUMPLE |
| G03 ProxyACatalogo | carga | consulta | gateway | 9772 | 0 (0.00%) | 11 | 15 | 19 | 450 | 32.6 | CUMPLE |
| G04 ProxyAInventario | carga | consulta | gateway | 9809 | 0 (0.00%) | 9 | 13 | 21 | 715 | 32.8 | CUMPLE |
| I01 ListadoSaldos | carga | consulta | directo | 9827 | 0 (0.00%) | 2 | 5 | 6 | 18 | 32.8 | CUMPLE |
| I02 KardexConFiltros | carga | consulta | directo | 9819 | 0 (0.00%) | 3 | 5 | 6 | 28 | 32.7 | CUMPLE |
| I03 LotesFefo | carga | consulta | directo | 9739 | 0 (0.00%) | 3 | 6 | 11 | 55 | 32.5 | CUMPLE |
| M01 CargaMixta | carga | mezcla | gateway | 19398 | 0 (0.00%) | 23 | 50 | 96 | 3385 | 32.4 | dentro del umbral |
| E01 EstresMixto | estres | mezcla | gateway | 25635 | 0 (0.00%) | 29 | 130 | 80000 | 142633 | 83.6 | dentro del umbral |
| S01 CapacidadMixta | capacidad | mezcla | gateway | 276188 | 0 (0.00%) | 28 | 150 | 770 | 2193 | 76.7 | dentro del umbral |
| G05 EscrituraPorElGateway | carga | escritura | gateway | 9564 | 0 (0.00%) | 32 | 56 | 88 | 218 | 31.9 | dentro del umbral |
| G06 InicioDeSesion | carga | sesion | gateway | 945 | 0 (0.00%) | 340 | 420 | 550 | 674 | 5.3 | dentro del umbral |
| I04 RegistrarEntradas | carga | escritura | directo | 9722 | 0 (0.00%) | 16 | 32 | 72 | 468 | 32.4 | dentro del umbral |
| I05 IdempotenciaReintentos | carga | idempotencia | directo | 28162 | 0 (0.00%) | 4 | 30 | 60 | 1161 | 157.2 | dentro del umbral |
| I06 SalidasMismoSaldo | carga | contencion | directo | 13714 | 0 (0.00%) | 22 | 68 | 140 | 1955 | 76.5 | dentro del umbral |

## Parámetros de cada escenario

| Prueba | Usuarios | Spawn rate (usuarios/s) | Duración | Host |
|---|---|---|---|---|
| G01 | 50 | 5 | 5m | http://api-gateway:8000 |
| G02 | 50 | 5 | 5m | http://api-gateway:8000 |
| G03 | 50 | 5 | 5m | http://api-gateway:8000 |
| G04 | 50 | 5 | 5m | http://api-gateway:8000 |
| I01 | 50 | 5 | 5m | http://ms-inventario:3000 |
| I02 | 50 | 5 | 5m | http://ms-inventario:3000 |
| I03 | 50 | 5 | 5m | http://ms-inventario:3000 |
| M01 | 50 | 5 | 10m | http://api-gateway:8000 |
| E01 | 300 | 2 | 5m | http://api-gateway:8000 |
| S01 | 120 | 5 | 60m | http://api-gateway:8000 |
| G05 | 50 | 5 | 5m | http://api-gateway:8000 |
| G06 | 10 | 2 | 3m | http://api-gateway:8000 |
| I04 | 50 | 5 | 5m | http://ms-inventario:3000 |
| I05 | 50 | 10 | 3m | http://ms-inventario:3000 |
| I06 | 30 | 10 | 3m | http://ms-inventario:3000 |

## Estrés (E01): punto de quiebre

**No se quebró**: llegó a 300 usuarios y 100.9 peticiones/s sin salir del umbral de forma sostenida.

**Meseta de rendimiento a los 78 s, con 168 usuarios y 95.7 peticiones/s**: desde ahí las peticiones por segundo no crecen aunque lleguen hasta 300 usuarios. Los 132 de más esperan turno sin completar peticiones (no cuentan en el p95 ni en los errores); la petición más lenta tardó 143 s.

## Capacidad (S01): tendencia en el tiempo con 120 usuarios

| Tramo | p95 medio (ms) | Peticiones/s | Errores |
|---|---|---|---|
| Primer 10 % de la meseta | 67 | 77.9 | 0.00% |
| Último 10 % de la meseta | 131 | 77.5 | 0.00% |

Cambio del p95 entre los dos tramos: +95% → **se degrada con el tiempo** (se toma como estable un cambio menor del 20 %).

Lectura por minuto (minutos 5 a 58): mediana del p95 de cada minuto **67 ms** en la primera mitad y **195 ms** en la segunda; 14 de 54 minutos superan tres veces la mediana de la primera mitad (el primero, el minuto 25).

Peor ventana de 4 minutos (44 a 47): p95 de 755 ms a 67.0 peticiones/s (lo habitual: 78.1).

Una subida con picos que se recupera no es lo mismo que una degradación continua: contrastarla con `results/recursos.csv` (contenedores que la prueba no usa) y con el crecimiento de los datos antes de atribuirla al sistema.

## CPU y memoria de los contenedores

| Contenedor | CPU mediana (%) | CPU máx. (%) | Memoria en el pico |
|---|---|---|---|
| gi-prueba-api-gateway-1 | 48.3 | 555.1 | 432.3MiB / 7.748GiB |
| gi-prueba-ms-catalogo-1 | 11.8 | 99.1 | 56.81MiB / 7.748GiB |
| gi-prueba-db-api-gateway-1 | 11.3 | 136.8 | 501.8MiB / 7.748GiB |
| gi-prueba-ms-inventario-1 | 9.9 | 166.0 | 117.4MiB / 7.748GiB |
| gi-prueba-db-ms-inventario-1 | 5.8 | 139.8 | 69.09MiB / 7.748GiB |
| gi-prueba-db-ms-catalogo-1 | 2.6 | 100.7 | 474.8MiB / 7.748GiB |
| gi-prueba-db-ms-proveedores-1 | 0.3 | 162.9 | 467.8MiB / 7.748GiB |
| gi-prueba-ms-reportes-1 | 0.0 | 114.0 | 229.3MiB / 7.748GiB |
| gi-prueba-ms-notificaciones-1 | 0.0 | 297.4 | 73.66MiB / 7.748GiB |
| gi-prueba-web-client-1 | 0.0 | 120.5 | 64.98MiB / 7.748GiB |
| gi-prueba-ms-proveedores-1 | 0.0 | 25.2 | 52.51MiB / 7.748GiB |
| gi-prueba-ms-compras-1 | 0.0 | 24.3 | 35.75MiB / 7.748GiB |
| gi-prueba-db-ms-compras-1 | 0.0 | 120.8 | 24.45MiB / 7.748GiB |
| gi-prueba-db-ms-notificaciones-1 | 0.0 | 125.1 | 27.78MiB / 7.748GiB |
| gi-prueba-db-ms-reportes-1 | 0.0 | 56.5 | 25.53MiB / 7.748GiB |

## Detalle por operación

### G01 — GET /health: lo mínimo que cuesta una petición al Gateway (sin sesión ni base de datos)

| Operación | Peticiones | Errores | p95 (ms) |
|---|---|---|---|
| `GET GET /health` | 9792 | 0 | 8 |

### G02 — Usuarios y roles, que resuelve el propio Gateway con su base MySQL (JWT, usuario releído en cada petición)

| Operación | Peticiones | Errores | p95 (ms) |
|---|---|---|---|
| `GET GET /api/roles` | 2419 | 0 | 11 |
| `GET GET /api/usuarios` | 7340 | 0 | 12 |

### G03 — Consultas de productos y categorías reenviadas a ms-catalogo

| Operación | Peticiones | Errores | p95 (ms) |
|---|---|---|---|
| `GET GET /api/categorias` | 1910 | 0 | 15 |
| `GET GET /api/productos` | 5902 | 0 | 16 |
| `GET GET /api/productos?nombre` | 1960 | 0 | 15 |

### G04 — Saldos, kardex y bodegas reenviados a ms-inventario

| Operación | Peticiones | Errores | p95 (ms) |
|---|---|---|---|
| `GET GET /api/bodegas` | 2006 | 0 | 13 |
| `GET GET /api/movimientos` | 3846 | 0 | 13 |
| `GET GET /api/saldos` | 3957 | 0 | 13 |

### I01 — Listado paginado de saldos por producto y bodega (GET /saldos)

| Operación | Peticiones | Errores | p95 (ms) |
|---|---|---|---|
| `GET GET /saldos` | 9827 | 0 | 5 |

### I02 — Kardex paginado y filtrado por tipo, bodega, producto y fechas (GET /movimientos)

| Operación | Peticiones | Errores | p95 (ms) |
|---|---|---|---|
| `GET GET /movimientos` | 4203 | 0 | 5 |
| `GET GET /movimientos?fechas&id_producto` | 2765 | 0 | 5 |
| `GET GET /movimientos?tipo&id_bodega` | 2851 | 0 | 5 |

### I03 — Lotes con existencia en orden FEFO, por vencer y por producto (GET /lotes)

| Operación | Peticiones | Errores | p95 (ms) |
|---|---|---|---|
| `GET GET /lotes?id_producto&id_bodega` | 3235 | 0 | 6 |
| `GET GET /lotes?vence_antes_de` | 6504 | 0 | 6 |

### M01 — Carga: ~85 % GET y ~15 % POST por el Gateway hacia ms-inventario y ms-catalogo, 50 usuarios en meseta

| Operación | Peticiones | Errores | p95 (ms) |
|---|---|---|---|
| `GET GET /api/bodegas` | 1033 | 0 | 41 |
| `GET GET /api/lotes?vence_antes_de` | 1884 | 0 | 41 |
| `GET GET /api/movimientos` | 3856 | 0 | 39 |
| `GET GET /api/productos` | 2862 | 0 | 52 |
| `GET GET /api/productos?nombre` | 942 | 0 | 50 |
| `GET GET /api/saldos` | 4869 | 0 | 39 |
| `GET GET /api/usuarios` | 1029 | 0 | 38 |
| `POST POST /api/movimientos (ENTRADA)` | 1934 | 0 | 66 |
| `POST POST /api/movimientos (SALIDA)` | 989 | 0 | 67 |

### E01 — Estrés: la misma mezcla con una rampa hasta 300 usuarios (2 por segundo), para hallar el punto de quiebre

| Operación | Peticiones | Errores | p95 (ms) |
|---|---|---|---|
| `GET GET /api/bodegas` | 1198 | 0 | 120 |
| `GET GET /api/lotes?vence_antes_de` | 2566 | 0 | 120 |
| `GET GET /api/movimientos` | 5051 | 0 | 120 |
| `GET GET /api/productos` | 3906 | 0 | 130 |
| `GET GET /api/productos?nombre` | 1349 | 0 | 140 |
| `GET GET /api/saldos` | 6525 | 0 | 120 |
| `GET GET /api/usuarios` | 1241 | 0 | 130 |
| `POST POST /api/movimientos (ENTRADA)` | 2546 | 0 | 160 |
| `POST POST /api/movimientos (SALIDA)` | 1253 | 0 | 150 |

### S01 — Capacidad (soak): la misma mezcla con 120 usuarios durante 60 min, para ver la tendencia en el tiempo

| Operación | Peticiones | Errores | p95 (ms) |
|---|---|---|---|
| `GET GET /api/bodegas` | 13809 | 0 | 130 |
| `GET GET /api/lotes?vence_antes_de` | 27651 | 0 | 140 |
| `GET GET /api/movimientos` | 55614 | 0 | 150 |
| `GET GET /api/productos` | 41405 | 0 | 160 |
| `GET GET /api/productos?nombre` | 13612 | 0 | 170 |
| `GET GET /api/saldos` | 68600 | 0 | 140 |
| `GET GET /api/usuarios` | 14033 | 0 | 140 |
| `POST POST /api/movimientos (ENTRADA)` | 27642 | 0 | 190 |
| `POST POST /api/movimientos (SALIDA)` | 13822 | 0 | 180 |

### G05 — POST /movimientos por el Gateway, con su Idempotency-Key, hacia ms-inventario (que valida con ms-catalogo)

| Operación | Peticiones | Errores | p95 (ms) |
|---|---|---|---|
| `POST POST /api/movimientos` | 9564 | 0 | 56 |

### G06 — POST /auth/login: lo que cuesta emitir un token (contraseña con bcrypt y firma del JWT)

| Operación | Peticiones | Errores | p95 (ms) |
|---|---|---|---|
| `POST POST /api/auth/login` | 945 | 0 | 420 |

### I04 — Entradas de mercancía a la vez (POST /movimientos): una transacción por movimiento, con clave de idempotencia

| Operación | Peticiones | Errores | p95 (ms) |
|---|---|---|---|
| `POST POST /movimientos (ENTRADA)` | 9722 | 0 | 32 |

### I05 — El mismo movimiento reintentado con la misma clave devuelve el original sin duplicarse (RNF17)

| Operación | Peticiones | Errores | p95 (ms) |
|---|---|---|---|
| `POST POST /movimientos (primer intento)` | 11240 | 0 | 44 |
| `POST POST /movimientos (reintento)` | 16922 | 0 | 5 |

### I06 — Salidas simultáneas sobre la MISMA fila de saldo (SELECT … FOR UPDATE): deben serializarse sin errores

| Operación | Peticiones | Errores | p95 (ms) |
|---|---|---|---|
| `POST POST /movimientos (SALIDA mismo saldo)` | 13714 | 0 | 68 |
