# -*- coding: utf-8 -*-
"""Talabnoma uçun tashkilotlar va ular körsatadigan yordam turlari.

ASOS: Özbekiston Respublikasi Vazirlar Mahkamasining 2023-yil 7-oktabrdagi
539-son qarori — "Inson" ijtimoiy xizmatlar markazi va ijtimoiy xodimlar
körsatadigan ijtimoiy xizmatlar va yordamlar röyxati (1-ilova). Qarorning
7-bandiga köra ijtimoiy xodimlar guruhi tuzgan reja davlat boşqaruv
organlari, mahalliy ijro etuvçi hokimiyat organlari, xöjalik birlaşmalari,
fuqarolarning özini-özi boşqariş organlari va boshqa tashkilotlar
tomonidan öz vakolatlari doirasida BAJARILIŞI MAJBURIY.

╔══════════════════════════════════════════════════════════════════════════╗
║ DIQQAT — bu röyxat tayyor javob emas, TAVSIYA.                          ║
║ U qarorning 1-ilovasidagi yönalişlar va tumandagi amaldagi idoralar    ║
║ nomlari asosida tuzilgan. Hujjat yuborişdan oldin tashkilot nomi va     ║
║ yordam ta'rifini öz tumaningizdagi rasmiy nomlaniş bilan soliştiring. ║
║ Forma erkin matnni ham qabul qiladi — röyxatda yöq variantni şunçaki ║
║ yozib ketiş mumkin.                                                     ║
║                                                                          ║
║ Röyxatni özgartiriş uçun faqat şu faylni tahrirlang.                ║
╚══════════════════════════════════════════════════════════════════════════╝
"""

# Har bir yozuv:
#   kod       — içki belgi (özgartirilmaydi)
#   nomi      — hujjatga "...boşliğiga" sözidan oldin yoziladigan matn
#   izoh      — tanlaş röyxatida kulrang izoh sifatida körinadi
#   yordamlar — şu taşkilotdan söralişi mumkin bölgan yordam turlari
TASHKILOTLAR = [
    {
        "kod": "bandlik",
        "nomi": "{tuman} kambağallikni qisqartiriş va bandlik bölimi",
        "izoh": "Bandlik, kasb-hunar, tadbirkorlik",
        "yordamlar": [
            "Mahalla xokim yordamçisiga daromad manbai va bandlikni ta'minlaş uçun yönaltiriş",
            "Doimiy iş bilan ta'minlaş uçun böş iş örinlariga yönaltiriş",
            "Kasb-hunarga öqitiş kurslariga jalb qiliş",
            "Haq tölanadigan jamoat işlariga jalb qiliş",
            "Oilaviy tadbirkorlikni yölga qöyiş uçun subsidiya ajratiş",
            "Özini özi band qilgan şaxs sifatida röyxatga oliş",
        ],
    },
    {
        "kod": "tibbiyot",
        "nomi": "{tuman} tibbiyot birlaşmasi",
        "izoh": "Tibbiy körik, davolaniş, dori-darmon",
        "yordamlar": [
            "Çuqurlaştirilgan tibbiy körikdan ötkaziş",
            "Statsionar davolanişga yöllanma beriş",
            "Imtiyozli dori-darmon bilan ta'minlaş",
            "Surunkali kasallikni dispanser hisobiga oliş",
            "Nogironlikni belgilaş uçun TIETMga (VTEK) yönaltiriş",
            "Uyda tibbiy patronaj xizmatini taşkil etiş",
        ],
    },
    {
        "kod": "xalq_talimi",
        "nomi": "{tuman} xalq ta'limi bölimi",
        "izoh": "Maktab, öquv qurollari",
        "yordamlar": [
            "Bolani umumta'lim maktabiga joylaştiriş",
            "Öquv qurollari va maktab formasi bilan ta'minlaş",
            "Maktabdan taşqari tögaraklarga jalb qiliş",
            "Uyda öqitişni taşkil etiş",
        ],
    },
    {
        "kod": "maktabgacha",
        "nomi": "{tuman} maktabgaça va maktab ta'limi bölimi",
        "izoh": "Boğça, maktabgaça ta'lim",
        "yordamlar": [
            "Bolani maktabgaça ta'lim muassasasiga navbatsiz joylaştiriş",
            "Maktabgaça ta'lim tölovidan ozod qiliş yoki imtiyoz beriş",
        ],
    },
    {
        "kod": "hokimlik",
        "nomi": "{tuman} hokimligi",
        "izoh": "Uy-joy, kommunal, moddiy yordam",
        "yordamlar": [
            "Uy-joy şaroitini yaxşilaş böyiça kömak körsatiş",
            "Uy-joyni ta'mirlaş uçun quriliş materiallari ajratiş",
            "Içimlik suvi, elektr yoki tabiiy gaz tarmoğiga ulaş",
            "Bir martalik moddiy yordam ajratiş",
            "Tomorqa yer uçastkasi ajratiş masalasini körib çiqiş",
        ],
    },
    {
        "kod": "mahalla",
        "nomi": "Fuqarolarning özini özi boşqariş organi (mahalla) raisi",
        "izoh": "Mahalla darajasidagi kömak",
        "yordamlar": [
            "Mahalla xokim yordamçisiga daromad manbai va bandlikni ta'minlaş uçun yönaltiriş",
            "Oilaning ijtimoiy-maişiy şaroitini örganiş",
            "Homiylar hisobidan yordam taşkil etiş",
            "Mahalla yettiligi muhokamasiga kiritiş",
        ],
    },
    {
        "kod": "pensiya",
        "nomi": "{tuman} pensiya jamğarmasi bölimi",
        "izoh": "Pensiya va nafaqa",
        "yordamlar": [
            "Pensiya tayinlaş uçun hujjatlarni rasmiylaştiriş",
            "Nogironlik böyiça nafaqa tayinlaş",
            "Boquvçisini yöqotganlik böyiça nafaqa tayinlaş",
            "Pensiya miqdorini qayta hisoblaş",
        ],
    },
    {
        "kod": "iib",
        "nomi": "{tuman} içki işlar bölimi",
        "izoh": "Hujjat, röyxat, profilaktika",
        "yordamlar": [
            "Biometrik pasport rasmiylaştirişda kömak beriş",
            "Doimiy yaşaş joyi böyiça röyxatga oliş",
            "Oilaviy nizolar böyiça profilaktik işlarni taşkil etiş",
        ],
    },
    {
        "kod": "davlat_xizmatlari",
        "nomi": "{tuman} davlat xizmatlari markazi",
        "izoh": "Hujjatlarni rasmiylaştiriş",
        "yordamlar": [
            "Zarur hujjatlarni navbatsiz rasmiylaştiriş",
            "Yöqolgan hujjatlarni tiklaş",
            "Ijtimoiy reestrga kiritiş uçun ariza qabul qiliş",
        ],
    },
    {
        "kod": "kadastr",
        "nomi": "{tuman} kadastr bölimi",
        "izoh": "Mulk hujjatlari",
        "yordamlar": [
            "Uy-joyni kadastr hisobiga oliş",
            "Mulk huquqini rasmiylaştirişda kömak beriş",
        ],
    },
    {
        "kod": "xotin_qizlar",
        "nomi": "{tuman} xotin-qizlar qömitasi",
        "izoh": "Ayollar bilan işlaş",
        "yordamlar": [
            "\"Ayollar daftari\" röyxatiga kiritiş",
            "Kasb-hunar örgatiş kurslariga jalb qiliş",
            "Oilada nizoli vaziyatni bartaraf etişda kömak beriş",
        ],
    },
    {
        "kod": "yoshlar",
        "nomi": "{tuman} yoşlar işlari agentligi bölimi",
        "izoh": "Yoşlar bilan işlaş",
        "yordamlar": [
            "\"Yoshlar daftari\" röyxatiga kiritiş",
            "Yoşlarni iş bilan ta'minlaş dasturiga jalb qiliş",
            "Tadbirkorlik loyihasi uçun imtiyozli kredit rasmiylaştiriş",
        ],
    },
    {
        "kod": "protez",
        "nomi": "Andijon viloyat protez-ortopediya markazi",
        "izoh": "Reabilitatsiya vositalari",
        "yordamlar": [
            "Nogironlik aravaçasi bilan ta'minlaş",
            "Protez-ortopediya buyumlari bilan ta'minlaş",
            "Eşitiş yoki köriş apparati bilan ta'minlaş",
            "Reabilitatsiya kursiga yöllanma beriş",
        ],
    },
]


# Ba'zi yozuvlar "{tuman}" placeholderi bilan ("{tuman} hokimligi" kabi) —
# bu XodimProfil.tuman qiymati bilan almaştiriladi (masalan "Andijon tuman"),
# şu orqali boshqa tumandagi xodimga öz tumanidagi idora nomi taklif
# qilinadi. Placeholder bölmagan yozuvlar (mahalla, viloyat darajasidagi
# protez-ortopediya markazi) özgarişsiz qoladi.
def _nomi_toldirilgan(tashkilot, tuman):
    return tashkilot["nomi"].replace("{tuman}", tuman or "Andijon tuman")


def tashkilot_nomlari(tuman=""):
    """(nomi, izoh) juftliklari — <datalist> uçun. `tuman` — sörov
    yuborayotgan xodimning XodimProfil.tuman qiymati."""
    return [(_nomi_toldirilgan(t, tuman), t["izoh"]) for t in TASHKILOTLAR]


def yordamlar_xaritasi(tuman=""):
    """{tashkilot nomi: [yordam turlari]} — tanlangan taşkilotga qarab
    yordam röyxatini filtrlaş uçun (JSON sifatida sahifaga beriladi)."""
    return {_nomi_toldirilgan(t, tuman): t["yordamlar"] for t in TASHKILOTLAR}


def barcha_yordamlar():
    """Takrorlarsiz umumiy röyxat — tashkilot hali tanlanmagan bölsa
    yoki erkin matn yozilgan bölsa körsatiladi."""
    korilgan, natija = set(), []
    for tashkilot in TASHKILOTLAR:
        for yordam in tashkilot["yordamlar"]:
            if yordam not in korilgan:
                korilgan.add(yordam)
                natija.append(yordam)
    return natija
