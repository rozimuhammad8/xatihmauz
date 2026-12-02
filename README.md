# IHMA hujjat tizimi

Andijon tumani "Inson" ijtimoiy xizmatlar markazi uçun rasmiy Word hujjatlarini
avtomatik tayyorlaş tizimi. Ikki mustaqil bölim va bitta brauzer kengaytmasidan
iborat.

| Bölim | Rol | URL | Nima qiladi |
|---|---|---|---|
| **Boş ijtimoiy** | `bosh_ijtimoiy` | `/ariza/` | "Saxovat va kömak" arizalariga javob xatlari + xizmat hujjatlari |
| **Reestr tizimi** | `reestr` | `/reestr/` | "Ijtimoiy himoya yagona reyestri" böyiça javob xatlari |
| **Chrome kengaytmasi** | — | — | `sr.ihma.uz` dan ma'lumot olib, reestr formasini avtomatik töldiradi |

Barça hujjat matnlari [`Shablons/`](Shablons) papkasidagi `.docx` fayllarda —
ularni Wordda oçib tahrirlaş mumkin, kodga tegiş şart emas.

---

## Tez boşlaş (işlab çiqiş)

```bash
python -m venv .venv
.venv\Scripts\activate          # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt

copy .env.example .env          # Linux/macOS: cp .env.example .env
# .env içida DJANGO_DEBUG=True va DJANGO_SECRET_KEY töldiring

python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Maxfiy kalit yaratiş:

```bash
python -c "from django.core.management.utils import get_random_secret_key as k; print(k())"
```

### Xodim qöşiş

1. `/admin/` ga superuser bilan kiring
2. **Taşkilotlar** — markaz nomi va rahbar F.I.O ni kiriting (imzo blokida işlatiladi)
3. **Foydalanuvçilar** — yangi xodim yarating, pastdagi *Xodim profili* blokida:
   - **Rol** — `Boş ijtimoiy` yoki `Reestr tizimi`
   - **Taşkilot** — yuqorida yaratganingiz
   - **Ism / Familiya** — imzo blokidagi "Ijroçi: I.Familya" şundan olinadi

---

## Işga tuşiriş (production)

### 1. Muhit

`.env` faylini töldiring:

```ini
DJANGO_DEBUG=False
DJANGO_SECRET_KEY=<yangi tasodifiy kalit>
DJANGO_ALLOWED_HOSTS=ihma.uz,www.ihma.uz
DJANGO_CSRF_TRUSTED_ORIGINS=https://ihma.uz,https://www.ihma.uz
DJANGO_HTTPS=True
```

`DJANGO_DEBUG=False` bölganda `DJANGO_SECRET_KEY` va `DJANGO_ALLOWED_HOSTS`
**majburiy** — ularsiz dastur ataylab işga tuşmaydi.

### 2. Tayyorlaş

```bash
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py check --deploy
```

### 3. Server

```bash
# Linux / macOS
gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 3

# Windows
pip install waitress
waitress-serve --port=8000 config.wsgi:application
```

Statik fayllarni WhiteNoise uzatadi — nginx uçun alohida `location /static/`
sozlaş şart emas.

### 4. Zaxira nusxa

Saqlanişi kerak bölgan uçta narsa:

```
db.sqlite3        # barça arizalar, xatlar va hujjatlar
Shablons/         # tahrirlangan .docx şablonlar
.env              # sozlamalar (SECRET_KEY!)
```

---

## Kengaytmani örnatiş

1. Chrome → `chrome://extensions` → **Developer mode** yoqing
2. **Load unpacked** → `extension/` papkasini tanlang

Reestr tizimi manzili endi sozlaş talab qilmaydi — kengaytma doim
`https://xatihmauz.pythonanywhere.com` ga töldiradi (kodda qattiq yozilgan:
`extension/background.js` dagi `LETTER_HOST`).

Işlatiş: `sr.ihma.uz` da arizani oçing → kengaytma belgisini bosing →
**Töldiriş**. Şablon ariza holatiga (`statusId`) qarab avtomatik tanlanadi.
Xat avtomatik yuborilmaydi — tekşirib, özingiz saqlaysiz.

---

## Foydali buyruqlar

```bash
python manage.py test core              # barça sinovlar (40 ta)
python manage.py reestr_shablon --force # reestr şablonlarini tiklaş
python manage.py xizmat_shablon --force # xizmat şablonlarini tiklaş
python manage.py xat_reestrga_kochir    # eski "xat" bazasini "reestr" ga köçiriş
```

> `--force` qölda kiritilgan tahrirlarni öçiradi.

### Eski versiyadan yangilaş

`xat` ilovasi `reestr` deb qayta nomlangan. Eski bazangiz bölsa,
**migratsiyadan oldin**:

```bash
python manage.py xat_reestrga_kochir --dry-run   # nima özgarişini köriş
python manage.py xat_reestrga_kochir
python manage.py migrate
```

Buyruq özini tekşiradi — yangi bazada heç narsa qilmaydi.

---

## Loyiha tuzilmasi

```
xatihmauz/
├── config/            # sozlamalar, URL'lar, xato sahifalari
├── core/              # "Boş ijtimoiy": arizalar + xizmat hujjatlari
│   ├── docx_utils.py    # ikkala tizim uçun umumiy .docx quroli
│   ├── docx_export.py   # ariza -> .docx
│   ├── xizmat_export.py # xizmat hujjati -> .docx
│   ├── reasons.py       # rad etiş sabablari (VM 462-son)
│   ├── talabnoma.py     # tashkilot/yordam tavsiyalari (VM 539-son)
│   └── text_utils.py    # kiritişni özi töğrilaş (sana, pul, kirilça)
├── reestr/            # "Reestr tizimi": xatlar
│   ├── docx_templates.py # şablondan xat yasaş
│   ├── docx_generator.py # zaxira: kodda xat quriş
│   └── letter_text.py    # brauzerdagi köriniş (.docx bilan bir xil matn)
└── Shablons/          # BARÇA .docx şablonlar (Ariza / reeystr / xizmat)
```

## Huquqiy asoslar

| Qaror | Nimada işlatiladi |
|---|---|
| VM 2025-yil 23-iyul **462-son** | "Saxovat va kömak" arizalari va rad sabablari |
| VM 2026-yil 29-yanvar **35-son** | Reestr tizimi xatlaridagi Nizom iqtiboslari |
| VM 2023-yil 7-oktabr **539-son** | Talabnoma va undagi yordam turlari |
| ÖRQ-445-son | Muddat söraş xati (28-modda) va şikoyat huquqi |

> Şablonlardagi qaror raqamlari va bandlarini amaldagi tahrir bilan
> soliştirib turing — ular `.docx` fayllarda, Wordda tahrirlanadi.
