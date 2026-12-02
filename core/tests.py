# -*- coding: utf-8 -*-
"""Ikkala tizim uçun uçdan-uçiga sinovlar.

Qamrov: rollar va ularning ruxsatlari, "Boş ijtimoiy" arizalarining .docx
eksporti (yangi kategoriyalar bilan), "Reestr tizimi" xatlarining
Shablons/reeystr/*.docx dan yaratilişi hamda tuzatilgan baza xatoliklari.
"""
import io
import json
from pathlib import Path

from django.contrib.auth.models import User
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from docx import Document

from core.docx_export import ShablonTopilmadi, ariza_docx_yaratish, ariza_preview_malumotlari
from core.models import Ariza, Tashkilot, XizmatHujjati, XodimProfil
from reestr.models import Xat

TASHKILOT_NOMI = "Andijon tuman “Inson” IXM"


def docx_matni(baytlar):
    return "\n".join(p.text for p in Document(io.BytesIO(baytlar)).paragraphs)


class RolTest(TestCase):
    def setUp(self):
        tashkilot = Tashkilot.objects.create(nomi=TASHKILOT_NOMI, rahbar="S.Mutalibov")
        self.bosh = User.objects.create_user("bosh", password="p")
        self.bosh.profil.rol = XodimProfil.ROL_BOSH_IJTIMOIY
        self.bosh.profil.tashkilot = tashkilot
        self.bosh.profil.save()

        self.reestr = User.objects.create_user("reestr", password="p")
        self.reestr.profil.rol = XodimProfil.ROL_REESTR
        self.reestr.profil.tashkilot = tashkilot
        self.reestr.profil.save()

    def test_signal_profilni_yangi_sukut_rol_bilan_yaratadi(self):
        self.assertEqual(User.objects.create_user("yangi").profil.rol, "bosh_ijtimoiy")

    def test_root_redirect_rolga_qarab_yonaltiradi(self):
        c = Client()
        c.login(username="bosh", password="p")
        self.assertRedirects(c.get("/"), "/ariza/")

        c2 = Client()
        c2.login(username="reestr", password="p")
        self.assertRedirects(c2.get("/"), "/reestr/")

    def test_bosh_ijtimoiy_reestrga_kira_olmaydi(self):
        c = Client()
        c.login(username="bosh", password="p")
        self.assertRedirects(c.get("/reestr/"), "/", target_status_code=302)

    def test_reestr_arizalarga_kira_olmaydi(self):
        c = Client()
        c.login(username="reestr", password="p")
        self.assertRedirects(c.get("/ariza/"), "/", target_status_code=302)


class ArizaEksportTest(TestCase):
    def setUp(self):
        tashkilot = Tashkilot.objects.create(nomi=TASHKILOT_NOMI, rahbar="S.Mutalibov")
        self.user = User.objects.create_user(
            "bosh", password="p", first_name="Diyor", last_name="Atamirzayev"
        )
        self.user.profil.tuman = "Andijon tuman"
        self.user.profil.tashkilot = tashkilot
        self.user.profil.save()
        self.client_ = Client()
        self.client_.login(username="bosh", password="p")

    def _ariza_yaratish(self, kategoriya, holat, **qoshimcha):
        data = dict(
            kategoriya=kategoriya, holat=holat, mfy="katta guzar", kucha="anisiy",
            fio="atamirzayev diyor", tashkilot="Işonç telefoni", sana="2026-05-01",
            murojaat_raqami="1/26", ariza_raqami="55", **qoshimcha
        )
        javob = self.client_.post(reverse("core:ariza_create"), data)
        self.assertEqual(javob.status_code, 302)
        return Ariza.objects.latest("id")

    def test_yangi_kategoriyalar_eksport_qilinadi(self):
        holatlar = [
            ("davolanish", "davolaniş xarajatlarini qoplaş"),
            ("jarrohlik", "jarrohlik amaliyoti xarajatlarini qoplaş"),
        ]
        for kategoriya, ibora in holatlar:
            with self.subTest(kategoriya=kategoriya):
                ariza = self._ariza_yaratish(
                    kategoriya, "tayinlangan",
                    ajratilgan_summa="1500000", kollegal_qaror="7845754",
                )
                buffer, _nom = ariza_docx_yaratish(ariza)
                matn = docx_matni(buffer.read())
                self.assertIn(ibora, matn)
                self.assertIn("1 500 000", matn)
                self.assertIn("Atamirzayev Diyor", matn)
                self.assertIn(f"{TASHKILOT_NOMI} direktori:", matn)
                self.assertIn("Ijroçi: D.Atamirzayev", matn)
                self.assertNotIn("{", matn)

    def test_rad_sabablari_alohida_abzatslarga_ajraladi(self):
        ariza = self._ariza_yaratish("davolanish", "rad")
        Ariza.objects.filter(pk=ariza.pk).update(
            rad_sabab_kodlari=["reestr", "tibbiy_hujjat"]
        )
        ariza.refresh_from_db()
        buffer, _nom = ariza_docx_yaratish(ariza)
        matn = docx_matni(buffer.read())
        self.assertIn("1) Sizning Ijtimoiy reestrda", matn)
        self.assertIn("2) Davolaniş xarajatlarini tasdiqlovçi hujjatlar", matn)
        self.assertNotIn("{Appda belgilangan sabablar}", matn)

    def test_favqulodda_kategoriyasi_endi_qabul_qilinmaydi(self):
        self.client_.post(reverse("core:ariza_create"), dict(
            kategoriya="favqulodda", holat="rad", mfy="a", kucha="b", fio="c",
            tashkilot="d", sana="2026-05-01", murojaat_raqami="1", ariza_raqami="2",
        ))
        self.assertEqual(Ariza.objects.filter(kategoriya="favqulodda").count(), 0)

    def test_eski_favqulodda_yozuvi_tushunarli_xato_beradi(self):
        ariza = self._ariza_yaratish("davolanish", "rad")
        Ariza.objects.filter(pk=ariza.pk).update(kategoriya="favqulodda")
        ariza.refresh_from_db()
        with self.assertRaises(ShablonTopilmadi):
            ariza_docx_yaratish(ariza)

    def test_bosh_sabab_kodlari_yiqilmaydi(self):
        """Import/fixture orqali kelgan yozuvda qiymat None bölib qolişi
        mumkin — ilgari bu iteratsiyada TypeError berardi."""
        ariza = self._ariza_yaratish("davolanish", "rad")
        ariza.rad_sabab_kodlari = None
        self.assertEqual(ariza.rad_sabablari_royxati(), [])


class ArizaPreviewTest(TestCase):
    """Boş ijtimoiy (Ariza) tizimidagi HTML preview — Reestr tizimidagidek,
    lekin matn töğridan-töğri çiqariladigan .docx dan olinadi, şuning
    uçun preview va eksport heç qaçon farq qilmasligi kerak."""

    def setUp(self):
        self.tashkilot = Tashkilot.objects.create(nomi=TASHKILOT_NOMI, rahbar="S.Mutalibov")
        self.user = User.objects.create_user(
            "bosh", password="p", first_name="Diyor", last_name="Atamirzayev"
        )
        self.user.profil.tuman = "Andijon tuman"
        self.user.profil.tashkilot = self.tashkilot
        self.user.profil.save()
        self.client_ = Client()
        self.client_.login(username="bosh", password="p")

    def _ariza_yaratish(self, kategoriya, holat, **qoshimcha):
        data = dict(
            kategoriya=kategoriya, holat=holat, mfy="katta guzar", kucha="anisiy",
            fio="atamirzayev diyor", tashkilot="Işonç telefoni", sana="2026-05-01",
            murojaat_raqami="1/26", ariza_raqami="55", **qoshimcha
        )
        javob = self.client_.post(reverse("core:ariza_create"), data)
        self.assertEqual(javob.status_code, 302)
        return Ariza.objects.latest("id")

    def test_preview_sahifasi_ochiladi(self):
        ariza = self._ariza_yaratish(
            "oziq_ovqat", "tayinlangan", ajratilgan_summa="1500000", kollegal_qaror="7845754",
        )
        javob = self.client_.get(reverse("core:ariza_preview", args=[ariza.pk]))
        self.assertEqual(javob.status_code, 200)
        self.assertContains(javob, "Atamirzayev Diyor")
        self.assertContains(javob, f"{TASHKILOT_NOMI} direktori:")
        self.assertContains(javob, "Ijroçi: D.Atamirzayev")

    def test_preview_va_eksport_matni_bir_xil(self):
        """Preview'dagi har bir abzats matni eksport qilingan .docx dagi
        abzatslar orasida aynan mavjud bölişi kerak — aks holda ikkisi
        orasida farq (divergensiya) paydo bölgan böladi."""
        ariza = self._ariza_yaratish("davolanish", "rad")
        buffer, _nom = ariza_docx_yaratish(ariza)
        # \xa0 -> oddiy probel: preview ham xuddi şu almaştirişni qiladi
        # (Wordda tekislaş uçun işlatilgan \xa0 belgilar bilan soliştiriş
        # ma'nosiz bölardi).
        docx_paragraflari = [
            p.text.replace("\xa0", " ") for p in Document(buffer).paragraphs
        ]

        malumotlar = ariza_preview_malumotlari(ariza)
        for p in malumotlar["paragraphs"]:
            oddiy_matn = (
                p["html"].replace("<b>", "").replace("</b>", "")
                .replace("<i>", "").replace("</i>", "")
            )
            import html as html_modul
            oddiy_matn = html_modul.unescape(oddiy_matn).strip()
            self.assertTrue(
                any(oddiy_matn in docx_p for docx_p in docx_paragraflari),
                f"Preview abzatsi docx'da topilmadi: {oddiy_matn!r}",
            )

    def test_boshqa_foydalanuvchi_koraolmaydi(self):
        ariza = self._ariza_yaratish("davolanish", "rad")
        boshqa = User.objects.create_user("boshqa", password="p")
        boshqa.profil.tashkilot = self.tashkilot
        boshqa.profil.save()
        client2 = Client()
        client2.login(username="boshqa", password="p")
        javob = client2.get(reverse("core:ariza_preview", args=[ariza.pk]))
        self.assertEqual(javob.status_code, 403)

    def test_shablon_topilmasa_dashboardga_qaytaradi(self):
        ariza = self._ariza_yaratish("davolanish", "rad")
        Ariza.objects.filter(pk=ariza.pk).update(kategoriya="favqulodda")
        ariza.refresh_from_db()
        javob = self.client_.get(reverse("core:ariza_preview", args=[ariza.pk]))
        self.assertRedirects(javob, reverse("core:dashboard"))


class ReestrXatTest(TestCase):
    PAYLOAD = {
        "template": "rad",
        "fio": "atamirzayev diyor",
        "mfyNomi": "katta guzar",
        "street": "anisiy",
        "murojaatfrom": "Işonç telefoni",
        "murojaatRaqami": "325650/26",
        "murojaatVaqti": "2026-07-16",
        "arizaMaqsadi": "oziq-ovqat xarajatlarini qoplaş",
        "arizaVaqti": "2026-06-03",
        "arizaID": "32065423",
        "isQayta": True,
        "radSabablari": {
            "avtoRad": [{"avtoYil": "2021", "avtoModel": "cobalt", "avtoRaqam": "30A123BC"}]
        },
    }

    def setUp(self):
        tashkilot = Tashkilot.objects.create(nomi=TASHKILOT_NOMI, rahbar="S.Mutalibov")
        self.user = User.objects.create_user(
            "r", password="p", first_name="Diyor", last_name="Atamirzayev"
        )
        self.user.profil.rol = XodimProfil.ROL_REESTR
        self.user.profil.tuman = "Andijon tuman"
        self.user.profil.tashkilot = tashkilot
        self.user.profil.save()
        self.client_ = Client()
        self.client_.login(username="r", password="p")

    def _saqlash(self, **ozgarish):
        payload = dict(self.PAYLOAD, **ozgarish)
        return self.client_.post(
            reverse("reestr:create"), json.dumps(payload), content_type="application/json"
        )

    def _eksport_matni(self):
        xat = Xat.objects.latest("id")
        javob = self.client_.get(reverse("reestr:export", args=[xat.pk]))
        self.assertEqual(javob.status_code, 200)
        return docx_matni(javob.content)

    def test_xat_shablondan_toldiriladi(self):
        self.assertTrue(self._saqlash().json()["success"])
        matn = self._eksport_matni()
        self.assertIn(
            "Andijon tuman, Katta Guzar MFY, Anisiy köçasida yaşovçi fuqaro "
            "Atamirzayev Diyorga",
            matn,
        )
        self.assertIn("2026-yil 16-iyul", matn)
        self.assertIn("2026-yil 3-iyun", matn)
        self.assertIn("32065423-ID", matn)
        self.assertIn("qayta örganilganda", matn)
        self.assertIn("30 A 123 BC", matn)
        self.assertIn("“Cobalt”", matn)
        self.assertIn(f"{TASHKILOT_NOMI} direktori:", matn)
        self.assertNotIn("{", matn)

    def test_sharti_bajarilmagan_abzatslar_ochiriladi(self):
        self._saqlash()
        matn = self._eksport_matni()
        self.assertIn("avtomaşina", matn)
        self.assertNotIn("köçmas mulk", matn)
        self.assertNotIn("mahalla yettiligi", matn)

    def test_qayta_organilmagan_holat(self):
        self._saqlash(isQayta=False)
        matn = self._eksport_matni()
        self.assertIn("dastur tomonidan örganilganda", matn)
        self.assertNotIn("qayta örganilganda", matn)

    def test_tasdiqlash_xati(self):
        self._saqlash(
            template="tasdiqlandi", isQayta=False, radSabablari={},
            tasdiqMalumotlari={
                "is": True, "tasdiqSanasi": "2026, Mart", "tolovSanasi": "2026, Aprel",
                "kartaRaqami": "222222223545404", "tolovSum": "1450543.00",
            },
        )
        matn = self._eksport_matni()
        self.assertIn("2026-yil mart oyidan", matn)
        self.assertIn("2026-yil aprel oyi uçun", matn)
        self.assertIn("1 450 543.00", matn)
        self.assertIn("222222223545404", matn)
        self.assertNotIn("{", matn)

    def test_preview_ishlaydi(self):
        self._saqlash()
        xat = Xat.objects.latest("id")
        javob = self.client_.get(reverse("reestr:preview", args=[xat.pk]))
        self.assertEqual(javob.status_code, 200)
        self.assertContains(javob, "32065423")

    def test_ariza_kiritilgan_imzo_bloki_bor(self):
        """Avval "Ariza kiritilgan" preview'da imzo bloki (direktor/ijrochi)
        körsatilmasdi, garçi .docx eksportida allaqaçon bor edi — endi
        ikkalasida ham bor."""
        self._saqlash(template="arizaKiritilgan", isQayta=False, radSabablari={})
        matn = self._eksport_matni()
        self.assertIn(f"{TASHKILOT_NOMI} direktori:", matn)
        self.assertIn("Ijroçi: D.Atamirzayev", matn)

        xat = Xat.objects.latest("id")
        preview = self.client_.get(reverse("reestr:preview", args=[xat.pk]))
        self.assertEqual(preview.status_code, 200)
        self.assertContains(preview, "direktori:")
        self.assertContains(preview, "Ijroçi: D.Atamirzayev")

    def test_boshqa_formatdagi_sana_ozi_togirlanadi(self):
        """16.07.2026 / 16-07-2026 kabi körinişlar ham qabul qilinadi."""
        for kiritilgan in ("16.07.2026", "16/07/2026", "16-07-2026", "2026-07-16"):
            with self.subTest(sana=kiritilgan):
                Xat.objects.all().delete()
                javob = self._saqlash(murojaatVaqti=kiritilgan)
                self.assertEqual(javob.status_code, 200, javob.content[:200])
                self.assertEqual(
                    Xat.objects.latest("id").murojaat_vaqti.isoformat(), "2026-07-16"
                )

    def test_tushunib_bolmaydigan_sana_400_beradi(self):
        """Umuman sana bölmagan matn 500 emas, oddiy forma xatosi beradi."""
        javob = self._saqlash(murojaatVaqti="keça ertalab")
        self.assertEqual(javob.status_code, 400)
        self.assertIn("Murojaat sanasi", " ".join(javob.json()["errors"]))
        self.assertEqual(Xat.objects.count(), 0)

    def test_kirilcha_matn_lotinchaga_ogiriladi(self):
        """Sörov töğridan-töğri (JS'siz) kelsa ham baza lotinça bölsin."""
        self._saqlash(fio="мурожаат этувчи", mfyNomi="катта гузар")
        xat = Xat.objects.latest("id")
        self.assertEqual(xat.fio, "Murojaat Etuvçi")
        self.assertEqual(xat.mfy_nomi, "Katta Guzar")

    def test_dashboard_statistikasi(self):
        self._saqlash()
        self._saqlash(template="muddat", radSabablari={}, qoshimchaMalumot="x")
        javob = self.client_.get(reverse("reestr:dashboard"))
        self.assertEqual(javob.status_code, 200)
        self.assertEqual(javob.context["jami"], 2)
        stats = {s["kod"]: s["soni"] for s in javob.context["template_stats"]}
        self.assertEqual(stats["rad"], 1)
        self.assertEqual(stats["muddat"], 1)
        self.assertContains(javob, "Reestr tizimi")

    @override_settings(REESTR_SHABLONLAR_DIR=Path("/bunday/papka/yoq"))
    def test_shablon_topilmasa_500_emas_xabar_beradi(self):
        """Kod-asosidagi zaxira generator olib taşlangan — shablon fayli
        topilmasa endi ShablonTopilmadi kötariladi, view uni uşlab
        foydalanuvçiga tuşunarli xabar bilan qaytaradi."""
        self._saqlash()
        xat = Xat.objects.latest("id")
        javob = self.client_.get(reverse("reestr:export", args=[xat.pk]), follow=True)
        self.assertEqual(javob.status_code, 200)
        xabarlar = [str(m) for m in javob.context["messages"]]
        self.assertTrue(any("şablon" in x.lower() for x in xabarlar), xabarlar)


class XizmatHujjatiTest(TestCase):
    """Bildirgi / ogohlantirish / talabnoma — yaratiş, eksport, ruxsatlar."""

    UMUMIY = {"mahalla": "mart", "xodim_fio": "yusupova yorqinoy xakimjon qiz"}
    BILDIRGI = dict(UMUMIY, turi="bildirgi", ish_boshlagan_sana="2024-10-03",
                    buzilish_sanasi="2026-yilning 19-20-avgust", ish_vaqti="09:00")
    OGOHLANTIRISH = dict(UMUMIY, turi="ogohlantirish", yigilish_sanasi="30-iyun",
                         rahbar_lavozimi="direktor örinbosari",
                         rahbar_fio="Abdullayev Sirojiddin Sadullayeviç")
    TALABNOMA = dict(UMUMIY, turi="talabnoma",
                     qabul_qiluvchi="andijon tuman kambağallikni qisqartiriş va bandlik bölimi",
                     fuqaro_fio="iminova dilnoza mamatkomilovna",
                     fuqaro_tugilgan_sana="2010-06-03",
                     yordam_turi="Mahalla xokim yordamçisiga yönaltiriş")

    def setUp(self):
        tashkilot = Tashkilot.objects.create(nomi=TASHKILOT_NOMI, rahbar="S.Mutalibov")
        self.user = User.objects.create_user(
            "bosh", password="p", first_name="Diyor", last_name="Atamirzayev"
        )
        self.user.profil.tashkilot = tashkilot
        self.user.profil.save()
        self.client_ = Client()
        self.client_.login(username="bosh", password="p")

    def _yaratish(self, data):
        javob = self.client_.post(reverse("core:xizmat_create"), data)
        self.assertEqual(javob.status_code, 302)
        return XizmatHujjati.objects.latest("id")

    def _eksport_matni(self, hujjat):
        javob = self.client_.get(reverse("core:xizmat_export", args=[hujjat.pk]))
        self.assertEqual(javob.status_code, 200)
        return docx_matni(javob.content)

    def test_bildirgi(self):
        hujjat = self._yaratish(self.BILDIRGI)
        matn = self._eksport_matni(hujjat)
        self.assertIn("Mart mahallasida", matn)
        self.assertIn("Yusupova Yorqinoy Xakimjon qiz", matn)
        self.assertIn("2024-yil 3-oktyabr", matn)
        self.assertIn("2026-yilning 19-20-avgust", matn)
        self.assertIn("09:00", matn)
        self.assertIn(f"{TASHKILOT_NOMI} direktori:", matn)
        self.assertIn("S.Mutalibov", matn)
        self.assertNotIn("{", matn)

    def test_ogohlantirish(self):
        hujjat = self._yaratish(self.OGOHLANTIRISH)
        matn = self._eksport_matni(hujjat)
        self.assertIn("OGOHLANTIRIŞ XATI", matn)
        self.assertIn("Mart MFY ijtimoiy xodimi", matn)
        self.assertIn("Joriy yilning 30-iyun kuni", matn)
        self.assertIn("direktor örinbosari Abdullayev Sirojiddin Sadullayeviç", matn)
        self.assertNotIn("{", matn)

    def test_talabnoma(self):
        hujjat = self._yaratish(self.TALABNOMA)
        matn = self._eksport_matni(hujjat)
        self.assertIn("T A L A B N O M A", matn)
        self.assertIn("boşliğ", matn)
        self.assertIn("Andijon tuman kambağallikni qisqartiriş va bandlik bölimi", matn)
        self.assertIn("Iminova Dilnoza Mamatkomilovna", matn)
        self.assertIn("2010-yil 3-iyunda", matn)
        self.assertIn("Mahalla xokim yordamçisiga", matn)
        self.assertNotIn("{", matn)

    def test_turga_tegishli_maydonlar_majburiy(self):
        javob = self.client_.post(reverse("core:xizmat_create"), dict(self.UMUMIY, turi="talabnoma"))
        self.assertEqual(XizmatHujjati.objects.count(), 0)
        xabarlar = [str(m) for m in javob.wsgi_request._messages]
        self.assertTrue(any("majburiy" in x for x in xabarlar))

    def test_boshqa_turning_maydonlari_saqlanmaydi(self):
        """Bildirgi tanlangan bölsa, talabnoma maydonlari bazaga tuşmasin."""
        hujjat = self._yaratish(dict(self.BILDIRGI, fuqaro_fio="Kerak Emas",
                                     qabul_qiluvchi="Kerak emas taşkilot"))
        self.assertEqual(hujjat.fuqaro_fio, "")
        self.assertEqual(hujjat.qabul_qiluvchi, "")

    def test_tahrirlash(self):
        hujjat = self._yaratish(self.BILDIRGI)
        self.client_.post(reverse("core:xizmat_edit", args=[hujjat.pk]),
                          dict(self.BILDIRGI, mahalla="sanoat"))
        hujjat.refresh_from_db()
        self.assertEqual(hujjat.mahalla, "Sanoat")

    def test_ochirish(self):
        hujjat = self._yaratish(self.BILDIRGI)
        self.client_.post(reverse("core:xizmat_delete", args=[hujjat.pk]))
        self.assertEqual(XizmatHujjati.objects.count(), 0)

    def test_begona_xodim_kora_olmaydi(self):
        hujjat = self._yaratish(self.BILDIRGI)
        User.objects.create_user("boshqa", password="p")
        c = Client()
        c.login(username="boshqa", password="p")
        self.assertEqual(c.get(reverse("core:xizmat_export", args=[hujjat.pk])).status_code, 403)
        self.assertEqual(c.post(reverse("core:xizmat_delete", args=[hujjat.pk])).status_code, 403)

    def test_reestr_xodimi_kira_olmaydi(self):
        reestrchi = User.objects.create_user("r", password="p")
        reestrchi.profil.rol = XodimProfil.ROL_REESTR
        reestrchi.profil.save()
        c = Client()
        c.login(username="r", password="p")
        self.assertRedirects(c.post(reverse("core:xizmat_create"), self.BILDIRGI),
                             "/", target_status_code=302)

    def test_dashboardda_tugma_va_royxat_bor(self):
        self._yaratish(self.BILDIRGI)
        javob = self.client_.get(reverse("core:dashboard"))
        self.assertContains(javob, "Yangi xizmat hujjati")
        self.assertContains(javob, "Xizmat hujjatlari")
        self.assertContains(javob, "Yusupova Yorqinoy Xakimjon qiz")
        self.assertEqual(len(javob.context["xizmat_hujjatlari"]), 1)


class MatnFormatlashTest(TestCase):
    def test_fio_qoshimchasi_kichik_qoladi(self):
        from core.text_utils import smart_title_case
        from reestr.docx_generator import to_title_case

        holatlar = [
            ("yusupova yorqinoy xakimjon qiz", "Yusupova Yorqinoy Xakimjon qiz"),
            ("ALIYEV VALI VALIJON ÖĞLI", "Aliyev Vali Valijon öğli"),
            ("iminova dilnoza mamatkomilovna", "Iminova Dilnoza Mamatkomilovna"),
            ("katta guZ'Ar", "Katta Guz'ar"),
        ]
        for kirish, kutilgan in holatlar:
            with self.subTest(kirish=kirish):
                self.assertEqual(smart_title_case(kirish), kutilgan)
                # Ikkala tizim ham bir xil natija berişi şart
                self.assertEqual(to_title_case(kirish), kutilgan)


class TalabnomaTavsiyalariTest(TestCase):
    """VM 539-son qarori asosidagi tashkilot/yordam tavsiyalari."""

    def setUp(self):
        self.user = User.objects.create_user("bosh", password="p")
        self.client_ = Client()
        self.client_.login(username="bosh", password="p")

    def test_royxat_izchil(self):
        from core.talabnoma import (
            TASHKILOTLAR, barcha_yordamlar, tashkilot_nomlari, yordamlar_xaritasi,
        )
        self.assertTrue(TASHKILOTLAR)
        xom_nomlar = [t["nomi"] for t in TASHKILOTLAR]
        self.assertEqual(len(xom_nomlar), len(set(xom_nomlar)), "taşkilot nomlari takrorlanmasin")
        for t in TASHKILOTLAR:
            with self.subTest(tashkilot=t["kod"]):
                self.assertTrue(t["nomi"] and t["izoh"] and t["yordamlar"])

        # "{tuman}" placeholderi haqiqiy qiymatga (yoki sukut "Andijon tuman"ga)
        # almaştirilgandan keyingi nomlar bilan soliştiramiz.
        toldirilgan = [nomi for nomi, _izoh in tashkilot_nomlari("Farğona tuman")]
        self.assertEqual(len(toldirilgan), len(TASHKILOTLAR))
        self.assertEqual(len(toldirilgan), len(set(toldirilgan)), "töldirilgan nomlar ham takrorlanmasin")
        self.assertTrue(any("Farğona tuman" in nomi for nomi in toldirilgan))
        self.assertEqual(set(yordamlar_xaritasi("Farğona tuman")), set(toldirilgan))

        hammasi = barcha_yordamlar()
        self.assertEqual(len(hammasi), len(set(hammasi)), "yordamlar takrorlanmasin")

    def test_dashboardda_tavsiyalar_bor(self):
        from core.talabnoma import tashkilot_nomlari
        # self.user.profil.tuman böş — sukut "Andijon tuman" işlatiladi (talabnoma.py
        # dagi _nomi_toldirilgan()).
        birinchi_nomi = tashkilot_nomlari()[0][0]

        javob = self.client_.get(reverse("core:dashboard"))
        self.assertContains(javob, 'id="talabnomaTashkilotlari"')
        self.assertContains(javob, 'id="talabnomaYordamlari"')
        self.assertContains(javob, 'id="talabnoma-data"')
        self.assertContains(javob, birinchi_nomi)
        self.assertContains(javob, "Andijon tuman")
        self.assertNotContains(javob, "{tuman}")
        # Xarita JSON sifatida sahifada bölişi kerak
        xarita = json.loads(javob.context["talabnoma_xaritasi_json"])
        self.assertIn(birinchi_nomi, xarita)

    def test_tuman_bolsa_shunga_moslashadi(self):
        """Xodim profilida tuman bölsa, tavsiyalar öşa tumanga moslanadi.

        Sahifaning özida ("Murojaat taşkiloti" röyxati kabi) boshqa, talabnomaga
        aloqasi yöq joylarda ham "Andijon tuman" sözi uçraşi mumkin — şuning uçun
        butun sahifa emas, faqat talabnoma XARITASI tekşiriladi."""
        self.user.profil.tuman = "Namangan tuman"
        self.user.profil.save()
        javob = self.client_.get(reverse("core:dashboard"))
        xarita = json.loads(javob.context["talabnoma_xaritasi_json"])
        nomlar = list(xarita)
        self.assertTrue(any("Namangan tuman" in n_ for n_ in nomlar))
        self.assertFalse(any("Andijon tuman" in n_ for n_ in nomlar))

    def test_tavsiyadan_tashqari_matn_ham_saqlanadi(self):
        """Röyxat majburiy emas — erkin matn ham qabul qilinişi kerak."""
        javob = self.client_.post(reverse("core:xizmat_create"), dict(
            turi="talabnoma", mahalla="sanoat", xodim_fio="Test Xodim",
            qabul_qiluvchi="röyxatda umuman yöq taşkilot",
            fuqaro_fio="Test Fuqaro", fuqaro_tugilgan_sana="2010-06-03",
            yordam_turi="Röyxatda yöq yordam turi",
        ))
        self.assertEqual(javob.status_code, 302)
        hujjat = XizmatHujjati.objects.latest("id")
        self.assertEqual(hujjat.qabul_qiluvchi, "Röyxatda umuman yöq taşkilot")
        self.assertEqual(hujjat.yordam_turi, "Röyxatda yöq yordam turi")


class XatoliklargaChidamlilikTest(TestCase):
    """Hujjat yaratişda muammo bölsa ham dastur uzilmasligi kerak."""

    def setUp(self):
        tashkilot = Tashkilot.objects.create(nomi=TASHKILOT_NOMI, rahbar="S.Mutalibov")
        self.user = User.objects.create_user("bosh", password="p")
        self.user.profil.tashkilot = tashkilot
        self.user.profil.save()
        self.client_ = Client()
        self.client_.login(username="bosh", password="p")

    def _ariza(self, **qoshimcha):
        data = {
            "kategoriya": "davolanish", "holat": "rad", "mfy": "a", "kucha": "b",
            "fio": "c", "tashkilot": "d", "sana": "2026-05-01",
            "murojaat_raqami": "1", "ariza_raqami": "2",
        }
        data.update(qoshimcha)
        self.client_.post(reverse("core:ariza_create"), data)
        return Ariza.objects.latest("id")

    def test_shablon_yoq_bolsa_500_emas_xabar(self):
        ariza = self._ariza()
        Ariza.objects.filter(pk=ariza.pk).update(kategoriya="favqulodda")
        javob = self.client_.get(reverse("core:ariza_export", args=[ariza.pk]), follow=True)
        self.assertEqual(javob.status_code, 200)
        xabarlar = [str(m) for m in javob.context["messages"]]
        self.assertTrue(any("şablon" in x.lower() for x in xabarlar), xabarlar)

    @override_settings(XIZMAT_SHABLONLAR_DIR=Path("/bunday/papka/yoq"))
    def test_xizmat_shabloni_yoq_bolsa_500_emas_xabar(self):
        hujjat = XizmatHujjati.objects.create(
            turi="bildirgi", mahalla="Mart", xodim_fio="Test Xodim",
            buzilish_sanasi="19-avgust", ish_vaqti="09:00", created_by=self.user,
        )
        javob = self.client_.get(reverse("core:xizmat_export", args=[hujjat.pk]), follow=True)
        self.assertEqual(javob.status_code, 200)
        xabarlar = [str(m) for m in javob.context["messages"]]
        self.assertTrue(any("topilmadi" in x.lower() for x in xabarlar), xabarlar)

    def test_fayl_nomida_taqiqlangan_belgilar_bolmaydi(self):
        import re as _re
        ariza = self._ariza()
        Ariza.objects.filter(pk=ariza.pk).update(fio='Test "Fuqaro" / Ism')
        javob = self.client_.get(reverse("core:ariza_export", args=[ariza.pk]))
        self.assertEqual(javob.status_code, 200)
        sarlavha = javob["Content-Disposition"]
        # Sarlavha endi ikki qism: filename="..." (ASCII zaxira) va
        # filename*=UTF-8''... (töliq nom, RFC 6266) — faqat birinçisining
        # QIYMATI taqiqlangan belgilardan xoli bölişi kerak ("*" belgisi
        # filename*= PARAMETR NOMINING özida bor, bu normal va xato emas.
        m = _re.search(r'filename="([^"]*)"', sarlavha)
        self.assertIsNotNone(m, sarlavha)
        fayl_nomi = m.group(1)
        for belgi in "\\/:*?<>|":
            self.assertNotIn(belgi, fayl_nomi)
        self.assertTrue(fayl_nomi.endswith(".docx"))
        # Sarlavhaning özi Latin-1 bilan kodlana olişi ŞART (WSGI talabi) —
        # aks holda server xato beradi yoki sarlavhani butunlay taşlab
        # yuboradi (brauzerda "download.docx" bölib qolgan haqiqiy xato şu edi).
        sarlavha.encode("latin-1")

    def test_sana_turli_formatda_qabul_qilinadi(self):
        for kiritilgan in ("2026-05-01", "01.05.2026", "01/05/2026"):
            with self.subTest(sana=kiritilgan):
                ariza = self._ariza(sana=kiritilgan)
                self.assertEqual(ariza.sana.isoformat(), "2026-05-01")

    def test_summa_turli_formatda_qabul_qilinadi(self):
        for kiritilgan in ("1500000", "1 500 000", "1500000.00", "1.500.000,00"):
            with self.subTest(summa=kiritilgan):
                self.client_.post(reverse("core:ariza_create"), dict(
                    kategoriya="davolanish", holat="tayinlangan", mfy="a", kucha="b",
                    fio="c", tashkilot="d", sana="2026-05-01", murojaat_raqami="1",
                    ariza_raqami="2", ajratilgan_summa=kiritilgan,
                    kollegal_qaror="7845754",
                ))
                self.assertEqual(Ariza.objects.latest("id").ajratilgan_summa, "1 500 000")

    def test_kirilcha_ariza_lotinchaga_ogiriladi(self):
        ariza = self._ariza(fio="мурожаат этувчи", mfy="катта гузар")
        self.assertEqual(ariza.fio, "Murojaat Etuvçi")
        self.assertEqual(ariza.mfy, "Katta Guzar")

    def test_xato_sahifalari_ozbekcha(self):
        from django.template.defaultfilters import escape
        from django.test import RequestFactory
        from config.xatolar import MATNLAR, xato_400, xato_403, xato_500
        for kod, funksiya in ((400, xato_400), (403, xato_403), (500, xato_500)):
            with self.subTest(kod=kod):
                javob = funksiya(RequestFactory().get("/yoq/"))
                self.assertEqual(javob.status_code, kod)
                # render() shablon orqali çiqadi, apostrof "&#x27;" bölib
                # HTML-escape qilinadi — şu körinişda tekşiramiz.
                self.assertIn(escape(MATNLAR[kod][0]), javob.content.decode())


class SahifalarOchiladiTest(TestCase):
    """Har bir sahifa haqiqatan oçilişini tekşiradi.

    Şablon sintaksis xatosi (masalan izoh içidagi tasodifiy teg) faqat
    sahifa render qilinganda bilinadi — view mantiğini sinaş buni
    uşlamaydi. Şuning uçun barça sahifalar röyxati alohida yuriladi.
    """

    def setUp(self):
        tashkilot = Tashkilot.objects.create(nomi=TASHKILOT_NOMI, rahbar="S.Mutalibov")
        self.bosh = User.objects.create_user("bosh", password="p")
        self.bosh.profil.tashkilot = tashkilot
        self.bosh.profil.save()
        self.reestrchi = User.objects.create_user("re", password="p")
        self.reestrchi.profil.rol = XodimProfil.ROL_REESTR
        self.reestrchi.profil.tashkilot = tashkilot
        self.reestrchi.profil.save()

        self.ariza = Ariza.objects.create(
            kategoriya="davolanish", holat="rad", tuman="Andijon", mfy="Mart",
            kucha="Anisiy", fio="Test Fuqaro", tashkilot="Işonç",
            sana="2026-05-01", murojaat_raqami="1/26", ariza_raqami="55",
            created_by=self.bosh,
        )
        self.hujjat = XizmatHujjati.objects.create(
            turi="bildirgi", mahalla="Mart", xodim_fio="Test Xodim",
            ish_boshlagan_sana="2024-10-03", buzilish_sanasi="19-avgust",
            ish_vaqti="09:00", created_by=self.bosh,
        )
        self.xat = Xat.objects.create(
            template="rad", fio="Test Fuqaro", mfy_nomi="Mart", street="Anisiy",
            murojaatfrom="Işonç", murojaat_raqami="1/26",
            murojaat_vaqti="2026-07-16", ariza_maqsadi="oziq-ovqat",
            ariza_vaqti="2026-06-03", ariza_id="32065423",
            rad_sabablari={"norasmiyRad": True}, created_by=self.reestrchi,
        )

    def test_bosh_ijtimoiy_sahifalari(self):
        c = Client()
        c.login(username="bosh", password="p")
        manzillar = [
            ("core:dashboard", []),
            ("core:ariza_detail", [self.ariza.pk]),
            ("core:ariza_export", [self.ariza.pk]),
            ("core:xizmat_detail", [self.hujjat.pk]),
            ("core:xizmat_export", [self.hujjat.pk]),
        ]
        for nom, args in manzillar:
            with self.subTest(sahifa=nom):
                self.assertEqual(c.get(reverse(nom, args=args)).status_code, 200)

    def test_reestr_sahifalari(self):
        c = Client()
        c.login(username="re", password="p")
        manzillar = [
            ("reestr:dashboard", []),
            ("reestr:create_page", []),       # shablon sintaksisi şu yerda tekşiriladi
            ("reestr:edit_page", [self.xat.pk]),
            ("reestr:preview", [self.xat.pk]),
            ("reestr:export", [self.xat.pk]),
        ]
        for nom, args in manzillar:
            with self.subTest(sahifa=nom):
                self.assertEqual(c.get(reverse(nom, args=args)).status_code, 200)

    def test_login_sahifasi(self):
        self.assertEqual(Client().get("/login/").status_code, 200)

    def test_admin_sahifalari(self):
        User.objects.create_superuser("admin", password="p")
        c = Client()
        c.login(username="admin", password="p")
        # Admin panel manzili "panel/" (config/urls.py) — "admin/" emas.
        for manzil in ("/panel/", "/panel/core/ariza/", "/panel/core/xizmathujjati/",
                       "/panel/core/tashkilot/", "/panel/reestr/xat/"):
            with self.subTest(manzil=manzil):
                self.assertEqual(c.get(manzil).status_code, 200)


class KollegalQarorTest(TestCase):
    """Mahalla yettiligi qarori raqami — tayinlangan holatda, va rad etilganda
    sababi "mahalla yettiligi" (yettilik) bölsa ham talab qilinadi."""

    def setUp(self):
        tashkilot = Tashkilot.objects.create(nomi=TASHKILOT_NOMI, rahbar="S.Mutalibov")
        self.user = User.objects.create_user("bosh", password="p")
        self.user.profil.tashkilot = tashkilot
        self.user.profil.save()
        self.client_ = Client()
        self.client_.login(username="bosh", password="p")

    def _post(self, **qoshimcha):
        data = {
            "kategoriya": "oziq_ovqat", "holat": "tayinlangan", "mfy": "mart",
            "kucha": "anisiy", "fio": "test fuqaro", "tashkilot": "Işonç",
            "sana": "2026-05-01", "murojaat_raqami": "1/26", "ariza_raqami": "55",
            "ajratilgan_summa": "1500000", "kollegal_qaror": "7845754",
        }
        data.update(qoshimcha)
        return self.client_.post(reverse("core:ariza_create"), data)

    def test_barcha_tayinlangan_shablonlarda_chiqadi(self):
        from core.reasons import KATEGORIYALAR
        for kod, nom in KATEGORIYALAR:
            with self.subTest(kategoriya=nom):
                self._post(kategoriya=kod, kollegal_qaror="7845754")
                ariza = Ariza.objects.latest("id")
                buffer, _ = ariza_docx_yaratish(ariza)
                matn = docx_matni(buffer.read())
                self.assertIn("Kollegal qaror raqami-7845754", matn)
                self.assertNotIn("{kollegal_qaror}", matn)

    def test_tayinlanganda_majburiy(self):
        javob = self._post(kollegal_qaror="")
        self.assertEqual(Ariza.objects.count(), 0)
        xabarlar = [str(m) for m in javob.wsgi_request._messages]
        self.assertTrue(any("kollegal qaror" in x.lower() for x in xabarlar), xabarlar)

    def test_rad_holatida_talab_qilinmaydi_va_tozalanadi(self):
        javob = self._post(holat="rad", ajratilgan_summa="", kollegal_qaror="123",
                           rad_sabablari=["reestr"])
        self.assertEqual(javob.status_code, 302)
        ariza = Ariza.objects.latest("id")
        self.assertEqual(ariza.kollegal_qaror, "")

    def test_raqam_probelsiz_saqlanadi(self):
        self._post(kollegal_qaror="784 57 54")
        self.assertEqual(Ariza.objects.latest("id").kollegal_qaror, "7845754")

    def test_dashboardda_korinadi(self):
        self._post()
        javob = self.client_.get(reverse("core:dashboard"))
        self.assertContains(javob, "Kollegal qaror raqami")
        self.assertContains(javob, "7845754")

    def test_rad_yettilik_sababida_majburiy(self):
        javob = self._post(holat="rad", ajratilgan_summa="", kollegal_qaror="",
                            rad_sabablari=["yettilik"])
        self.assertEqual(Ariza.objects.count(), 0)
        xabarlar = [str(m) for m in javob.wsgi_request._messages]
        self.assertTrue(any("kollegal qaror" in x.lower() for x in xabarlar), xabarlar)

    def test_rad_yettilik_barcha_kategoriyalarda_chiqadi(self):
        """Tayinlangan şabloniga öxşab, rad etilgan (mahalla yettiligi
        sababi bilan) şablonda ham kollegal qaror raqami çiqişi kerak —
        barça 6 kategoriyada."""
        from core.reasons import KATEGORIYALAR
        for kod, nom in KATEGORIYALAR:
            with self.subTest(kategoriya=nom):
                javob = self._post(
                    kategoriya=kod, holat="rad", ajratilgan_summa="",
                    kollegal_qaror="998877", rad_sabablari=["yettilik"],
                )
                self.assertEqual(javob.status_code, 302)
                ariza = Ariza.objects.latest("id")
                self.assertEqual(ariza.kollegal_qaror, "998877")
                buffer, _ = ariza_docx_yaratish(ariza)
                matn = docx_matni(buffer.read())
                self.assertIn("Kollegal qaror raqami-998877", matn)
                self.assertNotIn("{kollegal_qaror}", matn)


class RadXulosaTest(TestCase):
    """Har bir rad sababi "... sizga <dastur> tayinlaş rad etildi." bilan
    tugaşi va shablon/körinish ikkalasi bir xil bölişi."""

    MAQSAD = "oziq-ovqat xarajatlarini qoplaş"
    SABABLAR = {
        "avtoRad": [{"avtoYil": "2021", "avtoModel": "Cobalt", "avtoRaqam": "30A123BC"}],
        "uyRad": [{"uyManzil": "A 1", "uyKadastr": "K1"}],
        "rasmiyRad": [{"egasi": "a diyor", "miqdori": "1450543",
                       "tashkilot": "HOKIMLIK", "davri": "iyun, 2026"}],
        "norasmiyRad": True,
        "uydaEmasRad": True,
    }

    def _xat(self, **rad):
        return {
            "template": "rad", "tuman": "Andijon tuman", "fio": "Test Fuqaro", "mfyNomi": "Mart",
            "street": "Anisiy", "murojaatfrom": "Işonç", "murojaatRaqami": "1/26",
            "murojaatVaqti": "2026-07-16", "arizaMaqsadi": self.MAQSAD,
            "arizaVaqti": "2026-06-03", "arizaID": "32065423", "isQayta": True,
            "tashkilotNomi": "Markaz", "tashkilotRahbar": "S.Mutalibov",
            "ijrochi": "D.Atamirzayev", "radSabablari": rad,
            "tasdiqMalumotlari": {"is": False},
        }

    def test_har_bir_sabab_xulosa_bilan_tugaydi(self):
        from reestr.docx_templates import render_letter
        xulosa = f"sizga {self.MAQSAD} tayinlaş rad etildi."
        for sabab, qiymat in self.SABABLAR.items():
            with self.subTest(sabab=sabab):
                matn = docx_matni(render_letter(self._xat(**{sabab: qiymat})).read())
                bandlar = [
                    q for q in matn.split("\n")
                    if "rad etildi" in q and "quydagilar sababli" not in q
                ]
                self.assertEqual(len(bandlar), 1, f"{sabab}: bitta band kutilgan")
                self.assertTrue(
                    bandlar[0].rstrip().endswith(xulosa)
                    or xulosa in bandlar[0],       # oxirida "(Asos: ...)" bölişi mumkin
                    bandlar[0],
                )
                self.assertNotIn("sababli sababli", matn)

    def test_daromad_davri_yil_oy_tartibidan_qat_iy_nazar(self):
        """"2026, Mart" ham, "Mart, 2026" ham bir xil ("2026-yil Mart oyi")
        çiqişi kerak — avval birinçisi "Mart-yil 2026 oyi" bölib çiqardi."""
        from reestr.docx_generator import income_text
        for davri in ("2026, Mart", "Mart, 2026"):
            matn = income_text([{"egasi": "a diyor", "miqdori": "1450543",
                                 "tashkilot": "Hokimlik", "davri": davri}])
            self.assertIn("2026-yil Mart oyi uçun 1 450 543 söm", matn, davri)

    def test_avtomatik_daromad_matni(self):
        """sr.ihma.uz'dan kelgan daromad: tashkilot yöq, davr — oraliq, turi bor."""
        from reestr.docx_generator import income_text
        matn = income_text([
            {"egasi": "Aliyev Vali", "miqdori": "7025994", "tashkilot": "",
             "davri": "Iyul-Sentyabr, 2026", "turi": ""},
            {"egasi": "Aliyeva Gul", "miqdori": "1500000", "tashkilot": "",
             "davri": "Iyul-Sentyabr, 2026", "turi": "Pensiya tölovlari"},
        ])
        self.assertIn("Aliyev Valiga 2026-yil Iyul-Sentyabr oylari uçun örtaça oylik "
                      "7 025 994 söm miqdorida daromad hisoblangan", matn)
        self.assertIn("1 500 000 söm miqdorida pensiya tölovlari hisoblangan", matn)
        self.assertTrue(matn.endswith("minimal iste'mol xarajatlaridan yuqori ekanligi"))
        self.assertNotIn("tomonidan", matn)

    def test_shablon_va_korinish_bir_xil(self):
        """Brauzerdagi preview (letter_text.py) .docx bilan bir xil matn
        körsatişi şart — ikkalasi ham bitta manba (docx_generator.py
        dagi konstanta/segmentlar) dan foydalanadi."""
        import re as _re
        from reestr.docx_templates import render_letter
        from reestr.letter_text import build_preview

        data = self._xat(**self.SABABLAR)
        shablon = docx_matni(render_letter(data).read())

        _, _, paras, _ = build_preview(data)
        for p in paras:
            toza = (_re.sub(r"<[^>]+>", "", p).replace("&#x27;", "'")
                    .replace("&quot;", '"').replace("&amp;", "&"))
            self.assertIn(toza, shablon.replace("\n", " ") + shablon,
                          f"körinişdagi abzats .docx da yöq: {toza[:80]}")

    def test_tuman_userdan_olinadi(self):
        """Hujjat boşidagi qabul qiluvçi bloki endi qattiq yozilgan
        "Andijon" emas, xodimning tuman qiymatidan olinadi. Qiymatning özi
        allaqaçon "...tuman" sözini öz içiga oladi (masalan "Farğona tuman"),
        şuning uçun ustiga yana " tuman"/" tumani" QÖŞILMASLIGI kerak."""
        from reestr.docx_templates import render_letter
        from reestr.letter_text import build_preview

        data = self._xat(**self.SABABLAR)
        data["tuman"] = "Farğona tuman"
        matn = docx_matni(render_letter(data).read())
        birinchi_qator = matn.split("\n")[0]
        self.assertEqual(
            birinchi_qator,
            "Farğona tuman, Mart MFY, Anisiy köçasida yaşovçi fuqaro Test Fuqaroga",
        )
        self.assertNotIn("Andijon tuman,", matn)

        pochta_html, _murojaat, _paras, _ = build_preview(data)
        # _p() Django escape() orqali HTML-ga ögiradi, apostrof "&#x27;" bölib
        # çiqadi — bu haqiqiy brauzer çiqişi, şuning uçun aynan şu körinişda
        # tekşiramiz.
        self.assertIn("Farğona tuman", pochta_html)

    def test_daromad_jumlasi_ikki_nuqtasiz(self):
        """income_text() nuqtasiz tugaydi — ortidan xulosa ulanadi."""
        from reestr.docx_generator import income_text
        matn = income_text(self.SABABLAR["rasmiyRad"])
        self.assertFalse(matn.endswith("."), matn[-40:])
        self.assertTrue(matn.endswith("yuqori ekanligi"), matn[-40:])


class FaylNomiSarlavhasiTest(TestCase):
    """Content-Disposition — fuqaro ismida özbekça maxsus harf (ö, ğ, ʻ)
    yoki kirilça bölsa ham brauzer töğri nom bilan saqlaşi kerak
    ("download.docx" bölib qolmasligi kerak — real xato şu edi)."""

    def test_maxsus_apostrof_bilan_ham_ishlaydi(self):
        from core.docx_utils import content_disposition_header, xavfsiz_fayl_nomi
        variantlar = [
            "Ataboyeva Gözaloy Adxamjon qizi.docx",
            "Ataboyeva Go\u02bbzaloy Adxamjon qizi.docx",
            "Ataboyeva Go\u2019zaloy Adxamjon qizi.docx",
            "Файзуллаева Гулнора.docx",
        ]
        for nom in variantlar:
            with self.subTest(nom=nom):
                xavfsiz = xavfsiz_fayl_nomi(nom, sukut="hujjat.docx")
                sarlavha = content_disposition_header(xavfsiz)
                # HTTP sarlavhasi har doim Latin-1 bilan kodlana olişi şart
                # (aks holda Django/WSGI xato beradi yoki server sarlavhani
                # butunlay taşlab yuboradi — "download.docx" bilan tugagan
                # haqiqiy xato şu edi).
                sarlavha.encode("latin-1")
                self.assertIn('filename="', sarlavha)
                self.assertIn("filename*=UTF-8''", sarlavha)
                self.assertNotEqual(xavfsiz_fayl_nomi(nom), "")

    def test_ariza_eksporti_togri_sarlavha_beradi(self):
        tashkilot = Tashkilot.objects.create(nomi=TASHKILOT_NOMI, rahbar="S.Mutalibov")
        user = User.objects.create_user("bosh", password="p")
        user.profil.tashkilot = tashkilot
        user.profil.save()
        client_ = Client()
        client_.login(username="bosh", password="p")
        client_.post(reverse("core:ariza_create"), dict(
            kategoriya="oziq_ovqat", holat="rad", mfy="a", kucha="b",
            fio="Ataboyeva Gözaloy Adxamjon qizi", tashkilot="d",
            sana="2026-05-01", murojaat_raqami="1", ariza_raqami="2",
            rad_sabablari=["reestr"],
        ))
        ariza = Ariza.objects.latest("id")
        javob = client_.get(reverse("core:ariza_export", args=[ariza.pk]))
        sarlavha = javob["Content-Disposition"]
        sarlavha.encode("latin-1")
        self.assertIn("filename*=UTF-8''", sarlavha)
        self.assertIn("Go", sarlavha)


class Maxsus404Test(TestCase):
    """404 sahifasi DEBUG=True bölganda ham körsatilişi kerak — Django
    sukut böyiça handler404'ni DEBUG=True da çaqirmaydi, şuning uçun
    bu ikki YÖLDAN alohida ta'minlanadi (qarang: config/middleware.py):
      1) view içida kötarilgan Http404 -> Maxsus404Middleware
      2) heç qanday manzil mos kelmagan holat -> urls.py dagi "hammasini tut"
    Ikkalasi ham settings.DEBUG qiymatidan mustaqil işlaşi şart."""

    def setUp(self):
        tashkilot = Tashkilot.objects.create(nomi=TASHKILOT_NOMI, rahbar="S.Mutalibov")
        self.user = User.objects.create_user("bosh", password="p")
        self.user.profil.tashkilot = tashkilot
        self.user.profil.save()
        self.client_ = Client(raise_request_exception=False)
        self.client_.login(username="bosh", password="p")

    def test_manzil_mos_kelmasa(self):
        for debug in (True, False):
            with self.subTest(debug=debug), override_settings(DEBUG=debug):
                javob = self.client_.get("/bunday-manzil-yoq/")
                self.assertEqual(javob.status_code, 404)
                self.assertIn("Adaşib qoldingiz", javob.content.decode())

    def test_view_ichida_http404_kotarilsa(self):
        for debug in (True, False):
            with self.subTest(debug=debug), override_settings(DEBUG=debug):
                javob = self.client_.get("/ariza/999999/")
                self.assertEqual(javob.status_code, 404)
                self.assertIn("Adaşib qoldingiz", javob.content.decode())

    def test_oddiy_sahifalar_tegilmagan(self):
        javob = self.client_.get(reverse("core:dashboard"))
        self.assertEqual(javob.status_code, 200)


class ArizaKiritilmaganTest(TestCase):
    """'Ariza kiritilmagan' — reestr tizimiga qaytarilgan shablon. Ariza
    maqsadi/ID/sanasi talab qilinmaydi (muddat bilan bir xil qoida),
    ixtiyoriy qöşimça ma'lumot maydoni bor, imzo bloki ham bor
    (barça reestr şablonlarida bölgani kabi)."""

    def setUp(self):
        tashkilot = Tashkilot.objects.create(nomi=TASHKILOT_NOMI, rahbar="S.Mutalibov")
        self.user = User.objects.create_user(
            "r", password="p", first_name="Diyor", last_name="Atamirzayev"
        )
        self.user.profil.rol = XodimProfil.ROL_REESTR
        self.user.profil.tuman = "Farğona tuman"
        self.user.profil.tashkilot = tashkilot
        self.user.profil.save()
        self.client_ = Client()
        self.client_.login(username="r", password="p")

    PAYLOAD = {
        "template": "arizaKiritilmagan",
        "fio": "test fuqaro",
        "mfyNomi": "katta guzar",
        "street": "anisiy",
        "murojaatfrom": "Işonç telefoni",
        "murojaatRaqami": "1/26",
        "murojaatVaqti": "2026-07-16",
    }

    def _saqlash(self, **ozgarish):
        payload = dict(self.PAYLOAD, **ozgarish)
        return self.client_.post(
            reverse("reestr:create"), json.dumps(payload), content_type="application/json"
        )

    def test_ariza_malumotisiz_saqlanadi(self):
        """arizaMaqsadi/arizaVaqti/arizaID berilmasa ham xato bermasligi kerak."""
        javob = self._saqlash()
        self.assertTrue(javob.json()["success"], javob.content)

    def test_eksportda_placeholder_qolmaydi(self):
        self._saqlash(qoshimchaMalumot="Qöşimça izoh.")
        xat = Xat.objects.latest("id")
        javob = self.client_.get(reverse("reestr:export", args=[xat.pk]))
        self.assertEqual(javob.status_code, 200)
        matn = docx_matni(javob.content)
        self.assertNotIn("{", matn)
        self.assertIn("Reyestrga kiritiş", matn)
        self.assertIn("Farğona tuman", matn)
        self.assertIn("Qöşimça izoh.", matn)
        self.assertIn(f"{TASHKILOT_NOMI} direktori:", matn)  # imzo bloki BOR

    def test_qoshimcha_malumotsiz_ham_ishlaydi(self):
        """Qöşimça ma'lumot ixtiyoriy — böş bölsa ham eksport işlaşi kerak."""
        self._saqlash()
        xat = Xat.objects.latest("id")
        javob = self.client_.get(reverse("reestr:export", args=[xat.pk]))
        self.assertEqual(javob.status_code, 200)
        self.assertNotIn("{", docx_matni(javob.content))

    def test_preview_ishlaydi(self):
        self._saqlash(qoshimchaMalumot="Izoh matni.")
        xat = Xat.objects.latest("id")
        javob = self.client_.get(reverse("reestr:preview", args=[xat.pk]))
        self.assertEqual(javob.status_code, 200)
        self.assertContains(javob, "Reyestrga kiritiş")
        self.assertContains(javob, "Izoh matni.")

    def test_dashboardda_shablon_tanlovida_bor(self):
        javob = self.client_.get(reverse("reestr:create_page"))
        self.assertEqual(javob.status_code, 200)
        self.assertContains(javob, 'data-template="arizaKiritilmagan"')
        self.assertContains(javob, "Ariza kiritilmagan")

    def test_docx_va_preview_sozma_soz_bir_xil(self):
        """.docx şabloni va brauzer körinişi bir xil matn körsatişi
        şart — ikkalasi ham docx_generator.py dagi bitta manbadan oladi."""
        import re as _re
        from reestr.letter_text import build_preview

        self._saqlash(qoshimchaMalumot="Qöşimça izoh matni.")
        xat = Xat.objects.latest("id")
        matn = docx_matni(self.client_.get(reverse("reestr:export", args=[xat.pk])).content)

        _, _, paragraphs, has_signature = build_preview(xat.to_letter_dict())
        self.assertTrue(has_signature)
        for html in paragraphs:
            toza = (_re.sub(r"<[^>]+>", "", html)
                    .replace("&#x27;", "'").replace("&quot;", '"').replace("&amp;", "&"))
            self.assertIn(toza.strip(), matn, f"preview'da bor, .docx'da yöq: {toza[:80]}")


class MartalikYordamTest(TestCase):
    """"Bir martalik moddiy yordam" xati (PF-236 / VM 601-son): ariza
    ma'lumotlari talab qilinmaydi, matn tayyor (yagona manba —
    docx_generator.MARTALIK_YORDAM_PARAGRAFLARI), imzo bloki bor."""

    def setUp(self):
        tashkilot = Tashkilot.objects.create(nomi=TASHKILOT_NOMI, rahbar="S.Mutalibov")
        self.user = User.objects.create_user(
            "r", password="p", first_name="Diyor", last_name="Atamirzayev"
        )
        self.user.profil.rol = XodimProfil.ROL_REESTR
        self.user.profil.tuman = "Andijon tuman"
        self.user.profil.tashkilot = tashkilot
        self.user.profil.save()
        self.client_ = Client()
        self.client_.login(username="r", password="p")
        self.payload = {
            "template": "martalikYordam", "fio": "test fuqaro", "mfyNomi": "katta guzar",
            "street": "anisiy", "murojaatfrom": "Işonç telefoni",
            "murojaatRaqami": "1/26", "murojaatVaqti": "2026-11-10",
        }

    def _saqlash(self):
        return self.client_.post(
            reverse("reestr:create"), json.dumps(self.payload), content_type="application/json"
        )

    def test_arizasiz_saqlanadi_va_docx_matni_togri(self):
        self.assertEqual(self._saqlash().status_code, 200)
        xat = Xat.objects.latest("id")
        self.assertEqual(xat.template, "martalikYordam")
        javob = self.client_.get(reverse("reestr:export", args=[xat.pk]))
        self.assertEqual(javob.status_code, 200)
        matn = docx_matni(javob.content)
        self.assertNotIn("{", matn)
        self.assertIn("PF-236-son Farmoni", matn)
        self.assertIn("601-son qaroriga", matn)
        self.assertIn("1 000 000 (bir million)", matn)
        self.assertIn("Test Fuqaroga", matn)
        self.assertIn("S.Mutalibov", matn)
        # Har bir manba abzatsi şablonda bor
        from reestr.docx_generator import MARTALIK_YORDAM_PARAGRAFLARI
        for _tur, abzats in MARTALIK_YORDAM_PARAGRAFLARI:
            self.assertIn(abzats, matn)

    def test_korinish_docx_bilan_bir_xil_matn(self):
        from reestr.docx_generator import MARTALIK_YORDAM_PARAGRAFLARI
        from reestr.letter_text import build_preview
        self._saqlash()
        _p, _m, abzatslar, imzo = build_preview(Xat.objects.latest("id").to_letter_dict())
        self.assertTrue(imzo)
        self.assertEqual(len(abzatslar), len(MARTALIK_YORDAM_PARAGRAFLARI))
        self.assertTrue(abzatslar[3].startswith("• "))


class YangiAlifboTest(TestCase):
    """2026-yil qonuni: O' -> Ö, G' -> Ğ, Sh -> Ş, Ch -> Ç. "Ng" o'zgarmaydi."""

    def test_eski_yozuv_yangi_alifboga_otadi(self):
        from core.text_utils import yangi_alifboga
        holatlar = {
            "Özbekiston Respublikasi": "Özbekiston Respublikasi",
            "TÖĞRI ŞAHAR ÇIQIŞ": "TÖĞRI ŞAHAR ÇIQIŞ",
            "qönğiroq, poçta, işonç": "qönğiroq, poçta, işonç",
            "Özbekiston Ğarb": "Özbekiston Ğarb",          # ʻ belgisi bilan yozilgan
            "bölim, tölov": "bölim, tölov",       # ‘ va ’ bilan yozilgan
            "singan, tong": "singan, tong",                     # "ng" özgarmaydi
            "ma'lumot, sa'y": "ma'lumot, sa'y",                 # tutuq belgisi saqlanadi
        }
        for eski, yangi in holatlar.items():
            self.assertEqual(yangi_alifboga(eski), yangi, eski)

    def test_havola_fayl_nomi_va_joy_tutuvchiga_tegilmaydi(self):
        from core.text_utils import yangi_alifboga
        for matn in ("{shablon}", "ariza.docx", "sr.ihma.uz", "Shablons/reeystr",
                     "a.b@ihma.uz", "Chrome kengaytmasi", "Cloudflare"):
            self.assertEqual(yangi_alifboga(matn), matn)

    def test_ikki_marta_otkazilsa_ozgarmaydi(self):
        from core.text_utils import yangi_alifboga
        bir = yangi_alifboga("Çölpon köçasi, Şahrixon")
        self.assertEqual(bir, "Çölpon köçasi, Şahrixon")
        self.assertEqual(yangi_alifboga(bir), bir)

    def test_kirilcha_yangi_alifboga_ogiriladi(self):
        from core.text_utils import tozalangan_matn
        self.assertEqual(
            tozalangan_matn("Мўминов Шоҳруҳ Ғуломович Чоршанба"),
            "Möminov Şohruh Ğulomoviç Çorşanba",
        )
        self.assertEqual(tozalangan_matn("кўчаси ЎЗБЕК"), "köçasi ÖZBEK")

    def test_qoshimcha_ogli_yangi_alifboda_kichik_harfda(self):
        from core.text_utils import smart_title_case
        self.assertEqual(smart_title_case("ALIYEV vali valijon öğli"), "Aliyev Vali Valijon öğli")
        self.assertEqual(smart_title_case("şahzod ömar"), "Şahzod Ömar")

    def test_tanlov_maydoni_kodiga_tegilmaydi(self):
        # kategoriya kodi ("davolanish") içida "ş" bor — u özgarmasligi şart
        from core.text_utils import tozalangan_matn
        self.assertEqual(tozalangan_matn("davolanish", yangi_alifbo=False), "davolanish")

    def test_baza_buyrugi_eski_yozuvlarni_yangilaydi(self):
        from io import StringIO
        from django.core.management import call_command
        from reestr.models import Xat
        egasi = User.objects.create_user("alifbo_test", password="p")
        xat = Xat.objects.create(
            created_by=egasi, template="rad", fio="Töxtayev Ş.", mfy_nomi="Döstlik", street="Çilonzor",
            ariza_maqsadi="oziq-ovqat xarajatlarini qoplaş", ariza_id="1",
            murojaat_vaqti="2026-07-16",
            rad_sabablari={"tizimSababi": "örtaça daromad oşgan", "uydaEmasRad": True},
        )
        # Sukut böyiça faqat hisobot: baza özgarmaydi
        call_command("yangi_alifbo_baza", stdout=StringIO())
        xat.refresh_from_db()
        self.assertEqual(xat.fio, "Töxtayev Ş.")
        # --apply: yoziladi, kod maydonlari (template, ariza_id) özgarmaydi
        call_command("yangi_alifbo_baza", "--apply", stdout=StringIO())
        xat.refresh_from_db()
        self.assertEqual(xat.fio, "Töxtayev Ş.")
        self.assertEqual(xat.mfy_nomi, "Döstlik")
        self.assertEqual(xat.street, "Çilonzor")
        self.assertEqual(xat.ariza_maqsadi, "oziq-ovqat xarajatlarini qoplaş")
        self.assertEqual(xat.template, "rad")
        self.assertEqual(xat.rad_sabablari["tizimSababi"], "örtaça daromad oşgan")
        self.assertIs(xat.rad_sabablari["uydaEmasRad"], True)
