from datetime import date
from decimal import Decimal
from django.conf import settings
from django.db import models
from django.utils import timezone


class Autor(models.Model):
    nombre = models.CharField(max_length=150)
    nacionalidad = models.CharField(max_length=80)
    biografia = models.TextField(blank=True)

    class Meta:
        ordering = ['nombre']
        verbose_name = 'Autor'
        verbose_name_plural = 'Autores'

    def __str__(self) -> str:
        return self.nombre


class Libro(models.Model):
    isbn = models.CharField(max_length=20, unique=True)
    titulo = models.CharField(max_length=220)
    autor = models.ForeignKey(Autor, on_delete=models.CASCADE, related_name='libros')
    editorial = models.CharField(max_length=120)
    anio_publicacion = models.PositiveIntegerField()
    categoria = models.CharField(max_length=100, db_index=True)
    stock = models.PositiveIntegerField(default=0)
    ubicacion = models.CharField(max_length=100, help_text='Ej. Piso 2 - Estante B4')
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-creado_en']
        verbose_name = 'Libro'
        verbose_name_plural = 'Libros'

    def __str__(self) -> str:
        return f'{self.titulo} ({self.isbn})'

    @property
    def disponible(self) -> bool:
        return self.stock > 0


class PerfilUsuario(models.Model):
    ROL_CHOICES = [
        ('administrador', 'Administrador'),
        ('bibliotecario', 'Bibliotecario'),
        ('estudiante', 'Estudiante'),
        ('docente', 'Docente/Investigador'),
        ('externo', 'Sistema Externo'),
    ]
    TIPO_USUARIO_CHOICES = [
        ('estudiante', 'Estudiante'),
        ('docente', 'Docente'),
    ]

    usuario = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='perfil_biblioteca',
    )
    rol = models.CharField(max_length=20, choices=ROL_CHOICES, default='estudiante')
    tipo_usuario = models.CharField(
        max_length=20, choices=TIPO_USUARIO_CHOICES, default='estudiante'
    )
    carrera = models.CharField(max_length=120, blank=True)
    telefono = models.CharField(max_length=25, blank=True)
    carnet_activo = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'Perfil de Usuario'
        verbose_name_plural = 'Perfiles de Usuarios'

    def __str__(self) -> str:
        return f'{self.usuario.get_full_name() or self.usuario.username} ({self.rol})'


class Prestamo(models.Model):
    ESTADO_CHOICES = [
        ('activo', 'Activo'),
        ('devuelto', 'Devuelto'),
        ('vencido', 'Vencido'),
    ]
    TARIFA_MORA_DIARIA = Decimal('2.00')

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='prestamos',
    )
    libro = models.ForeignKey(
        Libro,
        on_delete=models.PROTECT,
        related_name='prestamos',
    )
    fecha_prestamo = models.DateField(default=timezone.localdate)
    fecha_devolucion = models.DateField()
    fecha_devolucion_real = models.DateField(null=True, blank=True)
    estado = models.CharField(max_length=15, choices=ESTADO_CHOICES, default='activo')
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-creado_en']
        verbose_name = 'Préstamo'
        verbose_name_plural = 'Préstamos'

    def __str__(self) -> str:
        return f'Préstamo #{self.pk} - {self.usuario} - {self.libro.titulo}'

    @property
    def dias_restantes(self) -> int:
        hoy = timezone.localdate()
        fecha_referencia = self.fecha_devolucion_real or hoy
        return (self.fecha_devolucion - fecha_referencia).days

    @property
    def esta_vencido(self) -> bool:
        if self.estado == 'devuelto':
            return False
        hoy = timezone.localdate()
        return self.estado == 'vencido' or hoy > self.fecha_devolucion

    @property
    def multa(self) -> Decimal:
        if not self.esta_vencido:
            return Decimal('0.00')
        hoy = timezone.localdate()
        fecha_corte = self.fecha_devolucion_real or hoy
        dias_atraso = max((fecha_corte - self.fecha_devolucion).days, 0)
        return self.TARIFA_MORA_DIARIA * Decimal(dias_atraso)