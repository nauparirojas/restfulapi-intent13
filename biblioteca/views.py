from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.response import Response

from .filters import LibroFilter
from .models import Libro, Prestamo
from .pagination import LibroPageNumberPagination, PrestamoLimitOffsetPagination
from .permissions import (
    EsAdminOBibliotecario,
    EsAdminOBibliotecarioOPropietario,
    PuedeCrearPrestamo,
    _obtener_rol,
)
from .serializers import (
    LibroSerializer,
    PrestamoSerializer,
    UsuarioPrivadoSerializer,
    UsuarioPublicoSerializer,
)
from .throttling import BibliotecaBurstRateThrottle

User = get_user_model()


class LibroViewSet(viewsets.ModelViewSet):
    queryset = Libro.objects.select_related('autor').all()
    serializer_class = LibroSerializer
    pagination_class = LibroPageNumberPagination
    throttle_classes = [BibliotecaBurstRateThrottle]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = LibroFilter
    search_fields = ['titulo', 'autor__nombre', 'isbn']
    ordering_fields = ['anio_publicacion', 'titulo', 'creado_en']
    ordering = ['-creado_en']

    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            return [permissions.AllowAny()]
        if self.action == 'destroy':
            return [permissions.IsAdminUser()]
        return [permissions.IsAuthenticated(), EsAdminOBibliotecario()]


class PrestamoViewSet(viewsets.ModelViewSet):
    serializer_class = PrestamoSerializer
    pagination_class = PrestamoLimitOffsetPagination
    throttle_classes = [BibliotecaBurstRateThrottle]
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_fields = ['estado', 'usuario', 'libro']
    ordering_fields = ['fecha_prestamo', 'fecha_devolucion', 'creado_en']
    ordering = ['-creado_en']

    def get_queryset(self):
        user = self.request.user
        qs = Prestamo.objects.select_related('usuario', 'libro', 'libro__autor')
        if not user.is_authenticated:
            return qs.none()
        if _obtener_rol(user) in {'administrador', 'bibliotecario'}:
            return qs
        return qs.filter(usuario=user)

    def get_permissions(self):
        if self.action == 'create':
            return [permissions.IsAuthenticated(), PuedeCrearPrestamo()]
        if self.action == 'devolver':
            return [permissions.IsAuthenticated(), EsAdminOBibliotecario()]
        if self.action == 'destroy':
            return [permissions.IsAdminUser()]
        return [permissions.IsAuthenticated(), EsAdminOBibliotecarioOPropietario()]

    @transaction.atomic
    def perform_create(self, serializer):
        prestamo = serializer.save()
        Libro.objects.filter(pk=prestamo.libro_id, stock__gt=0).update(
            stock=models.F('stock') - 1
        )

    @action(detail=True, methods=['post'], url_path='devolver')
    @transaction.atomic
    def devolver(self, request, pk=None):
        prestamo = self.get_object()
        if prestamo.estado == 'devuelto':
            return Response(
                {'detail': 'El préstamo ya fue marcado como devuelto.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        prestamo.estado = 'devuelto'
        prestamo.fecha_devolucion_real = timezone.localdate()
        prestamo.save(update_fields=['estado', 'fecha_devolucion_real'])

        Libro.objects.filter(pk=prestamo.libro_id).update(
            stock=models.F('stock') + 1
        )

        serializer = self.get_serializer(prestamo)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @action(detail=False, methods=['get'], url_path='vencidos')
    def vencidos(self, request):
        hoy = timezone.localdate()
        queryset = self.get_queryset().filter(
            estado__in=['activo', 'vencido'],
            fecha_devolucion__lt=hoy,
        )
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)


class UsuarioViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = (
        User.objects.select_related('perfil_biblioteca')
        .prefetch_related('prestamos__libro')
        .all()
    )
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ['username', 'first_name', 'last_name', 'email']
    ordering_fields = ['id', 'username']
    ordering = ['id']

    def get_serializer_class(self):
        user = self.request.user
        if self.action == 'perfil':
            return UsuarioPrivadoSerializer
        if user.is_authenticated and (
            _obtener_rol(user) == 'administrador'
            or (self.action == 'retrieve' and str(self.get_object().pk) == str(user.pk))
        ):
            return UsuarioPrivadoSerializer
        return UsuarioPublicoSerializer

    def get_permissions(self):
        if self.action == 'perfil':
            return [permissions.IsAuthenticated()]
        if self.action == 'list':
            return [permissions.IsAdminUser()]
        if self.action == 'retrieve':
            return [permissions.IsAuthenticated(), EsAdminOBibliotecarioOPropietario()]
        return [permissions.IsAuthenticated()]

    @action(detail=False, methods=['get'], url_path='perfil')
    def perfil(self, request):
        serializer = UsuarioPrivadoSerializer(request.user, context={'request': request})
        return Response(serializer.data)