# Pruebas de rendimiento — Luis Saraza

15 pruebas con [Locust](https://locust.io) 2.31.8 sobre los dos servicios a cargo de Luis: **ms-compras** (C01 a C07) y
**ms-notificaciones** (N01 a N05), más tres sobre la mezcla de los dos con las tipologías de la guía del taller: **carga** (M01),
**estrés** (E01) y **capacidad** (S01). Usan la misma estructura que las de Brayan y Mateo: `escenarios.py` define las pruebas;
`compras.py`, `notificaciones.py` y `mixto.py` tienen su código; `ejecutar.py` las corre y `resumen.py` escribe [RESULTADOS.md](RESULTADOS.md).

## Criterio (RNF06, Entrega 1)

> Las consultas responden en menos de 2 s en el 95 % de los casos (percentil 95) y con menos de 1 % de errores, con
> 50 usuarios simulados al mismo tiempo durante 5 minutos.

Las siete pruebas de **consulta** verifican RNF06 con exactamente esa carga. Las demás se comparan con el mismo umbral, pero son
**de referencia**. Cada usuario simulado espera entre 1 y 2 s entre operaciones, como una persona usando la interfaz.

## Las 15 pruebas

| ID | Tipología (guía) | Servicio | Usuarios | Spawn rate | Duración | Qué mide |
|---|---|---|---|---|---|---|
| C01 | carga (RNF06) | ms-compras | 50 | 5/s | 5 min | Listado paginado de órdenes de compra |
| C02 | carga (RNF06) | ms-compras | 50 | 5/s | 5 min | Órdenes filtradas por estado, bodega y proveedor, y fechas |
| C03 | carga (RNF06) | ms-compras | 50 | 5/s | 5 min | Una orden con sus líneas y recepciones, y las recepciones de una orden |
| C04 | carga (RNF06) | ms-compras | 50 | 5/s | 5 min | Devoluciones a proveedor |
| N01 | carga (RNF06) | ms-notificaciones | 50 | 5/s | 5 min | Notificaciones del rol, primera y otras páginas |
| N02 | carga (RNF06) | ms-notificaciones | 50 | 5/s | 5 min | Sin leer, por tipo, y marcar como leída |
| N03 | carga (RNF06) | ms-notificaciones | 50 | 5/s | 5 min | Preferencia de correo y configuración de alertas |
| M01 | **carga** | los dos | 50 | 5/s | 10 min | Mezcla: ~86 % GET y ~14 % POST, en meseta |
| E01 | **estrés** | los dos | 0 → 300 | 2/s | 5 min | La misma mezcla con una rampa: **meseta y punto de quiebre** |
| S01 | **capacidad** | los dos | ~70 % de la meseta | 5/s | 60 min | La misma mezcla sostenida: **tendencia en el tiempo** |
| C05 | carga | ms-compras | 50 | 5/s | 5 min | Creación de órdenes a la vez (consecutivo sin repetir) |
| C06 | carga | compras → inventario → catálogo, notificaciones | 20 | 2/s | 5 min | Crear → enviar → recibir con lote → consultar |
| C07 | carga | ms-compras | 30 | 10/s | 3 min | Recepciones simultáneas sobre la misma orden (candado por orden) |
| N04 | carga | ms-notificaciones | 50 | 5/s | 5 min | Avisos internos nuevos (STOCK_BAJO y ORDEN_RECIBIDA) |
| N05 | carga | ms-notificaciones | 50 | 10/s | 3 min | Avisos repetidos: el índice único no duplica alertas sin leer |

La mezcla ([mixto.py](mixto.py)) pesa: listado de órdenes 4, detalle 3, por estado 2, recepciones 2, devoluciones 1, notificaciones 3,
sin leer 2, preferencia 1 (18 GET) y crear orden 2, aviso interno 1 (3 POST). E01 va antes que S01: `resumen.py` calcula la meseta de E01
y S01 se corre con el ~70 % de esos usuarios (`PERF_CAPACIDAD_USUARIOS`). Las escrituras van al final porque agrandan las tablas.

## Modos

| `PERF_MODO` | Cómo llega la petición | Para qué |
|---|---|---|
| `directo` (por defecto) | Al servicio, con las cabeceras `X-User-*` que pondría el Gateway | Medir el servicio aislado; sirve mientras el Gateway no esté en docker compose |
| `gateway` | `POST /api/auth/login` y luego `/api/<ruta>` con el token JWT | Como un cliente real: todo por el Gateway (la medición del informe) |

`POST /internas/notificaciones` (N04, N05 y los avisos de la mezcla) va siempre directo: el Gateway no publica las rutas internas,
las llaman ms-inventario y ms-compras dentro de la red.

**Límites del Gateway (RNF19).** El Gateway acepta 100 peticiones por minuto **por usuario** y 10 inicios de sesión
por minuto por IP. Con un usuario simulado haciendo una petición cada 1,5 s (unas 40 por minuto), una cuenta alcanza
para 2 usuarios simulados: 50 usuarios simulados necesitan **al menos 25 cuentas**, y se inician sesión de a una
por cuenta (25 inicios ≈ 2,5 min con el límite de 10 por minuto). Hay dos salidas:

1. Crear 25 o más cuentas de prueba (un seeder en el Gateway) y pasarlas en `PERF_USUARIOS`.
2. Correr el Gateway del entorno de pruebas con `RATE_LIMIT_PER_MINUTE` y `LOGIN_RATE_LIMIT_PER_MINUTE` altos, y
   decirlo en el informe: entonces se mide el rendimiento, no el límite.

Si no, los 429 cuentan como errores y la prueba no cumple por el limitador, no por el servicio.

## Requisitos de datos

- **C06 y C07** reciben mercancía: ms-inventario debe tener la bodega `PERF_ID_BODEGA` (1) y ms-catalogo el producto
  activo `PERF_ID_PRODUCTO` (1). Sin ms-catalogo, inventario responde 503 y esas pruebas fallan.
- Las demás preparan sus datos al empezar (40 órdenes en varios estados, recepciones, una devolución y 300
  alertas). La preparación no cuenta en las mediciones.
- **Las pruebas escriben en las bases de datos** (órdenes, movimientos, alertas). Córralas en un entorno de pruebas,
  no sobre los datos de la demo.

## Ejecutar

No hace falta instalar nada: se usa la imagen oficial de Locust en la red de docker compose. La corrida del informe se hizo sobre una pila
nueva y aislada, con los límites del Gateway subidos para medir los servicios y no el limitador (desde la raíz del repositorio):

```bash
GATEWAY_RATE_LIMIT_PER_MINUTE=100000 GATEWAY_LOGIN_RATE_LIMIT_PER_MINUTE=1000 ./smoke-tests/ejecutar.sh --conservar --sin-limites
```

Luego, desde esta carpeta, en tres tramos (S01 se calibra con la meseta de E01) y con `./recursos.sh` corriendo en otra terminal:

```bash
LOCUST=(docker run --rm --network gi-prueba_default -v "$PWD":/mnt/locust -w /mnt/locust -e PERF_MODO=gateway
  -e PERF_GATEWAY_URL=http://api-gateway:8000 -e PERF_USUARIOS="admin@prueba.test:ClaveNueva2026A"
  -e PERF_ENTORNO="equipo y cómo se levantó la pila" -e PERF_CAPACIDAD_USUARIOS --entrypoint python locustio/locust:2.31.8)
"${LOCUST[@]}" ejecutar.py C01 C02 C03 C04 N01 N02 N03 M01 E01      # RESULTADOS.md trae la meseta de E01
PERF_CAPACIDAD_USUARIOS=<70 % de la meseta> "${LOCUST[@]}" ejecutar.py S01
"${LOCUST[@]}" ejecutar.py C05 C06 C07 N04 N05
```

- Medir cada servicio aislado: `-e PERF_MODO=directo` (sin `PERF_USUARIOS`).
- Comprobación rápida (10 usuarios, 30 s por prueba; no vale como resultado): `... ejecutar.py --rapido`.
- Otras direcciones: `PERF_COMPRAS_URL`, `PERF_NOTIFICACIONES_URL`; otros datos: `PERF_ID_PRODUCTO`, `PERF_ID_BODEGA`, `PERF_ID_PROVEEDOR`.

Las 15 con su duración completa tardan unas 2 h 20 min. Cada una deja en `results/` (no se versiona) sus CSV, su historial y un informe
HTML de Locust, y `resumen.py` escribe [RESULTADOS.md](RESULTADOS.md): la tabla con el veredicto frente a RNF06, los parámetros de cada
escenario, la meseta y el quiebre de E01, la tendencia de S01 y el CPU y la memoria de cada contenedor.
