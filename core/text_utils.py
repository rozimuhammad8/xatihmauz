# -*- coding: utf-8 -*-
"""Foydalanuvçi kiritgan matn va sonlarni saqlaşdan oldin bir xil, töğri
körinişga keltiriş uçun umumiy yordamçi funksiyalar (core va xat ilovalari
uçun umumiy)."""
import re

_SOZ_BOSHI_RE = re.compile(r"(^|[.\s])([a-zöğşçʻʼ])")
_BIRINCHI_HARF_RE = re.compile(r"[a-zöğşçʻʼ]")

# F.I.O oxiridagi otasining ismi qöşimçalari rasmiy hujjatlarda KIÇIK
# harf bilan yoziladi: "Yusupova Yorqinoy Xakimjon qizi", "Aliyev Vali
# Valijon öğli". Bularsiz title-case ularni "Qizi"/"Öğli" qilib
# yuborardi.
_QOSHIMCHALAR = {"qiz", "qizi", "ogli", "oglii", "ugli", "ugly"}
# Yangi alifboda "o'g'li" -> "öğli": harf belgilari ham oddiy o/g ga tushiriladi.
_APOSTROFLAR = str.maketrans({"ʻ": "", "ʼ": "", "‘": "", "’": "", "`": "", "'": "", "ö": "o", "ğ": "g"})


def _qoshimchami(soz):
    return soz.lower().translate(_APOSTROFLAR) in _QOSHIMCHALAR


def _qoshimchalarni_kichiklashtirish(text):
    sozlar = text.split(" ")
    # Faqat OXIRIDAGI qöşimçalar kiçiklaştiriladi — ism örtasidagi
    # tasodifiy söz tegmasin.
    for i in range(len(sozlar) - 1, -1, -1):
        if not sozlar[i]:
            continue
        if _qoshimchami(sozlar[i]):
            sozlar[i] = sozlar[i].lower()
        else:
            break
    return " ".join(sozlar)


def _bosh_va_oxiridagi_boshliqlarni_tozalash(text):
    return " ".join(text.split()) if text else ""


def smart_title_case(text):
    """Har bir sözning birinçi harfini katta, qolganini kiçik qiladi.
    Apostrofdan keyingi harfni katta qilmaydi (masalan "guz'ar" -> "Guz'ar",
    "KATTA guZ'Ar" -> "Katta Guz'ar"), ortiqça probellarni yiğiştiradi."""
    text = _bosh_va_oxiridagi_boshliqlarni_tozalash(text)
    if not text:
        return ""
    text = text.lower()
    text = _SOZ_BOSHI_RE.sub(lambda m: m.group(1) + m.group(2).upper(), text)
    return _qoshimchalarni_kichiklashtirish(text)


def smart_sentence_case(text):
    """Faqat matndagi birinçi harfni katta, qolganini kiçik qiladi (taşkilot
    nomlari kabi bir martalik nomlar uçun)."""
    text = _bosh_va_oxiridagi_boshliqlarni_tozalash(text)
    if not text:
        return ""
    text = text.lower()
    m = _BIRINCHI_HARF_RE.search(text)
    if not m:
        return text
    i = m.start()
    return text[:i] + text[i].upper() + text[i + 1:]


def _parse_number(value):
    """'2 220000', '2220000.00', '2,220,000', '2.220.000,00' kabi turli
    formatdagi sonlarni işonçli tarzda floatga aylantiradi."""
    if value is None or value == "":
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip().replace(" ", "").replace("\xa0", "")
    if not text:
        return None
    last_sep = max(text.rfind(","), text.rfind("."))
    if last_sep == -1:
        cleaned = text
    else:
        frac_part = text[last_sep + 1:]
        int_part = text[:last_sep]
        if frac_part.isdigit() and 1 <= len(frac_part) <= 2:
            cleaned = re.sub(r"[.,]", "", int_part) + "." + frac_part
        else:
            cleaned = re.sub(r"[.,]", "", text)
    try:
        return float(cleaned)
    except ValueError:
        return None


def ijrochi_qisqa_ism(user):
    """F.I.O dan 'I.Familya' körinişini hosil qiladi (masalan 'D.Atamirzayev'),
    imzo blokidagi "Ijroçi:" qatori uçun. Familya bölmasa, foydalanuvçi
    nomi (username) qaytariladi."""
    if not user:
        return ""
    ism = (user.first_name or "").strip()
    familya = (user.last_name or "").strip()
    if ism and familya:
        return f"{ism[0].upper()}.{familya}"
    if familya:
        return familya
    return user.get_username()


def smart_money(value):
    """Turli formatda kiritilgan summani bitta körinişga keltiradi:
    '2 220000' yoki '2220000.00' -> '2 220 000' (butun söm, minglik probel
    bilan ajratilgan). Sonni tuşuna olmasa, kiritilgan matnni özgarişsiz
    qaytaradi."""
    if not value:
        return ""
    amount = _parse_number(value)
    if amount is None:
        return str(value).strip()
    text = f"{amount:,.0f}"
    return text.replace(",", " ")


# ------------------------------------------------------------------
# KIRITIŞNI ÖZI TÖĞRILAŞ
# Xodim şoşib, turli formatda yozişi mumkin. Formani xato bilan qaytariş
# örniga, tuşunarli bölgan hamma narsa avtomatik töğri körinişga
# keltiriladi. Faqat umuman tuşunib bölmaydigan qiymat xato beradi.
# ------------------------------------------------------------------
import datetime as _datetime

# Sana formatlari: 2026-07-16, 16.07.2026, 16/07/2026, 16-07-2026, 2026/07/16
_SANA_NAMUNALARI = (
    ("%Y-%m-%d", None),
    ("%Y/%m/%d", None),
    ("%Y.%m.%d", None),
    ("%d.%m.%Y", None),
    ("%d/%m/%Y", None),
    ("%d-%m-%Y", None),
    ("%d.%m.%y", None),
)


def sanani_oqish(value):
    """Turli formatdagi sanani `datetime.date` ga aylantiradi.

    '2026-07-16', '16.07.2026', '16/07/2026', '16-07-2026', '2026/07/16'
    hammasi bir xil natija beradi. Tuşunib bölmasa None qaytaradi.
    """
    if value in (None, ""):
        return None
    if isinstance(value, _datetime.datetime):
        return value.date()
    if isinstance(value, _datetime.date):
        return value

    matn = " ".join(str(value).split())
    if not matn:
        return None

    for namuna, _ in _SANA_NAMUNALARI:
        try:
            return _datetime.datetime.strptime(matn, namuna).date()
        except ValueError:
            continue
    return None


# ------------------------------------------------------------------
# YANGI ÖZBEK LOTIN ALIFBOSI (2026-yil 21-oktabrdagi qonun)
# O' -> Ö, G' -> Ğ, Sh -> Ş, Ch -> Ç. "Ng" alohida harf bo'lmaydi, lekin
# yozilişi özgarmaydi ("ng"). Tutuq belgisi (ma'lum) saqlanadi.
# `Ts -> C` özgarişi rasmiy manbalarda tasdiqlanmagan — qöllanmaydi.
# ------------------------------------------------------------------
_APOSTROF_BELGILARI = "'’‘ʻʼ`"

# Faqat söz içida (harflar orasida) işlaydigan almaştiriş.
_OG_RE = re.compile("([oOgG])[" + re.escape(_APOSTROF_BELGILARI) + "]")
_SH_RE = re.compile(r"([sS])[hH]")
_CH_RE = re.compile(r"([cC])[hH]")
_OG_XARITA = {"o": "ö", "O": "Ö", "g": "ğ", "G": "Ğ"}

# Almaştirilmaydigan söz/ildizlar: ingliz tilidagi nomlar, brendlar.
_SAQLANADIGAN_ILDIZLAR = ("chrome", "cloudflare", "chromium", "shablons", "django", "attachment", "checkbox", "mdash", "recheck")

# Almaştirilmaydigan bölaklar: {joy_tutuvchilar}, havola, elektron poçta,
# fayl yöli va kengaytmali nomlar (ariza.docx, sr.ihma.uz va h.k.).
_HIMOYALANGAN_RE = re.compile(
    r"\{[^{}]*\}"
    r"|\S*[/\\@_]\S*"
    r"|\b[\w-]+(?:\.[\w-]+)*\.(?:docx|xlsx|pdf|py|js|html|json|md|css|txt|uz|com|org|net)\b"
)
_SOZ_RE = re.compile("[A-Za-z" + re.escape(_APOSTROF_BELGILARI) + "]+")


def _soz_yangi_alifboda(soz):
    asos = re.sub("[" + re.escape(_APOSTROF_BELGILARI) + "]", "", soz).lower()
    if asos.startswith(_SAQLANADIGAN_ILDIZLAR):
        return soz
    soz = _OG_RE.sub(lambda m: _OG_XARITA[m.group(1)], soz)
    soz = _SH_RE.sub(lambda m: "Ş" if m.group(1) == "S" else "ş", soz)
    soz = _CH_RE.sub(lambda m: "Ç" if m.group(1) == "C" else "ç", soz)
    return soz


def yangi_alifboga(text):
    """Eski lotin yozuvidagi (o', g', sh, ch) matnni yangi alifboga
    (ö, ğ, ş, ç) ögiradi. Ikki marta çaqirilsa ham natija özgarmaydi.
    Kirilça, raqam, {joy_tutuvchi}, havola va fayl nomlariga tegilmaydi."""
    if not text:
        return text
    matn = str(text)
    if not re.search(r"[A-Za-z]['’‘ʻʼ`]|[sScC][hH]", matn):
        return matn
    natija = []
    oxirgi = 0
    for m in _HIMOYALANGAN_RE.finditer(matn):
        natija.append(_SOZ_RE.sub(lambda s: _soz_yangi_alifboda(s.group(0)), matn[oxirgi:m.start()]))
        natija.append(m.group(0))
        oxirgi = m.end()
    natija.append(_SOZ_RE.sub(lambda s: _soz_yangi_alifboda(s.group(0)), matn[oxirgi:]))
    return "".join(natija)


# Kirilça -> lotinça (yangi alifbo). Şablonlardan köçirilgan murojaat
# matni köpinça kirilçada keladi; brauzerdagi JS uni ögiradi, lekin server
# ham işonmasligi kerak — bazaga har doim yangi lotin alifbosida tuşsin.
_KIRIL_XARITA = {
    'А': 'A', 'Б': 'B', 'В': 'V', 'Г': 'G', 'Д': 'D', 'Ё': 'Yo',
    'Ж': 'J', 'З': 'Z', 'И': 'I', 'Й': 'Y', 'К': 'K', 'Л': 'L', 'М': 'M',
    'Н': 'N', 'О': 'O', 'П': 'P', 'Р': 'R', 'С': 'S', 'Т': 'T', 'У': 'U',
    'Ф': 'F', 'Х': 'X', 'Ц': 'S', 'Ч': 'Ç', 'Ш': 'Ş', 'Щ': 'Ş', 'Ъ': "'",
    'Ы': 'I', 'Ь': '', 'Э': 'E', 'Ю': 'Yu', 'Я': 'Ya',
    'Ў': 'Ö', 'Қ': 'Q', 'Ғ': 'Ğ', 'Ҳ': 'H',
}
_KIRIL_XARITA.update({k.lower(): v.lower() for k, v in _KIRIL_XARITA.items()})
_KIRIL_XARITA.update({'ў': 'ö', 'қ': 'q', 'ғ': 'ğ', 'ҳ': 'h'})


# "е" harfi söz boşida yoki unlidan keyin "ye", aks holda "e" böladi
# ("Елена" -> "Yelena", lekin "Сергей" -> "Sergey"). Qoida brauzerdagi
# krilToLotin() bilan bir xil — ikkalasi bir xil natija berişi şart.
_KIRIL_UNLILAR = "aeiouAEIOUаеёиоуыэюяАЕЁИОУЫЭЮЯ"
_KIRIL_HARFLAR = "a-zA-ZöÖğĞşŞçÇа-яА-ЯёЁўЎқҚғҒҳҲ'ʻʼ"


def kirilni_lotinga(text):
    """Kirilça harflarni lotinçaga ögiradi. Matnda kirilça bölmasa
    heç narsa özgarmaydi."""
    if not text:
        return text
    matn = str(text)
    if not any(ch in _KIRIL_XARITA or ch in "еЕ" for ch in matn):
        return matn

    natija = []
    for i, ch in enumerate(matn):
        if ch in ("е", "Е"):
            oldingi = matn[i - 1] if i else ""
            soz_boshi = not oldingi or not re.match(f"[{_KIRIL_HARFLAR}]", oldingi)
            ye = soz_boshi or oldingi in _KIRIL_UNLILAR
            if ch == "Е":
                natija.append("Ye" if ye else "E")
            else:
                natija.append("ye" if ye else "e")
        else:
            natija.append(_KIRIL_XARITA.get(ch, ch))
    return "".join(natija)


def tozalangan_matn(value, yangi_alifbo=True):
    """Har qanday matnli maydon uçun eng kam normalizatsiya:
    kirilçani va eski lotin yozuvini (o', g', sh, ch) yangi alifboga
    ögiradi, ortiqça probel va körinmas belgilarni yiğiştiradi.
    `yangi_alifbo=False` — kod/kalit qiymatlari uçun (alifbo almaştirilmaydi)."""
    if not value:
        return ""
    matn = kirilni_lotinga(str(value))
    if yangi_alifbo:
        matn = yangi_alifboga(matn)
    matn = matn.replace(chr(0xa0), " ").replace(chr(0x200b), "")
    return " ".join(matn.split())


def raqamli_matn(value):
    """Hisob raqami, murojaat raqami kabi maydonlar: probel va körinmas
    belgilar olib taşlanadi, qolgani tegilmaydi."""
    if not value:
        return ""
    return "".join(str(value).split())
