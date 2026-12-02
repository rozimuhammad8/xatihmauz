# -*- coding: utf-8 -*-
"""Bazadagi mavjud yozuvlarni yangi özbek alifbosiga (Ö, Ğ, Ş, Ç) ötkazadi.

    python manage.py yangi_alifbo_baza            # faqat nima özgarişini körsatadi
    python manage.py yangi_alifbo_baza --apply    # özgartirib saqlaydi

Eski yozuvlardagi o', g', sh, ch qo'llangan matnlar (F.I.O, MFY, köça,
taşkilot nomi, ariza maqsadi, rad sabablari matni va h.k.) yangilanadi.
Tanlov (choice) maydonlari va kod/raqam maydonlariga tegilmaydi.

Buyruqni işga tuşirişdan OLDIN baza nusxasini saqlab qöying
(db.sqlite3 faylidan nusxa). Qayta işga tuşiriş xavfsiz — özgargan
yozuvlar ikkinçi marta özgarmaydi.
"""
from django.apps import apps
from django.core.management.base import BaseCommand
from django.db import models, transaction

from core.text_utils import yangi_alifboga

# Matn emas, kod/raqam bölgan maydonlar — alifbo almaştirilmaydi.
KOD_MAYDONLARI = {
    "kategoriya", "holat", "rol", "template", "turi",
    "murojaat_raqami", "ariza_raqami", "ariza_id", "kollegal_qaror",
    "ajratilgan_summa", "karta_raqami", "tolov_sum", "rad_sabab_kodlari",
    "tasdiq_sanasi", "tolov_sanasi", "ish_vaqti", "buzilish_sanasi",
    "yigilish_sanasi",
}


def _json_yangilash(qiymat):
    if isinstance(qiymat, str):
        return yangi_alifboga(qiymat)
    if isinstance(qiymat, list):
        return [_json_yangilash(x) for x in qiymat]
    if isinstance(qiymat, dict):
        return {k: _json_yangilash(v) for k, v in qiymat.items()}
    return qiymat


class Command(BaseCommand):
    help = "Bazadagi mavjud matnlarni yangi özbek alifbosiga ötkazadi (sukut böyiça faqat körsatadi)"

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true",
                            help="Özgarişlarni bazaga yoziş (usiz faqat hisobot)")

    def handle(self, *args, **options):
        yozish = options["apply"]
        jami_yozuv = 0
        jami_maydon = 0
        with transaction.atomic():
            for ilova in ("core", "reestr"):
                for model in apps.get_app_config(ilova).get_models():
                    maydonlar = [
                        f for f in model._meta.get_fields()
                        if getattr(f, "concrete", False)
                        and isinstance(f, (models.CharField, models.TextField, models.JSONField))
                        and not f.choices and f.name not in KOD_MAYDONLARI
                    ]
                    if not maydonlar:
                        continue
                    ozgargan_yozuv = 0
                    for obj in model.objects.all():
                        ozgarganlar = []
                        for f in maydonlar:
                            eski = getattr(obj, f.name)
                            if isinstance(f, models.JSONField):
                                yangi = _json_yangilash(eski)
                            else:
                                yangi = yangi_alifboga(eski) if eski else eski
                            if yangi != eski:
                                setattr(obj, f.name, yangi)
                                ozgarganlar.append(f.name)
                        if ozgarganlar:
                            ozgargan_yozuv += 1
                            jami_maydon += len(ozgarganlar)
                            if yozish:
                                obj.save(update_fields=ozgarganlar)
                    jami_yozuv += ozgargan_yozuv
                    self.stdout.write(f"  {model.__name__}: {ozgargan_yozuv} ta yozuv özgaradi")
            if not yozish:
                transaction.set_rollback(True)

        if yozish:
            self.stdout.write(self.style.SUCCESS(
                f"\nTayyor: {jami_yozuv} ta yozuvdagi {jami_maydon} ta maydon yangilandi."))
        else:
            self.stdout.write(
                f"\nJami: {jami_yozuv} ta yozuv ({jami_maydon} maydon) özgaradi. "
                "Yoziş uçun: python manage.py yangi_alifbo_baza --apply")
