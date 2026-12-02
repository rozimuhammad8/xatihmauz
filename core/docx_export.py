# -*- coding: utf-8 -*-
"""DOCX eksport: Shablons/Ariza/*.docx fayllarni töldirib, tayyor hujjat qaytaradi.

Run (bir neça <w:r> ga bölingan) çegaralaridan qat'iy nazar matn almaştiriş
mantiği core/docx_utils.py da — u "Reestr tizimi" bilan umumiy.
"""
import io
from html import escape

from django.conf import settings
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH

from .docx_utils import ShablonTopilmadi, expand_paragraph, find_paragraph, replace_in_doc
from .reasons import TEMPLATE_FAYLLAR
from .text_utils import ijrochi_qisqa_ism

PLACEHOLDER = "{Appda belgilangan sabablar}"

OYLAR = {
    1: "yanvar", 2: "fevral", 3: "mart", 4: "aprel",
    5: "may", 6: "iyun", 7: "iyul", 8: "avgust",
    9: "sentyabr", 10: "oktyabr", 11: "noyabr", 12: "dekabr",
}


def format_sana(d):
    if not d:
        return ""
    return f"{d.year}-yil {d.day}-{OYLAR[d.month]}"


def shablon_yolini_topish(kategoriya, holat):
    """(kategoriya, holat) juftligi uçun shablon faylini qaytaradi.

    Ilgari bu yer töğridan-töğri TEMPLATE_FAYLLAR[...] edi: kategoriya
    röyxatdan çiqarilgan bölsa (masalan "favqulodda") yoki shablon fayli
    öçib ketgan bölsa, foydalanuvçi 500-xatolik körardi. Endi sababi
    tuşunarli xabar beriladi.
    """
    fayl_nomi = TEMPLATE_FAYLLAR.get((kategoriya, holat))
    if not fayl_nomi:
        raise ShablonTopilmadi(
            f"\"{kategoriya}\" kategoriyasi va \"{holat}\" holati uçun şablon "
            "belgilanmagan. Bu kategoriya tizimdan olib taşlangan bölişi mumkin — "
            "arizani mavjud kategoriyalardan biriga özgartiring."
        )
    yol = settings.SHABLONLAR_DIR / fayl_nomi
    if not yol.exists():
        raise ShablonTopilmadi(
            f"Şablon fayli topilmadi: Shablons/Ariza/{fayl_nomi}"
        )
    return yol, fayl_nomi


def _imzo_malumotlari(ariza):
    """Direktor/ijrochi ma'lumotlari — .docx töldirişda ham, preview'da ham
    xuddi şu joydan olinadi, şuning uçun ikkalasi heç qaçon farq qilmaydi."""
    profil = getattr(ariza.created_by, "profil", None)
    tashkilot = profil.tashkilot if profil else None
    tashkilot_nomi = tashkilot.nomi if tashkilot else "Taşkilot"
    tashkilot_rahbar = tashkilot.rahbar if tashkilot else ""
    ijrochi = ijrochi_qisqa_ism(ariza.created_by)
    return tashkilot_nomi, tashkilot_rahbar, ijrochi


def ariza_docx_yaratish(ariza):
    """Ariza obyekti asosida töldirilgan docx faylni BytesIO sifatida qaytaradi."""
    shablon_yoli, fayl_nomi = shablon_yolini_topish(ariza.kategoriya, ariza.holat)

    doc = Document(str(shablon_yoli))

    tashkilot_nomi, tashkilot_rahbar, ijrochi = _imzo_malumotlari(ariza)

    replacements = {
        "{tuman}": ariza.tuman,
        "{mfy}": ariza.mfy,
        "{kucha}": ariza.kucha,
        "{fio}": ariza.fio,
        "{sana}": format_sana(ariza.sana),
        "{murojaat_raqami}": ariza.murojaat_raqami,
        "{ariza_raqami}": ariza.ariza_raqami,
        "{tashkilot}": ariza.tashkilot,
        # Şablonlarda statik yozilgan imzo bloki — endi tashkilot va
        # xodimning öziga moslab almaştiriladi.
        "Markazi direktori:": f"{tashkilot_nomi} direktori:",
        "S.Mutalibov": tashkilot_rahbar,
        "Ijroçi: Y.Olimjonov": f"Ijroçi: {ijrochi}",
        # Eski alifbodagi (qölda tahrirlangan) shablonlar uçun ham işlasin.
        "Ijrochi: Y.Olimjonov": f"Ijroçi: {ijrochi}",
    }

    if ariza.holat == "tayinlangan":
        replacements["{ajratilgan_summa}"] = ariza.ajratilgan_summa
        replacements["{kollegal_qaror}"] = ariza.kollegal_qaror
        replace_in_doc(doc, replacements)
    else:
        replace_in_doc(doc, replacements)
        sabablar = ariza.rad_sabablari_royxati()
        # "Mahalla yettiligi" sababi matnida {kollegal_qaror} bor (reasons.py) —
        # rad_sabablari_royxati() bu matnni ariza obyektidan bilmagani uçun
        # placeholder şu yerda töldiriladi (tayinlangan holatdagi kabi).
        matnlar = [
            f"{i + 1}) {t.replace('{kollegal_qaror}', ariza.kollegal_qaror)}"
            for i, (_, t) in enumerate(sabablar)
        ] or ["Sabab körsatilmagan."]
        marker = find_paragraph(doc, PLACEHOLDER)
        if marker is not None:
            expand_paragraph(marker, matnlar)

    buffer = io.BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    return buffer, fayl_nomi


def _runlarni_html_qilish(paragraph):
    """Paragraf runlarini (bold/italic holatini saqlab) HTML qatoriga yiğadi.

    Ketma-ket kelgan bir xil formatdagi runlar birlaştiriladi — Word docx
    matnni köplab kiçik runlarga bölib saqlaydi (masalan bitta söz ham
    bir neça run bölişi mumkin), şuning uçun run boşiga qarab emas,
    holat özgarganda ajratib çiqiladi.
    """
    qismlar = []
    joriy_matn = []
    joriy_holat = None
    for run in paragraph.runs:
        matn = run.text.replace("\xa0", " ")
        if not matn:
            continue
        holat = (bool(run.bold), bool(run.italic))
        if joriy_matn and holat != joriy_holat:
            qismlar.append((joriy_holat, "".join(joriy_matn)))
            joriy_matn = []
        joriy_holat = holat
        joriy_matn.append(matn)
    if joriy_matn:
        qismlar.append((joriy_holat, "".join(joriy_matn)))

    html_boo = []
    for (bold, italic), matn in qismlar:
        parcha = escape(matn)
        if italic:
            parcha = f"<i>{parcha}</i>"
        if bold:
            parcha = f"<b>{parcha}</b>"
        html_boo.append(parcha)
    return "".join(html_boo)


def ariza_preview_malumotlari(ariza):
    """Ariza uçun HTML preview'da körsatiladigan ma'lumotlarni qaytaradi.

    Muhim: matn töğridan-töğri eksport qilinadigan (haqiqiy) .docx dan
    öqiladi — alohida "preview matni" moduli yozilmagan. Şu sababli preview
    va yuklab olinadigan hujjat matni heç qaçon bir-biridan farq qilmaydi
    (Reestr tizimida bunday ajralib qoliş bir neça marta xatolikka olib
    kelgan edi).

    Imzo qatori (direktor/ijrochi) alohida ajratib olinadi va toza HTML bilan
    çiziladi — çunki shablon faylida bu qator Wordda tekislaş uçun juda
    köp \xa0/tab belgilari bilan yozilgan va uni özgarişsiz veb-sahifaga
    çiqariş çiroyli körinmaydi. Qiymatlar (tashkilot nomi, rahbar, ijrochi)
    esa aynan .docx ni töldirişda işlatilgan joydan olinadi.
    """
    buffer, _fayl_nomi = ariza_docx_yaratish(ariza)
    doc = Document(buffer)
    tashkilot_nomi, tashkilot_rahbar, ijrochi = _imzo_malumotlari(ariza)

    paragraphs = []
    for p in doc.paragraphs:
        oddiy_matn = p.text.replace("\xa0", " ").strip()
        if not oddiy_matn:
            continue
        if "direktori:" in oddiy_matn or oddiy_matn.startswith(("Ijroçi:", "Ijrochi:")):
            continue
        paragraphs.append({
            "html": _runlarni_html_qilish(p),
            "center": p.alignment == WD_ALIGN_PARAGRAPH.CENTER,
        })

    return {
        "paragraphs": paragraphs,
        "tashkilot_nomi": tashkilot_nomi,
        "tashkilot_rahbar": tashkilot_rahbar,
        "ijrochi": ijrochi,
    }
