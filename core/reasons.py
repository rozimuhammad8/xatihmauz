# -*- coding: utf-8 -*-
"""
Har bir kategoriya uçun rad etiş sabablari.
Har bir yozuv: (kod, qisqa_nom (checkbox uçun), töliq_matn (docx ga yoziladigan)).
Bu matnlar avval Shablons/Ariza/*_rad.docx fayllarni yaratişda işlatilgan matnlar bilan bir xil.
"""

REESTR = (
    "Sizning Ijtimoiy reestrda röyxatda emasligingiz va (yoki) oilangizning örtaça daromadi belgilangan "
    "me'yordan (har bir oila a'zosi uçun minimal iste'mol xarajatlarining 2 baravaridan) oşganligi aniqlangan. "
    "462-sonli qarorga muvofiq, yordam faqat Ijtimoiy reestrga kiritilgan yoki belgilangan me'yordan oşmagan "
    "daromadga ega oilalarga körsatilişi belgilangan. Şu sababli, uşbu turdagi yordamni tayinlaş imkoni "
    "bölmagan."
)

FUND_LIMIT = (
    "462-sonli qarorning 2-bandiga muvofiq, \"Saxovat va kömak\" jamğarmasi mablağlari mahallalar kesimida "
    "aholi soni, kambağal oilalar soni va nogironligi bölgan şaxslar soniga mutanosib ravişda hamda tuman "
    "toifasiga qarab belgilangan tuzatiş koeffitsiyenti (0,88–1,1) asosida har oyning 5-sanasiga qadar "
    "taqsimlanadi. Mahallangiz uçun joriy oyga taqsimlangan mablağ miqdori töliq sarflanganligi sababli, "
    "uşbu bosqiçda yordam körsatiş imkoni bölmagan. Qayta murojaat qilişingiz mumkin."
)

MAHALLA_YETTILIGI = (
    "462-sonli qarorga muvofiq, yordam körsatiş töğrisidagi yakuniy qaror \"mahalla yettiligi\" tomonidan "
    "körib çiqiladi va qabul qilinadi. Arizangiz körib çiqilgaç, \"mahalla yettiligi\" tomonidan yordam "
    "berişni rad etiş töğrisida qaror qabul qilingan (Kollegal qaror raqami-{kollegal_qaror})."
)

# "Mahalla yettiligi" barça kategoriyalarda şu kod bilan belgilangan — rad
# etilganda ham (xuddi tayinlangandagi kabi) kollegal qaror raqami talab
# qilinadi, çunki bu ham "yettilik" ning kollegial qarori hisoblanadi.
YETTILIK_KOD = "yettilik"


def _double_funding(noun):
    return (
        f"Sizga (yoki oila a'zoingizga) {noun} maqsadida möljallangan yordam \"Ayollar daftari\", \"Yoshlar "
        "daftari\" yoki \"Saxovat va kömak\" jamğarmalaridan biri hisobidan allaqaçon körsatilgani "
        "aniqlangan. 462-sonli qaror bilan tasdiqlangan Nizomga muvofiq, bir xil turdagi ijtimoiy yordam uşbu "
        "uç jamğarma mablağlaridan faqat bittasi hisobidan körsatilişi belgilangan. Şu sababli, uşbu "
        "turdagi yordamni tayinlaş imkoni bölmagan."
    )


# Faqat tibbiy yönalişdagi ikki yangi kategoriya uçun — yordam xarajatni
# tasdiqlovçi hujjatlar asosida qoplanadi, şuning uçun hujjat yetişmasligi
# alohida rad sababi hisoblanadi.
_TIBBIY_HUJJAT_DAVOLANISH = (
    "Davolaniş xarajatlarini tasdiqlovçi hujjatlar (tibbiy muassasaning xulosasi, "
    "retsept, dori-darmon yoki tibbiy xizmat uçun tölov hujjatlari) töliq taqdim "
    "etilmaganligi aniqlangan. 462-sonli qaror bilan tasdiqlangan Nizomga muvofiq, "
    "davolaniş xarajatlarini qoplaş yordami faqat amalga oşirilgan xarajat "
    "hujjat bilan tasdiqlangan taqdirdagina körsatilişi belgilangan. Şu sababli, "
    "uşbu turdagi yordamni tayinlaş imkoni bölmagan."
)

_TIBBIY_HUJJAT_JARROHLIK = (
    "Jarrohlik amaliyoti zarurligi töğrisida tibbiy muassasaning xulosasi hamda "
    "amaliyot xarajatlarini tasdiqlovçi hujjatlar taqdim etilmaganligi aniqlangan. "
    "462-sonli qaror bilan tasdiqlangan Nizomga muvofiq, jarrohlik amaliyoti "
    "xarajatlarini qoplaş yordami faqat vakolatli tibbiy muassasa xulosasi va "
    "xarajatni tasdiqlovçi hujjatlar asosida körsatilişi belgilangan. Şu sababli, "
    "uşbu turdagi yordamni tayinlaş imkoni bölmagan."
)


BOSHQA_KOD = "boshqa"

RAD_SABABLARI = {
    "oziq_ovqat": [
        ("reestr", "Ijtimoiy reestrda emas / daromad çegarasidan oşgan", REESTR),
        ("ikki_karra", "Xuddi şu maqsadda boşqa jamğarmadan yordam olingan", _double_funding("oziq-ovqat")),
        ("limit", "Mahalla uçun ajratilgan mablağ (limit) tugagan", FUND_LIMIT),
        ("yettilik", "\"Mahalla yettiligi\" rad etiş qarorini qabul qilgan", MAHALLA_YETTILIGI),
        (BOSHQA_KOD, "Boşqa sabab (qölda kiritiladi)", None),
    ],
    "kiyim_kechak": [
        ("reestr", "Ijtimoiy reestrda emas / daromad çegarasidan oşgan", REESTR),
        ("ikki_karra", "Xuddi şu maqsadda boşqa jamğarmadan yordam olingan", _double_funding("kiyim-keçak")),
        ("limit", "Mahalla uçun ajratilgan mablağ (limit) tugagan", FUND_LIMIT),
        ("yettilik", "\"Mahalla yettiligi\" rad etiş qarorini qabul qilgan", MAHALLA_YETTILIGI),
        (BOSHQA_KOD, "Boşqa sabab (qölda kiritiladi)", None),
    ],
    "kommunal_tolovlar": [
        ("reestr", "Ijtimoiy reestrda emas / daromad çegarasidan oşgan", REESTR),
        ("ikki_karra", "Xuddi şu maqsadda boşqa jamğarmadan yordam olingan", _double_funding("kommunal tölovlar")),
        ("limit", "Mahalla uçun ajratilgan mablağ (limit) tugagan", FUND_LIMIT),
        ("yettilik", "\"Mahalla yettiligi\" rad etiş qarorini qabul qilgan", MAHALLA_YETTILIGI),
        (BOSHQA_KOD, "Boşqa sabab (qölda kiritiladi)", None),
    ],
    "davolanish": [
        ("reestr", "Ijtimoiy reestrda emas / daromad çegarasidan oşgan", REESTR),
        ("ikki_karra", "Xuddi şu maqsadda boşqa jamğarmadan yordam olingan", _double_funding("davolaniş xarajatlari")),
        ("tibbiy_hujjat", "Tibbiy hujjatlar taqdim etilmagan", _TIBBIY_HUJJAT_DAVOLANISH),
        ("limit", "Mahalla uçun ajratilgan mablağ (limit) tugagan", FUND_LIMIT),
        ("yettilik", "\"Mahalla yettiligi\" rad etiş qarorini qabul qilgan", MAHALLA_YETTILIGI),
        (BOSHQA_KOD, "Boşqa sabab (qölda kiritiladi)", None),
    ],
    "jarrohlik": [
        ("reestr", "Ijtimoiy reestrda emas / daromad çegarasidan oşgan", REESTR),
        ("ikki_karra", "Xuddi şu maqsadda boşqa jamğarmadan yordam olingan", _double_funding("jarrohlik amaliyoti xarajatlari")),
        ("tibbiy_hujjat", "Jarrohlik zarurati haqida tibbiy xulosa yöq", _TIBBIY_HUJJAT_JARROHLIK),
        ("limit", "Mahalla uçun ajratilgan mablağ (limit) tugagan", FUND_LIMIT),
        ("yettilik", "\"Mahalla yettiligi\" rad etiş qarorini qabul qilgan", MAHALLA_YETTILIGI),
        (BOSHQA_KOD, "Boşqa sabab (qölda kiritiladi)", None),
    ],
    "uy_joy": [
        ("egalik", "Nomida uy-joy egalik huquqi mavjud emas",
         "Sizning nomingizda uşbu qaror talablariga javob beradigan uy-joy egalik huquqi mavjud emasligi "
         "aniqlangan. Mazkur qaror bilan tasdiqlangan tartibga muvofiq, yordam faqat ariza beruvçining öz "
         "nomiga rasmiylaştirilgan uy-joyi bölgan taqdirdagina körsatilişi belgilangan. Şu sababli, "
         "axborot tizimi tomonidan ariza şakllantiriş imkoniyati çeklangan va uşbu turdagi yordamni "
         "rasmiylaştiriş imkoni bölmagan."),
        ("kadastr", "Uy-joy kadastr va soliq organlarida röyxatda emas",
         "Ta'mirlanişi rejalaştirilgan uy-joy kadastr organlarida hisobga olinmagan hamda soliq organlari "
         "axborot tizimiga soliq tölovçi sifatida kiritilmaganligi aniqlangan. Mazkur qaror talablariga "
         "köra, yordam faqat kadastr organlarida hisobga olingan hamda soliq organlari axborot tizimiga "
         "soliq tölovçi sifatida kiritilgan uy-joylarga körsatilişi belgilangan. Şu sababli, uşbu "
         "turdagi yordamni rasmiylaştiriş imkoni bölmagan."),
        ("reestr", "Ijtimoiy himoyaga muhtoj toifaga kirmaydi", REESTR.replace(
            "462-sonli qarorga muvofiq", "Mazkur qarorga muvofiq")),
        ("yettilik", "Mahalla yettiligi tekşiruvidan ötmagan",
         "Mahalla yettiligi tomonidan ötkazilgan örganiş natijasiga köra, uy-joyingiz ta'mirtalab holatda "
         "deb topilmagan va (yoki) ta'mirlanişi zarur bölgan qismlar aniq belgilanmagan. Mazkur tartibga "
         "muvofiq, yordam körsatiş töğrisida qaror \"mahalla yettiligi\"ning kollegial xulosasiga asosan "
         "qabul qilinadi (Kollegal qaror raqami-{kollegal_qaror}). Şu sababli, uşbu turdagi yordamni "
         "tayinlaş imkoni bölmagan."),
        ("mablagh", "Jamğarma mablağlari yetarli emas", FUND_LIMIT.replace(
            "462-sonli qarorning 2-bandiga muvofiq", "Mazkur qarorga muvofiq")),
        (BOSHQA_KOD, "Boşqa sabab (qölda kiritiladi)", None),
    ],
}

KATEGORIYALAR = [
    ("oziq_ovqat", "Oziq-ovqat"),
    ("kiyim_kechak", "Kiyim-keçak"),
    ("kommunal_tolovlar", "Kommunal tölovlar"),
    ("uy_joy", "Uy-joy ta'mirlaş"),
    ("davolanish", "Davolaniş xarajatlari"),
    ("jarrohlik", "Jarrohlik amaliyoti xarajatlari"),
]

HOLATLAR = [
    ("tayinlangan", "Tayinlangan (ijobiy)"),
    ("rad", "Rad etilgan"),
]

TASHKILOTLAR = [
    ("Prezident işonç telefoni", "Özbekiston Respublikasi Prezidenti işonç telefoni"),
    ("Milliy agentlik", "Özbekiston Respublikasi Prezidenti huzuridagi Ijtimoiy himoya milliy agentligi"),
    ("Viloyat hokimligi", "Andijon viloyat hokimligi"),
    ("Tuman hokimligi", "Andijon tuman hokimligi"),
    ("Boşqa", "Boşqa taşkilot"),
]

TEMPLATE_FAYLLAR = {
    ("oziq_ovqat", "tayinlangan"): "oziq_ovqat_tayinlangan.docx",
    ("oziq_ovqat", "rad"): "oziq_ovqat_rad.docx",
    ("kiyim_kechak", "tayinlangan"): "kiyim_kechak_tayinlangan.docx",
    ("kiyim_kechak", "rad"): "kiyim_kechak_rad.docx",
    ("kommunal_tolovlar", "tayinlangan"): "kommunal_tolovlar_tayinlangan.docx",
    ("kommunal_tolovlar", "rad"): "kommunal_tolovlar_rad.docx",
    ("uy_joy", "tayinlangan"): "uy_joy_tamirlash_tayinlangan.docx",
    ("uy_joy", "rad"): "uy_joy_rad.docx",
    ("davolanish", "tayinlangan"): "davolanish_tayinlangan.docx",
    ("davolanish", "rad"): "davolanish_rad.docx",
    ("jarrohlik", "tayinlangan"): "jarrohlik_tayinlangan.docx",
    ("jarrohlik", "rad"): "jarrohlik_rad.docx",
}


def sabablar_royxati(kategoriya):
    return RAD_SABABLARI.get(kategoriya, [])


def sabab_matni_kod_orqali(kategoriya, kod):
    for k, nom, matn in sabablar_royxati(kategoriya):
        if k == kod:
            return nom, matn
    return None, None
