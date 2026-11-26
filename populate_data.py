import os
from datetime import timedelta
import django
from django.utils import timezone

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.contrib.auth import get_user_model
from django.db import models
from rest_framework.authtoken.models import Token
from biblioteca.models import Autor, Libro, PerfilUsuario, Prestamo

User = get_user_model()


def run():
    autores_data = [
        ('Andrew S. Tanenbaum', 'Países Bajos', 'Autor de obras clásicas sobre redes y sistemas operativos.'),
        ('Thomas H. Cormen', 'Estados Unidos', 'Coautor de Introducción a los Algoritmos.'),
        ('Ian Sommerville', 'Reino Unido', 'Especialista en ingeniería de software.'),
        ('Robert C. Martin', 'Estados Unidos', 'Autor sobre arquitectura y buenas prácticas de código.'),
        ('Abraham Silberschatz', 'Israel', 'Coautor de textos de bases de datos y sistemas operativos.'),
        ('Luís Joyanes Aguilar', 'España', 'Autor de referencia en programación y estructuras de datos.'),
    ]
    autores = []
    for nombre, nac, bio in autores_data:
        autor, _ = Autor.objects.get_or_create(
            nombre=nombre,
            defaults={'nacionalidad': nac, 'biografia': bio},
        )
        autores.append(autor)

    usuarios = []
    for i in range(1, 13):
        username = f'usuario_bib_{i:02d}'
        user, created = User.objects.get_or_create(
            username=username,
            defaults={
                'first_name': f'Nombre{i}',
                'last_name': f'Apellido{i}',
                'email': f'{username}@uncp.edu.pe',
                'is_staff': i == 1,
            },
        )
        if created:
            user.set_password('Clave1234!')
            user.save()
        Token.objects.get_or_create(user=user)

        rol = 'administrador' if i == 1 else ('bibliotecario' if i == 2 else ('docente' if i <= 4 else 'estudiante'))
        tipo = 'docente' if i in (3, 4) else 'estudiante'
        PerfilUsuario.objects.get_or_create(
            usuario=user,
            defaults={
                'rol': rol,
                'tipo_usuario': tipo,
                'carrera': 'Ingeniería de Sistemas',
                'telefono': f'964000{i:03d}',
                'carnet_activo': True,
            },
        )
        usuarios.append(user)

    categorias = ['ingenieria', 'algoritmos', 'bases_datos', 'redes', 'software']
    libros = []
    for idx in range(1, 56):
        isbn = f'978-612-00-{idx:04d}'
        cat = categorias[idx % len(categorias)]
        libro, _ = Libro.objects.get_or_create(
            isbn=isbn,
            defaults={
                'titulo': f'Libro Técnico UNCP #{idx:02d} - {cat.replace("_", " ").title()}',
                'autor': autores[idx % len(autores)],
                'editorial': 'Editorial Universitaria UNCP',
                'anio_publicacion': 2016 + (idx % 10),
                'categoria': cat,
                'stock': 0 if idx % 11 == 0 else (3 + (idx % 5)),
                'ubicacion': f'Piso {(idx % 3) + 1} - Estante E{(idx % 8) + 1}',
            },
        )
        libros.append(libro)

    hoy = timezone.localdate()
    prestamos_existentes = Prestamo.objects.count()
    if prestamos_existentes < 35:
        faltan = 35 - prestamos_existentes
        candidatos_usuarios = usuarios[4:]
        libros_con_stock = [l for l in libros if l.stock > 2]

        for p in range(faltan):
            u = candidatos_usuarios[p % len(candidatos_usuarios)]
            activos_u = Prestamo.objects.filter(usuario=u, estado='activo').count()

            if p % 3 == 0:
                estado = 'devuelto'
                f_prestamo = hoy - timedelta(days=20)
                f_dev = hoy - timedelta(days=6)
                f_real = hoy - timedelta(days=5)
                libro = libros[p % len(libros)]
            elif p % 4 == 1 and activos_u < 5:
                estado = 'vencido'
                f_prestamo = hoy - timedelta(days=15)
                f_dev = hoy - timedelta(days=3)
                f_real = None
                libro = libros_con_stock[p % len(libros_con_stock)]
            elif activos_u < 5:
                estado = 'activo'
                f_prestamo = hoy - timedelta(days=2)
                f_dev = hoy + timedelta(days=7)
                f_real = None
                libro = libros_con_stock[p % len(libros_con_stock)]
            else:
                estado = 'devuelto'
                f_prestamo = hoy - timedelta(days=14)
                f_dev = hoy - timedelta(days=2)
                f_real = hoy - timedelta(days=2)
                libro = libros[p % len(libros)]

            prestamo = Prestamo.objects.create(
                usuario=u,
                libro=libro,
                fecha_prestamo=f_prestamo,
                fecha_devolucion=f_dev,
                fecha_devolucion_real=f_real,
                estado=estado,
            )
            if estado in ('activo', 'vencido'):
                Libro.objects.filter(pk=libro.pk, stock__gt=0).update(stock=models.F('stock') - 1)

    print(
        f'Listo -> Autores: {Autor.objects.count()} | '
        f'Libros: {Libro.objects.count()} | '
        f'Usuarios: {User.objects.count()} | '
        f'Préstamos: {Prestamo.objects.count()}'
    )


if __name__ == '__main__':
    run()
