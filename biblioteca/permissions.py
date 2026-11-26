from rest_framework import permissions
from .models import Prestamo


def _obtener_rol(user) -> str | None:
    if not user or not user.is_authenticated:
        return None
    if user.is_superuser or user.is_staff:
        return 'administrador'
    perfil = getattr(user, 'perfil_biblioteca', None)
    return perfil.rol if perfil else None


class EsAdminOBibliotecario(permissions.BasePermission):
    def has_permission(self, request, view) -> bool:
        return _obtener_rol(request.user) in {'administrador', 'bibliotecario'}


class EsAdminOBibliotecarioOPropietario(permissions.BasePermission):
    def has_object_permission(self, request, view, obj) -> bool:
        rol = _obtener_rol(request.user)
        if rol in {'administrador', 'bibliotecario'}:
            return True
        if hasattr(obj, 'usuario'):
            return obj.usuario == request.user
        return obj == request.user


class PuedeCrearPrestamo(permissions.BasePermission):
    message = 'No tiene permisos o el usuario excedió el límite de 5 préstamos activos.'

    def has_permission(self, request, view) -> bool:
        if request.method != 'POST':
            return True
        rol = _obtener_rol(request.user)
        if rol not in {'administrador', 'bibliotecario'}:
            return False

        usuario_id = request.data.get('usuario')
        if usuario_id:
            activos = Prestamo.objects.filter(
                usuario_id=usuario_id, estado='activo'
            ).count()
            if activos >= 5:
                return False
        return True