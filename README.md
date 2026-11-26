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
