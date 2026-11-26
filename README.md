# API RESTful - Sistema de Gestión de Biblioteca Universitaria (UNCP)

Solución desarrollada con **Django** y **Django REST Framework (DRF)** para la asignatura **Desarrollo de Aplicaciones Web (IS093A)** — Práctica Semana 13[cite: 4].

## Diagrama de Arquitectura

```text
Cliente (Campus Virtual / App Móvil / Swagger / Postman)
                        │
                        ▼  HTTPS / JSON + TokenAuth
        ┌───────────────────────────────┐
        │   Django REST Framework API   │
        │        (config/urls.py)       │
        └───────────────┬───────────────┘
                        │
        ┌───────────────┼───────────────┐
        ▼               ▼               ▼
 /api/libros/    /api/prestamos/  /api/usuarios/
 (LibroViewSet) (PrestamoViewSet) (UsuarioViewSet)
        │               │               │
        └───────────────┼───────────────┘
                        ▼
    Permisos · Throttling · Filtros · Paginación
                        │
                        ▼
               ORM Django / SQLite
## Estructura
C:\restfulapi-intent13\
├── config\
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── biblioteca\
│   ├── models.py
│   ├── serializers.py
│   ├── views.py
│   ├── permissions.py
│   ├── filters.py
│   ├── pagination.py
│   ├── throttling.py
│   └── urls.py
├── populate_data.py
├── schema.yml
├── requirements.txt
└── .gitignore
## Instalación guiadagit clone [https://github.com/nauparirojas/restfulapi-intent13.git](https://github.com/nauparirojas/restfulapi-intent13.git)
cd restfulapi-intent13
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser
python manage.py shell -c "import populate_data; populate_data.run()"
python manage.py spectacular --file schema.yml
python manage.py runserver
```[cite: 4, 8, 16, 17]

## Lista de Endpoints con Ejemplos

| Método | Endpoint | Descripción | Ejemplo / Parámetros |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/auth/token/` | Genera token de acceso DRF | `{"username": "admin", "password": "..."}` |
| `GET` | `/api/libros/` | Catálogo paginado (20/pág) con HATEOAS | `?categoria=ingenieria&anio_gte=2020&disponible=true&search=algoritmos&ordering=-anio_publicacion` |
| `POST` | `/api/libros/` | Crea un libro (Admin/Bibliotecario) | JSON con `isbn`, `titulo`, `autor_id`, `editorial`, `anio_publicacion`, `categoria`, `stock`, `ubicacion` |
| `GET/PUT/PATCH/DELETE` | `/api/libros/{id}/` | Detalle, actualización o eliminación | `/api/libros/1/` |
| `GET/POST` | `/api/prestamos/` | Lista o registra préstamos (máx. 5 activos) | `{"usuario": 5, "libro": 1, "fecha_devolucion": "2026-12-05"}` |
| `POST` | `/api/prestamos/{id}/devolver/` | Marca devolución y repone stock (`@action`) | `/api/prestamos/1/devolver/` |
| `GET` | `/api/prestamos/vencidos/` | Lista préstamos vencidos con multa (`@action`) | `/api/prestamos/vencidos/` |
| `GET` | `/api/usuarios/` | Listado de usuarios (Admin) | `/api/usuarios/` |
| `GET` | `/api/usuarios/{id}/` | Vista pública o privada según permiso | `/api/usuarios/5/` |
| `GET` | `/api/usuarios/perfil/` | Perfil privado del usuario autenticado (`@action`) | Header `Authorization: Token <token>` |
| `GET` | `/api/docs/` | Documentación interactiva Swagger UI | `http://127.0.0.1:8000/api/docs/` |
| `GET` | `/api/redoc/` | Documentación ReDoc OpenAPI 3.0 | `http://127.0.0.1:8000/api/redoc/`[cite: 6, 7, 8]

## Decisiones de Diseño

* Serialización avanzada y HATEOAS: `HyperlinkedModelSerializer` en `LibroSerializer` para exponer la URL propia del recurso, serialización anidada de `Autor` y campo calculado `disponible` (`stock > 0`)[cite: 6]
* Reglas de negocio atómicas en préstamos: actualización de `stock` con `transaction.atomic`, validación del límite de 5 préstamos activos por usuario y cálculo de `dias_restantes` y `multa` (S/ 2.00 por día vencido)[cite: 7]
* Serialización diferenciada en usuarios: alternancia entre `UsuarioPublicoSerializer` y `UsuarioPrivadoSerializer` según autenticación/rol, con `prestamos_activos` en solo lectura[cite: 7]
* Seguridad, control de tráfico y documentación: `TokenAuthentication` y `SessionAuthentication`, permisos personalizados, *throttling* (`anon`, `user`, `burst`), `CORS_ALLOWED_ORIGINS` para dominios institucionales y OpenAPI 3.0 con `drf-spectacular`[cite: 8]
