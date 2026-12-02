import json
import logging

from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import HttpResponse, HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from core.decorators import reestr_talab
from core.docx_utils import ShablonTopilmadi, content_disposition_header
from core.text_utils import raqamli_matn, sanani_oqish, tozalangan_matn

from .docx_generator import format_money, safe_filename, to_title_case
from .docx_templates import render_letter
from .letter_text import build_preview
from .models import TEMPLATE_CHOICES, TEMPLATES_WITHOUT_ARIZA_INFO, Xat

logger = logging.getLogger(__name__)

XAT_FROM = [
    ("Prezidentga işonç telefoni", "Özbekiston Respublikasi Prezidentiga işonç telefoni"),
    ("Prezidentga veb-sayt", "Özbekiston Respublikasi Prezidentiga veb-sayt"),
    ("Prezidentga Xalq qabulxonasi", "Özbekiston Respublikasi Prezidentiga Xalq qabulxonasi"),
    ("Prokuraturaga murojaat.gov.uz", "Özbekiston Respublikasi Andijon tuman prokuraturasiga murojaat.gov.uz"),
    ("Prokuraturaga yozma", "Özbekiston Respublikasi Andijon tuman prokuraturasiga yozma murojaat"),
    ("Adliya Vazirligi murojaat.gov.uz", "Özbekiston Respublikasi Adliya vazirligiga murojaat.gov.uz yozma murojaat"),
    ("Adliya Vazirligi yozma", "Özbekiston Respublikasi Adliya vazirligiga yozma murojaat"),
    ("Davlat xavfsizlik murojaat.gov.uz", "Özbekiston Respublikasi Davlat xavfsizlik xizmatiga murojaat.gov.uz yozma murojaat"),
    ("Davlat xavfsizlik yozma", "Özbekiston Respublikasi Davlat xavfsizlik xizmatiga yozma murojaat"),
    ("Tuman hokimi şaxsiy qabuli", "Andijon viloyati, Andijon tumani hokimining şaxsiy qabul"),
    ("Tuman hokimi sayyor qabuli", "Özbekiston Respublikasi Andijon viloyati, Andijon tuman hokimining sayyor qabuli"),
    ("Agentlik Direktori Sayyor Qabuli", "Özbekiston Respublikasi Prezident huzuridagi Ijtimoiy himoya milliy Agentligi Andijon viloyat boşqarmasi Andijon tuman \"Inson\" Ijtimoiy xizmatlar markazi Direktorining sayyor qabuli"),
    ("Agentlik Işonç telefoni", "Özbekiston Respublikasi Prezident huzuridagi Ijtimoiy himoya milliy Agentligi Andijon viloyat boşqarmasi Andijon tuman \"Inson\" Ijtimoiy xizmatlar markazi işonç telefoni"),
]

# "Norasmiy daromad mavjud" tanlanganda qaysi turdagi norasmiy bandlik
# ekanligini tanlash/yozish uçun. Röyxat Özbekiston Respublikasi
# Prezidentining 2025-yil 19-martdagi PF-50-son Farmoni bilan tasdiqlangan
# "özini özi band qilgan şaxslar" şuğullanişi mumkin bölgan faoliyat
# turlari röyxatidan olingan — xodim röyxatdan tanlaşi yoki erkin matn
# yozişi mumkin (forma erkin matnni ham qabul qiladi).
NORASMIY_BANDLIK_TURLARI = [
    "Bolalarga qarab turiş va ularni parvariş qiliş böyiça jismoniy şaxslarga körsatiladigan xizmatlar",
    "Oilaviy bolalar uyini taşkil etiş va faoliyatini yuritiş",
    "Bemorlar hamda doimiy ravişda özgalar parvarişiga muhtoj keksa kişilarga qarab turiş va ularni parvariş qiliş",
    "Uy xöjaligini yuritiş va uy işlarini bajariş, şu jumladan, turar joylarni tozalaş",
    "Jismoniy şaxslarning santexnika uskunalarini mayda ta'mirlaş va örnatiş",
    "Jismoniy şaxslarga kvartira içida (şaxsiy quriliş işlarida — uy içida) elektr montaj xizmatlari körsatiş",
    "Dehqon xöjaliklari va fuqarolarning tomorqa yer uçastkalarida yer çopiş va rekultivatsiya işlari",
    "Fermer xöjaliklari egalari, pilla yetiştiriş va ipak qurti uruğçiligi taşkilotlari buyurtmasi böyiça qişloq xöjaligi işlari",
    "Fuqarolarning dalahovli va tomorqa uçastkalari landşaftini barpo etiş işlari",
    "Qişloq xöjaligi ösimliklarini ekiş va parvariş qilişda, qişloq xöjaligi ekinlari hosilini yiğib olişda dehqon xöjaliklari va tomorqa yer uçastkalari egalariga yordam beriş",
    "Çorva mollarini ötlatiş, ularni parvariş qiliş, şu jumladan, uruğlantiriş, qözilatiş, qirqiş va dağal xaşak jamğariş işlari",
    "Jismoniy şaxslarga kompyuterlarni ta'mirlaş va sozlaş xizmatlarini körsatiş, litsenziyalangan dasturiy ta'minot örnatiş işlari",
    "Buyurtmaçining uyida bajariladigan maişiy texnikani örnatiş va ta'mirlaş",
    "Jismoniy şaxslarning avtomobillarini yuviş, avtomobillar kuzovlarini silliqlaş",
    "Mexanizatsiya vositalarini qöllamay, uyda bajariladigan yuk ortiş-yuk tuşiriş işlari",
    "Xalq tabobati (litsenziyasi bölganda)",
    "Xususiy şaxslarga boş xizmatkor va kons'yerj xizmatlarini körsatiş",
    "Buyurtma asosida tovarlarni yetkazib beriş (yuk taşiş bundan mustasno)",
    "Bozorlar va savdo komplekslarida mayda yuklarni aravalarda taşiş",
    "Ilgari foydalanilgan tovarlarni sotib oliş va sotiş",
    "Velosipedlarni ta'mirlaş",
    "Rassomlik",
    "Aholining yakka tartibdagi buyurtmalari böyiça poyabzal tikiş, poyabzalni ta'mirlaş, böyaş va tozalaş",
    "Kalitlar tayyorlaş",
    "Ölçov vositalari tayyorlaş va ijaraga beriş",
    "Kesuvçi buyumlar va asboblarni çarxlaş",
    "Musiqiy asboblarni ta'mirlaş va sozlaş",
    "Milliy non va patirlarni tayyorlaş va sotiş",
    "Tulumni şişiriş xizmatlari (taksidermik işlar)",
    "Namoyişlarda kiyimlar modelini namoyiş qiliş, rasmli jurnallarda, reklama filmlari va videokliplarda suratga tuşiş",
    "Multimedia, dizayn va san'at materiallarini yaratiş va işlov beriş",
    "Dasturiy ta'minot, axborot tizimlari, mobil ilovalar va veb-saytlarni işlab çiqiş va texnik qöllab-quvvatlaş",
    "Elektron savdo maydonçasida tovarlarni (işlarni, xizmatlarni) çakana sotiş böyiça faoliyatni amalga oşiriş",
    "Ijtimoiy tarmoqlardagi faoliyat",
    "Kadrlar tanlaş sohasidagi faoliyat",
    "Onlayn konsultatsiya beriş (onlayn-konsultant, onlayn-trener, moliyaviy maslahatçi, vebinar olib boruvçi)",
    "Nomoddiy madaniy meros obektlarini (dorboz, askiya va lapar) asraş va ulardan foydalaniş",
    "Uy şaroitida xonaki tovuqlarni yetiştiriş va köpaytiriş",
    "Hamşiralik işi",
    "Uy hayvonlari (qoramol, qöy, eçki, ot va boşqalar) bozorlarida vositaçilik xizmati",
    "Avtomobil bozorlarida vositaçilik xizmati",
    "Uyda sut va sut mahsulotlarini qayta işlaş va sotiş xizmati",
    "Gips va gançdan buyumlar yasaş (uy jihozlari, ertak qahramonlari haykallarini yasaş)",
    "Toş va toş maxsulotlaridan yodgorlik, suvenir va dekorativ buyumlar tayyorlaş",
    "Yoğoç mahsulotlaridan savat, non mahsulotlari uçun maxsus idiş va boşqa buyumlarni töqiş",
    "Uy şaroitida pilla yetiştiriş, şaxsiy tomorqa yer uçastkasida tut mevasi, niholi va köçatini yetiştiriş",
    "Kulolçilik",
    "Kibersport faoliyati",
    "\"Özbekiston Respublikasi Sport vazirligining stipendiyasi\" tayinlangan sportçilar faoliyati",
    "Teri xomaşyosini yiğiş va tayyorlaş",
    "Junni yiğiş va tayyorlaş",
    "Qayta işlangan jundan kiyim va boşqa mahsulotlarni tikiş",
    "Uyda loydan tandir yasaş",
    "Atlas va adras töqiş",
    "Mayda munçoq (biser) tikiş",
    "Döppidözlik mahsulotlarini uy şaroitida tayyorlaş",
    "Temirçilik mahsulotlarini uy şaroitida tayyorlaş",
    "Asalariçilik, şuningdek, asalari uyasi va ramkalarini yasaş",
    "Quroqçilik usulida köylak, körpa va yopinçiqlar tikiş",
    "Qöziqorinlarni teriş, uy şaroitlarida yetiştiriş va sotiş",
    "Piçoq tayyorlaş, çarxlaş va sotiş",
    "Qoğozdan qutilar, banderollar tayyorlaş",
    "Uy şaroitida issiqxona mahsulotlarini yetiştiriş",
    "Tayyor mahsulotga etiketka biriktiriş",
    "Uy şaroitida bolalar öyinçoği işlab çiqariş",
    "Uy şaroitida supurgi yetiştiriş va tayyorlaş",
    "Yassi oyoqli bolalar oyoq kiyimlarini tayyorlaş",
    "Milliy taqinçoqlar yasaş",
    "Kandakorlik, miskarlik buyumlarini uy şaroitida tayyorlaş",
    "Dağal jundan gilam, körpa va yostiq tayyorlaş",
    "Artemiya tsistalarini yiğiş va topşiriş",
    "Yengil avtotransport vositasida yölovçilarni şahar, şahar atrofi va şaharlararo taşiş (litsenziya varaqasi bölganda)",
]


def _parse_date(value):
    """Sanani turli formatda qabul qiladi (2026-07-16, 16.07.2026, ...).
    Tuşunib bölmasa None."""
    return sanani_oqish(value)


def _validate_payload(payload):
    errors = []
    template = payload.get("template", "rad")

    for key, msg in [
        ("fio", "F.I.O kiriting!"),
        ("mfyNomi", "MFY nomini kiriting!"),
        ("street", "Köça nomini kiriting!"),
        ("murojaatfrom", "Murojaat manbasini tanlang!"),
        ("murojaatVaqti", "Murojaat sanasini tanlang!"),
        ("murojaatRaqami", "Murojaat raqamini kiriting!"),
    ]:
        if not payload.get(key):
            errors.append(msg)

    # murojaat_vaqti bazada NOT NULL. Sana turli formatda kelişi mumkin
    # (_parse_date ularni özi tuşunadi); umuman tuşunib bölmasa, saqlaşda
    # IntegrityError bilan 500-xatolik çiqmasligi uçun şu yerda uşlanadi.
    if payload.get("murojaatVaqti") and _parse_date(payload["murojaatVaqti"]) is None:
        errors.append("Murojaat sanasini tuşunib bölmadi (masalan: 16.07.2026)!")

    if template not in TEMPLATES_WITHOUT_ARIZA_INFO:
        if not payload.get("arizaVaqti"):
            errors.append("Ariza sanasini tanlang!")
        elif _parse_date(payload["arizaVaqti"]) is None:
            errors.append("Ariza sanasini tuşunib bölmadi (masalan: 03.06.2026)!")
        if not payload.get("arizaID"):
            errors.append("Ariza raqamini (ID) kiriting!")
        if not payload.get("arizaMaqsadi"):
            errors.append("Ariza maqsadini tanlang!")

    if template in ("rad", "toxtatilgan"):
        rad = payload.get("radSabablari") or {}
        has_reason = (
            rad.get("tizimSababi")
            or rad.get("uydaEmasRad")
            or rad.get("norasmiyRad")
            or (rad.get("uyRad") and len(rad["uyRad"]) > 0)
            or (rad.get("avtoRad") and len(rad["avtoRad"]) > 0)
            or (rad.get("rasmiyRad") and len(rad["rasmiyRad"]) > 0)
        )
        if not has_reason:
            errors.append("Kamida bitta rad etiş sababini tanlang!")
        if rad.get("norasmiyRad") and not rad.get("norasmiyTuri"):
            errors.append("Norasmiy bandlik turini kiriting!")

    if template == "tasdiqlandi":
        tasdiq = payload.get("tasdiqMalumotlari") or {}
        for key, msg in [
            ("tasdiqSanasi", "Tasdiqlaş sanasini kiriting!"),
            ("tolovSanasi", "Tölov sanasini kiriting!"),
            ("kartaRaqami", "Karta raqamini kiriting!"),
            ("tolovSum", "Tölov summasini kiriting!"),
        ]:
            if not tasdiq.get(key):
                errors.append(msg)

    return errors


def _clean_name(value):
    """Erkin matnli maydonlarni (fio/mfy_nomi/street/uyManzil/avtoModel)
    bir xil körinişga keltiradi: kirilça -> lotinça, ortiqça probellar
    olib taşlanadi, söz boşlari katta harf.

    Kirilçani brauzerdagi JS ham ögiradi, lekin server unga işonmaydi —
    sörov töğridan-töğri (kengaytma yoki skript orqali) kelişi mumkin.
    """
    return to_title_case(tozalangan_matn(value))


def _normalize_rad_sabablari(rad):
    """uyManzil/avtoModel kabi erkin matnli maydonlarni bir xil, töğri
    körinişga keltiradi (docx_generator bu qiymatlarni özgarişsiz işlatadi,
    şuning uçun saqlaşdan oldin şu yerda tozalanadi)."""
    if not rad:
        return rad
    if rad.get("tizimSababi"):
        rad["tizimSababi"] = tozalangan_matn(rad.get("tizimSababi"))
    if rad.get("norasmiyTuri"):
        rad["norasmiyTuri"] = tozalangan_matn(rad.get("norasmiyTuri"))
    for item in rad.get("uyRad") or []:
        item["uyManzil"] = _clean_name(item.get("uyManzil"))
        item["uyKadastr"] = raqamli_matn(item.get("uyKadastr"))
    for item in rad.get("avtoRad") or []:
        item["avtoModel"] = _clean_name(item.get("avtoModel"))
        item["avtoRaqam"] = raqamli_matn(item.get("avtoRaqam")).upper()
        item["avtoYil"] = raqamli_matn(item.get("avtoYil"))
    for item in rad.get("rasmiyRad") or []:
        item["egasi"] = _clean_name(item.get("egasi"))
        item["tashkilot"] = tozalangan_matn(item.get("tashkilot"))
        item["turi"] = tozalangan_matn(item.get("turi"))
        item["davri"] = tozalangan_matn(item.get("davri"))
    return rad


def _apply_payload(xat, payload):
    template = payload.get("template", "rad")
    tasdiq = payload.get("tasdiqMalumotlari") or {}

    xat.template = template
    xat.fio = _clean_name(payload.get("fio", ""))
    xat.mfy_nomi = _clean_name(payload.get("mfyNomi", ""))
    xat.street = _clean_name(payload.get("street", ""))
    xat.murojaatfrom = tozalangan_matn(payload.get("murojaatfrom", ""))
    xat.murojaat_raqami = tozalangan_matn(payload.get("murojaatRaqami"))
    xat.murojaat_vaqti = _parse_date(payload.get("murojaatVaqti"))
    xat.ariza_maqsadi = tozalangan_matn(payload.get("arizaMaqsadi", "")).lower()
    xat.ariza_vaqti = _parse_date(payload.get("arizaVaqti"))
    xat.ariza_id = raqamli_matn(payload.get("arizaID"))
    xat.is_qayta = bool(payload.get("isQayta"))

    xat.rad_sabablari = (
        _normalize_rad_sabablari(payload.get("radSabablari") or {})
        if template in ("rad", "toxtatilgan") else {}
    )
    xat.tasdiq_sanasi = tozalangan_matn(tasdiq.get("tasdiqSanasi")) if template == "tasdiqlandi" else ""
    xat.tolov_sanasi = tozalangan_matn(tasdiq.get("tolovSanasi")) if template == "tasdiqlandi" else ""
    xat.tolov_sum = format_money(tasdiq.get("tolovSum", "")) if template == "tasdiqlandi" else ""
    xat.karta_raqami = raqamli_matn(tasdiq.get("kartaRaqami")) if template == "tasdiqlandi" else ""
    xat.tayinlash_qoshimcha = tozalangan_matn(payload.get("tayinlashQoshimcha")) if template == "tayinlandi" else ""
    # "muddat" va "arizaKiritilmagan" ikkalasi ham xuddi şu ixtiyoriy
    # "qöşimça ma'lumot" maydonidan foydalanadi (bir xil model maydoni).
    xat.qoshimcha_malumot = (
        tozalangan_matn(payload.get("qoshimchaMalumot"))
        if template in ("muddat", "arizaKiritilmagan") else ""
    )


def _form_context(request):
    return {
        "template_choices": TEMPLATE_CHOICES,
        "xat_from": XAT_FROM,
        "norasmiy_bandlik_turlari": NORASMIY_BANDLIK_TURLARI,
    }


@reestr_talab
def dashboard(request):
    base_qs = Xat.objects.select_related("created_by").all()
    if not request.user.is_superuser:
        base_qs = base_qs.filter(created_by=request.user)
    xatlar = base_qs

    search = request.GET.get("q", "").strip()
    if search:
        xatlar = xatlar.filter(
            Q(fio__icontains=search)
            | Q(mfy_nomi__icontains=search)
            | Q(street__icontains=search)
            | Q(murojaat_raqami__icontains=search)
        )

    template_filter = request.GET.get("template", "")
    if template_filter:
        xatlar = xatlar.filter(template=template_filter)

    from_date = _parse_date(request.GET.get("from", ""))
    if from_date:
        xatlar = xatlar.filter(murojaat_vaqti__gte=from_date)
    to_date = _parse_date(request.GET.get("to", ""))
    if to_date:
        xatlar = xatlar.filter(murojaat_vaqti__lte=to_date)

    paginator = Paginator(xatlar, 20)
    page_obj = paginator.get_page(request.GET.get("page"))

    # Bitta GROUP BY sörovi — ilgari har bir shablon turi uçun alohida
    # COUNT sörovi ketardi.
    sanoq = dict(
        base_qs.values_list("template").annotate(soni=Count("id")).values_list("template", "soni")
    )
    template_stats = [
        {"kod": kod, "nom": nom, "soni": sanoq.get(kod, 0)}
        for kod, nom in TEMPLATE_CHOICES
    ]

    ctx = {
        "page_obj": page_obj,
        "template_choices": TEMPLATE_CHOICES,
        "search": search,
        "template_filter": template_filter,
        "from_date": request.GET.get("from", ""),
        "to_date": request.GET.get("to", ""),
        "jami": sum(sanoq.values()),
        "template_stats": template_stats,
    }
    return render(request, "reestr/dashboard.html", ctx)


@reestr_talab
def xat_create_page(request):
    ctx = _form_context(request)
    ctx["is_edit"] = False
    ctx["xat_id"] = None
    ctx["xat_json"] = "null"
    return render(request, "reestr/create.html", ctx)


@reestr_talab
@require_POST
def xat_create(request):
    try:
        payload = json.loads(request.body.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return JsonResponse({"success": False, "error": "Notöğri sörov formati"}, status=400)

    errors = _validate_payload(payload)
    if errors:
        return JsonResponse({"success": False, "errors": errors}, status=400)

    xat = Xat(created_by=request.user)
    _apply_payload(xat, payload)
    # Ariza (core) tizimidagi Ariza.tuman bilan bir xil: xodim kiritmaydi,
    # öz profilidagi tuman avtomatik yoziladi (docx hujjatning boşidagi
    # qabul qiluvçi blokida işlatiladi).
    profil = getattr(request.user, "profil", None)
    xat.tuman = profil.tuman if profil else ""
    xat.save()

    return JsonResponse({"success": True, "id": xat.id, "redirect": reverse("reestr:dashboard")})


def _xat_uchun_ruxsat(request, xat):
    return request.user.is_superuser or xat.created_by_id == request.user.id


@reestr_talab
def xat_edit_page(request, pk):
    xat = get_object_or_404(Xat, pk=pk)
    if not _xat_uchun_ruxsat(request, xat):
        return HttpResponseForbidden("Sizga bu xatni körişga ruxsat yöq.")
    ctx = _form_context(request)
    ctx["is_edit"] = True
    ctx["xat_id"] = xat.id
    ctx["xat_json"] = json.dumps(xat.to_letter_dict(), ensure_ascii=False)
    return render(request, "reestr/create.html", ctx)


@reestr_talab
@require_POST
def xat_edit(request, pk):
    xat = get_object_or_404(Xat, pk=pk)
    if not _xat_uchun_ruxsat(request, xat):
        return HttpResponseForbidden("Sizga bu xatni tahrirlaşga ruxsat yöq.")

    try:
        payload = json.loads(request.body.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return JsonResponse({"success": False, "error": "Notöğri sörov formati"}, status=400)

    errors = _validate_payload(payload)
    if errors:
        return JsonResponse({"success": False, "errors": errors}, status=400)

    # tuman qayta yozilmaydi (Ariza tizimidagi ariza_edit bilan bir xil) —
    # tahrirlovçi boshqa xodim yoki superuser bölişi mumkin, letter yaratgan
    # xodimning tumani saqlanib qolişi kerak.
    _apply_payload(xat, payload)
    xat.save()

    return JsonResponse({"success": True, "id": xat.id, "redirect": reverse("reestr:dashboard")})


@reestr_talab
@require_POST
def xat_delete(request, pk):
    xat = get_object_or_404(Xat, pk=pk)
    if not _xat_uchun_ruxsat(request, xat):
        return HttpResponseForbidden("Sizga bu xatni öçirişga ruxsat yöq.")
    xat.delete()
    return JsonResponse({"success": True})


@reestr_talab
def xat_export(request, pk):
    xat = get_object_or_404(Xat, pk=pk)
    if not _xat_uchun_ruxsat(request, xat):
        return HttpResponseForbidden("Sizga bu xatni yuklab olişga ruxsat yöq.")
    letter = xat.to_letter_dict()
    # Shablons/reeystr/*.docx dan öqiladi (qarang: docx_templates.render_letter).
    # Şablon topilmasa yoki hujjat yasaşda kutilmagan xatolik çiqsa,
    # foydalanuvçi oq sahifa emas, tuşunarli xabar körişi kerak.
    try:
        buffer = render_letter(letter)
    except ShablonTopilmadi as xato:
        messages.error(request, str(xato))
        return redirect("reestr:dashboard")
    except Exception:
        logger.exception("Xat eksportida xatolik (xat id=%s)", xat.pk)
        messages.error(
            request,
            "Hujjatni yaratib bölmadi. Şablon fayli buzilgan bölişi mumkin — "
            "administratorga xabar bering.",
        )
        return redirect("reestr:dashboard")
    response = HttpResponse(
        buffer.read(),
        content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )
    # RFC 6266 kodlaş — fuqaro ismida özbekça maxsus harf (ö, ğ, ʻ, ʼ)
    # bölsa ham brauzer töğri nom bilan saqlaydi (aks holda "download.docx"
    # deb qöyib yuboradi, aynan şu xato kuzatilgan edi).
    response["Content-Disposition"] = content_disposition_header(safe_filename(letter))
    return response


@reestr_talab
def xat_preview(request, pk):
    xat = get_object_or_404(Xat, pk=pk)
    if not _xat_uchun_ruxsat(request, xat):
        return HttpResponseForbidden("Sizga bu xatni körişga ruxsat yöq.")
    letter = xat.to_letter_dict()
    pochta_html, murojaat_html, paragraphs, has_signature = build_preview(letter)
    ctx = {
        "xat": xat,
        "pochta_html": pochta_html,
        "murojaat_html": murojaat_html,
        "paragraphs": paragraphs,
        "has_signature": has_signature,
        "tashkilot_nomi": letter.get("tashkilotNomi", ""),
        "tashkilot_rahbar": letter.get("tashkilotRahbar", ""),
        "ijrochi": letter.get("ijrochi", ""),
    }
    return render(request, "reestr/preview.html", ctx)
