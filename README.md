# Sistema de Gestión de Inventarios basado en Microservicios

Caso de estudio: **Distribuidora El Montañero S.A.S.** (Manizales).
Proyecto de aula de Ingeniería de Software II, Universidad Nacional de Colombia, Sede Manizales.

Integrantes: Luis Alejandro Saraza Marín, Brayan David Collazos Escobedo y Mateo Falla Muñoz.

## Arquitectura

Un API Gateway propio (único punto de entrada, gestiona usuarios y roles) y seis microservicios,
cada uno con su propia base de datos. Toda la comunicación es REST con JSON. El diseño completo
está en [`docs/entrega-2`](docs/entrega-2) y la justificación y los requerimientos en [`docs/entrega-1`](docs/entrega-1).

| Componente | Framework | Base de datos | Puerto (clúster) |
| --- | --- | --- | --- |
| `api-gateway` | Laravel | MySQL | 8000 |
| `services/ms-catalogo` | Laravel | MySQL | 8000 |
| `services/ms-proveedores` | Laravel | MySQL | 8000 |
| `services/ms-inventario` | Express | PostgreSQL | 3000 |
| `services/ms-compras` | Express | PostgreSQL | 3000 |
| `services/ms-notificaciones` | Flask | PostgreSQL | 5000 |
| `services/ms-reportes` | Flask | PostgreSQL | 5000 |
| `web-client` | Laravel (Blade + Bootstrap) | — | — |

## Estructura del repositorio (monorepo)

```text
api-gateway/          API Gateway (incluye usuarios y roles)
services/             Los seis microservicios
web-client/           Cliente web (solo se comunica con el Gateway)
k8s/                  Archivos de configuración de Kubernetes
performance-tests/    Pruebas de rendimiento (Locust), una carpeta por integrante
smoke-tests/          Pruebas de funcionamiento de todo el sistema en contenedores (67 pruebas)
docs/                 Documentos de cada entrega y contratos de API
bitacoras-ia/         Bitácoras de uso de IA de cada entrega
.github/workflows/    Integración continua
docker-compose.yml    Entorno local: las siete bases de datos, los siete servicios y el cliente web
```

## Entorno local

El paso a paso completo (requisitos, configuración del `.env`, verificación, primer ingreso, problemas frecuentes y despliegue en
Kubernetes) está en el **[manual de instalación](docs/manual-de-instalacion.md)**. En resumen:

```bash
cp .env.example .env      # cambiar las contraseñas y completar los secretos (cada uno trae el comando que lo genera)
docker compose up -d --build
```

Levanta todo el sistema: cada servicio aplica sus migraciones en su propio contenedor antes de arrancar, y el del Gateway siembra al
primer administrador con `ADMIN_EMAIL` y `ADMIN_PASSWORD`. Quedan publicados, solo en `127.0.0.1`, el **cliente web**
(`WEB_PORT`, 8080 por defecto) y el **API Gateway** (`GATEWAY_PORT`, 8000; documentación en `/docs`); los microservicios se hablan
por la red de Compose. Si algún puerto ya lo usa otro proyecto de su equipo, cámbielo en el `.env`.

Puertos de las bases de datos en el equipo local: MySQL 3307 (gateway), 3308 (catálogo), 3309 (proveedores);
PostgreSQL 5433 (inventario), 5434 (compras), 5435 (notificaciones), 5436 (reportes).

Kubernetes (RNF04): los manifiestos están en [`k8s/`](k8s) con sus instrucciones; `k8s/probar-en-kind.sh` los despliega y prueba en un
clúster local.

Pruebas de funcionamiento: `./smoke-tests/ejecutar.sh` levanta todo con Docker Compose en un proyecto aparte, corre las 67 pruebas de
[`smoke-tests/`](smoke-tests) y lo borra.

## Documentación técnica

El documento completo de la entrega final (arquitectura, manual de instalación, API, pruebas, bitácoras y reflexión sobre el uso de la
IA) es [`Entrega4_Documentacion_Final.pdf`](docs/entrega%20final/Entrega4_Documentacion_Final.pdf), con sus fuentes LaTeX en
[`docs/entrega final/latex/`](docs/entrega%20final/latex) (se compila con `herramientas/compilar.sh`). Aquí va el resumen.

### Arquitectura final

Las flechas entre servicios son las nueve llamadas de la Tabla 2 de la Entrega 2 (continuas: con espera, un fallo da `503`;
punteadas: avisos, un fallo solo se anota en el registro).

```mermaid
flowchart LR
    U([Navegador]) --> W[web-client<br/>Laravel + Blade]
    W -->|REST + JWT| G[API Gateway<br/>Laravel · MySQL]
    G --> C[ms-catalogo<br/>Laravel · MySQL]
    G --> P[ms-proveedores<br/>Laravel · MySQL]
    G --> I[ms-inventario<br/>Express · PostgreSQL]
    G --> O[ms-compras<br/>Express · PostgreSQL]
    G --> N[ms-notificaciones<br/>Flask · PostgreSQL]
    G --> R[ms-reportes<br/>Flask · PostgreSQL]
    I -->|1| C
    O -->|2| I
    C -->|8| P
    R -->|6, 7| C & P & I & O
    I -.->|3 aviso| N
    O -.->|4 aviso| N
    N -->|5| I
    N -.->|9 SMTP| M([Correo])
```

- **Flujo de una petición.** El cliente web habla solo con el Gateway (`/api/...`, `Authorization: Bearer <JWT>`). El Gateway valida el
  token (sin estado, 60 min), relee al usuario de su base en cada petición (el rol y la bodega salen de la base, no del token), aplica
  los permisos por rol (66 reglas) y el límite de peticiones (100 por minuto y usuario; 10 inicios de sesión por minuto y IP), quita el
  prefijo `/api` y reenvía por REST añadiendo `X-User-Id`, `X-User-Rol`, `X-User-Bodega` y `X-Request-Id`. Solo el Gateway y el cliente
  web son accesibles desde fuera de la red interna (RNF09).
- **Datos.** Cada componente es dueño exclusivo de su base (RNF02): no hay claves foráneas entre servicios, solo se guarda el
  identificador del dato ajeno y se valida llamando a su servicio dueño.
- **Defensa en profundidad.** Los seis servicios repiten la matriz de roles del Gateway (no confían solo en él).
- **Resiliencia (RNF18).** Espera máxima de 3 s por llamada, reintentos solo donde no se duplica, cortacircuitos tras 5 fallos seguidos
  (30 s sin llamar). Un servicio o una base de datos caídos dan `503 SERVICIO_NO_DISPONIBLE`, nunca un `500`.
- **Idempotencia (RNF17).** Movimientos, recepciones, devoluciones y traslados llevan `Idempotency-Key`; repetirla devuelve la
  respuesta original.
- **Escalado (RNF05).** En Kubernetes, el Gateway y `ms-inventario` pasan de 1 a 4 réplicas con la CPU por encima del 70 %.

### API

78 operaciones públicas bajo `/api` (12 propias del Gateway y 66 reenviadas). La especificación OpenAPI 3.0.3 de cada componente está
en su `openapi.yaml` y se publica en su ruta `/docs` (la del Gateway, en `http://127.0.0.1:8000/docs`).

| Prefijo público | Atiende | Operaciones |
| --- | --- | --- |
| `/api/auth`, `/api/usuarios`, `/api/roles` | API Gateway | 12 |
| `/api/productos`, `/api/categorias` | `ms-catalogo` | 11 |
| `/api/proveedores` | `ms-proveedores` | 9 |
| `/api/bodegas`, `/api/saldos`, `/api/umbrales`, `/api/movimientos`, `/api/lotes`, `/api/traslados`, `/api/conteos` | `ms-inventario` | 23 |
| `/api/ordenes-compra`, `/api/devoluciones-proveedor` | `ms-compras` | 9 |
| `/api/notificaciones`, `/api/preferencias`, `/api/configuracion-alertas` | `ms-notificaciones` | 6 |
| `/api/reportes`, `/api/indicadores`, `/api/importaciones` | `ms-reportes` | 8 |

Convenciones comunes: errores `{"error": {"codigo", "mensaje", "detalles"}}` (`PETICION_MAL_FORMADA` 400, `NO_AUTENTICADO` 401,
`SIN_PERMISO` 403, `NO_EXISTE` 404, `CONFLICTO` 409, `DATOS_NO_VALIDOS` 422, `DEMASIADAS_PETICIONES` 429, `SERVICIO_NO_DISPONIBLE` 503);
listados `{"datos": [...], "meta": {"pagina", "por_pagina", "total"}}` con `?pagina=1&por_pagina=20` (máximo 100); fechas ISO 8601.

```bash
curl -s -X POST http://127.0.0.1:8000/api/auth/login -H 'Content-Type: application/json' \
  -d '{"correo":"admin@example.com","contrasena":"<la de su .env>"}'     # devuelve el token JWT
curl -s 'http://127.0.0.1:8000/api/saldos?id_bodega=1' -H "Authorization: Bearer $TOKEN"
```

### Calidad y rendimiento

- Pruebas automáticas en cada pull request (9 flujos de GitHub Actions), con cobertura del 90 al 99 % por componente (mínimo del 60 %,
  RNF20) y 67 pruebas de funcionamiento sobre la pila real (`./smoke-tests/ejecutar.sh`).
- 15 pruebas de rendimiento por integrante en `performance-tests/` (carga, estrés y capacidad con Locust). Las consultas cumplen RNF06
  (p95 menor de 2 s con 50 usuarios) con un margen enorme; el sistema topa en unas 97 peticiones por segundo (unos 170 usuarios):
  los usuarios de más esperan turno, sin errores y sin saturar ningún contenedor. Subir los topes de Apache y MySQL en un experimento
  reduce la espera máxima de 136 a 6 s pero no el ritmo sostenido; la causa del techo no está identificada (ver el documento final).

## Convenciones

- Ramas: `main` (versión estable), `develop` (integración) y una rama por componente, con su nombre y sin sufijos: `api-gateway`,
  `ms-catalogo`, `ms-proveedores`, `ms-inventario`, `ms-compras`, `ms-notificaciones`, `ms-reportes`, `web-client`, `performance-tests`,
  `k8s` y `docs`. Cada integrante tiene además su rama personal (`brayan`, `Mateo-FM`, `LuisSaraza`). El detalle de cada cambio va en los
  commits y en el pull request, no en el nombre de la rama.
- Todo cambio entra por pull request hacia `develop`, revisado por otro integrante.
- Commits con Conventional Commits (`feat:`, `fix:`, `docs:`).
- Cada servicio publica su especificación OpenAPI en `/docs` y expone `/health`.
- La configuración que cambia según el entorno va en variables de entorno, nunca en el código.
- Cada integrante mantiene sus pruebas de rendimiento (Locust) en `performance-tests/<nombre>/`.
