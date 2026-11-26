from rest_framework.throttling import AnonRateThrottle, ScopedRateThrottle, UserRateThrottle


class BibliotecaAnonRateThrottle(AnonRateThrottle):
    scope = 'anon'


class BibliotecaUserRateThrottle(UserRateThrottle):
    scope = 'user'


class BibliotecaBurstRateThrottle(ScopedRateThrottle):
    scope = 'burst'