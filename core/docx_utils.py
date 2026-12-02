# -*- coding: utf-8 -*-
"""Word (.docx) şablonlari bilan işlaşning umumiy quroli.

Ikkala tizim ham şu moduldan foydalanadi:
  * core  — Shablons/Ariza/*.docx ("Boş ijtimoiy" arizalari)
  * xat   — Shablons/reeystr/*.docx ("Reestr tizimi" xatlari)

Asosiy muammo: Word bitta jumlani bir neça <w:r> (run) ga bölib taşlaydi
(imlo tekşiruvi, til belgisi va h.k. sababli), şuning uçun oddiy
`paragraph.text.replace(...)` işlamaydi — matn run çegaralaridan ötib
almaştirilişi kerak. Şu mantiq uyjoy.py dasturidan olingan va bu yerda
bitta joyda saqlanadi.
"""
import copy
import re
import unicodedata
from urllib.parse import quote

from docx.oxml.ns import qn


class ShablonTopilmadi(Exception):
    """Kerakli .docx shablon fayli topilmadi yoki belgilanmagan.

    Ikkala tizim ham (core/docx_export.py, core/xizmat_export.py,
    reestr/docx_templates.py) şu istisnoni kötaradi — view'lar buni
    uşlab, foydalanuvçiga 500-xatolik örniga tuşunarli xabar körsatadi.
    """


# ------------------------------------------------------------
# MATN ALMAŞTIRIŞ (run çegaralaridan ötib)
# ------------------------------------------------------------
def _replace_once(paragraph, old, new, start=0):
    """`old`ning `start`dan boşlab birinçi uçraşini `new`ga almaştiradi.

    Qaytadan almaştirilgan matn içidan qidirmaslik uçun (masalan
    new="S.MutalibovA" bölsa-yu old="S.Mutalibov" bölsa, new özi old'ni
    içiga oladi va har safar qayta topilib çeksiz ösib ketişi mumkin edi)
    keyingi qidiruv şu almaştirilgan matndan KEYINGI joydan boşlanadi.
    Yana uçraşi topilsa uning boşlaniş indeksini, topilmasa None qaytaradi.
    """
    runs = paragraph.runs
    full_text = "".join(r.text for r in runs)
    idx = full_text.find(old, start)
    if idx == -1:
        return None
    end = idx + len(old)
    pos = 0
    start_run = start_off = None
    end_run = end_off = None
    for i, r in enumerate(runs):
        rlen = len(r.text)
        if start_run is None and pos <= idx < pos + rlen:
            start_run, start_off = i, idx - pos
        if pos < end <= pos + rlen:
            end_run, end_off = i, end - pos
            break
        pos += rlen
    if start_run is None or end_run is None:
        return None
    before = runs[start_run].text[:start_off]
    after = runs[end_run].text[end_off:]
    if start_run == end_run:
        runs[start_run].text = before + new + after
    else:
        runs[start_run].text = before + new
        runs[end_run].text = after
        for i in range(start_run + 1, end_run):
            runs[i].text = ""
    return idx + len(new)


def replace_in_paragraph(paragraph, replacements):
    for old, new in replacements.items():
        if not old:
            continue
        pos = 0
        while True:
            pos = _replace_once(paragraph, old, new, pos)
            if pos is None:
                break


def iter_all_paragraphs(doc):
    """Hujjatdagi BARÇA abzatslar: asosiy matn, jadvallar (içma-iç ham),
    kolontitullar. Şablonning qaysi qismida placeholder turganidan qat'i
    nazar topilişi uçun."""

    def from_table(table):
        for row in table.rows:
            for cell in row.cells:
                yield from cell.paragraphs
                for nested in cell.tables:
                    yield from from_table(nested)

    yield from doc.paragraphs
    for table in doc.tables:
        yield from from_table(table)
    for section in doc.sections:
        for part in (section.header, section.footer):
            yield from part.paragraphs
            for table in part.tables:
                yield from from_table(table)


def replace_in_doc(doc, replacements):
    for paragraph in iter_all_paragraphs(doc):
        replace_in_paragraph(paragraph, replacements)


# ------------------------------------------------------------
# ABZATS DARAJASIDAGI AMALLAR
# ------------------------------------------------------------
def find_paragraph(doc, marker):
    """Matnida `marker` bölgan birinçi abzatsni qaytaradi (topilmasa None)."""
    for p in iter_all_paragraphs(doc):
        if marker in p.text:
            return p
    return None


def delete_paragraph(paragraph):
    element = paragraph._p
    parent = element.getparent()
    if parent is not None:
        parent.remove(element)


def _blank_clone(paragraph):
    """Abzatsning run'larsiz nusxasi — abzats formatlari (tekislaş, çekiniş,
    intervallar) saqlanadi, içidagi matn esa tozalanadi."""
    clone = copy.deepcopy(paragraph._p)
    for r in clone.findall(qn("w:r")):
        clone.remove(r)
    # Word'ning imlo/grammatika belgilari nusxada ortiqça böş joy hosil
    # qilmasligi uçun olib taşlanadi.
    for tag in ("w:proofErr", "w:bookmarkStart", "w:bookmarkEnd"):
        for el in clone.findall(qn(tag)):
            clone.remove(el)
    return clone


def _source_rpr(paragraph):
    """Abzatsdagi birinçi run'ning formatlaş bloki (<w:rPr>) — yangi
    run'lar aynan şu shrift/ölcham/rangni meros qilib oladi."""
    runs = paragraph._p.findall(qn("w:r"))
    return runs[0].find(qn("w:rPr")) if runs else None


def _make_run(p_elem, rpr_src, text, bold=None, italic=None):
    """Yangi <w:r> elementi yasaydi (hujjatga qöşmaydi).

    Format `rpr_src` dan meros olinadi; bold/italic faqat None BÖLMAGANDA
    ustidan yoziladi, ya'ni şablonning shrifti/ölchami/rangi saqlanadi.
    """
    r_elem = p_elem.makeelement(qn("w:r"), {})
    if rpr_src is not None:
        rpr = copy.deepcopy(rpr_src)
    else:
        rpr = r_elem.makeelement(qn("w:rPr"), {})
    if bold is not None:
        for tag in ("w:b", "w:bCs"):
            for el in rpr.findall(qn(tag)):
                rpr.remove(el)
        if bold:
            for tag in ("w:b", "w:bCs"):
                rpr.append(rpr.makeelement(qn(tag), {}))
    if italic is not None:
        for tag in ("w:i", "w:iCs"):
            for el in rpr.findall(qn(tag)):
                rpr.remove(el)
        if italic:
            for tag in ("w:i", "w:iCs"):
                rpr.append(rpr.makeelement(qn(tag), {}))
    if len(rpr):
        r_elem.append(rpr)
    t_elem = r_elem.makeelement(qn("w:t"), {})
    t_elem.set(qn("xml:space"), "preserve")
    t_elem.text = text
    r_elem.append(t_elem)
    return r_elem


def _normalize_segments(item):
    """Bandni segmentlar röyxatiga keltiradi.

    Qabul qilinadigan körinişlar:
      "oddiy matn"
      [("matn", {}), ("qalin", {"bold": True})]
    """
    if isinstance(item, str):
        return [(item, {})]
    segments = []
    for seg in item:
        text, kwargs = seg if isinstance(seg, tuple) else (seg, {})
        segments.append((text, kwargs or {}))
    return segments


def expand_paragraph(paragraph, items):
    """Marker abzatsini har bir band uçun ALOHIDA abzats bilan almaştiradi.

    `items` — matnlar yoki segment röyxatlari. Har bir yangi abzats marker
    abzatsining formatini (şrift, ölçam, tekislaş, qizil çiziq) meros
    qiladi, şuning uçun şablonni Wordda qanday bezasangiz, natija ham
    şunday çiqadi. Bandlar böş bölsa, marker abzatsining özi ham
    öçiriladi.
    """
    rpr_src = _source_rpr(paragraph)
    anchor = paragraph._p
    for item in items:
        p_elem = _blank_clone(paragraph)
        for text, kwargs in _normalize_segments(item):
            p_elem.append(_make_run(p_elem, rpr_src, text,
                                    bold=kwargs.get("bold"), italic=kwargs.get("italic")))
        anchor.addnext(p_elem)
        anchor = p_elem
    delete_paragraph(paragraph)


def set_paragraph_segments(paragraph, segments):
    """Abzats içidagi barça run'larni yangi segmentlar bilan almaştiradi
    (abzats formati özgarmaydi)."""
    rpr_src = _source_rpr(paragraph)
    p_elem = paragraph._p
    for r in p_elem.findall(qn("w:r")):
        p_elem.remove(r)
    for text, kwargs in _normalize_segments(segments):
        p_elem.append(_make_run(p_elem, rpr_src, text,
                                bold=kwargs.get("bold"), italic=kwargs.get("italic")))


def _consolidate(paragraph, needle, start=0):
    """`needle` bir neça run'ga bölinib ketgan bölsa, uni BITTA run içiga
    yiğadi va (run indeksi, run içidagi siljiş) juftligini qaytaradi."""
    runs = paragraph.runs
    full_text = "".join(r.text for r in runs)
    idx = full_text.find(needle, start)
    if idx == -1:
        return None
    end = idx + len(needle)
    pos = 0
    start_run = start_off = None
    end_run = end_off = None
    for i, r in enumerate(runs):
        rlen = len(r.text)
        if start_run is None and pos <= idx < pos + rlen:
            start_run, start_off = i, idx - pos
        if pos < end <= pos + rlen:
            end_run, end_off = i, end - pos
            break
        pos += rlen
    if start_run is None or end_run is None:
        return None
    before = runs[start_run].text[:start_off]
    after = runs[end_run].text[end_off:]
    if start_run == end_run:
        runs[start_run].text = before + needle + after
    else:
        runs[start_run].text = before + needle
        runs[end_run].text = after
        for i in range(start_run + 1, end_run):
            runs[i].text = ""
    return start_run, len(before)


def replace_with_segments(paragraph, placeholder, segments):
    """`placeholder` matnini FORMATLANGAN segmentlar bilan almaştiradi.

    expand_paragraph() butun abzatsni almaştirsa, bu funksiya abzats içidagi
    bitta sözni almaştiradi va atrofidagi qölda yozilgan matnni tegmay
    qoldiradi. Şu sababli şablonda jumlani ("Sizning oilangiz foydalanuvida
    bölgan {avto_royxati} mavjudligi sababli.") Wordda erkin tahrirlaş
    mumkin, lekin röyxat içidagi avtomobil rusumi/raqami baribir qalin
    çiqadi. Almaştirilgan bölsa True qaytaradi.
    """
    topilgan = _consolidate(paragraph, placeholder)
    if topilgan is None:
        return False
    run_idx, off = topilgan
    run = paragraph.runs[run_idx]
    matn = run.text
    before = matn[:off]
    after = matn[off + len(placeholder):]

    r_elem = run._r
    rpr_src = r_elem.find(qn("w:rPr"))
    p_elem = paragraph._p
    run.text = before

    anchor = r_elem
    for text, kwargs in _normalize_segments(segments):
        yangi = _make_run(p_elem, rpr_src, text,
                          bold=kwargs.get("bold"), italic=kwargs.get("italic"))
        anchor.addnext(yangi)
        anchor = yangi
    if after:
        anchor.addnext(_make_run(p_elem, rpr_src, after))
    return True


# ------------------------------------------------------------
# YUKLAB OLIŞ FAYL NOMI (Content-Disposition)
# ------------------------------------------------------------
_TAQIQLANGAN_BELGILAR = re.compile(r'[\/:*?"<>|]+')


def _ascii_zaxira_nomi(nomi):
    """Eski brauzerlar uçun ASCII zaxira nomi: diakritik belgili lotin
    harflari (unicodedata orqali) oddiy harfga tuşiriladi, qolgan ASCII
    bölmagan belgilar (kirilça va h.k.) olib taşlanadi.

    Natijada harf/raqam umuman qolmasa (masalan butunlay kirilça nom —
    faqat ".docx" kabi kengaytma qoladi), böş qatorga tenglaştiriladi —
    çaqiruvçi şu holatda umumiy zaxira nomiga (masalan "hujjat.docx")
    ötişi uçun."""
    normallashgan = unicodedata.normalize("NFKD", nomi)
    faqat_ascii = normallashgan.encode("ascii", "ignore").decode("ascii")
    faqat_ascii = re.sub(r"[^A-Za-z0-9._-]+", "_", faqat_ascii).strip("_")
    # Kengaytmani (masalan ".docx") olib taşlab tekşiramiz — aks holda
    # kengaytmaning öz harflari "mazmun bor" deb notöğri hisoblanardi.
    tanasi = re.sub(r"\.[A-Za-z0-9]+$", "", faqat_ascii)
    if not re.search(r"[A-Za-z0-9]", tanasi):
        return ""
    return faqat_ascii


def xavfsiz_fayl_nomi(nomi, sukut="hujjat"):
    r"""Fayl nomidan Windows/brauzer taqiqlagan belgilarni (\ / : * ? " < > |)
    olib taşlaydi va böş joylarni "_" ga almashtiradi. Özbekcha maxsus
    harflar (ö, ğ, ʻ, ʼ) SAQLANIB QOLADI — ular Windows uçun taqiqlanmagan,
    faqat Content-Disposition sarlavhasida alohida kodlanishi kerak (qarang:
    content_disposition_header)."""
    tozalangan = _TAQIQLANGAN_BELGILAR.sub("", nomi)
    tozalangan = re.sub(r"\s+", "_", tozalangan).strip("_")
    return tozalangan or sukut


def content_disposition_header(fayl_nomi):
    """`Content-Disposition: attachment; filename=...` qiymatini RFC 6266 ga
    mos tarzda quradi.

    Fuqaro ismida özbekça maxsus belgi (masalan "Gözaloy" dagi ʻ/' harfi
    kod nuqtasiga qarab, yoki mobil klaviaturada avtomatik almaştirilgan
    qayrilgan tirnoq ’) bölsa, oddiy `filename="..."` HTTP sarlavhasi
    Latin-1'ga siğmaydi — Django buni yuborişda xato beradi yoki server
    proksisi buzilgan sarlavhani butunlay taşlab yuboradi, natijada brauzer
    umuman nom topolmay "download.docx" deb ataydi (aynan şu xato kuzatilgan).

    Yeçim ikkala qiymatni ham beradi:
      filename="..."   — faqat ASCII zaxira (eski brauzerlar uçun)
      filename*=UTF-8'' — töliq, asl nom (RFC 5987 foiz-kodlaş bilan;
                          bu qism har doim ASCII-xavfsiz, çunki quote()
                          barça ASCII bölmagan baytlarni %XX körinişiga
                          ögiradi)
    Zamonaviy brauzerlarning barçasi filename*= ni afzal köradi.
    """
    ascii_nom = _ascii_zaxira_nomi(fayl_nomi) or "hujjat.docx"
    utf8_nom = quote(fayl_nomi, safe="")
    return f'attachment; filename="{ascii_nom}"; filename*=UTF-8\'\'{utf8_nom}'
