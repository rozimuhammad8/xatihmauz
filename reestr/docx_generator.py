# ============================================================
# XAT MATNI VA FORMATLAŞ YORDAMÇILARI
# ------------------------------------------------------------
# Xat butun holda bu yerda QURILMAYDI — u Shablons/reeystr/*.docx
# fayllaridan öqiladi (qarang: docx_templates.py). Bu modulda faqat:
#   * matn/son formatlaş (split_date, format_money, car_segments, ...)
#   * şablonlarni yasaydigan buyruq uçun quruvchi bloklar
#     (new_document, add_paragraph, add_recipient_block, ...) — ular
#     shablon_qurish.py da işlatiladi ("python manage.py reestr_shablon")
#   * huquqiy matn konstantalari (INTRO_PARAGRAPH, NIZOM_*, APPEAL_PARAGRAPH)
#     — letter_text.py (brauzer körinişi) ham aynan şu matnlarni
#     qayta işlatadi, şu sababli .docx va sayt heç qaçon farq qilmaydi.
# ============================================================

import re

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.shared import Emu, Pt

# ------------------------------------------------------------
# NAMUNADAN OLINGAN ÖLÇAMLAR (exmple/AVTO_NORASMIY.docx)
# ------------------------------------------------------------
PAGE_WIDTH = Emu(7560310)
PAGE_HEIGHT = Emu(10692130)
MARGIN_TOP = Emu(540385)
MARGIN_BOTTOM = Emu(720090)
MARGIN_LEFT = Emu(720090)
MARGIN_RIGHT = Emu(719455)

RECIPIENT_LEFT_INDENT = Emu(3240405)
MUROJAAT_RIGHT_INDENT = Emu(2879090)
BODY_FIRST_LINE_INDENT = Emu(450215)
SIGNATURE_TAB_POSITION = Emu(5943600)  # ~6.5 sm dan keyin, imzo joyiga mos

FONT_NAME = 'Times New Roman'

MONTHS = [
    "yanvar", "fevral", "mart", "aprel", "may", "iyun",
    "iyul", "avgust", "sentyabr", "oktyabr", "noyabr", "dekabr",
]


# ------------------------------------------------------------
# YORDAMÇI FUNKSIYALAR
# ------------------------------------------------------------
def split_date(value):
    """'YYYY-MM-DD' ni (yil, kun, oy nomi) ga ajratadi.

    Kun oldidagi nol olib taşlanadi: "2026-06-03" -> ("2026", "3", "iyun").
    Ilgari "03-iyun" deb yozilar, "Boş ijtimoiy" arizalari esa (format_sana
    d.day butun sonini işlatgani uçun) "3-iyun" deb yozar edi — bitta markaz
    ikki xil sana formatida rasmiy xat çiqarardi.
    """
    if not value:
        return '', '', ''
    parts = value.split('-')
    year = parts[0] if len(parts) > 0 else ''
    day = parts[2] if len(parts) > 2 else ''
    if day.isdigit():
        day = str(int(day))
    month = ''
    if len(parts) > 1 and parts[1].isdigit():
        idx = int(parts[1]) - 1
        if 0 <= idx < len(MONTHS):
            month = MONTHS[idx]
    return year, day, month


def parse_year_month(value):
    """'YYYY, OyNomi' (masalan '2026, Mart') formatidagi erkin matnni (yil, oy) ga ajratadi.
    tasdiqSanasi/tolovSanasi maydonlari index.html da sana emas, şu formatdagi matn sifatida
    kiritiladi (split_date() bilan aralaştirib bölmaydi)."""
    if not value:
        return '', ''
    parts = value.split(',')
    year = parts[0].strip() if len(parts) > 0 else ''
    month = parts[1].strip() if len(parts) > 1 else ''
    if not month and year:
        # vergulsiz "2026 mart" kabi kiritilgan bölsa ham urinib köramiz
        bits = year.split()
        if len(bits) >= 2:
            year, month = bits[0], ' '.join(bits[1:])
    # oy nomlari dastur böylab har doim kiçik harf bilan yoziladi (masalan "16-iyul")
    return year, month.lower()


def to_title_case(text):
    """Har bir sözning bosh harfini katta qiladi.

    "qizi"/"öğli" kabi F.I.O qöşimçalari kiçik qoladi — mantiq
    core.text_utils da, ikkala tizimda bir xil bölişi uçun.
    """
    if not text:
        return ''
    from core.text_utils import smart_title_case
    return smart_title_case(text)


def to_sentence_case(text):
    """Faqat matndagi birinçi harfni katta qiladi, qolganini kiçik (tashkilot nomlari uçun).
    Qöştirnoq kabi harf bölmagan belgilar bilan boşlansa ham, birinçi harfni topib katta qiladi."""
    if not text:
        return ''
    text = text.lower()
    m = re.search(r'[a-zöğşçʻʼ]', text)
    if not m:
        return text
    i = m.start()
    return text[:i] + text[i].upper() + text[i + 1:]


def format_car_number(number):
    if not number:
        return ''
    m = re.match(r'^(\d+)([A-Za-z])(\d+)([A-Za-z]+)$', number)
    if not m:
        return number
    return f"{m.group(1)} {m.group(2)} {m.group(3)} {m.group(4)}"


def _parse_number(value):
    """Foydalanuvçi kiritişi mumkin bölgan '687 810.00', '687,810.00', '476720,00',
    '1.450.543,00' kabi turli formatdagi sonlarni işonçli tarzda floatga aylantiradi.
    Oxirgi vergul/nuqtadan keyin 1-2 ta raqam kelsa, öşa kasr ajratgiçi deb topiladi
    (masalan '476720,00' -> 476720.00), aks holda barça vergul/nuqtalar minglik
    ajratgiçi sifatida olib taşlanadi (masalan '1,234,567' -> 1234567)."""
    if value is None or value == '':
        return 0.0
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip().replace(' ', '').replace('\xa0', '')
    if not text:
        return 0.0
    last_sep = max(text.rfind(','), text.rfind('.'))
    if last_sep == -1:
        cleaned = text
    else:
        frac_part = text[last_sep + 1:]
        int_part = text[:last_sep]
        if frac_part.isdigit() and 1 <= len(frac_part) <= 2:
            cleaned = re.sub(r'[.,]', '', int_part) + '.' + frac_part
        else:
            cleaned = re.sub(r'[.,]', '', text)
    try:
        return float(cleaned)
    except (TypeError, ValueError):
        return 0.0


def format_amount(value):
    amount = _parse_number(value)
    text = f"{amount:,.0f}"
    return text.replace(',', ' ')


def format_money(value):
    """Pul summasi uçun: 2 xonali kasr va probel bilan ajratilgan minglik ("687 810.00")."""
    amount = _parse_number(value)
    text = f"{amount:,.2f}"
    return text.replace(',', ' ')


def car_segments(items):
    """Avtomobil(lar) haqidagi matnni (matn, format) segmentlar röyxati sifatida qaytaradi."""
    if not items:
        return []
    segs = []
    if len(items) == 1:
        it = items[0]
        segs += [
            (f"{it.get('avtoYil', '')}-yilda işlab çiqarilgan davlat raqami ", {}),
            (format_car_number(it.get('avtoRaqam', '')), {'bold': True}),
            (" bölgan ", {}),
            (f"“{it.get('avtoModel', '')}”", {'bold': True}),
            (" rusumli avtomaşina", {}),
        ]
    else:
        for i, it in enumerate(items):
            prefix = '' if i == 0 else ' va '
            segs += [
                (f"{prefix}{it.get('avtoYil', '')}-yilda işlab çiqarilgan davlat raqami ", {}),
                (format_car_number(it.get('avtoRaqam', '')), {'bold': True}),
                (" bölgan ", {}),
                (f"“{it.get('avtoModel', '')}”", {'bold': True}),
                (" rusumli", {}),
            ]
        segs.append((" avtomaşinalar", {}))
    return segs


def uy_segments(items):
    if not items:
        return []
    segs = []
    if len(items) == 1:
        it = items[0]
        segs.append((
            f"manzili {it.get('uyManzil', '')} kadastr raqami {it.get('uyKadastr', '')} bölgan",
            {},
        ))
    else:
        for i, it in enumerate(items):
            prefix = 'M' if i == 0 else ' va m'
            segs.append((
                f"{prefix}anzili {it.get('uyManzil', '')} kadastr raqami {it.get('uyKadastr', '')} bölgan",
                {},
            ))
        segs.append((" xonadonlar", {}))
    return segs


def davr_ajratish(davri):
    """'Mart, 2026' ham, '2026, Mart' ham, 'Iyul-Sentyabr, 2026' ham töğri
    öqiladi: 4 xonali raqam — yil, qolgani — oy (yoki oylar oraliği).
    Avval faqat "oy, yil" tartibi qabul qilinardi, forma namunasi esa
    "2026, Mart" deb yozilgani uçun yil bilan oy örni almaşib çiqardi."""
    year, month = '', ''
    for part in (davri or '').split(','):
        part = part.strip()
        if re.fullmatch(r'\d{4}', part):
            year = part
        elif part:
            month = part
    month = '-'.join(to_title_case(x) for x in re.split(r'\s*[-–]\s*', month) if x)
    return month, year


def income_text(items):
    if not items:
        return ''
    # Eski (qölda kiritilgan) şakl: har bir yozuvda tashkilot bor, "turi"
    # yöq — matn avvalgidek, bir xil tashkilot/egalar birlaştirilib yoziladi.
    eski_shakl = all(it.get('tashkilot') and not it.get('turi') for it in items)
    tail = " oylik daromad hisoblangan va bu minimal iste'mol xarajatlaridan yuqori ekanligi"

    if eski_shakl:
        owners, orgs, incomes = [], [], []
        for it in items:
            owner = to_title_case(it.get('egasi', ''))
            if owner and owner not in owners:
                owners.append(owner)
            org = to_sentence_case(it.get('tashkilot', ''))
            if org and org not in orgs:
                orgs.append(org)
        for it in items:
            month, year = davr_ajratish(it.get('davri'))
            amount = format_amount(it.get('miqdori'))
            incomes.append(f"{year}-yil {month} oyi uçun {amount} söm")
        # Jumla ATAYLAB nuqtasiz tugaydi: ortidan rad_xulosa_segments() ning
        # " sababli sizga ... tayinlaş rad etildi." qismi ulanadi.
        return ' va '.join(orgs) + ' tomonidan ' + ' va '.join(owners) + "ga " + ', '.join(incomes) + tail

    # Yangi şakl (sr.ihma.uz'dan avtomatik): tashkilot noma'lum bölişi
    # mumkin, davr — oraliq ("Iyul-Sentyabr"), summa — şu davr böyiça
    # örtaça OYLIK daromad, "turi" — tizimdagi daromad manbai nomi.
    clauses = []
    for it in items:
        owner = to_title_case(it.get('egasi', ''))
        org = to_sentence_case(it.get('tashkilot', ''))
        month, year = davr_ajratish(it.get('davri'))
        oy_soz = 'oylari' if re.search(r'[-–\s]', month) else 'oyi'
        amount = format_amount(it.get('miqdori'))
        turi = (it.get('turi') or '').strip()
        turi = turi[:1].lower() + turi[1:] if turi else 'daromad'
        clauses.append(
            (f"{org} tomonidan " if org else '') + f"{owner}ga "
            f"{year}-yil {month} {oy_soz} uçun örtaça oylik {amount} söm "
            f"miqdorida {turi} hisoblangan"
        )
    return (
        ', '.join(clauses) +
        " va oilaning har bir a'zosiga töğri keladigan örtaça oylik jami daromad "
        "minimal iste'mol xarajatlaridan yuqori ekanligi"
    )


# "Bir martalik moddiy yordam" xati matni (PF-236 / VM 601-son). Yagona manba:
# martalik_yordam.docx şabloni ham, brauzerdagi köriniş ham (letter_text.py)
# şu röyxatdan quriladi. (tur, matn): tur — "body" (oddiy abzats) yoki
# "bullet" (röyxat bandi).
MARTALIK_YORDAM_PARAGRAFLARI = [
    ('body', 'Sizning bir martalik moddiy yordam ajratiş yuzasidan yöllagan murojaatingiz belgilangan tartibda körib çiqildi.'),
    ('body', 'Özbekiston Respublikasi Prezidentining 2026-yil 28-oktabrdagi PF-236-son Farmoni hamda Vazirlar Mahkamasining 2026-yil 31-oktabrdagi 601-son qaroriga muvofiq, 2026/2027-yilgi isitiş mavsumida aholining ehtiyojmand qatlamlarini qöşimça qöllab-quvvatlaş maqsadida 1 000 000 (bir million) söm miqdorida bir martalik moddiy yordam ajratilişi belgilangan.'),
    ('body', 'Mazkur normativ-huquqiy hujjatlarga asosan, bir martalik moddiy yordam quyidagi toifadagi fuqarolar va oilalarga ajratiladi:'),
    ('bullet', 'Ijtimoiy reyestrga kiritilgan oilalarga;'),
    ('bullet', '«Mahalla yettiligi» xulosasi asosida Ijtimoiy reyestrga kiritilmagan, biroq ijtimoiy-iqtisodiy holati böyiça reyestrga kiritiş mezonlariga mos keladigan ehtiyojmand oilalarga;'),
    ('bullet', 'Özgalar parvarişiga muhtoj bölgan yolğiz yaşovçi hamda yolğiz keksalar va nogironligi bölgan şaxslar reyestriga kiritilgan fuqarolarga;'),
    ('bullet', 'Yetim va ota-ona qaramoğidan mahrum bölgan bolalar yaşayotgan oilalarga.'),
    ('body', "Murojaatingizni örganiş natijasida, oilangiz bir martalik moddiy yordam oliş mezonlariga muvofiq deb topilib, Sizga 1 000 000 (bir million) söm miqdorida bir martalik moddiy yordam tayinlanganligini ma'lum qilamiz."),
    ('body', 'Şuningdek, Vazirlar Mahkamasining 2026-yil 31-oktabrdagi 601-son qaroriga 1-ilova bilan tasdiqlangan sxemaga muvofiq, bir martalik moddiy yordam oluvçilar böyiça tölov röyxatlari şakllantirilib, zarur mablağlar 2026-yil 20-noyabrda 30-noyabrga qadar tölab berilişi belgilangan.'),
    ('body', "Şu munosabat bilan, Sizga tayinlangan bir martalik moddiy yordam mablağlari belgilangan muddatlarda ijtimoiy yoki bank kartangizga ötkazib berilişini ma'lum qilamiz."),
    ('body', "Agarda murojaatingizni körib çiqiş natijasidan norozi bölsangiz, Özbekiston Respublikasining «Jismoniy va yuridik şaxslarning murojaatlari töğrisida»gi Qonunida belgilangan tartibda yuqori turuvçi organga yoki sudga şikoyat bilan murojaat qiliş huquqiga ega ekanligingizni ma'lum qilamiz."),
]


def rad_xulosa_segments(data):
    """Har bir rad sababining oxiriga qöşiladigan umumiy xulosa.

    Sabab jumlasi "... sababli" bilan tugaydi, bu funksiya esa
    "sizga <dastur nomi> tayinlaş rad etildi." qismini qöşadi — natijada
    har bir band nima uçun va nima rad etilganini özi töliq aytadi.
    """
    return [
        (" sizga ", {}),
        (data.get('arizaMaqsadi', ''), {'bold': True}),
        (" tayinlaş rad etildi.", {}),
    ]


def asos_segment(text):
    """'(Asos: ...)' matnini oldingi jumla bilan bitta qatorda, qalin qilib qöşadi."""
    return (' ' + text, {'bold': True})


# ------------------------------------------------------------
# HUJJAT QURIŞ BLOKLARI
# ------------------------------------------------------------
def new_document():
    doc = Document()
    normal = doc.styles['Normal']
    normal.font.name = FONT_NAME
    normal.font.size = Pt(14)

    section = doc.sections[0]
    section.page_width = PAGE_WIDTH
    section.page_height = PAGE_HEIGHT
    section.top_margin = MARGIN_TOP
    section.bottom_margin = MARGIN_BOTTOM
    section.left_margin = MARGIN_LEFT
    section.right_margin = MARGIN_RIGHT
    return doc


def add_run(paragraph, text, bold=False, italic=False, size=14, color=None):
    run = paragraph.add_run(text)
    run.bold = bold
    run.italic = italic
    run.font.size = Pt(size)
    run.font.name = FONT_NAME
    if color:
        run.font.color.rgb = color
    return run


def add_paragraph(doc, segments, align=None, first_line_indent=None,
                   left_indent=None, right_indent=None, space_after=0,
                   line_spacing=1.0):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    if align is not None:
        p.alignment = align
    if first_line_indent is not None:
        pf.first_line_indent = first_line_indent
    if left_indent is not None:
        pf.left_indent = left_indent
    if right_indent is not None:
        pf.right_indent = right_indent
    pf.space_before = Pt(0)
    pf.space_after = Pt(space_after)
    pf.line_spacing = line_spacing
    for seg in segments:
        text, kwargs = seg if isinstance(seg, tuple) else (seg, {})
        add_run(p, text, **kwargs)
    return p


def body_paragraph(doc, segments):
    """Asosiy matn: 14pt, ikki tomonga tekislangan, qizil çiziq bilan boşlanadi, böşliqsiz."""
    return add_paragraph(
        doc, segments,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        first_line_indent=BODY_FIRST_LINE_INDENT,
        space_after=2,
    )


def add_bullet_paragraph(doc, segments):
    """Röyxat bandi: "•" belgisi, osilgan (hanging) çekiniş bilan."""
    return add_paragraph(
        doc, [("•	", {})] + list(segments),
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        left_indent=Emu(457200),
        first_line_indent=Emu(-228600),
        space_after=2,
    )


def add_recipient_block(doc, tuman, mfy, street, fio):
    """`tuman` — xatni tayyorlagan xodimning tuman (XodimProfil.tuman)
    qiymati. Qiymatning özi allaqaçon "Andijon tuman" kabi töliq söz
    birikmasi (xodim şunday kiritadi) — şuning uçun bu yerda qöşimça
    " tuman"/" tumani" sözi QÖŞILMAYDI, avval "Andijon tumani" deb
    qattiq yozib qöyilgan edi."""
    add_paragraph(
        doc,
        [
            (tuman or '', {'bold': True}),
            (", ", {'bold': True}),
            (mfy or '', {'bold': True}),
            (" MFY, ", {'bold': True}),
            (street or '', {'bold': True}),
            (" köçasida yaşovçi fuqaro ", {'bold': True}),
            (fio or '', {'bold': True}),
            ("ga", {'bold': True}),
        ],
        left_indent=RECIPIENT_LEFT_INDENT,
    )


def add_murojaat_line(doc, data, sana_matni=None):
    """`sana_matni` berilmasa, sana data['murojaatVaqti'] dan hosil qilinadi.
    Şablon yasaşda (shablon_qurish.py) u yerga "{murojaat_sanasi}"
    placeholderi uzatiladi."""
    if sana_matni is None:
        year, day, month = split_date(data.get('murojaatVaqti'))
        sana_matni = f"{year}-yil {day}-{month}"
    add_paragraph(
        doc,
        [
            ("Sizning ", {'italic': True, 'size': 12}),
            (data.get('murojaatfrom', ''), {'italic': True, 'size': 12}),
            (" orqali yöllagan ", {'italic': True, 'size': 12}),
            (sana_matni, {'italic': True, 'size': 12}),
            ("dagi ", {'italic': True, 'size': 12}),
            (data.get('murojaatRaqami', ''), {'italic': True, 'size': 12}),
            (" raqamli murojaatingiz böyiça", {'italic': True, 'size': 12}),
        ],
        right_indent=MUROJAAT_RIGHT_INDENT,
        space_after=4,
    )
    # namunadagi böş ajratuvçi qator
    add_paragraph(doc, [], align=WD_ALIGN_PARAGRAPH.JUSTIFY)


def add_signature_block(doc, data):
    tashkilot_nomi = data.get('tashkilotNomi') or 'Taşkilot'
    tashkilot_rahbar = data.get('tashkilotRahbar') or ''
    ijrochi = data.get('ijrochi') or ''

    add_paragraph(doc, [], space_after=4)
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.tab_stops.add_tab_stop(SIGNATURE_TAB_POSITION, WD_TAB_ALIGNMENT.RIGHT)
    add_run(p, f"{tashkilot_nomi} direktori:", bold=True)
    p.add_run('\t')
    add_run(p, tashkilot_rahbar, bold=True)
    add_paragraph(doc, [], space_after=4)
    add_paragraph(doc, [(f"Ijroçi: {ijrochi}", {'bold': True, 'italic': True, 'size': 9})])


# "{tuman}" — bu yerda ham LITERAL placeholder matni sifatida saqlanadi
# (haqiqiy qiymat emas): shablon_qurish.py buni .docx şabloniga öşa
# körinişda köçiradi, keyin render_letter() umumiy almaştiriş
# mexanizmi orqali xodimning tuman qiymati bilan töldiradi (qarang:
# docx_templates._oddiy_almashtirishlar). Brauzer körinişi (letter_text.py)
# esa buni özi .replace("{tuman}", ...) qiladi, çunki u .docx orqali
# ötmaydi. "Andijon viloyati" statik qoladi — bu ilova hozirça faqat
# Andijon viloyati doirasidagi tumanlarga xizmat qiladi.
INTRO_PARAGRAPH = (
    "Özbekiston Respublikasi Prezidenti huzuridagi Ijtimoiy himoya milliy Agentligi "
    "Andijon viloyati boşqarmasi {tuman} “Inson” ijtimoiy xizmatlar markazi "
    "tomonidan murojaatingiz örganib çiqildi."
)

APPEAL_PARAGRAPH = (
    "Murojaatingiz yuzasidan qabul qilingan qarordan norozi bölsangiz Özbekiston "
    "Respublikasining “Jismoniy va yuridik şaxslarning murojaatlari töğrisida”gi "
    "Qonuniga köra yuqori turuvçi taşkilotga şikoyat qilişingiz mumkinligi haqida "
    "ogohlantirib ötaman."
)

# "Murojaatni körib çiqiş jarayonida sizga ..." abzasining umumiy boşlanişi.
# Rasmiy şablonlarda uşbu katta iqtibosning FAQAT "35-son" qismi qalin böladi.
NIZOM_CITATION_LEAD = (
    "Özbekiston Respublikasi Vazirlar Mahkamasining 2026-yil 29-yanvardagi "
    "“Ijtimoiy reestrga kiritilgan oilalarni qöllab-quvvatlaş tizimini "
    "takomillaştirişning qöşimça çora-tadbirlari töğrisida”gi "
)

NIZOM_INTRO_SEGMENTS = [
    ("Murojaatni körib çiqiş jarayonida sizga ", {}),
    (NIZOM_CITATION_LEAD, {}),
    ("35-son", {'bold': True}),
    (" qarori", {}),
]

# Shared by "rad" and "arizaKiritilgan" — both cite the same Nizom clause
# explaining that the benefit/assistance is only assigned to families
# already entered into the Ijtimoiy reestr.
NIZOM_FAMILY_REGISTRY_PARAGRAPH = NIZOM_INTRO_SEGMENTS + [
    ("ga asosan, ", {}),
    ("bolalar nafaqasi va moddiy yordamlar faqat Ijtimoiy reestrga kiritilgan oilalarga tayinlanişi", {'bold': True}),
    (" tuşuntirildi.", {}),
]

AGAR_PARAGRAPH_SEGMENTS = [
    (
        "Agar, oila a’zolariga töğri keladigan örtaça oylik daromad minimal "
        "iste’mol xarajatlaridan yuqori bölsa, ortiqça köçmas mulk yoki daromad "
        "keltiruvçi noturar ob’ektlar mavjud bölsa, belgilangan muddatdan yangi transport "
        "vositalari yoki bir neçta texnika vositalari bor bölsa, şuningdek bank omonatlari "
        "yoki qimmatli qoğozlari belgilangan miqdordan ortiq bölsa yoxud qonunçilikda "
        "nazarda tutilgan boşqa holatlar ",
        {},
    ),
    (
        "(jumladan, çet elga köçib ketiş, jinoyat uçun jazo ötaş, internat "
        "muassasalariga joylaşiş, murojaat talablariga rioya qilmaslik yoki ariza "
        "beruvçining vafoti)",
        {'italic': True},
    ),
    (
        " mavjud bölganda kam ta’minlangan oilalarga bolalar nafaqasi yoki moddiy "
        "yordam tayinlaş rad etilişi yoki töxtatilişi belgilangan.",
        {},
    ),
]

BANK_PARAGRAPH_SEGMENTS = [
    (
        "Bolalar nafaqasi yoki moddiy yordam tölovi Xalq bankining filiallari tomonidan "
        "belgilangan tartibda tölov oyining 4-sanasidan 27-sanasiga qadar amalga oşiriladi.",
        {'bold': True},
    ),
]


# "arizaKiritilmagan" şabloni (Ariza kiritilmagan xati) TEMPLATE_CHOICES'da
# yöq — heç qaçon işlatilmagan, şuning uçun kod-asosidagi quruvçisi ham
# olib taşlangan. Matni tarixiy sabablarga köra letter_text.py da qolgan
# (ariza_kiritilmagan_paragraphs), lekin PARAGRAPH_BUILDERS orqali çaqirilmaydi.

# ------------------------------------------------------------
# 6) ARIZA KIRITILGAN XATI (template == 'arizaKiritilgan')
# "Ariza kiritilmagan"ning aksi — ariza haqiqatan ham "Ijtimoiy himoya
# yagona reyestri"ga qabul qilib röyxatga olinganini tasdiqlaydi
# (exmple/"Ariza Kiritilgan.docx" asosida). Boşqa shablonlar kabi imzo
# bloki bilan tugaydi.
# ------------------------------------------------------------
ARIZA_KIRITILGAN_NIZOM_CLAUSE = [
    ("Şuningdek, mazkur qarorning ", {}),
    ("2-bob 7-bandi", {'bold': True}),
    ("ga köra, ", {}),
    (
        "ariza beruvçi davlat xizmatidan foydalanişdan uning har qanday bosqiçida "
        "boş tortiş huquqiga ega",
        {'italic': True},
    ),
    (". ", {}),
    ("Bundan taşqari, ", {}),
    ("11-band", {'bold': True}),
    ("ga muvofiq, ", {}),
    (
        "kam ta’minlangan oilalarga bolalar nafaqasi tayinlaş uçun kelib tuşgan "
        "ariza uç iş kuni içida örganilib, ariza beruvçining xonadoniga borilgan "
        "holda, u yoki muomalaga layoqatli oila a’zosi iştirokida Nizomning "
        "3-ilovasiga muvofiq savolnoma axborot modulida elektron şaklda töldirilişi "
        "belgilangan",
        {'italic': True},
    ),
    (".", {}),
]


# ARIZA_KIRITILGAN_NIZOM_CLAUSE letter_text.py (brauzer körinişi) va
# shablon_qurish.py (shablon quruvçisi) tomonidan ham işlatiladi —
# kod-asosidagi build_ariza_kiritilgan() funksiyasi (endi yöq) şu
# konstantani işlatgan edi, u olib taşlansa ham konstanta qoladi.

# "arizaKiritilgan" VA "arizaKiritilmagan" şablonlarida sözma-söz bir xil
# işlatiladigan ibora — letter_text.py (preview) va shablon_qurish.py
# (shablon quruvçisi) ikkalasi ham şuni işlatadi.
SHIKOYAT_APPEAL_PARAGRAPH = (
    "Murojaatingiz yuzasidan qabul qilingan qarordan qoniqiş hosil qilmagan "
    "taqdiringizda Özbekiston Respublikasining “Jismoniy va yuridik şaxslarning "
    "murojaatlari töğrisida”gi Qonuniga köra yuqori turuvçi taşkilotga şikoyat "
    "qilişingiz mumkinligi haqida ogohlantirib ötaman."
)


# ------------------------------------------------------------
# "ARIZA KIRITILMAGAN" XATI (template == 'arizaKiritilmagan')
# Butunlay statik matn — xat matnining özida "ariza"ga oid heç narsa yöq
# (çunki ariza umuman kiritilmagan). letter_text.py (preview) va
# shablon_qurish.py (shablon quruvçisi) tomonidan işlatiladi.
# ------------------------------------------------------------
# Matn Shablons/reeystr/ariza_kiritilmagan.docx fayli bilan SÖZMA-SÖZ bir xil.
ARIZA_KIRITILMAGAN_INTRO = 'Murojaatingiz, Andijon tumani “Inson” ijtimoiy xizmatlar markazi  xodimlari tomonidan örganildi. Örganiş davomida, Sizga Sizga Özbekiston Respublikasi Vazirlar Mahkamasining 2026 yil 29 yanvardagi “Ijtimoiy reestrni yuritiş tartibi töğrisida”gi 35-son qarori bilan tasdiqlangan Nizomning 1-ilova 2-bobida Oilani Reyestrga kiritiş töğrisidagi murojaatni körib çiqiş tartibi belgilanganligi tuşuntirildi.'

ARIZA_KIRITILMAGAN_FORM_INTRO = (
    "Uşbu nizomning 5-bandiga asosan Ariza beruvçi oilasini Reyestrga kiritiş "
    "uçun vakolatli organga quyidagi şakllarda murojaat qiladi:"
)

ARIZA_KIRITILMAGAN_FORM_1 = 'davlat xizmatlari markazi yoki vakolatli organga borgan holda yoki yaşaş manzili böyiça mahallaga biriktirilgan ijtimoiy xodim orqali;'

ARIZA_KIRITILMAGAN_FORM_2 = '“YAMIH” AT, Yagona interaktiv davlat xizmatlari portali (keyingi örinlarda — YIDXP) yoki “Ijtimoiy karta” mobil ilovasi orqali mustaqil ravişda.'

ARIZA_KIRITILMAGAN_MONTHLY_LIMIT = (
    "Har bir oila tomonidan Reyestrga kiritiş uçun ariza topşiriş bir oyda bir "
    "marta amalga oşirişligi belgilangan."
)

# Matn Shablons/reeystr/ariza_kiritilmagan.docx fayli bilan SÖZMA-SÖZ bir xil.
ARIZA_KIRITILMAGAN_CONCLUSION = 'Yuqoridagilardan kelib çikan xolda Siz kam ta’minlangan oilalarga bolalar nafaqasi yoki moddiy yordam tayinlaşni sörob murojaat qilmaganligingizni ma’lum qiladi.'


def safe_filename(letter):
    """Yuklab olingan fayl nomi — xat yozilgan fuqaroning F.I.O si
    (shablon turi qöşilmaydi, faqat ism-familiya)."""
    fio = (letter.get('fio') or 'xat').strip()
    base = re.sub(r'[\\/:*?"<>|]+', '', fio)
    base = re.sub(r'\s+', '_', base).strip('_')
    return f"{base or 'xat'}.docx"
