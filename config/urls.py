from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path, re_path

from core import views as core_views

from .xatolar import xato_404

urlpatterns = [
    path('panel/', admin.site.urls),
    path('', core_views.root_redirect, name='root'),
    path('login/', core_views.KirishView.as_view(), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('ariza/', include('core.urls')),
    path('reestr/', include('reestr.urls')),
]

# Xodim uçun tuşunarli özbekça xato sahifalari (config/xatolar.py).
# 400/403/500 uçun handler* işlatiladi — bular faqat DEBUG=False bölganda
# çaqiriladi (DEBUG=True bölsa Django'ning öz batafsil sahifasi köproq
# foyda beradi, şuning uçun ular qasddan tegilmagan).
#
# 404 boşqaça: Django DEBUG=True bölsa handler404'ni UMUMAN çaqirmaydi
# (bu handler'lar içida yagona bunday çeklovga ega bölgani). Şu sababli
# custom 404 ikki YÖLDAN ta'minlanadi (config/middleware.py da tuşuntirilgan):
#   1) view içida kötarilgan Http404 — Maxsus404Middleware uşlaydi
#   2) heç qanday manzil mos kelmagan holat — pastdagi "hammasini tut"
#      yönalişi orqali, DEBUG holatidan qat'i nazar.
# Şu ikkalasi ham handler404'dan MUSTAQIL işlaydi, şuning uçun bu yerda
# handler404 belgilanmagan.
handler400 = "config.xatolar.xato_400"
handler403 = "config.xatolar.xato_403"
handler500 = "config.xatolar.xato_500"

urlpatterns += [
    re_path(r'^.*$', xato_404),
]
