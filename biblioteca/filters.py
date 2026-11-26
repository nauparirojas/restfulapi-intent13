import django_filters
from .models import Libro


class LibroFilter(django_filters.FilterSet):
    categoria = django_filters.CharFilter(field_name='categoria', lookup_expr='iexact')
    anio_gte = django_filters.NumberFilter(field_name='anio_publicacion', lookup_expr='gte')
    disponible = django_filters.BooleanFilter(method='filter_disponible')

    class Meta:
        model = Libro
        fields = ['categoria', 'anio_gte', 'disponible']

    def filter_disponible(self, queryset, name, value):
        if value is True:
            return queryset.filter(stock__gt=0)
        if value is False:
            return queryset.filter(stock=0)
        return queryset