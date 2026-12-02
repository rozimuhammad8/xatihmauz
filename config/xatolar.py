# -*- coding: utf-8 -*-
"""Xato sahifalari.

DEBUG=False bölganda Django sukut böyiça inglizça, böş sahifalarni
körsatadi. Xodim uçun bu tuşunarsiz — şuning uçun har bir holat
özbekça, nima bölganini aytadigan sahifa bilan almaştiriladi.

404 uçun BU YERDAGI handler404 orqali ULANMAYDI — Django DEBUG=True bölsa
handler404'ni umuman çaqirmaydi (buni öçirib bölmaydi). Şuning uçun
`xato_404` DEBUG holatidan qat'i nazar işlaşi uçun ikki joydan
çaqiriladi: config/middleware.py (view içida kötarilgan Http404 uçun)
va config/urls.py dagi eng oxirgi "hammasini tut" yönalişi (heç qanday
manzil mos kelmagan holat uçun). Batafsil: config/middleware.py.
"""
from django.shortcuts import render

MATNLAR = {
    400: ("Sörov notöğri", "Yuborilgan ma'lumot tuşunarsiz böldi. Sahifani yangilab, qaytadan urinib köring."),
    403: ("Ruxsat yöq", "Sizda bu bölimga kiriş huquqi yöq. Boşqa rol bilan kirgan bölişingiz mumkin."),
    404: ("Sahifa topilmadi", "Adaşib qoldingiz yoki buzmoqçisiz... Ortga qayting."),
    500: ("Serverda xatolik", "Kutilmagan xatolik yuz berdi. Xatolik qayd etildi — administratorga xabar bering."),
}


def _javob(request, kod, exception=None):
    sarlavha, izoh = MATNLAR[kod]
    return render(
        request, "xato.html",
        {"kod": kod, "sarlavha": sarlavha, "izoh": izoh},
        status=kod,
    )


def xato_400(request, exception=None):
    return _javob(request, 400, exception)


def xato_403(request, exception=None):
    return _javob(request, 403, exception)


def xato_404(request, exception=None):
    return _javob(request, 404, exception)


def xato_500(request):
    return _javob(request, 500)
