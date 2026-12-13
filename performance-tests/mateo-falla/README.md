# Pruebas de rendimiento — Mateo Falla

15 pruebas con [Locust](https://locust.io) 2.31.8 sobre los tres servicios a cargo de Mateo: **ms-reportes** (R01 a R05), **ms-catalogo**
(K01 a K04) y **ms-proveedores** (P01 a P03), más tres sobre la mezcla de los tres con las tipologías de la guía del taller de Locust
(docente Albeiro Montes): **carga** (M01), **estrés** (E01) y **capacidad** (S01). Usan la misma estructura que las de Brayan
(`../brayan-collazos`) y las de Luis (`../luis-saraza`): `escenarios.py` define las pruebas; `reportes.py`, `catalogo.py`, `proveedores.py` y
`mixto.py` tienen su código; `ejecutar.py` las corre y `resumen.py` escribe [RESULTADOS.md](RESULTADOS.md).

> Parten del borrador que preparó Brayan (PR #20) para completar RNF11. Mateo las ajustó a la guía del taller y a lo que conoce de sus
> servicios: agregó la importación masiva, el filtro por proveedor, la carga masiva interna y las asociaciones, y cambió los estrés y picos
> por servicio por las tres tipologías de la guía sobre una misma mezcla.

## Criterio (RNF06, Entrega 1)

> Las consultas responden en menos de 2 s en el 95 % de los casos (percentil 95) y con menos de 1 % de errores, con
> 50 usuarios simulados al mismo tiempo durante 5 minutos.

Las ocho pruebas de **consulta** por operación verifican RNF06 con exactamente esa carga. Las demás se comparan con el mismo umbral, pero
son **de referencia**. Cada usuario simulado espera entre 1 y 2 s entre operaciones, como una persona usando la interfaz: por eso el número de
usuarios **no** es el de peticiones por segundo (el informe da los dos).

**Qué cuenta como error** (la guía advierte no contar como éxito lo que no lo es): un estado inesperado (por ejemplo, un 409 o un 422 por un
NIT o un código repetido) y un cuerpo que no cumple lo esperado. Por ejemplo, una importación que responde 201 pero no queda `PROCESADA`,
un filtro por proveedor que no devuelve sus 20 productos o un lote que no crea sus 100 productos.

## Las 15 pruebas

| ID | Tipología (guía) | Servicio | Usuarios | Spawn rate | Duración | Qué mide |
|---|---|---|---|---|---|---|
| R01 | carga (RNF06) | ms-reportes | 50 | 5/s | 5 min | Existencias y valorización (`GET /reportes/existencias` y `/reportes/valorizacion`) |
| R02 | carga (RNF06) | ms-reportes | 50 | 5/s | 5 min | Rotación de 30 días e indicadores (`GET /reportes/rotacion` y `/indicadores`) |
| R03 | carga (RNF06) | ms-reportes | 50 | 5/s | 5 min | Kardex de un producto, con y sin periodo (`GET /reportes/kardex`) |
| R04 | carga | ms-reportes | 30 | 5/s | 3 min | Reportes como archivo: CSV de existencias y de kardex, PDF de valorización |
| R05 | carga | ms-reportes | 10 | 2/s | 3 min | **Importación STOCK_INICIAL** de 10 filas (`POST /importaciones`, RF16) |
| K01 | carga (RNF06) | ms-catalogo | 50 | 5/s | 5 min | Listado paginado y un producto (`GET /productos`, `/productos/{id}`) |
| K02 | carga (RNF06) | ms-catalogo | 50 | 5/s | 5 min | Búsqueda por nombre, código y categoría (con subcategorías) y categorías |
| K03 | carga (RNF06) | ms-catalogo → ms-proveedores | 50 | 5/s | 5 min | **Filtro por proveedor** (`GET /productos?id_proveedor`): llamada 8 con RNF18 |
| P01 | carga (RNF06) | ms-proveedores | 50 | 5/s | 5 min | Listado, por razón social y por producto (`GET /proveedores`) |
| P02 | carga (RNF06) | ms-proveedores | 50 | 5/s | 5 min | Un proveedor y sus productos (`GET /proveedores/{id}` y `/productos`) |
| M01 | **carga** | los tres | 50 | 5/s | 10 min | Mezcla: ~85 % GET y ~15 % POST, en meseta (comportamiento nominal) |
| E01 | **estrés** | los tres | 0 → 300 | 2/s | 5 min | La misma mezcla con una rampa agresiva: **punto de quiebre** (usuarios y RPS) |
| S01 | **capacidad** | los tres | 60 (ajustable) | 5/s | 60 min | La misma mezcla, sostenida cerca del máximo estable: **tendencia en el tiempo** |
| P03 | carga | ms-proveedores | 50 | 5/s | 5 min | **Alta de proveedores y asociación** de 3 productos a cada uno |
| K04 | carga | ms-catalogo | 10 | 2/s | 3 min | **Carga masiva interna** de 100 productos por petición (`/internas/productos/lote`) |

La definición exacta (clase, usuarios, spawn rate y duración) está en [escenarios.py](escenarios.py).

### La mezcla (M01, E01 y S01)

La guía pide que carga, estrés y capacidad usen **la misma mezcla** con GET predominante y POST minoritario, y que solo cambie la forma de la
carga. [mixto.py](mixto.py) la define, con el peso de cada operación:

| Operación | Peso |
|---|---|
| `GET /productos` (listado) | 4 |
| `GET /productos/{id}` | 3 |
| `GET /productos?nombre` y `GET /productos?id_proveedor` | 2 + 2 |
| `GET /proveedores` y `GET /proveedores/{id}/productos` | 2 + 2 |
| `GET /reportes/existencias`, `GET /reportes/kardex` y `GET /indicadores` | 1 + 1 + 1 |
| **POST** `/proveedores` (alta) | 2 |
| **POST** `/importaciones` (STOCK_INICIAL de 10 filas) | 1 |

Son 18 de 21 en GET (~86 %) y 3 en POST (~14 %). Las escrituras de la mezcla **no dan de alta productos**: así el catálogo no crece durante la
prueba (los reportes lo recorren entero) y, en S01, una degradación con el tiempo sería del sistema y no de tener más datos.

- **E01 (estrés)**: `resumen.py` busca en el historial segundo a segundo el primer momento en que el p95 pasa de 2 s o los errores de 1 % y
  siguen así 5 s seguidos (sin contar los primeros 10 s, cuando la ventana de percentiles de Locust aún arrastra la primera petición en
  frío), y anota **con cuántos usuarios y a cuántas peticiones por segundo** ocurrió. Busca también la **meseta de rendimiento**: el momento
  en que las peticiones por segundo dejan de crecer aunque lleguen más usuarios (mismo criterio que las pruebas de Brayan).
- **S01 (capacidad)**: la guía pide una carga **cercana al máximo estable, no al quiebre**. Corra E01 primero y ajuste
  `PERF_CAPACIDAD_USUARIOS` a ~70 % de los usuarios del quiebre o, si no se quiebra, de la meseta (por defecto 60). `resumen.py` compara el p95, las peticiones por segundo y
  los errores del primer y el último 10 % de la meseta.

## Orden y datos

- **El orden importa.** ms-reportes recorre todos los productos de ms-catalogo en cada petición, y K04 da de alta miles (en la comprobación
  rápida, ~14 000 en 30 s): por eso las pruebas de reportes van primero, la mezcla (que incluye reportes) después, y las escrituras P03 y K04
  al final. Una primera comprobación con la mezcla después de K04 dio p95 de 2,5 s y 503 en los reportes: medía el tamaño del catálogo, no el
  sistema. `ejecutar.py` las corre en el orden de `escenarios.py` (el de la tabla); si las corre por separado, respete ese orden y prefiera una
  pila nueva.
- **Cada prueba prepara sus datos** al empezar, y eso no cuenta en la medición:
  - catálogo: una categoría con una subcategoría, 60 productos y 3 proveedores con 20 de esos productos cada uno;
  - proveedores: 40 proveedores con 5 productos asociados;
  - reportes: 30 productos con stock en las dos bodegas, un lote y 4 movimientos.
- **Las pruebas escriben en las bases de datos** (productos, proveedores, movimientos e importaciones). Córralas en un entorno de pruebas,
  no sobre los datos de la demo.

## Lo que mostraron (corrida final, 12/12/2026)

Detalle en [RESULTADOS.md](RESULTADOS.md): pila nueva, duración completa (2 h 10 min) y ms-reportes ya optimizado.

- **Las 15 pruebas quedan dentro del umbral, sin un solo error en 444 783 peticiones.** Las ocho consultas obligatorias cumplen RNF06 con
  un p95 de entre 28 y 50 ms.
- **Estrés (E01): no se quebró** con 300 usuarios, pero el rendimiento se estanca a los 172 usuarios y ~97 peticiones/s (meseta). Desde ahí
  las peticiones esperan turno: el p99 llega a 76 s. El contenedor con más CPU es el Gateway.
- **Capacidad (S01)**: 60 min con 120 usuarios (70 % de la meseta) sin errores. El p95 sube de 65 a 153 ms porque la propia prueba
  acumula ~167 000 movimientos en ms-inventario (el kardex y los indicadores los leen); el listado de productos no cambia.

## Optimización: antes y después (Entrega 4)

La primera corrida mostró que **ms-reportes no escalaba con el tamaño del catálogo**: con ~15 000 productos, cada reporte recorría ~150
páginas de ms-catalogo, una tras otra; las llamadas pasaban de 3 s, se abría el cortacircuitos y R01 a R03 respondían 503 en el 66 % al
99,7 % de los casos. La optimización (rama `ms-reportes`) pide las páginas de 8 en 8 y guarda la lista de productos 30 s
(`CATALOGO_CACHE_SEGUNDOS`) para los reportes y el panel.

`comparacion.py` repite R01, R02 y R03 sobre el mismo catálogo grande cambiando solo la imagen de ms-reportes, y escribe
[COMPARACION.md](COMPARACION.md):

```bash
# en el mismo docker run de «Ejecutar», cambiando ejecutar.py por:
python comparacion.py antes     # con la versión anterior de ms-reportes (llena el catálogo hasta 15 000 productos)
python comparacion.py despues   # después de reconstruir ms-reportes con la optimización
python comparacion.py informe   # escribe COMPARACION.md
```

Resultado: los errores pasan del 66–99,7 % al 0 % en las tres, el p95 queda en 28 a 890 ms y las peticiones por segundo suben entre 34 %
y 86 %.

## Ejecutar

Las pruebas se corren **dentro de la red de contenedores**, porque ms-catalogo, ms-proveedores y ms-reportes no publican puertos (RNF09) y
la carga masiva interna (K04) no pasa por el Gateway. Se usa la imagen oficial de Locust, sin instalar nada.

**1. Levantar la pila de pruebas** (desde la raíz del repositorio), con los límites del Gateway subidos para medir los servicios y no el
limitador (RNF19). El informe lo dice en «Entorno»:

```bash
GATEWAY_RATE_LIMIT_PER_MINUTE=100000 GATEWAY_LOGIN_RATE_LIMIT_PER_MINUTE=1000 ./smoke-tests/ejecutar.sh --conservar --sin-limites
```

Al final imprime el Gateway (`http://127.0.0.1:18100`), el administrador (`admin@prueba.test` / `ClaveNueva2026A`) y cómo apagarla.

**2. Registrar CPU y memoria** (opcional, en otra terminal, desde esta carpeta): `./recursos.sh`, y Ctrl+C al terminar.

**3. Correr las pruebas** (desde esta carpeta):

```bash
docker run --rm --network gi-prueba_default -v "$PWD":/mnt/locust -w /mnt/locust \
  -e PERF_MODO=gateway -e PERF_GATEWAY_URL=http://api-gateway:8000 -e PERF_USUARIOS="admin@prueba.test:ClaveNueva2026A" \
  -e PERF_ENTORNO="describa aquí el equipo (CPU, RAM) y cómo se levantó la pila" \
  --entrypoint python locustio/locust:2.31.8 ejecutar.py
```

- Comprobación rápida (10 usuarios, 30 s por prueba; no vale como resultado): agregar `--rapido` al final.
- Preliminar: `ejecutar.py --duracion=2m` (los mismos usuarios, cada prueba dura 2 min).
- Solo algunas: `ejecutar.py R01 K03`. Medir cada servicio aislado: `-e PERF_MODO=directo` (sin `PERF_USUARIOS`).
- Otros datos: `PERF_ID_BODEGA`, `PERF_ID_BODEGA_2`, `PERF_CAPACIDAD_USUARIOS` (la corrida final usó 120, el ~70 % de la meseta de E01;
  pasarlo también a `resumen.py`).

Las 15 con su duración completa tardan unas **2 h 10 min** (S01 sola, 60 min). Cada una deja en `results/` (no se versiona) sus CSV, el
historial y un informe HTML de Locust; al final `resumen.py` escribe [RESULTADOS.md](RESULTADOS.md) con la tabla frente a RNF06, los
parámetros de cada escenario, la versión de Locust, el punto de quiebre de E01, la tendencia de S01 y el CPU y la memoria de los contenedores.
