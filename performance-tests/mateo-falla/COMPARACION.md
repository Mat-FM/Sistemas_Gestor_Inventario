# Comparación antes/después de la optimización de ms-reportes — Mateo Falla

Generado con `comparacion.py`. Pruebas de consulta de reportes R01, R02 y R03 (50 usuarios, 5/s, 5 min, por el Gateway) sobre un **catálogo grande**, donde ms-reportes debe recorrer todas las páginas de ms-catalogo en cada reporte. Entre las dos mediciones solo cambia la imagen de ms-reportes.

| | Antes | Después |
|---|---|---|
| Fecha | 2026-12-12 19:11 | 2026-12-12 19:27 |
| Versión de ms-reportes | antes: develop b764390 (páginas en fila, sin copia del catálogo) | después: ms-reportes dfed7c8 (páginas de 8 en 8 y copia del catálogo de 30 s) |
| Productos en el catálogo | 15000 | 15090 |
| Entorno | AMD Ryzen 9 270 (16 hilos), 14 GB RAM, Linux; pila Docker Compose aislada (smoke-tests --conservar) con los límites del Gateway subidos; Locust en el mismo equipo | AMD Ryzen 9 270 (16 hilos), 14 GB RAM, Linux; pila Docker Compose aislada (smoke-tests --conservar) con los límites del Gateway subidos; Locust en el mismo equipo |

Criterio RNF06: p95 < 2000 ms y errores < 1 %.

| Prueba | Métrica | Antes | Después | Cambio |
|---|---|---|---|---|
| R01 | Peticiones | 5193 | 9522 | +83 % ✔ |
|  | Errores | 99.27 % | 0.00 % | — |
|  | Mediana (ms) | 18 | 25 | +39 % |
|  | p95 (ms) | 3000 | 32 | -99 % ✔ |
|  | p99 (ms) | 6100 | 420 | -93 % ✔ |
|  | Peticiones/s | 17.2 | 31.8 | +85 % ✔ |
|  | RNF06 | NO CUMPLE | CUMPLE |  |
| R02 | Peticiones | 5740 | 7721 | +35 % ✔ |
|  | Errores | 65.91 % | 0.00 % | — |
|  | Mediana (ms) | 26 | 340 | +1208 % |
|  | p95 (ms) | 3000 | 890 | -70 % ✔ |
|  | p99 (ms) | 3200 | 1300 | -59 % ✔ |
|  | Peticiones/s | 19.2 | 25.8 | +34 % ✔ |
|  | RNF06 | NO CUMPLE | CUMPLE |  |
| R03 | Peticiones | 5231 | 9656 | +85 % ✔ |
|  | Errores | 99.73 % | 0.00 % | — |
|  | Mediana (ms) | 21 | 22 | +5 % |
|  | p95 (ms) | 3000 | 28 | -99 % ✔ |
|  | p99 (ms) | 5700 | 100 | -98 % ✔ |
|  | Peticiones/s | 17.3 | 32.3 | +86 % ✔ |
|  | RNF06 | NO CUMPLE | CUMPLE |  |

## Qué se cambió

En `services/ms-reportes` (commit `dfed7c8`):

- **Páginas en paralelo.** `todas_las_paginas` pide la primera página, lee el `total` y pide las demás de 8 en 8 en lugar de una
  tras otra. Con 15 000 productos son 150 páginas de ms-catalogo.
- **Copia del catálogo para los reportes.** Los reportes y el panel reutilizan la lista de productos durante 30 s
  (`CATALOGO_CACHE_SEGUNDOS`), con una sola descarga a la vez. El stock (ms-inventario) sigue siendo del momento y la importación
  no usa la copia, porque necesita ver los productos recién creados.

## Interpretación

**Antes**, los tres reportes fallaban: entre el 66 % y el 99,7 % de las peticiones respondieron 503. Cada reporte pedía las 150
páginas del catálogo una tras otra; con 50 usuarios eso son miles de páginas por segundo, ms-catalogo no alcanzaba a responderlas,
las llamadas superaban los 3 s, el cortacircuitos de ms-reportes se abría y respondía 503 de inmediato. Por eso el p95 quedó en
3 000 ms (el corte del Gateway) y, a la vez, la mediana fue baja (18–26 ms): la mayoría de las respuestas eran **503 instantáneos**,
no reportes. R02 falló «solo» en el 66 % porque el panel de indicadores se degrada por partes y responde con lo que tiene.

**Después**, los tres cumplen RNF06 con **0 errores**:

- **R01 (existencias y valorización)** y **R03 (kardex)**: p95 de 32 y 28 ms, casi el doble de peticiones atendidas (+83 % y
  +85 %). La mayoría de los reportes usan la copia del catálogo y solo piden a ms-inventario el stock del momento.
- **R02 (rotación e indicadores)**: p95 de 890 ms, el más alto, pero 2,2 veces por debajo del límite. Es el reporte más pesado:
  la rotación ordena los 15 000 productos por sus salidas y el panel consulta tres servicios y calcula siete indicadores en cada
  petición. Su mediana pasa de 26 a 340 ms porque **antes casi no había reportes, solo errores rápidos**: la mediana del después
  es el costo real de calcularlo.

**Conclusión.** El cuello de botella no era ms-catalogo, que respondía cada página en ~20 ms, sino que ms-reportes repitiera todo
el trabajo de traer el catálogo en cada reporte. Reutilizar la lista unos segundos elimina casi toda esa carga, y pedir las páginas
en paralelo hace que, cuando sí hay que descargarla, tarde décimas de segundo en lugar de más de 3 s. El costo es que nombres y
precios pueden tener hasta 30 s de antigüedad en los reportes, aceptable porque cambian poco y el stock siempre es del momento.

**Validez.** Las dos mediciones se hicieron el mismo día, en la misma pila y el mismo equipo, con los mismos datos (los 90
productos de diferencia son los que crea cada prueba al prepararse), los mismos usuarios, el mismo ritmo de llegada y la misma
duración. Solo cambió la imagen de ms-reportes. Es una sola corrida por versión: la diferencia (de ~99 % de errores a 0 %) es
mucho mayor que la variación esperable entre corridas.
