# Shablons

Tizimdagi barça Word (.docx) şablonlari şu papkada, uç bölimga ajratilgan.
Har bir fayl içida `{belgi}` körinişidagi örinbosarlar bor — ilova ularni
haqiqiy ma'lumot bilan almaştiradi. **Matnni özgartiriş uçun faylni Wordda
oçib tahrirlaş kifoya, kodga tegiş şart emas.**

| Papka | Tizim | Nimalar bor |
|---|---|---|
| [`Ariza/`](Ariza) | Boş ijtimoiy | "Saxovat va kömak" arizalariga javob xatlari — 6 ta kategoriya × 2 holat = 12 ta fayl |
| [`reeystr/`](reeystr) | Reestr tizimi | Rad etiş, tasdiqlaş, tayinlaş, muddat söraş, ariza kiritilgan — 5 ta fayl |
| [`xizmat/`](xizmat) | Boş ijtimoiy | Bildirgi, ogohlantiriş, talabnoma — 3 ta fayl |

`reeystr/` va `xizmat/` papkalarida öz `README.md` fayli bor — u yerda har bir
belgining ma'nosi jadval körinişida yozilgan.

## Qaysi belgilar bor

**Ariza/** şablonlarida: `{tuman}`, `{mfy}`, `{kucha}`, `{fio}`, `{sana}`,
`{murojaat_raqami}`, `{ariza_raqami}`, `{tashkilot}`, `{ajratilgan_summa}`
va rad xatlarida `{Appda belgilangan sabablar}` — bu belgi turgan abzats
tanlangan har bir sabab uçun alohida abzatsga bölinadi.

**reeystr/** va **xizmat/** — öşa papkalardagi README ga qarang.

## Qayta yasaş

`reeystr/` va `xizmat/` papkalaridagi fayllarni boşlanğiç holatiga
qaytariş mumkin:

```bash
python manage.py reestr_shablon --force
python manage.py xizmat_shablon --force
```

`--force` **qölda kiritilgan tahrirlarni öçiradi**. `Ariza/` papkasidagi
fayllar qölda tayyorlangan — ular uçun bunday buyruq yöq, ehtiyot böling.
