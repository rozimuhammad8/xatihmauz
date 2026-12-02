# -*- coding: utf-8 -*-
"""DEBUG rejimidan qat'i nazar işlaydigan 404 sahifasi.

Django'ning standart qoidasi: `settings.DEBUG = True` bölsa, `handler404`
(config/urls.py dagi) UMUMAN çaqirilmaydi — Django har doim özining
texnik (manzillar röyxati, SQL sörovi körsatilgan) sahifasini körsatadi.
Buni handler404 orqali öçirib bölmaydi.

Yeçim — Django'ning içki oqimidan foydalaniş (django/core/handlers/base.py,
BaseHandler._get_response): view içida Http404 kötarilsa (masalan
get_object_or_404), Django DEBUG tekşiruvidan OLDIN barça middleware'larning
`process_exception` metodini çaqiradi. Şu middleware öşa bosqiçda işga
tuşib, javobni DEBUG holatiga qaramay qaytarib yuboradi.

Bu FAQAT view IÇIDA kötarilgan Http404'ni qamrab oladi. "Bunday manzil
umuman yöq" holati (heç qanday URL naqşi mos kelmasa) BOŞQAÇA işlaydi —
u Django içida middleware'ga yetib kelişdan oldin javobga aylantiriladi.
Şu sababli config/urls.py oxiriga alohida "hammasini tut" yönalişi
qöşilgan — ikkalasi birga barça 404 holatlarini qamrab oladi.
"""
from django.http import Http404

from .xatolar import xato_404


class Maxsus404Middleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_exception(self, request, exception):
        if isinstance(exception, Http404):
            return xato_404(request, exception)
        return None
