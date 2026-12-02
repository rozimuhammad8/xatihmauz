# -*- coding: utf-8 -*-
"""Shablons/reeystr/*.docx — boşlanğiç şablonlarni yasaydi.

Bu fayl xat yaratmaydi, faqat ŞABLON yasaydi: haqiqiy qiymatlar örniga
{fio}, {ariza_sanasi} kabi placeholder'lar yoziladi. Yasalgan .docx'ni keyin
Wordda xohlagança tahrirlaş mumkin — jumlani özgartiriş, yangi abzats
qöşiş, qonun bandini yangilaş. Ilova işlaganda aynan şu fayl öqiladi
(qarang: xat/docx_templates.py).

Işga tuşiriş:
    python manage.py reestr_shablon

Sahifa ölçami, şrift va abzats formatlari docx_generator.py dagi bir xil
yordamçilardan olinadi, huquqiy matnlar esa öşa moduldagi konstantalardan
— ya'ni matn bitta joyda saqlanadi, bu yerda faqat qayta işlatiladi.
"""
from . import docx_generator as dg
from .docx_generator import (
    add_murojaat_line,
    add_recipient_block,
    add_signature_block,
    body_paragraph,
    new_document,
)

# ------------------------------------------------------------
# PLACEHOLDER'LAR
# Şablonda şu belgilar turadi, ilova ularni haqiqiy qiymatga almaştiradi.
# ------------------------------------------------------------
P_TUMAN = "{tuman}"
P_MFY = "{mfy}"
P_KUCHA = "{kucha}"
P_FIO = "{fio}"
P_MUROJAAT_MANBASI = "{murojaat_manbasi}"
P_MUROJAAT_SANASI = "{murojaat_sanasi}"
P_MUROJAAT_RAQAMI = "{murojaat_raqami}"
P_ARIZA_MAQSADI = "{ariza_maqsadi}"
P_ARIZA_SANASI = "{ariza_sanasi}"
P_ARIZA_ID = "{ariza_id}"
P_QAYTA = "{qayta}"
P_TASDIQ_DAVRI = "{tasdiq_davri}"
P_TOLOV_DAVRI = "{tolov_davri}"
P_KARTA_RAQAMI = "{karta_raqami}"
P_TOLOV_SUMMASI = "{tolov_summasi}"
P_TAYINLASH_QOSHIMCHA = "{tayinlash_qoshimcha}"
P_QOSHIMCHA_MALUMOT = "{qoshimcha_malumot}"
P_TIZIM_SABABI_MATNI = "{tizim_sababi_matni}"
P_NORASMIY_TURI = "{norasmiy_turi}"

# Dinamik röyxatlar — içida qalin qismlar böladi, şuning uçun oddiy matn
# bilan emas, formatlangan segmentlar bilan almaştiriladi.
P_AVTO_ROYXATI = "{avto_royxati}"
P_UY_SONI = "{uy_soni}"
P_UY_ROYXATI = "{uy_royxati}"
P_RASMIY_MATNI = "{rasmiy_matni}"

# Şartli abzatslar. Abzats şu belgi bilan BOŞLANSA, şarti bajarilmagan
# taqdirda butun abzats hujjatdan öçiriladi; bajarilsa belgi olib
# taşlanadi va abzats qoladi.
SHART_AVTO = "{?avtoRad}"
SHART_UY = "{?uyRad}"
SHART_RASMIY = "{?rasmiyRad}"
SHART_TIZIM_SABABI = "{?tizimSababi}"
SHART_NORASMIY = "{?norasmiyRad}"
SHART_UYDA_EMAS = "{?uydaEmasRad}"
SHART_TOLOV = "{?tolov}"
SHART_TAYINLASH_QOSHIMCHA = "{?tayinlashQoshimcha}"
SHART_QOSHIMCHA_MALUMOT = "{?qoshimchaMalumot}"


def _sarlavha(doc):
    """Barça xatlarda bir xil: qabul qiluvçi bloki + murojaat qatori."""
    add_recipient_block(doc, P_TUMAN, P_MFY, P_KUCHA, P_FIO)
    add_murojaat_line(
        doc,
        {"murojaatfrom": P_MUROJAAT_MANBASI, "murojaatRaqami": P_MUROJAAT_RAQAMI},
        sana_matni=P_MUROJAAT_SANASI,
    )


def qur_rad(doc):
    _sarlavha(doc)

    body_paragraph(doc, [(dg.INTRO_PARAGRAPH, {})])
    body_paragraph(doc, [
        ("Sizga ", {}),
        (P_MFY, {'bold': True}),
        (
            " MFY mahallada kompleks xizmat körsatuvçi xodim, Özbekiston Respublikasi "
            "Prezidenti huzuridagi Ijtimoiy himoya milliy Agentligi Andijon viloyati boşqarmasi "
            "{tuman} “Inson” ijtimoiy xizmatlar markazi faoliyati, hamda xizmat "
            "turlarini yaqindan taniştirildi.",
            {},
        ),
    ])
    body_paragraph(doc, dg.NIZOM_FAMILY_REGISTRY_PARAGRAPH)
    body_paragraph(doc, [
        ("Nizom talabalariga asosan sizning ", {}),
        (P_ARIZA_MAQSADI, {'bold': True}),
        (" uçun berilgan ", {}),
        (P_ARIZA_SANASI, {'bold': True}),
        (" kungi arizangiz va unga ilova qilingan ma’lumotlari «Ijtimoiy himoya yagona reyestri» axborot tizimiga ", {}),
        (f"{P_ARIZA_ID}-ID", {'bold': True}),
        (" raqam bilan kiritilgan va dastur tomonidan ", {}),
        (P_QAYTA, {}),
        ("örganilganda quydagilar sababli rad etildi:", {}),
    ])

    body_paragraph(doc, [
        (SHART_TIZIM_SABABI, {}),
        (P_TIZIM_SABABI_MATNI, {}),
        dg.asos_segment("(Asos: VM 35-son qarori 4-bob.)"),
    ])
    body_paragraph(doc, [
        (SHART_AVTO, {}),
        ("Sizning oilangiz foydalanuvida bölgan ", {}),
        (P_AVTO_ROYXATI, {}),
        (" mavjudligi sababli", {}),
        (" sizga ", {}),
        (P_ARIZA_MAQSADI, {'bold': True}),
        (" tayinlaş rad etildi.", {}),
        dg.asos_segment("(Asos: VM 35-son qarori 4-bob v-band.)"),
    ])
    body_paragraph(doc, [
        (SHART_UY, {}),
        ("Sizning oilangiz nomiga rasmiylaştirilgan ", {}),
        (P_UY_SONI, {}),
        (" ta köçmas mulk (", {}),
        (P_UY_ROYXATI, {}),
        (") mavjudligi sababli", {}),
        (" sizga ", {}),
        (P_ARIZA_MAQSADI, {'bold': True}),
        (" tayinlaş rad etildi.", {}),
        dg.asos_segment("(Asos: VM 35-son qarori 4-bob b-band.)"),
    ])
    body_paragraph(doc, [
        (SHART_RASMIY, {}),
        (P_RASMIY_MATNI, {}),
        (" sababli", {}),
        (" sizga ", {}),
        (P_ARIZA_MAQSADI, {'bold': True}),
        (" tayinlaş rad etildi.", {}),
        dg.asos_segment("(Asos: VM 35-son qarori 4-bob a-band.)"),
    ])
    body_paragraph(doc, [
        (SHART_NORASMIY, {}),
        ("Örganiş natijasida ", {}),
        ("“mahalla yettiligi”", {'bold': True}),
        (" tomonidan ötkazilgan sörovnoma xulosasida ", {}),
        (P_NORASMIY_TURI, {'bold': True}),
        (
            " bilan şuğullanib norasmiy daromad manbaiyga ega "
            "ekanligingiz “Ijtimoiy himoya yagona reyestri” axborot tizimiga kiritilganda "
            "minimal iste'mol xarajatlaridan yuqori daromadingiz mavjudligi sababli",
            {},
        ),
        (" sizga ", {}),
        (P_ARIZA_MAQSADI, {'bold': True}),
        (" tayinlaş rad etildi.", {}),
        dg.asos_segment("(Asos: VM 35-son qarori 4-bob a-band.)"),
    ])
    body_paragraph(doc, [
        (SHART_UYDA_EMAS, {}),
        (
            "Ijtimoiy xodim tomonidan yaşaş şaroitini örganiş maqsadida amalga oşirilgan "
            "taşrif davomida sizni yaşaş manzilida mavjud bölmaganligi sababli ijtimoiy "
            "holatini örganiş imkoni bölmadi. Natijada murojaat böyiça zarur örganiş "
            "yakunlanmaganligi sababli",
            {},
        ),
        (" sizga ", {}),
        (P_ARIZA_MAQSADI, {'bold': True}),
        (" tayinlaş rad etildi.", {}),
    ])

    body_paragraph(doc, [(dg.APPEAL_PARAGRAPH, {})])
    add_signature_block(doc, _imzo_placeholderlari())


def qur_toxtatilgan(doc):
    """"Tölov töxtatilgan" xati — "rad" bilan bir xil holatga tegişli
    (oila avval Ijtimoiy reestrga/nafaqaga tayinlangan, keyin qayta tekşiruvda
    töxtatilgan), şuning uçun sarlavha/Nizom abzatslari bir xil, faqat
    xulosa jumlasi "rad etildi" emas "töxtatildi" deyiladi. Sabab matni
    (tizimSababi) tizimdan tayyor jumla sifatida keladi — qarang: qur_rad.
    """
    _sarlavha(doc)

    body_paragraph(doc, [(dg.INTRO_PARAGRAPH, {})])
    body_paragraph(doc, dg.NIZOM_FAMILY_REGISTRY_PARAGRAPH)
    body_paragraph(doc, [
        ("Nizom talabalariga asosan sizning ", {}),
        (P_ARIZA_MAQSADI, {'bold': True}),
        (" uçun berilgan ", {}),
        (P_ARIZA_SANASI, {'bold': True}),
        (" kungi arizangiz va unga ilova qilingan ma’lumotlari «Ijtimoiy himoya yagona reyestri» axborot tizimiga ", {}),
        (f"{P_ARIZA_ID}-ID", {'bold': True}),
        (" raqam bilan kiritilgan va dastur tomonidan qayta tekşirilganda quydagilar sababli tölovingiz töxtatildi:", {}),
    ])
    body_paragraph(doc, [
        (SHART_TIZIM_SABABI, {}),
        (P_TIZIM_SABABI_MATNI, {}),
        dg.asos_segment("(Asos: VM 35-son qarori 4-bob.)"),
    ])

    body_paragraph(doc, [(dg.APPEAL_PARAGRAPH, {})])
    add_signature_block(doc, _imzo_placeholderlari())


def qur_tasdiqlandi(doc):
    _sarlavha(doc)

    body_paragraph(doc, [(dg.INTRO_PARAGRAPH, {})])
    body_paragraph(doc, dg.NIZOM_INTRO_SEGMENTS + [
        (" bilan tasdiqlangan Nizomning 33-bandiga muvofiq quyidagilar ma’lum qilinadi.", {}),
    ])
    body_paragraph(doc, dg.AGAR_PARAGRAPH_SEGMENTS)
    body_paragraph(doc, [
        (P_FIO, {'bold': True}),
        (" sizning ", {}),
        (P_ARIZA_SANASI, {'bold': True}),
        (" kunidan ", {}),
        (P_ARIZA_MAQSADI, {'bold': True}),
        (" tayinlaş böyiça yuborgan arizangiz «Ijtimoiy himoya yagona reestri» axborot tizimiga ", {}),
        (f"{P_ARIZA_ID}-ID", {'bold': True}),
        (" raqam bilan kiritilgan va dastur tomonidan ", {}),
        (P_QAYTA, {}),
        ("örganilganda ", {}),
        (P_TASDIQ_DAVRI, {'bold': True}),
        (" oyidan ", {}),
        (P_ARIZA_MAQSADI, {'bold': True}),
        (" tayinlangan hamda Kambağal oila toifasiga kiritilgan.", {}),
    ])
    body_paragraph(doc, [
        (SHART_TOLOV, {}),
        ("Sizga ", {}),
        (P_TOLOV_DAVRI, {}),
        (" uçun ", {}),
        (P_KARTA_RAQAMI, {}),
        (" karta raqamiga ", {}),
        (P_TOLOV_SUMMASI, {}),
        (" söm tölab berilganligini ma’lum qilamiz.", {}),
    ])
    body_paragraph(doc, dg.BANK_PARAGRAPH_SEGMENTS)
    body_paragraph(doc, [(dg.APPEAL_PARAGRAPH, {})])
    add_signature_block(doc, _imzo_placeholderlari())


def qur_tayinlandi(doc):
    _sarlavha(doc)

    body_paragraph(doc, [(dg.INTRO_PARAGRAPH, {})])
    body_paragraph(doc, dg.NIZOM_INTRO_SEGMENTS + [
        (" bilan tasdiqlangan Nizomning 33-bandiga muvofiq quyidagilar ma’lum qilinadi.", {}),
    ])
    body_paragraph(doc, dg.AGAR_PARAGRAPH_SEGMENTS)
    body_paragraph(doc, [
        (P_FIO, {'bold': True}),
        (" sizning ", {}),
        (P_ARIZA_SANASI, {'bold': True}),
        (" kuni yuborgan ", {}),
        (P_ARIZA_MAQSADI, {'bold': True}),
        (" tayinlaş böyiça yuborgan arizangiz «Ijtimoiy himoya yagona reestri» axborot tizimiga ", {}),
        (f"{P_ARIZA_ID}-ID", {'bold': True}),
        (" raqam bilan kiritilgan va ", {}),
        (P_ARIZA_MAQSADI, {'bold': True}),
        (" tayinlangan hamda Kambağal oila toifasiga kiritilgan.", {}),
    ])
    body_paragraph(doc, [(SHART_TAYINLASH_QOSHIMCHA, {}), (P_TAYINLASH_QOSHIMCHA, {})])
    body_paragraph(doc, dg.BANK_PARAGRAPH_SEGMENTS)
    body_paragraph(doc, [(dg.APPEAL_PARAGRAPH, {})])
    add_signature_block(doc, _imzo_placeholderlari())


def qur_martalik_yordam(doc):
    _sarlavha(doc)
    for tur, matn in dg.MARTALIK_YORDAM_PARAGRAFLARI:
        if tur == "bullet":
            dg.add_bullet_paragraph(doc, [(matn, {})])
        else:
            body_paragraph(doc, [(matn, {})])
    add_signature_block(doc, _imzo_placeholderlari())


def qur_muddat(doc):
    _sarlavha(doc)

    body_paragraph(doc, [
        (
            "Özbekiston Respublikasi Prezidenti huzuridagi Ijtimoiy himoya milliy agentligi "
            "Andijon viloyati {tuman} “Inson” ijtimoiy xizmatlar markazi ",
            {},
        ),
        (P_MUROJAAT_RAQAMI, {'bold': True}),
        (
            "-raqamli murojaatingiz yuzasidan {tuman} “Inson” ijtimoiy xizmatlar "
            "markazi quyidagilar ma’lum qilinadi.",
            {},
        ),
    ])
    body_paragraph(doc, [(
        "Mazkur murojaatingiz böyiça qöşimça örganiş talab etilayotganligi "
        "sababli, Özbekiston Respublikasi “Jismoniy va yuridik şaxslarning murojaatlari "
        "töğrisida”gi ÖRQ-445-son Qonunning 28-moddasiga muvofiq murojaatni "
        "körib çiqiş muddati uzaytirilganligini bildiramiz.",
        {},
    )])
    body_paragraph(doc, [(SHART_QOSHIMCHA_MALUMOT, {}), (P_QOSHIMCHA_MALUMOT, {})])
    add_signature_block(doc, _imzo_placeholderlari())


def qur_ariza_kiritilgan(doc):
    _sarlavha(doc)

    body_paragraph(doc, dg.NIZOM_FAMILY_REGISTRY_PARAGRAPH)
    body_paragraph(doc, dg.ARIZA_KIRITILGAN_NIZOM_CLAUSE)
    body_paragraph(doc, [
        ("Yuqoridagi qaror talablariga asosan, Sizning ", {}),
        (f"{P_ARIZA_SANASI} kuni", {'bold': True}),
        (" ", {}),
        (f"{P_ARIZA_MAQSADI} oliş uçun topşirgan arizangiz belgilangan tartibda ", {}),
        ("“Ijtimoiy himoya yagona reyestri” ", {'bold': True}),
        ("AT dasturida ", {}),
        (f"ID-{P_ARIZA_ID}", {'bold': True}),
        (" bilan röyxatga olinganligini ma’lum qilamiz.", {}),
    ])
    body_paragraph(doc, [(dg.SHIKOYAT_APPEAL_PARAGRAPH, {})])
    add_signature_block(doc, _imzo_placeholderlari())


def qur_ariza_kiritilmagan(doc):
    _sarlavha(doc)

    body_paragraph(doc, [(dg.ARIZA_KIRITILMAGAN_INTRO, {})])
    body_paragraph(doc, [(dg.ARIZA_KIRITILMAGAN_FORM_INTRO, {})])
    body_paragraph(doc, [(dg.ARIZA_KIRITILMAGAN_FORM_1, {})])
    body_paragraph(doc, [(dg.ARIZA_KIRITILMAGAN_FORM_2, {})])
    body_paragraph(doc, [(dg.ARIZA_KIRITILMAGAN_MONTHLY_LIMIT, {})])
    body_paragraph(doc, [(dg.ARIZA_KIRITILMAGAN_CONCLUSION, {})])
    body_paragraph(doc, [(dg.SHIKOYAT_APPEAL_PARAGRAPH, {})])
    body_paragraph(doc, [(SHART_QOSHIMCHA_MALUMOT, {}), (P_QOSHIMCHA_MALUMOT, {})])
    add_signature_block(doc, _imzo_placeholderlari())


def _imzo_placeholderlari():
    return {
        "tashkilotNomi": "{tashkilot_nomi}",
        "tashkilotRahbar": "{rahbar}",
        "ijrochi": "{ijrochi}",
    }


# Şablon kodi -> (fayl nomi, quruvchi funksiya)
SHABLONLAR = {
    "rad": ("rad.docx", qur_rad),
    "toxtatilgan": ("toxtatilgan.docx", qur_toxtatilgan),
    "tasdiqlandi": ("tasdiqlandi.docx", qur_tasdiqlandi),
    "tayinlandi": ("tayinlandi.docx", qur_tayinlandi),
    "muddat": ("muddat.docx", qur_muddat),
    "martalikYordam": ("martalik_yordam.docx", qur_martalik_yordam),
    "arizaKiritilgan": ("ariza_kiritilgan.docx", qur_ariza_kiritilgan),
    "arizaKiritilmagan": ("ariza_kiritilmagan.docx", qur_ariza_kiritilmagan),
}


def shablon_yasash(kod, yol):
    """Bitta şablonni yasab, `yol` ga saqlaydi."""
    _fayl, quruvchi = SHABLONLAR[kod]
    doc = new_document()
    quruvchi(doc)
    doc.save(str(yol))
    return yol
