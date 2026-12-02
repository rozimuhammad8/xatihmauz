# Xizmat hujjatlari şablonlari

Bu papkadagi `.docx` fayllar — "Boş ijtimoiy" bölimidagi **xizmat
hujjatlari**ning manbasi. Ular fuqaroga emas, xodim yoki boşqa taşkilotga
yoziladi. Matnni özgartiriş uçun faylni Wordda oçib tahrirlaş kifoya.

| Fayl | Hujjat | Kimga |
|---|---|---|
| `bildirgi.docx` | Bildirgi (intizom yuzasidan) | Viloyat boşqarmasi boşliğiga |
| `ogohlantirish.docx` | Ogohlantiriş xati (zoom yiğilişi) | Ijtimoiy xodimning öziga |
| `talabnoma.docx` | Talabnoma | Boşqa taşkilotga (bandlik bölimi va h.k.) |

## Belgilar

Har bir belgi ilova tomonidan qiymatga almaştiriladi. Belgi qanday formatda
tursa (qalin, kursiv), qiymat ham şunday çiqadi.

**Uçala hujjatda ham:**

| Belgi | Nima yoziladi |
|---|---|
| `{mahalla}` | Mahalla / MFY nomi |
| `{xodim}` | Ijtimoiy xodim F.I.O |
| `{tashkilot_nomi}` | Imzo blokidagi taşkilot nomi |
| `{rahbar}` | Rahbar F.I.O |
| `{ijrochi}` | Hujjatni tayyorlagan xodim (I.Familya) |

**Faqat `bildirgi.docx` da:**

| Belgi | Nima yoziladi | Namuna |
|---|---|---|
| `{ish_boshlagan_sana}` | Xodim lavozimga kirgan sana | 2024-yil 3-oktyabr |
| `{buzilish_sanasi}` | Qoidabuzarlik sanasi (erkin matn) | 2026-yilning 19-20-avgust |
| `{ish_vaqti}` | Iş boşlaniş vaqti | 09:00 |

**Faqat `ogohlantirish.docx` da:**

| Belgi | Nima yoziladi | Namuna |
|---|---|---|
| `{yigilish_sanasi}` | Yiğiliş sanasi | 30-iyun |
| `{rahbar_lavozimi}` | Yiğilişni ötkazgan rahbar lavozimi | direktor örinbosari |
| `{rahbar_fio}` | Öşa rahbarning F.I.O | Abdullayev Sirojiddin Sadullayeviç |

**Faqat `talabnoma.docx` da:**

| Belgi | Nima yoziladi | Namuna |
|---|---|---|
| `{qabul_qiluvchi}` | Qaysi taşkilotga ("boşliğiga" sözisiz) | Andijon tuman kambağallikni qisqartiriş va bandlik bölimi |
| `{fuqaro}` | Fuqaro F.I.O | Iminova Dilnoza Mamatkomilovna |
| `{tugilgan_sana}` | Fuqaro tuğilgan sana | 2010-yil 3-iyun |
| `{yordam_turi}` | Söralayotgan yordam turi | Mahalla xokim yordamçisiga yönaltiriş |

## Boşlanğiç holatga qaytariş

Şablonlar `yangi shablonlar/` papkasidagi haqiqiy namunalardan yasaladi:

```bash
python manage.py xizmat_shablon --force
```

`--force` **qölda kiritilgan tahrirlarni öçiradi**. Buyruq har bir
almaştirişni sanab tekşiradi — namuna matni özgargan bölsa, jim
qolmasdan xato beradi.
