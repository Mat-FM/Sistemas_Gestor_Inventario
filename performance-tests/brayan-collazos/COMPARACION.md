# Comparación antes/después del arreglo de los deadlocks del Gateway — Brayan Collazos

Generado con `comparacion.py`. Pruebas G02 (Gateway con su base MySQL, 50 usuarios, 5 min), M01 (mezcla, 50 usuarios, 10 min) y E01 (mezcla con rampa de estrés hasta 300 usuarios, 5 min), todas por el Gateway. Entre las dos mediciones solo cambia la imagen del Gateway: **antes** es la versión anterior al PR #33 y **después** la actual, con `DatabaseStoreConReintento`.

| | Antes | Después |
|---|---|---|
| Fecha | 2026-12-13 04:32 | 2026-12-13 05:25 |
| Versión del Gateway | 9d21960 (antes del PR #33: sin reintento de deadlocks) | eef0236 (con reintento de deadlocks, PR #33) |
| Entorno | MacBook Apple M5 Pro, 24 GB de RAM, macOS 27.2.1; Docker Desktop con 15 CPU y 7.7 GiB; pila Docker Compose nueva (proyecto gi-prueba) con el código de develop (eef0236) y los límites del Gateway subidos (RNF19); Locust en el mismo equipo | MacBook Apple M5 Pro, 24 GB de RAM, macOS 27.2.1; Docker Desktop con 15 CPU y 7.7 GiB; pila Docker Compose nueva (proyecto gi-prueba) con el código de develop (eef0236) y los límites del Gateway subidos (RNF19); Locust en el mismo equipo |

Criterio RNF06: p95 < 2000 ms y errores < 1 %.

| Prueba | Métrica | Antes | Después | Cambio |
|---|---|---|---|---|
| G02 | Peticiones | 9606 | 9560 | -0 % |
|  | Errores (500) | 0 (0.000 %) | 0 (0.000 %) | — |
|  | Mediana (ms) | 16 | 17 | +6 % |
|  | p95 (ms) | 26 | 37 | +42 % |
|  | p99 (ms) | 58 | 72 | +24 % |
|  | Máximo (ms) | 3973 | 5132 | +29 % |
|  | Peticiones/s | 32.2 | 32.0 | -1 % |
|  | RNF06 | CUMPLE | CUMPLE |  |
| M01 | Peticiones | 19382 | 19150 | -1 % |
|  | Errores (500) | 15 (0.077 %) | 0 (0.000 %) | — |
|  | Mediana (ms) | 24 | 26 | +8 % |
|  | p95 (ms) | 50 | 66 | +32 % |
|  | p99 (ms) | 140 | 290 | +107 % |
|  | Máximo (ms) | 1029 | 3854 | +275 % |
|  | Peticiones/s | 32.4 | 32.0 | -1 % |
|  | RNF06 | CUMPLE | CUMPLE |  |
| E01 | Peticiones | 24771 | 24320 | -2 % |
|  | Errores (500) | 13 (0.052 %) | 0 (0.000 %) | — |
|  | Mediana (ms) | 38 | 50 | +32 % |
|  | p95 (ms) | 490 | 710 | +45 % |
|  | p99 (ms) | 79000 | 88000 | +11 % |
|  | Máximo (ms) | 140068 | 135867 | -3 % |
|  | Peticiones/s | 80.8 | 79.3 | -2 % |
|  | RNF06 | CUMPLE | CUMPLE |  |

## Lo que dicen los registros del Gateway

| | Antes | Después |
|---|---|---|
| Respuestas 500 (`ERROR_INTERNO`) | 28 | 0 |
| `1213 Deadlock found` sin resolver | 28 | 0 |
| Deadlocks reintentados (`deadlock_reintentado`) | 0 | 29 |

## Experimento: subir los topes de Apache y MySQL (no aplicado al repositorio)

E01 (rampa hasta 300 usuarios, 5 min) con los topes normales (Apache 150 procesos, MySQL 151 conexiones) frente a una copia temporal con Apache en 300 procesos (`ServerLimit` y `MaxRequestWorkers`) y MySQL en 600 conexiones.

| Métrica | Topes normales | Topes subidos | Cambio |
|---|---|---|---|
| Peticiones | 24320 | 27697 | +14 % ✔ |
| Errores | 0 (0.000 %) | 0 (0.000 %) | — |
| Mediana (ms) | 50 | 680 | +1260 % |
| p95 (ms) | 710 | 2800 | +294 % |
| p99 (ms) | 88000 | 4400 | -95 % ✔ |
| Petición más lenta (ms) | 135867 | 6144 | -95 % ✔ |
| Peticiones/s (promedio) | 79.3 | 92.3 | +16 % ✔ |
| Peticiones/s (pico) | 101.1 | 201.6 | +99 % ✔ |
| Usuarios alcanzados | 300 | 300 | — |

- **Topes normales**: sin meseta: las peticiones por segundo siguieron creciendo con los usuarios.
- **Topes subidos**: sin meseta: las peticiones por segundo siguieron creciendo con los usuarios.
