# Recipe Distributed System

API de recetas y reseñas construida como **sistema distribuido** para la clase de *Distributed
Systems*. El núcleo es una API REST en **Flask** que persiste en **MongoDB (dentro de Docker)** y
clasifica el sentimiento de cada reseña delegando el trabajo por **HTTP** a uno de dos
microservicios intercambiables: uno **local** (palabras clave) y otro que usa la **API de Google
Gemini**. Incluye un **cliente de consola en Python** para probar todo sin Postman.

Todo el sistema se levanta con un único comando:

```bash
docker compose up --build
```

---

## 1. Descripción general

El sistema permite administrar **recetas** (crear, listar, ver, actualizar, eliminar) y capturar
**opiniones/reseñas** sobre ellas. Cada reseña se clasifica automáticamente como `positive`,
`negative` o `neutral`. Al crear una reseña el usuario elige **qué servicio** hace la clasificación:
`"local"` o `"gemini"`.

## 2. Qué problema resuelve

Centraliza la gestión de recetas y, sobre todo, demuestra cómo un sistema puede **descomponer una
responsabilidad** (el análisis de sentimiento) en servicios independientes que se pueden
desarrollar, desplegar, escalar o reemplazar por separado, comunicándose por la red mediante
contratos HTTP/JSON. El servicio "local" puede sustituirse luego por el modelo de análisis de
sentimiento hecho en clase sin tocar el resto del sistema.

## 3. Arquitectura del sistema

```
Cliente Python
     |
     v
Recipe API Flask
     |
     |------> MongoDB en Docker
     |
     |------> Local Sentiment Service
     |
     |------> Gemini Sentiment Service
                    |
                    v
              Google Gemini API
```

## 4. Por qué es un sistema distribuido

- **Múltiples procesos/contenedores independientes** (4 servicios + base de datos) que corren por
  separado y se coordinan por la red, no en un único proceso.
- **Comunicación por HTTP/JSON** entre `recipe_api` y los servicios de sentimiento (contratos bien
  definidos: `POST /analyze`).
- **Persistencia desacoplada**: MongoDB es un servicio aparte con su propio volumen.
- **Descubrimiento por nombre de servicio** en la red de Docker (DNS interno): `recipe_api` llama a
  `http://local_sentiment_service:5001` y `http://gemini_sentiment_service:5002`.
- **Tolerancia a fallos parciales**: si Gemini no está configurado o falla, el sistema sigue
  funcionando con el servicio local; los errores se propagan de forma controlada (HTTP 503).
- **Servicios reemplazables/escalables**: cualquier servicio de sentimiento puede cambiarse o
  replicarse sin modificar a los demás.

## 5. Servicios del sistema

| Servicio | Tecnología | Puerto | Rol |
|---|---|---|---|
| `recipe_api` | Flask + pymongo + requests | 5000 | API principal: recetas, reseñas, orquesta el análisis de sentimiento y persiste en MongoDB |
| `local_sentiment_service` | Flask | 5001 | Análisis de sentimiento local por palabras clave |
| `gemini_sentiment_service` | Flask + requests | 5002 | Análisis de sentimiento usando la API de Google Gemini |
| `mongodb` | Imagen oficial `mongo:7` | 27017 | Base de datos (volumen persistente, sin instalación local) |
| `client_app` | Python + requests | — | Cliente de consola (corre en el host, contra `http://localhost:5000`) |

## 6. Flujo del sistema

1. El cliente envía una receta u opinión al **API principal** (`recipe_api`).
2. El API principal guarda las recetas en **MongoDB**.
3. Cuando llega una opinión, el API principal revisa si se pidió `"local"` o `"gemini"`.
4. Si se pidió `"local"`, llama por HTTP a **`local_sentiment_service`**.
5. Si se pidió `"gemini"`, llama por HTTP a **`gemini_sentiment_service`**, que a su vez llama a la
   **API de Google Gemini**.
6. El servicio elegido devuelve el sentimiento (`positive` / `negative` / `neutral`) y una confianza.
7. El API principal guarda la opinión y su clasificación en **MongoDB**.
8. El cliente puede consultar recetas y opiniones (incluyendo filtrar opiniones por sentimiento).

---

## 7. Cómo ejecutar el proyecto con Docker

Requisitos: **Docker** y **Docker Compose v2** (el comando `docker compose`).

```bash
# 1. (Opcional) configura tu API key de Gemini
cp .env.example .env          # En PowerShell: Copy-Item .env.example .env
# edita .env y coloca tu GEMINI_API_KEY real

# 2. Levanta todo el sistema
docker compose up --build
```

Esto construye e inicia `mongodb`, `local_sentiment_service`, `gemini_sentiment_service` y
`recipe_api`. MongoDB tiene un *healthcheck* y `recipe_api` espera a que esté sano antes de arrancar.

La API queda disponible en **http://localhost:5000**.

Para detener: `Ctrl+C`, y para limpiar contenedores: `docker compose down` (agrega `-v` para borrar
también el volumen de datos).

## 8. Cómo configurar `GEMINI_API_KEY`

1. Obtén una API key en [Google AI Studio](https://aistudio.google.com/app/apikey).
2. Copia `.env.example` a `.env` y coloca el valor:
   ```
   GEMINI_API_KEY=tu_clave_real
   ```
3. `docker compose` inyecta esa variable al servicio `gemini_sentiment_service` automáticamente.
4. (Opcional) Cambia el modelo con `GEMINI_MODEL` en `.env` (por defecto `gemini-2.0-flash`).

## 9. Cómo probar sin Gemini (solo "local")

No necesitas API key para probar el sistema. Usa siempre `"sentiment_service": "local"` al crear
reseñas. Si intentas usar `"gemini"` sin clave configurada, el sistema responde de forma controlada:

```json
{ "error": "Sentiment service 'gemini' error: GEMINI_API_KEY is not configured" }
```

con código **HTTP 503**, sin romper el resto del sistema.

---

## 10. Ejemplos de `curl`

> Reemplaza `RECIPE_ID` por el `id` devuelto al crear una receta.

**Crear receta**
```bash
curl -X POST http://localhost:5000/recipes \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Pasta Alfredo",
    "description": "Pasta cremosa con pollo",
    "ingredients": ["pasta", "crema", "pollo", "queso"],
    "steps": ["Cocer la pasta", "Preparar la salsa", "Mezclar todo"]
  }'
```

**Listar recetas**
```bash
curl http://localhost:5000/recipes
```

**Agregar review con sentimiento local**
```bash
curl -X POST http://localhost:5000/recipes/RECIPE_ID/reviews \
  -H "Content-Type: application/json" \
  -d '{
    "author": "Yehoshua",
    "comment": "La receta está muy buena y fácil",
    "sentiment_service": "local"
  }'
```

**Agregar review con Gemini**
```bash
curl -X POST http://localhost:5000/recipes/RECIPE_ID/reviews \
  -H "Content-Type: application/json" \
  -d '{
    "author": "Yehoshua",
    "comment": "La receta está horrible y no me gustó",
    "sentiment_service": "gemini"
  }'
```

**Consultar todas las reviews**
```bash
curl http://localhost:5000/reviews
```

**Consultar reviews positivas (filtro)**
```bash
curl "http://localhost:5000/reviews?sentiment=positive"
```

> En Windows PowerShell, `curl` es un alias de `Invoke-WebRequest`. Para usar el `curl` real ejecuta
> `curl.exe ...`, o simplemente usa el cliente Python (sección 12).

---

## 11. Explicación de endpoints

### `recipe_api` (puerto 5000)

| Método | Endpoint | Descripción | Códigos |
|---|---|---|---|
| GET | `/health` | Estado del servicio + conexión a MongoDB | 200 / 503 |
| POST | `/recipes` | Crea una receta | 201 / 400 |
| GET | `/recipes` | Lista todas las recetas | 200 |
| GET | `/recipes/<id>` | Obtiene una receta por ID | 200 / 400 / 404 |
| PUT | `/recipes/<id>` | Actualiza una receta | 200 / 400 / 404 |
| DELETE | `/recipes/<id>` | Elimina la receta **y sus reseñas** | 200 / 400 / 404 |
| POST | `/recipes/<id>/reviews` | Agrega una reseña (clasifica con `local`/`gemini`) | 201 / 400 / 404 / 503 |
| GET | `/recipes/<id>/reviews` | Lista las reseñas de una receta | 200 / 400 / 404 |
| GET | `/reviews` | Lista todas las reseñas (filtro opcional `?sentiment=`) | 200 / 400 |

### `local_sentiment_service` (puerto 5001) y `gemini_sentiment_service` (puerto 5002)

| Método | Endpoint | Descripción |
|---|---|---|
| GET | `/health` | Estado del servicio |
| POST | `/analyze` | Recibe `{"text": "..."}` y devuelve `{"sentiment", "service", "confidence"}` |

**Modelo de datos (MongoDB)** — colección `recipes` y colección `reviews`:

```jsonc
// recipes
{ "_id": ObjectId, "title", "description", "ingredients": [...], "steps": [...],
  "created_at", "updated_at" }

// reviews
{ "_id": ObjectId, "recipe_id": ObjectId, "author", "comment",
  "sentiment_service": "local|gemini", "sentiment": "positive|negative|neutral",
  "confidence": 0.0-1.0, "created_at" }
```

> En las respuestas JSON, los `ObjectId` se convierten a string en el campo `id` (y `recipe_id`).

---

## 12. Cómo usar `client_app`

El cliente corre en tu máquina (host) y se conecta a `http://localhost:5000`.

```bash
cd client_app
pip install -r requirements.txt
python client.py
```

Menú interactivo:

```
1. Crear receta
2. Listar recetas
3. Ver detalle de receta
4. Actualizar receta
5. Eliminar receta
6. Agregar opinión a una receta (elige local/gemini)
7. Ver opiniones de una receta
8. Ver todas las opiniones (con filtro opcional)
9. Verificar estado del sistema (health)
10. Salir
```

Puedes apuntar a otra URL con la variable `API_BASE_URL` (p. ej. `API_BASE_URL=http://localhost:5000`).

### Scripts de demo (extra)

Con el sistema corriendo:

```bash
pip install requests

# Carga recetas y reseñas de ejemplo
python scripts/seed_data.py

# Prueba end-to-end automática (imprime PASS/FAIL)
python scripts/smoke_test.py
```

---

## 13. Cómo demostrarlo en clase como sistema distribuido

1. **Levanta el sistema**: `docker compose up --build`. Muestra los 4 contenedores arrancando con
   `docker compose ps` — son procesos independientes.
2. **Health check distribuido**: `curl http://localhost:5000/health` → el API responde y reporta el
   estado de MongoDB (otro servicio).
3. **Crea una receta** y muéstrala persistida (`GET /recipes`). Explica que los datos viven en el
   contenedor de MongoDB, no en el API.
4. **Agrega una reseña con `"local"`** y abre los **logs** del contenedor
   `local_sentiment_service` (`docker compose logs -f local_sentiment_service`): se ve que el API
   delegó la clasificación por HTTP a otro servicio.
5. **Agrega una reseña con `"gemini"`**: el API llama a `gemini_sentiment_service`, que a su vez
   llama a la nube de Google. Explica el salto adicional de red.
6. **Demuestra tolerancia a fallos**: detén un servicio
   (`docker compose stop gemini_sentiment_service`) y crea una reseña `gemini` → el API responde
   **503** controlado; con `local` el sistema sigue funcionando. Reinícialo con
   `docker compose start gemini_sentiment_service`.
7. **Escalabilidad/reemplazo**: explica que `local_sentiment_service` puede sustituirse por el
   modelo de clase editando solo `local_sentiment_service/sentiment.py`, sin tocar el API.

## 14. Estructura del proyecto

```
recipe-distributed-system/
├── docker-compose.yml
├── README.md
├── .env.example
├── .gitignore
├── recipe_api/
│   ├── app.py
│   ├── config.py
│   ├── db.py
│   ├── requirements.txt
│   ├── Dockerfile
│   ├── routes/{__init__.py, recipes.py, reviews.py}
│   └── services/{__init__.py, sentiment_client.py}
├── local_sentiment_service/
│   ├── app.py
│   ├── sentiment.py
│   ├── requirements.txt
│   └── Dockerfile
├── gemini_sentiment_service/
│   ├── app.py
│   ├── requirements.txt
│   └── Dockerfile
├── client_app/
│   ├── client.py
│   └── requirements.txt
└── scripts/
    ├── seed_data.py
    └── smoke_test.py
```

## 15. Posibles mejoras futuras

- **Autenticación** y autorización (API keys / JWT) en `recipe_api`.
- **Frontend web** (React/Vue) en lugar del cliente de consola.
- **Modelo local de sentimiento más avanzado** (ML real) reemplazando las palabras clave.
- **Balanceo de carga** y réplicas de los servicios de sentimiento.
- **Logs centralizados** y trazas distribuidas (ELK, OpenTelemetry).
- **Tests automatizados** (pytest) integrados en CI.
- **Caché** de clasificaciones y reintentos con *backoff* entre servicios.
