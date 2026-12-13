# Pruebas de rendimiento — Brayan Collazos

15 pruebas con [Locust](https://locust.io) 2.31.8 sobre los dos servicios a cargo de Brayan: el **API Gateway** (G01 a G06) y
**ms-inventario** (I01 a I06), más tres sobre la mezcla de ambos con las tipologías de la guía del taller de Locust (docente Albeiro
Montes): **carga** (M01), **estrés** (E01) y **capacidad** (S01). Usan la misma estructura que las de Mateo (`../mateo-falla`) y las de Luis
(`../luis-saraza`): `escenarios.py` define las pruebas; `gateway.py`, `inventario.py` y `mixto.py` tienen su código; `ejecutar.py` las corre
y `resumen.py` escribe [RESULTADOS.md](RESULTADOS.md).

> **Sobre la guía del taller.** El texto de la guía no está en el repositorio: esta adaptación sigue la lectura que de ella hizo Mateo en
> `../mateo-falla` (las tres tipologías sobre una misma mezcla, spawn rate, qué cuenta como error, registro de CPU y memoria y qué documentar
> por escenario). Conviene contrastarla con el documento original.

## Criterio (RNF06, Entrega 1)

> Las consultas responden en menos de 2 s en el 95 % de los casos (percentil 95) y con menos de 1 % de errores, con
> 50 usuarios simulados al mismo tiempo durante 5 minutos.

Las siete pruebas de **consulta** (G01 a G04 e I01 a I03) verifican RNF06 con exactamente esa carga. Las demás se comparan con el mismo
umbral, pero son **de referencia**. Cada usuario simulado espera entre 1 y 2 s entre operaciones, como una persona usando la interfaz: por eso
el número de usuarios **no** es el de peticiones por segundo (el informe da los dos).

**Qué cuenta como error** (la guía advierte no contar como éxito lo que no lo es): un estado inesperado (un 409 por stock insuficiente, un
429 por el límite de peticiones…) y un cuerpo que no cumple lo esperado: un listado vacío o sin `meta`, un movimiento sin `id_movimiento`
o un reintento idempotente que devuelve otro movimiento.

## Las 15 pruebas

| ID | Tipología (guía) | Servicio | Usuarios | Spawn rate | Duración | Qué mide |
|---|---|---|---|---|---|---|
| G01 | carga (RNF06) | Gateway | 50 | 5/s | 5 min | `GET /health`: lo mínimo que cuesta una petición al Gateway (sin sesión ni base de datos) |
| G02 | carga (RNF06) | Gateway | 50 | 5/s | 5 min | Usuarios y roles, que resuelve el propio Gateway con su base MySQL (valida el JWT y relee al usuario en cada petición) |
| G03 | carga (RNF06) | Gateway → ms-catalogo | 50 | 5/s | 5 min | Productos y categorías reenviados a ms-catalogo |
| G04 | carga (RNF06) | Gateway → ms-inventario | 50 | 5/s | 5 min | Saldos, kardex y bodegas reenviados a ms-inventario |
| I01 | carga (RNF06) | ms-inventario | 50 | 5/s | 5 min | Listado paginado de saldos por producto y bodega (`GET /saldos`) |
| I02 | carga (RNF06) | ms-inventario | 50 | 5/s | 5 min | Kardex paginado y filtrado por tipo, bodega, producto y fechas (`GET /movimientos`) |
| I03 | carga (RNF06) | ms-inventario | 50 | 5/s | 5 min | Lotes con existencia en orden FEFO, por vencer y por producto (`GET /lotes`) |
| M01 | **carga** | los dos | 50 | 5/s | 10 min | Mezcla: ~85 % GET y ~15 % POST por el Gateway, en meseta (comportamiento nominal) |
| E01 | **estrés** | los dos | 0 → 300 | 2/s | 5 min | La misma mezcla con una rampa agresiva: **punto de quiebre** (usuarios y RPS) |
| S01 | **capacidad** | los dos | 120 (ajustable) | 5/s | 60 min | La misma mezcla, sostenida cerca del máximo estable: **tendencia en el tiempo** |
| G05 | carga | Gateway → ms-inventario | 50 | 5/s | 5 min | `POST /movimientos` por el Gateway, con su `Idempotency-Key` |
| G06 | carga | Gateway | 10 | 2/s | 3 min | **Inicio de sesión** (`POST /auth/login`): contraseña con bcrypt y firma del JWT |
| I04 | carga | ms-inventario | 50 | 5/s | 5 min | Entradas de mercancía a la vez (`POST /movimientos`): una transacción por movimiento |
| I05 | carga | ms-inventario | 50 | 10/s | 3 min | El mismo movimiento reintentado con la misma clave devuelve el original y no se duplica (RNF17) |
| I06 | carga | ms-inventario | 30 | 10/s | 3 min | Salidas simultáneas sobre la **misma** fila de saldo (`SELECT … FOR UPDATE`): se serializan sin errores |

La definición exacta (clase, usuarios, spawn rate y duración) está en [escenarios.py](escenarios.py). Respecto a la versión anterior, el estrés
y el pico por servicio (G06, G07, I07 e I08) pasaron a ser las tres tipologías sobre la mezcla, y se agregó G06 (inicio de sesión).

### La mezcla (M01, E01 y S01)

La guía pide que carga, estrés y capacidad usen **la misma mezcla** con GET predominante y POST minoritario, y que solo cambie la forma de la
carga. [mixto.py](mixto.py) la define, siempre por el Gateway (como las pruebas G):

| Operación | Peso |
|---|---|
| `GET /saldos` | 5 |
| `GET /movimientos` (kardex) | 4 |
| `GET /productos` (ms-catalogo) | 3 |
| `GET /lotes?vence_antes_de` | 2 |
| `GET /productos?nombre`, `GET /usuarios` y `GET /bodegas` | 1 + 1 + 1 |
| **POST** `/movimientos` ENTRADA | 2 |
| **POST** `/movimientos` SALIDA | 1 |

Son 17 de 20 en GET (85 %) y 3 en POST (15 %). El stock de preparación (1 000 000 de unidades por producto y bodega) no se agota ni en los
60 minutos de S01 (unas 7 000 salidas de 1 a 3 unidades), así que un 409 `STOCK_INSUFICIENTE` sería un defecto y no el fin de las existencias.

- **E01 (estrés)**: `resumen.py` busca en el historial segundo a segundo el primer momento en que el p95 pasa de 2 s o los errores de 1 % y
  siguen así 5 s seguidos, y anota **con cuántos usuarios y a cuántas peticiones por segundo** ocurrió. Como esa regla no ve a los usuarios
  que esperan turno sin completar peticiones (no dejan muestras), también anota la **meseta de rendimiento**: el momento en que las
  peticiones por segundo dejan de crecer aunque sigan entrando usuarios.
- **S01 (capacidad)**: la guía pide una carga **cercana al máximo estable, no al quiebre**: ~70 % de los usuarios de la meseta de E01. En la
  medición de diciembre E01 se estancó en ~168 usuarios (en la anterior, ~172), y el 70 % es **120** (el valor por defecto; se cambia con `PERF_CAPACIDAD_USUARIOS`). `resumen.py` compara el p95, las peticiones por segundo y
  los errores del primer y el último 10 % de la meseta.

## Orden y datos

- **El orden importa.** `escenarios.py` pone las consultas primero, luego la mezcla y al final las escrituras (G05, G06 e I04 a I06):
  las escrituras agregan miles de movimientos y cambian lo que leen las pruebas siguientes (el kardex, los saldos), y S01 tiene que medir el
  sistema y no un kardex que crece. `ejecutar.py` las corre en ese orden; si las corre por separado, respételo y prefiera una pila nueva.
- Dos bodegas activas (`PERF_ID_BODEGA`=1 y `PERF_ID_BODEGA_2`=2) y dos productos activos (`PERF_ID_PRODUCTO`=1 y `PERF_ID_PRODUCTO_2`=2):
  ms-inventario valida el producto con ms-catalogo en cada movimiento.
- **Cada prueba prepara sus datos** al empezar, y eso no cuenta en la medición: un millón de unidades de stock por producto y bodega con un
  lote, un mínimo alto para que haya productos bajo el umbral y 200 movimientos de historia.
- **Las pruebas escriben en las bases de datos** (movimientos, saldos). Córralas en un entorno de pruebas, no sobre los datos de la demo.

## Lo que mostraron

Campaña completa del 12 al 13 de diciembre de 2026 sobre una pila Docker Compose nueva con el código de `develop` (`eef0236`), con las 15
pruebas en su duración definida: **451 845 peticiones y 0 errores**. Detalle en [RESULTADOS.md](RESULTADOS.md) y, para el antes y el después
del arreglo del Gateway, en [COMPARACION.md](COMPARACION.md). El documento final de la entrega los explica en el capítulo 6
(`docs/entrega final/`).

- **Las siete consultas cumplen RNF06 con un margen de más de cien veces**: p95 de 5 a 15 ms con 50 usuarios (límite: 2 000 ms) y 0 % de
  errores, por el Gateway (G01 a G04) y directo a `ms-inventario` (I01 a I03).
- **Escrituras, idempotencia y contención**: G05 (p95 56 ms), I04 (32 ms), I05 (30 ms; ningún reintento con la misma clave duplicó un
  movimiento en 28 162 peticiones) e I06 (68 ms con 30 usuarios sobre el mismo saldo), todas con 0 % de errores. El inicio de sesión (G06)
  tiene un p95 de 420 ms, lo que cuesta verificar la contraseña (hash lento a propósito) y firmar el JWT.
- **Mezcla (M01)**: 19 398 peticiones, p95 de 50 ms, 0 errores.
- **Estrés (E01, 300 usuarios, 5 min)**: 25 635 peticiones, 0 errores y p95 de 130 ms, así que por el criterio de la guía no se quebró. Pero
  **las peticiones por segundo se estancan en unas 96 desde los 168 usuarios** (a los 78 s) y la petición más lenta tardó 143 s: los usuarios de
  más no fallan, esperan turno, y por eso no aparecen en el p95. En una corrida anterior Apache (`mpm_prefork`, 150 procesos) anunció
  `AH00161: server reached MaxRequestWorkers` y MySQL tiene `max_connections` = 151. Consecuencia para RNF05: el Gateway no satura la CPU,
  así que el autoescalado por CPU (> 70 %) no avisaría.
- **Capacidad (S01, 120 usuarios = 70 % de la meseta, 60 min)**: 276 188 peticiones, 0 errores, p95 de 150 ms y p99 de 770 ms en todo el
  tramo. **No es estable de punta a punta**: la mediana del p95 por minuto pasó de 67 ms en la primera mitad a 195 ms en la segunda, con 14
  de 54 minutos por encima de tres veces la mediana inicial y una peor ventana (minutos 44 a 47: p95 de 755 ms a 67 peticiones/s frente a 78
  habituales). Pudo ser el crecimiento de los datos que escriben las propias pruebas o una perturbación del equipo (en esa ventana subió al triple
  la CPU de contenedores que la prueba no usa); la corrida no permite distinguirlas.
- **CPU y memoria**: el Gateway es el contenedor más usado (mediana del 48 % de un núcleo, picos de 555 %) y ninguno pasa de 510 MiB. Se
  descartan las muestras de `docker stats` por encima del 100 % por núcleo del equipo, que da al crear o destruir un contenedor.

### Antes y después del arreglo del *deadlock* del Gateway (`comparacion.py`)

El Gateway guardaba el contador del límite de peticiones en la tabla `cache` de MySQL (`CACHE_STORE=database`, para que las réplicas lo
compartan: RNF05). Cuando varias peticiones intentaban crear a la vez la misma clave, MySQL abortaba una (`SQLSTATE[40001] 1213 Deadlock
found` en `insert ignore into cache … :timer`) y el Gateway respondía `500 ERROR_INTERNO` a una petición válida. El PR #33 añadió
`DatabaseStoreConReintento`, que reintenta la escritura hasta 4 veces. `python comparacion.py antes|despues|limites|informe` repite G02, M01
y E01 sobre la misma pila con la imagen del Gateway de antes (`9d21960`) y de después (`eef0236`), cuenta las respuestas 500 en el registro
del Gateway y escribe `COMPARACION.md`.

| | Antes | Después |
|---|---|---|
| Respuestas `500` (G02 + M01 + E01) | 28 (15 en M01, 13 en E01) | 0 |
| `1213 Deadlock found` que llegaron a la petición | 28 | 0 |
| *Deadlocks* reintentados y resueltos (`deadlock_reintentado`) | 0 | 29 |

Lo que se puede afirmar es la diferencia grande (de 28 respuestas 500 a ninguna). **No** se puede afirmar nada sobre la latencia: el p95 de
«después» es mayor (por ejemplo E01: 490 a 710 ms), pero la misma versión midió 130 ms en la campaña de las 15 pruebas, así que es variación entre corridas
(cada fase mide sobre una base de datos más grande y en un momento distinto del equipo), no un costo del arreglo.

### Experimento: ¿fijan Apache y MySQL el techo? (no aplicado al repositorio)

Se repitió E01 en un contenedor temporal con Apache a 300 procesos y MySQL con `max_connections=600`. La espera máxima bajó de 136 a 6 s
(p99 de 88 a 4,4 s) y se completaron 14 % más peticiones sin errores de conexión, pero **el ritmo sostenido no subió** (95,4 frente a
93,2 peticiones/s) y la latencia de cada petición empeoró (mediana de 50 a 680 ms, p95 de 710 a 2 800 ms), porque ahora todos se atienden a la
vez. Ningún contenedor se satura (Gateway del 138 al 174 % de CPU). La hipótesis de que esos topes fijaban el techo queda **descartada**; qué
recurso lo fija **sigue sin identificar**. No se cambió ningún límite en el repositorio ni en `k8s/`.

## Modos

| `PERF_MODO` | Cómo llega la petición | Para qué |
|---|---|---|
| `directo` (por defecto) | A ms-inventario, con las cabeceras `X-User-*` que pondría el Gateway | Medir el servicio aislado (solo las pruebas I) |
| `gateway` | `POST /api/auth/login` y luego `/api/<ruta>` con el token JWT | La medición de punta a punta: pasa por el Gateway, que valida el token y limita las peticiones |

**Las pruebas G y la mezcla (M01, E01 y S01) van siempre por el Gateway** y necesitan `PERF_USUARIOS` con una cuenta de ADMINISTRADOR. La
columna «Vía» de `RESULTADOS.md` dice cómo llegó cada prueba.

**Límites del Gateway (RNF19).** Acepta 100 peticiones por minuto **por usuario** y 10 inicios de sesión por minuto por IP: con los
límites de siempre, los 429 contarían como errores y se mediría el limitador, no el Gateway. Para medir el rendimiento se suben
(`RATE_LIMIT_PER_MINUTE` y `LOGIN_RATE_LIMIT_PER_MINUTE` del Gateway, o `GATEWAY_RATE_LIMIT_PER_MINUTE` y
`GATEWAY_LOGIN_RATE_LIMIT_PER_MINUTE` en el compose) **y el informe lo dice**; así una sola cuenta atiende a los 50 usuarios simulados.
El comportamiento del propio límite (429 con `Retry-After`) lo comprueban las pruebas de funcionamiento (`../../smoke-tests`).

## Ejecutar

Se usa la imagen oficial de Locust, sin instalar nada, dentro de la red del compose.

**1. Levantar la pila de pruebas** (desde la raíz del repositorio), con los límites del Gateway subidos. Deja las dos bodegas y los
productos creados y la pila en pie:

```bash
GATEWAY_RATE_LIMIT_PER_MINUTE=100000 GATEWAY_LOGIN_RATE_LIMIT_PER_MINUTE=1000 ./smoke-tests/ejecutar.sh --conservar --sin-limites
# al final imprime el Gateway (http://127.0.0.1:18100), el administrador (admin@prueba.test / ClaveNueva2026A) y cómo apagarla
```

**2. Registrar CPU y memoria** (opcional, en otra terminal, desde esta carpeta): `./recursos.sh`, y Ctrl+C al terminar.

**3. Correr las pruebas** (desde esta carpeta):

```bash
docker run --rm --network gi-prueba_default -v "$PWD":/mnt/locust -w /mnt/locust \
  -e PERF_MODO=directo -e PERF_GATEWAY_URL=http://api-gateway:8000 -e PERF_INVENTARIO_URL=http://ms-inventario:3000 \
  -e PERF_USUARIOS="admin@prueba.test:ClaveNueva2026A" \
  -e PERF_ENTORNO="describa aquí el equipo (CPU, RAM) y cómo se levantó la pila" \
  --entrypoint python locustio/locust:2.31.8 ejecutar.py
```

- Comprobación rápida (10 usuarios, 30 s por prueba; no vale como resultado): agregar `--rapido` al final.
- Preliminar: `ejecutar.py --duracion=2m` (los mismos usuarios; `--duracion` es un tope: cada prueba dura como máximo ese tiempo).
- Solo algunas: `ejecutar.py G01 I03` (respete el orden de la tabla). Las de ms-inventario también se pueden medir por el Gateway con
  `PERF_MODO=gateway`.
- Otros datos: `PERF_ID_PRODUCTO`, `PERF_ID_PRODUCTO_2`, `PERF_ID_BODEGA`, `PERF_ID_BODEGA_2`, `PERF_CAPACIDAD_USUARIOS`.

Las 15 con su duración completa tardan unas **2 h 20 min** (S01 sola, 60 min). Cada una deja en `results/` (no se versiona) sus CSV, el
historial y un informe HTML de Locust; al final `resumen.py` escribe [RESULTADOS.md](RESULTADOS.md) con la tabla frente a RNF06, los
parámetros de cada escenario, la versión de Locust, el punto de quiebre de E01, la tendencia de S01 y el CPU y la memoria de los contenedores.
