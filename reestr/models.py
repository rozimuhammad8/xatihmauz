from django.conf import settings
from django.db import models

from core.text_utils import ijrochi_qisqa_ism

TEMPLATE_CHOICES = [
    ("rad", "Rad etiş"),
    ("toxtatilgan", "Tölov töxtatilgan"),
    ("tasdiqlandi", "Tasdiqlaş"),
    ("tayinlandi", "Tayinlaş"),
    ("muddat", "Muddat söraş"),
    ("martalikYordam", "Bir martalik moddiy yordam"),
    ("arizaKiritilgan", "Ariza kiritilgan"),
    ("arizaKiritilmagan", "Ariza kiritilmagan"),
]

# arizaMaqsadi/arizaVaqti/arizaID bu şablonlarda işlatilmaydi (docx_generator.py
# bilan mos): "muddat" — murojaatga hali javob tayyor emas; "arizaKiritilmagan" —
# ariza umuman kiritilmagan, şuning uçun uning maqsadi/sanasi/ID'si yöq.
TEMPLATES_WITHOUT_ARIZA_INFO = ("muddat", "martalikYordam", "arizaKiritilmagan")


class Xat(models.Model):
    template = models.CharField(max_length=32, choices=TEMPLATE_CHOICES)

    # Asosiy ma'lumotlar (barça şablonlarda umumiy)
    # Xatni tayyorlagan xodimning tumani — saqlaşda XodimProfil.tuman'dan
    # avtomatik töldiriladi (qarang: views._apply_payload). Ariza (core)
    # tizimidagi Ariza.tuman bilan bir xil yondaşuv: xodim qölda kiritmaydi,
    # forma ham bunday maydonni körsatmaydi.
    tuman = models.CharField("Tuman", max_length=100, blank=True, default="")
    fio = models.CharField("F.I.O", max_length=255)
    mfy_nomi = models.CharField("MFY nomi", max_length=255)
    street = models.CharField("Köça nomi", max_length=255)
    murojaatfrom = models.CharField("Qayerdan murojaat", max_length=500)
    murojaat_raqami = models.CharField("Murojaat raqami", max_length=100)
    murojaat_vaqti = models.DateField("Murojaat sanasi")

    # rad / tasdiqlandi / tayinlandi / arizaKiritilgan uçun
    ariza_maqsadi = models.CharField("Ariza maqsadi", max_length=255, blank=True, default="")
    ariza_vaqti = models.DateField("Ariza sanasi", null=True, blank=True)
    ariza_id = models.CharField("Ariza raqami (ID)", max_length=100, blank=True, default="")
    is_qayta = models.BooleanField("Qayta örganildimi", default=False)

    # rad
    rad_sabablari = models.JSONField("Rad sabablari", default=dict, blank=True)

    # tasdiqlandi
    tasdiq_sanasi = models.CharField("Tasdiqlaş sanasi", max_length=100, blank=True, default="")
    tolov_sanasi = models.CharField("Tölov sanasi", max_length=100, blank=True, default="")
    tolov_sum = models.CharField("Tölov summasi", max_length=100, blank=True, default="")
    karta_raqami = models.CharField("Karta raqami", max_length=100, blank=True, default="")

    # tayinlandi
    tayinlash_qoshimcha = models.CharField("Qöşimça ma'lumot", max_length=1000, blank=True, default="")

    # muddat
    qoshimcha_malumot = models.CharField("Qöşimça ma'lumot", max_length=1000, blank=True, default="")

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="xatlar"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Xat"
        verbose_name_plural = "Xatlar"
        indexes = [
            # Daşboard: "öz xatlarim, eng yangisi birinçi" + shablon turi va
            # murojaat sanasi böyiça filtr.
            models.Index(fields=["created_by", "-created_at"], name="xat_muallif_sana_idx"),
            models.Index(fields=["template"], name="xat_shablon_idx"),
            models.Index(fields=["murojaat_vaqti"], name="xat_murojaat_sana_idx"),
        ]

    def __str__(self):
        return f"{self.fio} - {self.get_template_display()}"

    def to_letter_dict(self):
        """docx_generator.py va letter_text.py kutayotgan aynan öşa kalitlar bilan
        (Flask ilovasidagi `letter` dict şakli bilan bir xil) luğat qaytaradi —
        şu orqali eski tizim bilan bir xil hujjat yaratiladi."""
        profil = getattr(self.created_by, "profil", None)
        tashkilot = profil.tashkilot if profil else None
        return {
            "id": self.id,
            "template": self.template,
            "tuman": self.tuman,
            "fio": self.fio,
            "mfyNomi": self.mfy_nomi,
            "street": self.street,
            "murojaatfrom": self.murojaatfrom,
            "murojaatRaqami": self.murojaat_raqami,
            "murojaatVaqti": self.murojaat_vaqti.isoformat() if self.murojaat_vaqti else "",
            "arizaMaqsadi": self.ariza_maqsadi,
            "arizaVaqti": self.ariza_vaqti.isoformat() if self.ariza_vaqti else "",
            "arizaID": self.ariza_id,
            "isQayta": self.is_qayta,
            "radSabablari": self.rad_sabablari or {},
            "tasdiqMalumotlari": {
                "is": self.template == "tasdiqlandi",
                "tasdiqSanasi": self.tasdiq_sanasi,
                "tolovSanasi": self.tolov_sanasi,
                "tolovSum": self.tolov_sum,
                "kartaRaqami": self.karta_raqami,
            },
            "tayinlashQoshimcha": self.tayinlash_qoshimcha,
            "qoshimchaMalumot": self.qoshimcha_malumot,
            "tashkilotNomi": tashkilot.nomi if tashkilot else "Taşkilot",
            "tashkilotRahbar": tashkilot.rahbar if tashkilot else "",
            "ijrochi": ijrochi_qisqa_ism(self.created_by),
        }
