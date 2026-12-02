# Reestr tizimi şablonlari

Bu papkadagi `.docx` fayllar — "Reestr tizimi" rasmiy xatlarining manbasi.
Xat yaratilganda ilova şu fayllardan birini oçadi va içidagi belgilarni
haqiqiy ma'lumot bilan almaştiradi. **Matnni özgartiriş uçun faqat şu
fayllarni Wordda tahrirlaş kifoya — Python kodiga tegiş şart emas.**

| Fayl | Xat turi |
|---|---|
| `rad.docx` | Rad etiş |
| `tasdiqlandi.docx` | Tasdiqlaş |
| `tayinlandi.docx` | Tayinlaş |
| `muddat.docx` | Muddat söraş |
| `martalik_yordam.docx` | Bir martalik moddiy yordam |
| `ariza_kiritilgan.docx` | Ariza kiritilgan |

## 1. Oddiy belgilar

Bularni xohlagan joyga qöying — ilova örniga qiymat yozadi. Belgi qanday
formatda tursa (qalin, kursiv, ölçam), qiymat ham şunday çiqadi.

| Belgi | Nima yoziladi | Namuna |
|---|---|---|
| `{fio}` | Fuqaro F.I.O | Atamirzayev Diyor |
| `{mfy}` | MFY nomi | Katta Guzar |
| `{kucha}` | Köça nomi | Anisiy |
| `{murojaat_manbasi}` | Murojaat qayerdan kelgani | Prezidentga işonç telefoni |
| `{murojaat_sanasi}` | Murojaat sanasi | 2026-yil 16-iyul |
| `{murojaat_raqami}` | Murojaat raqami | 325650/26 |
| `{ariza_maqsadi}` | Ariza maqsadi (dastur nomi) | oziq-ovqat xarajatlarini qoplaş |
| `{ariza_sanasi}` | Ariza sanasi | 2026-yil 3-iyun |
| `{ariza_id}` | Ariza ID raqami | 32065423 |
| `{qayta}` | "qayta " yoki böş | qayta |
| `{tasdiq_davri}` | Tasdiqlaş davri | 2026-yil mart |
| `{tolov_davri}` | Tölov davri | 2026-yil aprel oyi |
| `{hisob_raqami}` | Hisob raqami | 222222223545404 |
| `{tolov_summasi}` | Tölov summasi | 1 450 543.00 |
| `{tayinlash_qoshimcha}` | Tayinlaş xatidagi qöşimça izoh | |
| `{qoshimcha_malumot}` | Muddat xatidagi qöşimça izoh | |
| `{tashkilot_nomi}` | Imzo blokidagi taşkilot | Andijon tuman "Inson" IXM |
| `{rahbar}` | Rahbar F.I.O | S.Mutalibov |
| `{ijrochi}` | Xatni tayyorlagan xodim | D.Atamirzayev |
| `{uy_soni}` | Köçmas mulklar soni | 2 |

## 2. Röyxatlar (içida qalin qismi bor)

Bular bir neçta yozuvdan grammatik töğri jumla yasaydi, şuning uçun
içidagi rusum/raqam qalin çiqadi. Faqat `rad.docx` da işlatiladi.

| Belgi | Natija |
|---|---|
| `{avto_royxati}` | 2021-yilda işlab çiqarilgan davlat raqami **30 A 123 BC** bölgan **"Cobalt"** rusumli avtomaşina |
| `{uy_royxati}` | Manzili ... kadastr raqami ... bölgan |
| `{rasmiy_matni}` | ... tomonidan ...ga ... söm oylik daromad hisoblangan ... |

## 3. Şartli abzatslar

Abzats `{?belgi}` bilan **boşlansa**, şarti bajarilmaganda butun abzats
hujjatdan öçiriladi. Bajarilsa — belgining özi yöqoladi, abzats qoladi.

| Belgi | Qaçon qoladi |
|---|---|
| `{?avtoRad}` | Avtomobil sababi tanlangan bölsa |
| `{?uyRad}` | Köçmas mulk sababi tanlangan bölsa |
| `{?rasmiyRad}` | Rasmiy daromad sababi tanlangan bölsa |
| `{?norasmiyRad}` | Norasmiy daromad sababi tanlangan bölsa |
| `{?uydaEmasRad}` | "Uyda bölmagan" sababi tanlangan bölsa |
| `{?tolov}` | Tölov summasi yoki hisob raqami kiritilgan bölsa |
| `{?tayinlashQoshimcha}` | Tayinlaş izohi yozilgan bölsa |
| `{?qoshimchaMalumot}` | Muddat izohi yozilgan bölsa |

Yangi şartli abzats qöşiş uçun mavjud abzatslardan birini nusxalab,
boşiga kerakli `{?...}` belgisini qöying.

## 4. Foydali eslatmalar

- Word ba'zan belgini bölib taşlaydi (`{fi` + `o}`) — ilova buni hisobga
  oladi, lekin işonç uçun belgini bir marta yozib, keyin ustiga
  formatlaşni qöllang.
- Belgi nomi notöğri yozilsa (masalan `{fiо}` — içida kirilça "о"),
  u almaştirilmay, xatda özi körinib qoladi. Şu böyiça tekşiring.
- Şablon fayli öçib ketsa, tizim eski kod generatoriga qaytadi va
  xat baribir yaratiladi.

## 5. Boşlanğiç holatga qaytariş

```bash
python manage.py reestr_shablon --force
```

`--force` **qölda kiritilgan barça tahrirlarni öçiradi**. Faqat
yöqolganlarini tiklaş uçun `--force` siz işlating, bitta şablon uçun:

```bash
python manage.py reestr_shablon rad --force
```
