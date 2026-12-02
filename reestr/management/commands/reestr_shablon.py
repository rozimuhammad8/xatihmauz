# -*- coding: utf-8 -*-
"""Shablons/reeystr/ papkasidagi .docx şablonlarni yasab beradi.

    python manage.py reestr_shablon            # yöqlarini yasaydi
    python manage.py reestr_shablon --force    # borini ham qayta yozadi
    python manage.py reestr_shablon rad        # faqat bittasini

DIQQAT: --force qölda kiritilgan tahrirlarni yöqotadi. Sukut böyiça
mavjud fayllarga tegilmaydi.
"""
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from reestr.shablon_qurish import SHABLONLAR, shablon_yasash


class Command(BaseCommand):
    help = "Reestr tizimi uçun boşlanğiç .docx şablonlarni yasaydi"

    def add_arguments(self, parser):
        parser.add_argument(
            "shablonlar", nargs="*",
            help=f"Qaysi şablon(lar): {', '.join(SHABLONLAR)}. Böş qoldirilsa — hammasi.",
        )
        parser.add_argument(
            "--force", action="store_true",
            help="Mavjud fayllarni ham qayta yoziş (qölda kiritilgan tahrirlar yöqoladi!)",
        )

    def handle(self, *args, **options):
        papka = settings.REESTR_SHABLONLAR_DIR
        papka.mkdir(parents=True, exist_ok=True)

        tanlangan = options["shablonlar"] or list(SHABLONLAR)
        notogri = [k for k in tanlangan if k not in SHABLONLAR]
        if notogri:
            raise CommandError(
                f"Noma'lum şablon: {', '.join(notogri)}. "
                f"Mavjudlari: {', '.join(SHABLONLAR)}"
            )

        for kod in tanlangan:
            fayl_nomi = SHABLONLAR[kod][0]
            yol = papka / fayl_nomi
            if yol.exists() and not options["force"]:
                self.stdout.write(f"  ötkazib yuborildi (mavjud): {fayl_nomi}")
                continue
            shablon_yasash(kod, yol)
            self.stdout.write(self.style.SUCCESS(f"  yasaldi: {fayl_nomi}"))

        self.stdout.write(f"\nPapka: {papka}")
        self.stdout.write("Şablonlarni Wordda oçib erkin tahrirlaşingiz mumkin.")
