from django.contrib.auth import get_user_model
from rest_framework import serializers
from .models import Autor, Libro, PerfilUsuario, Prestamo

User = get_user_model()


class AutorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Autor
        fields = ['id', 'nombre', 'nacionalidad', 'biografia']


class LibroSerializer(serializers.HyperlinkedModelSerializer):
    url = serializers.HyperlinkedIdentityField(view_name='libro-detail')
    autor = AutorSerializer(read_only=True)
    autor_id = serializers.PrimaryKeyRelatedField(
        queryset=Autor.objects.all(),
        source='autor',
        write_only=True,
    )
    disponible = serializers.SerializerMethodField()

    class Meta:
        model = Libro
        fields = [
            'url',
            'id',
            'isbn',
            'titulo',
            'autor',
            'autor_id',
            'editorial',
            'anio_publicacion',
            'categoria',
            'stock',
            'ubicacion',
            'disponible',
            'creado_en',
        ]
        read_only_fields = ['id', 'creado_en']

    def get_disponible(self, obj: Libro) -> bool:
        return obj.stock > 0

    def validate_stock(self, value: int) -> int:
        if value < 0:
            raise serializers.ValidationError('El stock no puede ser negativo.')
        return value


class PrestamoSerializer(serializers.ModelSerializer):
    dias_restantes = serializers.SerializerMethodField()
    multa = serializers.SerializerMethodField()
    libro_titulo = serializers.CharField(source='libro.titulo', read_only=True)
    usuario_username = serializers.CharField(source='usuario.username', read_only=True)

    class Meta:
        model = Prestamo
        fields = [
            'id',
            'usuario',
            'usuario_username',
            'libro',
            'libro_titulo',
            'fecha_prestamo',
            'fecha_devolucion',
            'fecha_devolucion_real',
            'estado',
            'dias_restantes',
            'multa',
            'creado_en',
        ]
        read_only_fields = ['id', 'fecha_devolucion_real', 'creado_en']

    def get_dias_restantes(self, obj: Prestamo) -> int:
        return obj.dias_restantes

    def get_multa(self, obj: Prestamo) -> str:
        return f'{obj.multa:.2f}'

    def validate(self, attrs):
        usuario = attrs.get('usuario', getattr(self.instance, 'usuario', None))
        libro = attrs.get('libro', getattr(self.instance, 'libro', None))
        fecha_prestamo = attrs.get(
            'fecha_prestamo', getattr(self.instance, 'fecha_prestamo', None)
        )
        fecha_devolucion = attrs.get(
            'fecha_devolucion', getattr(self.instance, 'fecha_devolucion', None)
        )

        if fecha_prestamo and fecha_devolucion and fecha_devolucion < fecha_prestamo:
            raise serializers.ValidationError(
                {'fecha_devolucion': 'La fecha de devolución no puede ser anterior a la de préstamo.'}
            )

        if self.instance is None:
            if usuario is not None:
                prestamos_activos = Prestamo.objects.filter(
                    usuario=usuario, estado='activo'
                ).count()
                if prestamos_activos >= 5:
                    raise serializers.ValidationError(
                        {'usuario': 'El usuario ya alcanzó el límite máximo de 5 préstamos activos.'}
                    )

            if libro is not None and libro.stock <= 0:
                raise serializers.ValidationError(
                    {'libro': 'El libro seleccionado no cuenta con stock disponible.'}
                )

        return attrs


class PrestamoHistorialSerializer(serializers.ModelSerializer):
    libro_titulo = serializers.CharField(source='libro.titulo', read_only=True)

    class Meta:
        model = Prestamo
        fields = [
            'id',
            'libro',
            'libro_titulo',
            'fecha_prestamo',
            'fecha_devolucion',
            'estado',
        ]


class UsuarioPublicoSerializer(serializers.ModelSerializer):
    nombre = serializers.SerializerMethodField()
    tipo = serializers.CharField(source='perfil_biblioteca.tipo_usuario', read_only=True)
    carrera = serializers.CharField(source='perfil_biblioteca.carrera', read_only=True)
    prestamos_activos = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ['id', 'nombre', 'tipo', 'carrera', 'prestamos_activos']
        read_only_fields = ['id', 'prestamos_activos']

    def get_nombre(self, obj) -> str:
        full_name = obj.get_full_name().strip()
        return full_name if full_name else obj.username

    def get_prestamos_activos(self, obj) -> int:
        return obj.prestamos.filter(estado='activo').count()


class UsuarioPrivadoSerializer(UsuarioPublicoSerializer):
    telefono = serializers.CharField(source='perfil_biblioteca.telefono', read_only=True)
    historial_prestamos = PrestamoHistorialSerializer(
        source='prestamos', many=True, read_only=True
    )

    class Meta(UsuarioPublicoSerializer.Meta):
        fields = [
            'id',
            'nombre',
            'tipo',
            'carrera',
            'email',
            'telefono',
            'prestamos_activos',
            'historial_prestamos',
        ]
        read_only_fields = ['id', 'prestamos_activos', 'historial_prestamos']