// REG_HOST/API_BASE — haqiqiy tizim (sr.ihma.uz), faqat öqiş uçun.
// Reestr tizimi (özimizning Django ilovamiz) manzili har doim şu — endi
// sozlanmaydi (avval popup orqali özgartiriş mumkin edi, lekin bu ikki
// faylda ikkita mustaqil DEFAULT_LETTER_HOST doimiysi orqali amalga
// oşirilgan edi va ular mos kelmay qolgan holat haqiqiy xatoga sabab
// bölgan — şuning uçun endi bitta qattiq yozilgan manzil işlatiladi).
const LETTER_HOST = "https://xatihmauz.pythonanywhere.com";
const REG_HOST = "https://sr.ihma.uz";

// Xat yaratiş sahifasi "/reestr/create/" (Django URL tuzilişi:
// config/urls.py -> "reestr/" -> reestr/urls.py -> "create/"). Sahifaga kiriş
// login talab qiladi (reestr_talab) — foydalanuvçi allaqaçon şu saytga
// tizimga kirgan bölişi kerak (xuddi sr.ihma.uz'da bölgani kabi).
const LETTER_CREATE_PATH = "/reestr/create";

// Django login sahifasi — bu yerga tuşib qolsak, xodim tizimga kirmagan.
const LETTER_LOGIN_PATH = "/login";

const LETTER_ORIGIN_URL = new URL(LETTER_HOST);
const LETTER_ORIGIN = {
  hostname: LETTER_ORIGIN_URL.hostname,
  port: LETTER_ORIGIN_URL.port,
  protocol: LETTER_ORIGIN_URL.protocol,
};

const REG_ORIGIN_URL = new URL(REG_HOST);
const REG_ORIGIN = { hostname: REG_ORIGIN_URL.hostname, port: REG_ORIGIN_URL.port };
const API_BASE = `${REG_HOST}/api`;

// sr.ihma.uz javob bermay qolsa, kengaytma çeksiz kutib qolmasligi kerak —
// har bir sörov şu muddatdan keyin bekor qilinadi.
const API_TIMEOUT_MS = 20000;

function waitForTabComplete(tabId, timeoutMs = 20000) {
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => {
      chrome.tabs.onUpdated.removeListener(listener);
      reject(new Error("Sahifa yuklanişi kutilgan vaqtda tugamadi"));
    }, timeoutMs);

    function listener(tabId_, changeInfo) {
      if (tabId_ === tabId && changeInfo.status === "complete") {
        clearTimeout(timer);
        chrome.tabs.onUpdated.removeListener(listener);
        resolve();
      }
    }
    chrome.tabs.onUpdated.addListener(listener);

    chrome.tabs.get(tabId, (tab) => {
      if (chrome.runtime.lastError) return;
      if (tab && tab.status === "complete") {
        clearTimeout(timer);
        chrome.tabs.onUpdated.removeListener(listener);
        resolve();
      }
    });
  });
}

// Generic: find an already-open tab matching `matchFn(tabUrl)`, or open a
// new one at `createUrl`. Either way, focuses/activates it and waits for it
// to finish loading before returning its id.
async function findOrOpenTab(matchFn, createUrl) {
  const tabs = await chrome.tabs.query({});
  const candidates = tabs.filter((t) => t.url && matchFn(t.url));

  // Multiple matching tabs can be open at once (leftovers from earlier
  // testing, an /admin tab on the same origin, etc). Prefer the one the
  // user is actually looking at right now, then the most recently used one
  // — never just "whichever chrome.tabs.query happened to list first".
  candidates.sort((a, b) => {
    if (a.active !== b.active) return a.active ? -1 : 1;
    return (b.lastAccessed || 0) - (a.lastAccessed || 0);
  });
  const match = candidates[0];

  if (match) {
    await chrome.tabs.update(match.id, { active: true });
    await chrome.windows.update(match.windowId, { focused: true });
    if (match.status !== "complete") {
      await waitForTabComplete(match.id);
    }
    return match.id;
  }

  const newTab = await chrome.tabs.create({ url: createUrl, active: true });
  await waitForTabComplete(newTab.id);
  return newTab.id;
}

// Extracts the applicationId from a "/applications/<id>" detail-page URL, or
// null if the URL isn't on that page. sr.ihma.uz is a client-routed SPA:
// the id lives in the PATH (unlike the old system, which used ?id=... on
// "/registration/details/view").
function parseRegistrationId(url) {
  try {
    const u = new URL(url);
    if (u.hostname !== REG_ORIGIN.hostname || u.port !== REG_ORIGIN.port) return null;
    // Qat'iy "yöl ANIQ /applications/<raqam> bilan tugaşi kerak" (oldingi
    // $ bilan tugaydigan qoida) endi işlatilmaydi — sr.ihma.uz manzil
    // oxiriga qöşimça bölim/parametr qöşsa (masalan
    // "/applications/123/baholaş" yoki "/applications/123?tab=...") ham
    // ID baribir topilişi uçun faqat BOŞLANIŞI şu shablonga mos
    // kelişi talab qilinadi.
    const m = u.pathname.match(/^\/applications\/(\d+)(?:\/|$)/);
    return m ? m[1] : null;
  } catch {
    return null;
  }
}

// Looks across all open tabs for one already sitting on an application
// detail page and returns its applicationId. Multiple such tabs can be open
// at once — prefer the one the user is actually looking at right now, then
// the most recently used one (same tie-break as findOrOpenTab).
async function findOpenRegistrationApplicationId() {
  const tabs = await chrome.tabs.query({});
  const matches = tabs
    .map((t) => ({ tab: t, id: t.url ? parseRegistrationId(t.url) : null }))
    .filter((m) => m.id);

  if (!matches.length) return null;

  matches.sort((a, b) => {
    if (a.tab.active !== b.tab.active) return a.tab.active ? -1 : 1;
    return (b.tab.lastAccessed || 0) - (a.tab.lastAccessed || 0);
  });

  return matches[0].id;
}

// sr.ihma.uz keeps its access token in an httpOnly "Authorization"
// cookie (unlike the old system, which kept a plain, JS-readable token in
// sessionStorage) — so it can't be read via a content script anymore. The
// chrome.cookies API can read it directly, from the background service
// worker, without needing any tab open at all.
//
// ihma.uz'da bir neçta sub-domen bor (sr.ihma.uz, imp.ihma.uz, ins.sr.ihma.uz
// va boşqalar), har biri özining "Authorization" nomli cookie'sini
// örnatişi mumkin. Agar ulardan biri cookie'sini butun ".ihma.uz"
// domeniga (sub-domenidan mustaqil) örnatgan bölsa, u sr.ihma.uz'ga
// sörov yuborilganda ham qöşilib ketişi mumkin edi. Şuning uçun
// olingan cookie'ning domeni ANIQ "sr.ihma.uz" ekanligi tekşiriladi —
// boşqaça bölsa, tokendan foydalaniş örniga aniq xato körsatiladi
// (chrome.cookies.getAll() bu Chrome versiyasida url-filter bilan doim
// böş natija qaytargani uçun işlatilmadi — get() esa işonçli işlaydi,
// faqat domenni qölda tasdiqlaş kerak).
// Ba'zan (masalan bir neçta Set-Cookie javobi ustma-ust tuşganda yoki
// brauzer/proksi öziga xos holatida) cookie qiymati IKKITA token
// birlaşgan holda kelişi mumkin — masalan böş joy, ";" yoki boshqa
// ajratuvçi bilan qöşilib ketgan. Haqiqiy JWT har doim uçta nuqta bilan
// ajratilgan segmentdan iborat (header.payload.signature) — şu şaklga
// mos keladigan segmentlar orasidan ENG QISQASI (ya'ni haqiqiy, bitta
// töliq token) tanlanadi.
function extractJwtCandidates(rawValue) {
  const parts = String(rawValue || "").split(/[\s;,]+/).filter(Boolean);
  const jwtLike = parts.filter((c) => c.split(".").length === 3);
  return jwtLike.length ? jwtLike : [String(rawValue || "")];
}

// Token haqiqatan işlaydimi — engil, autentifikatsiya talab qiladigan
// sörov (GetProfileData) bilan tekşiriladi. Uzunlikka qarab taxmin
// QILINMAYDI (qaysi biri "töğri" ekanini oldindan bilib bölmaydi —
// ba'zan qisqasi, ba'zan uzunroği haqiqiy token bölişi mumkin), faqat
// haqiqatan işlaşiga qarab tanlanadi.
async function tokenIshlaydimi(token) {
  try {
    const res = await fetch(`${API_BASE}/User/GetProfileData`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    return res.ok;
  } catch {
    return false;
  }
}

// ihma.uz'da BIR VAQTNING ÖZIDA ikkita "Authorization" cookie turişi
// mumkin ekanligi aniqlandi (DevTools orqali tasdiqlangan): biri aynan
// sr.ihma.uz'ga (host-only, tor), ikkinçisi butun ".ihma.uz"ga (keng,
// boshqa subdomen — masalan ins.sr.ihma.uz — ham örnatgan/yangilagan
// bölişi mumkin). `chrome.cookies.get()` ikkalasidan FAQAT bittasini
// qaytaradi va qaysi birini tanlaşi kafolatlanmagan — şuning uçun
// `getAll()` bilan HAMMASI olinadi va orasidan eng tor kölamlisi
// (host-only, aynan sr.ihma.uz) qölda tanlanadi.
function eng_mos_cookieni_tanlash(cookies) {
  const nomzodlar = cookies.filter((c) => {
    const domen = c.domain.replace(/^\./, "");
    return REG_ORIGIN.hostname === domen || REG_ORIGIN.hostname.endsWith("." + domen);
  });
  if (!nomzodlar.length) return null;
  // Ball: host-only + aynan sr.ihma.uz ikkalasi ham bölsa eng yuqori ball —
  // şunday cookie faqat sr.ihma.uz'ning özi tomonidan örnatilgan bölişi
  // MUMKIN (RFC 6265 — boshqa host buni soxtalaştira olmaydi).
  nomzodlar.sort((a, b) => {
    const ball = (c) =>
      (c.hostOnly ? 2 : 0) + (c.domain.replace(/^\./, "") === REG_ORIGIN.hostname ? 1 : 0);
    return ball(b) - ball(a);
  });
  return nomzodlar[0];
}

async function getAuthTokenFromCookie() {
  // `getAll({url})` ba'zi Chrome versiyalarida doim böş natija qaytargani
  // uçun (avval sinab körilgan), faqat `name` böyiça söraladi va mos
  // domenlar özimiz tomonidan filtrlanadi. Agar bu ham böş qaytsa (eski
  // muammo takrorlansa), yagona natija beradigan `get()`ga qaytiladi —
  // kengaytma şu holatda ham butunlay işlamay qolmasligi uçun.
  let cookie = null;
  try {
    const hammasi = await chrome.cookies.getAll({ name: "Authorization" });
    cookie = eng_mos_cookieni_tanlash(hammasi || []);
  } catch {
    cookie = null;
  }
  if (!cookie) {
    cookie = await chrome.cookies.get({ url: `${REG_HOST}/`, name: "Authorization" });
  }

  if (!cookie || !cookie.value) {
    throw new Error(
      "sr.ihma.uz sessiyasi topilmadi. Öşa saytda avval tizimga kiring."
    );
  }
  const cookieDomeni = cookie.domain.replace(/^\./, "");
  if (cookieDomeni !== REG_ORIGIN.hostname && !cookie.hostOnly) {
    // Faqat sr.ihma.uz'ga xos, host-only cookie topilmadi — qolgani
    // (masalan ".ihma.uz" darajasidagi umumiy cookie) boshqa subdomenga
    // tegişli bölişi mumkin, token notöğri bölib çiqişi mumkin.
    throw new Error(
      `Faqat sr.ihma.uz'ga xos sessiya topilmadi (mavjud cookie domeni: ` +
      `${cookie.domain}) — token ihma.uz'ning boşqa sahifasi (masalan ` +
      "boşqa subdomen) bilan aralaşib qolgan bölişi mumkin. Boşqa " +
      "ihma.uz sahifalaridan çiqib, faqat sr.ihma.uz'da qaytadan tizimga " +
      "kiring."
    );
  }

  const candidates = extractJwtCandidates(cookie.value);
  if (candidates.length === 1) {
    return candidates[0];
  }

  // Cookie qiymatida bir neçta (JWT şaklidagi) nomzod bor — har birini
  // navbati bilan HAQIQIY sörov bilan sinab, işlaydiganini tanlaymiz.
  for (const candidate of candidates) {
    if (await tokenIshlaydimi(candidate)) {
      return candidate;
    }
  }
  // Heç biri tasdiqlanmasa ham birinçisini qaytaramiz — keyingi haqiqiy
  // sörov baribir aniq ("sessiya tugagan") xato bilan muvaffaqiyatsiz
  // tugaydi, bu yerda jim qoliş notöğri bölardi.
  return candidates[0];
}

// Runs inside the letter page. Clicks the template card matching `template`
// so the page's own selectTemplate() runs (shows the right fields section,
// same as if the user had clicked it). Returns whether a matching card was
// found, so the caller can surface an error if the page markup ever changes.
function clickTemplateCard(template) {
  const card = document.querySelector(`.tpl-opt[data-template="${template}"]`);
  if (card) card.click();
  return !!card;
}

function findOrOpenLetterTab() {
  return findOrOpenTab((url) => {
    try {
      const u = new URL(url);
      if (u.hostname !== LETTER_ORIGIN.hostname || u.port !== LETTER_ORIGIN.port) return false;
      // Only the actual create/edit form page has the template selector —
      // exclude other pages on the same origin (dashboard, login, ariza app).
      const path = u.pathname.replace(/\/+$/, "") || "/";
      return path === LETTER_CREATE_PATH;
    } catch {
      return false;
    }
  }, `${LETTER_HOST}${LETTER_CREATE_PATH}/`);
}

// Tab yuklangaç, haqiqatan xat formasida turibmizmi? Django login talab
// qilsa, /login/ ga yönaltiradi — bunda "shablon kartasi topilmadi" degan
// çalğituvçi xato örniga aniq sabab aytiladi.
async function ensureLetterPageReady(tabId) {
  const tab = await chrome.tabs.get(tabId);
  let path = "";
  try {
    path = new URL(tab.url || "").pathname.replace(/\/+$/, "") || "/";
  } catch {
    path = "";
  }
  if (path.startsWith(LETTER_LOGIN_PATH)) {
    throw new Error(
      "Reestr tizimiga kirilmagan. Oçilgan sahifada login qiling va qaytadan urinib köring."
    );
  }
  if (path !== LETTER_CREATE_PATH) {
    throw new Error(
      `Xat yaratiş sahifasi oçilmadi (${tab.url || "manzil noma'lum"}). ` +
      "Popup'dagi server manzili töğriligini tekşiring."
    );
  }
}

function normalizeDateForInput(value) {
  if (!value) return "";
  const s = String(value).trim();
  let m = s.match(/^(\d{4})-(\d{2})-(\d{2})/);
  if (m) return `${m[1]}-${m[2]}-${m[3]}`;
  m = s.match(/^(\d{1,2})[.\/-](\d{1,2})[.\/-](\d{4})/);
  if (m) {
    const d = m[1].padStart(2, "0");
    const mo = m[2].padStart(2, "0");
    return `${m[3]}-${mo}-${d}`;
  }
  return "";
}

// ============================================================
// AUTOFILL (Django xat formasini töldiriş, /reestr/create/)
// Runs inside the target page. Must be self-contained apart from the
// `payload` argument.
// ============================================================
function fillLetterForm(payload) {
  function setVal(id, value) {
    const el = document.getElementById(id);
    if (!el || value === undefined || value === null || value === "") return false;
    el.value = value;
    el.dispatchEvent(new Event("input", { bubbles: true }));
    el.dispatchEvent(new Event("change", { bubbles: true }));
    return true;
  }
  const filled = {
    arizaID: false, arizaMaqsadi: false, arizaVaqti: false, isQayta: false,
    tizimSababi: false, radTizimSababi: false, avtoRad: 0, uyRad: 0, rasmiyRad: 0, uydaEmasRad: false,
    tasdiqSanasi: false, tolovSanasi: false, tolovSum: false, kartaRaqami: false,
  };

  filled.arizaID = setVal("arizaID", payload.arizaID);
  filled.arizaMaqsadi = setVal("arizaMaqsadi", payload.arizaMaqsadi);
  filled.arizaVaqti = setVal("arizaVaqti", payload.arizaVaqti);

  if (payload.isQayta === true || payload.isQayta === false) {
    const radio = document.getElementById(payload.isQayta ? "isQaytaHa" : "isQaytaYoq");
    if (radio) {
      radio.checked = true;
      radio.dispatchEvent(new Event("change", { bubbles: true }));
      filled.isQayta = true;
    }
  }

  // "Rad etiş" — tizim özi hisoblab bergan xulosa matni (mavjud bölsa)
  // avtomatik qöyiladi va "Tizim tomonidan aniqlangan sabab" katakçasi
  // avtomatik belgilanadi (qarang: runRadFill).
  if (payload.radTizimSababi !== undefined) {
    if (payload.radTizimSababi) {
      const toggle = document.getElementById("tizimSababiToggle");
      if (toggle) {
        toggle.checked = true;
        toggle.dispatchEvent(new Event("change", { bubbles: true }));
      }
    }
    filled.radTizimSababi = setVal("radTizimSababiMatni", payload.radTizimSababi);
  }

  // Avtomobil va köçmas mulk — sr.ihma.uz API'si (Eligibility/GetBySummary
  // -> members[].vehicles[]/properties[]) bularni TÖLIQ strukturaviy
  // körinişda beradi (yil/rusum/davlat raqami, manzil/kadastr raqami),
  // şuning uçun avval öylanganidek qölda emas, töğridan-töğri
  // avtomatik töldiriladi. create.html'dagi butun skript IIFE içiga
  // öralgan bölgani uçun addAvtoRad()/addUyRad() haqiqiy global EMAS —
  // şuning uçun create.html ularni ataylab window.__ihmaFillAvtoRad /
  // window.__ihmaFillUyRad orqali taşqariga çiqarib qöygan, şular
  // işlatiladi (şunda dinamik guruh UI'si ham, xodim qölda
  // qöşganidek, töğri şaklda çiqadi).
  if (Array.isArray(payload.avtoRad) && payload.avtoRad.length) {
    if (typeof window.__ihmaFillAvtoRad === "function") {
      window.__ihmaFillAvtoRad(payload.avtoRad);
      filled.avtoRad = payload.avtoRad.length;
    }
  }
  if (Array.isArray(payload.uyRad) && payload.uyRad.length) {
    if (typeof window.__ihmaFillUyRad === "function") {
      window.__ihmaFillUyRad(payload.uyRad);
      filled.uyRad = payload.uyRad.length;
    }
  }
  if (Array.isArray(payload.rasmiyRad) && payload.rasmiyRad.length) {
    if (typeof window.__ihmaFillRasmiyRad === "function") {
      window.__ihmaFillRasmiyRad(payload.rasmiyRad);
      filled.rasmiyRad = payload.rasmiyRad.length;
    }
  }
  if (payload.uydaEmasRad) {
    const cb = document.getElementById("uydaEmasRad");
    if (cb) {
      cb.checked = true;
      filled.uydaEmasRad = true;
    }
  }

  // "Tölov töxtatilgan" — bitta tayyor sabab matni (tizim özi hisoblab
  // bergan xulosa) erkin matn maydoniga qöyiladi (qarang: runToxtatilganFill).
  if (payload.tizimSababi !== undefined) {
    filled.tizimSababi = setVal("tizimSababiMatni", payload.tizimSababi);
  }

  // "Tasdiqlaş" — tölov ma'lumotlari (qarang: runTasdiqlandiFill).
  filled.tasdiqSanasi = setVal("tasdiqSanasi", payload.tasdiqSanasi);
  filled.tolovSanasi = setVal("tolovSanasi", payload.tolovSanasi);
  filled.tolovSum = setVal("tolovSum", payload.tolovSum);
  filled.kartaRaqami = setVal("kartaRaqami", payload.kartaRaqami);

  return { filled };
}

async function fillLetterCommonFields(letterTabId, letterPayload) {
  const fillInjection = await chrome.scripting.executeScript({
    target: { tabId: letterTabId },
    world: "MAIN",
    func: fillLetterForm,
    args: [letterPayload],
  });
  return fillInjection && fillInjection[0] && fillInjection[0].result;
}

// ============================================================
// sr.ihma.uz API OQIMI
// ============================================================
async function apiFetch(url, token, { method = "GET", body } = {}) {
  // AbortController'siz javob bermayotgan server kengaytmani muzlatib
  // qöyardi: badge "..." da qotib qolar, foydalanuvçi nima bölayotganini
  // bilmasdi.
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), API_TIMEOUT_MS);

  let res;
  try {
    res = await fetch(url, {
      method,
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
      },
      body: body ? JSON.stringify(body) : undefined,
      signal: controller.signal,
    });
  } catch (err) {
    if (err.name === "AbortError") {
      throw new Error(
        `Server ${API_TIMEOUT_MS / 1000} soniyada javob bermadi. ` +
        "Internet aloqasini yoki sr.ihma.uz işlayotganini tekşiring."
      );
    }
    throw new Error(`Serverga ulanib bölmadi: ${err.message}`);
  } finally {
    clearTimeout(timer);
  }

  // 401 va 403 ikki xil sabab: 401 — token haqiqatan yaroqsiz/eskirgan
  // (qaytadan kiriş kerak). 403 — token yaroqli, lekin şu hisobda öşa
  // amal (masalan "Moslik baholaş" bölimini köriş) uçun ruxsat yöq —
  // bu sessiya emas, balki ROL/RUXSAT masalasi (sr.ihma.uz'da
  // administratorga murojaat qiliş kerak). Ikkalasini bitta "sessiya
  // tugagan" deb körsatiş çalğituvçi edi — xodim hali tizimga kirgan
  // bölsa ham şu xabarni körib çalkaşib qolgan holat aynan şu edi.
  if (res.status === 401) {
    throw new Error(
      "sr.ihma.uz sessiyasi tugagan. Öşa sahifada qaytadan tizimga kiring."
    );
  }
  if (res.status === 403) {
    throw new Error(
      `sr.ihma.uz sizning hisobingizga bu amal uçun ruxsat bermadi ` +
      `(${new URL(url).pathname}). Bu sessiya tugaşi emas — hisobingizda ` +
      `kerakli bölimga (masalan "Moslik baholaş") kiriş huquqi yöqligi ` +
      `mumkin. sr.ihma.uz administratoriga murojaat qiling.`
    );
  }
  if (!res.ok) {
    throw new Error(`API xatolik: HTTP ${res.status} (${new URL(url).pathname})`);
  }

  try {
    return await res.json();
  } catch {
    throw new Error(`Server tuşunarsiz javob qaytardi: ${new URL(url).pathname}`);
  }
}

// Uçala "oddiy" shablon (Tasdiqlaş/Tayinlaş/Ariza kiritilgan) ham faqat
// "Asosiy ma'lumotlar" (Ariza raqami/maqsadi/sanasi) talab qiladi —
// Application/Get javobi buni töğridan-töğri beradi, alohida
// dastur/nom qidiruvi kerak emas (eski tizimda SocialProgramme röyxatidan
// programmeId orqali qidirilardi).
function commonLetterPayload(registration) {
  return {
    arizaID: registration.id != null ? String(registration.id) : "",
    arizaMaqsadi: registration.programmeName || "",
    arizaVaqti: normalizeDateForInput(registration.applicationDate),
  };
}

async function runCommonFieldsFill(template, letterTabId, registration) {
  const payload = commonLetterPayload(registration);
  const fillReport = await fillLetterCommonFields(letterTabId, payload);
  return { template, payload, fillReport };
}

// Joriy (isCurrent) baholaş xulosasini (Eligibility/GetBySummary) öqiydi —
// "rad" va "toxtatilgan" ikkalasi ham şu manbadan foydalanadi, faqat undan
// olingan ma'lumotni har biri boşqaça işlatadi (pastga qarang).
async function fetchCurrentSummary(id, token) {
  const revisions = await apiFetch(
    `${API_BASE}/Eligibility/GetRevisionsByApplication?applicationId=${encodeURIComponent(id)}`,
    token
  );
  const current = (revisions || []).find((r) => r.isCurrent) || (revisions || [])[0];
  if (!current) return null;
  return apiFetch(
    `${API_BASE}/Eligibility/GetBySummary?applicationId=${encodeURIComponent(id)}&summaryId=${current.id}`,
    token
  );
}

// summary.members[].vehicles[]/properties[] — sr.ihma.uz bularni TÖLIQ
// strukturaviy körinişda beradi (yil/rusum/davlat raqami, manzil/kadastr
// raqami), şuning uçun avval öylanganidek qölda emas, töğridan-töğri
// olib, Django formasidagi avtoRad/uyRad dinamik guruhlariga aylantiriladi.
// Mulk "isResidential: false" bölsa — bu Nizomning 33-band "b" qismidagi
// ALOHIDA asos ("daromad olib keluvçi ... noturar joylar"), oddiy
// köçmas mulkdan farqli — şuning uçun manzilga "(noturar joy)" deb
// aniq belgilab qöyiladi (joriy forma tuzilişida alohida maydon yöq,
// lekin matnda farq yöqolib ketmasligi kerak).
function extractAvtoUy(summary) {
  const avtoRad = [];
  const uyRad = [];
  const seenAvto = new Set();
  const seenUy = new Set();
  const members = (summary && summary.members) || [];
  members.forEach((m) => {
    (m.vehicles || []).forEach((v) => {
      if (seenAvto.has(v.id)) return;
      seenAvto.add(v.id);
      avtoRad.push({
        avtoYil: v.yearOfManufacture != null ? String(v.yearOfManufacture) : "",
        avtoModel: v.model || "",
        avtoRaqam: v.regNo || "",
      });
    });
    (m.properties || []).forEach((p) => {
      if (seenUy.has(p.id)) return;
      seenUy.add(p.id);
      const manzil = p.isResidential === false
        ? `${p.addressText || ""} (noturar joy${p.propertyTypeName ? ", " + p.propertyTypeName : ""})`
        : (p.addressText || "");
      uyRad.push({ uyManzil: manzil, uyKadastr: p.cadastreNo || "" });
    });
  });
  return { avtoRad, uyRad };
}

// "2026-07-01".."2026-09-30" -> "Iyul-Sentyabr, 2026" (bir oy bölsa "Iyul, 2026").
function davrMatni(incomeWindow) {
  const m1 = String((incomeWindow && incomeWindow.start) || "").match(/^(\d{4})-(\d{2})/);
  const m2 = String((incomeWindow && incomeWindow.end) || "").match(/^(\d{4})-(\d{2})/);
  if (!m1 || !m2) return "";
  // Xat matnidagi imlo (docx_generator.MONTHS): "sentyabr", "oktyabr".
  const OYLAR = ["Yanvar", "Fevral", "Mart", "Aprel", "May", "Iyun", "Iyul",
    "Avgust", "Sentyabr", "Oktyabr", "Noyabr", "Dekabr"];
  const a = OYLAR[Number(m1[2]) - 1];
  const b = OYLAR[Number(m2[2]) - 1];
  if (!a || !b) return "";
  return a === b && m1[1] === m2[1] ? `${a}, ${m1[1]}` : `${a}-${b}, ${m2[1]}`;
}

// Har bir oila a'zosining 0 dan katta daromad manbalari (income.items[]) —
// rasmiy iş haqi, pensiya, yakka tartibdagi tadbirkor daromadi, şartli
// hisoblangan (normativ) daromadlar va h.k. Tizimdagi summa BARÇA davr
// (incomeWindow, odatda 3 oy) böyiça jami; Nizomning 18-bandiga köra
// hisob örtaça OYLIK böyiça yuritilgani uçun summa oylar soniga
// bölinadi (tekşirildi: jami/oila a'zolari/3 = perCapitaIncome).
// Tizim daromad manbaining tashkilot nomini bermaydi (faqat tur va summa),
// şuning uçun "tashkilot" böş qoldiriladi va "turi" işlatiladi.
function extractRasmiyDaromad(summary) {
  const out = [];
  const months = (summary && summary.assessment && summary.assessment.incomeWindow
    && summary.assessment.incomeWindow.months) || 3;
  const davri = davrMatni(summary && summary.assessment && summary.assessment.incomeWindow);
  ((summary && summary.members) || []).forEach((m) => {
    ((m.income && m.income.items) || []).forEach((it) => {
      const amount = Number(it.amount) || 0;
      if (amount <= 0) return;
      out.push({
        egasi: m.fullName || "",
        miqdori: String(Math.round(amount / months)),
        tashkilot: "",
        davri,
        turi: it.code === "OFFICIAL_INCOME" ? "" : (it.name || ""),
      });
    });
  });
  return out;
}

function failedCheckCodes(summary) {
  const checks = (summary && summary.household && summary.household.checks) || [];
  return new Set(checks.filter((c) => c.passed === false).map((c) => c.code));
}

// "Rad etiş" — tizim özi hisoblab bergan umumiy xulosa matni avtomatik
// qöyiladi, avtomobil/köçmas mulk esa sr.ihma.uz'dagi haqiqiy
// (members[].vehicles[]/properties[]) ma'lumotlar asosida töliq
// avtomatik töldiriladi (qarang: extractAvtoUy). Rasmiy/norasmiy
// daromad ("rasmiyRad"/"norasmiyRad") — tizim API'sida bu ikkisi uçun
// alohida tuzilgan ma'lumot (egasi/tashkilot/miqdor, yoki norasmiy
// bandlik turi) topilmadi — Nizomning 15-bandiga köra bular ijtimoiy
// xodimning öz sörovnomasida (savolnoma) qayd etiladi, standart
// baholaş API orqali oçiq emas — şuning uçun bular hamon qölda
// kiritiladi.
async function runRadFill(id, letterTabId, registration, statusCode, token) {
  const payload = {
    ...commonLetterPayload(registration),
    isQayta: statusCode === "RECHECK_REJECTED",
    radTizimSababi: "",
    avtoRad: [],
    uyRad: [],
    rasmiyRad: [],
    uydaEmasRad: false,
  };

  try {
    const summary = await fetchCurrentSummary(id, token);
    payload.radTizimSababi = (summary && summary.assessment && summary.assessment.rejectReasonText) || "";
    // Faqat HAQIQATAN ötmagan mezonlarga tegişli bölimlar töldiriladi:
    // masalan daromad böyiça rad etilgan oilada bitta (ruxsat etilgan)
    // avtomobil bölsa, u "avtomobil sababli rad" deb xatga tuşmasligi kerak.
    const failed = failedCheckCodes(summary);
    const { avtoRad, uyRad } = extractAvtoUy(summary);
    if (failed.has("HH_NEW_VEHICLES_CHECK") || failed.has("HH_VEHICLES_CHECK")) payload.avtoRad = avtoRad;
    if (failed.has("HH_PROPERTIES_CHECK")) payload.uyRad = uyRad;
    if (failed.has("HH_INCOME_CHECK")) payload.rasmiyRad = extractRasmiyDaromad(summary);
    // "Örganiş imkoniyati mavjud emas" (ijtimoiy xodim borganda oila
    // yaşaş joyida bölmagan — Nizom 13-band) = "Uyda bölmagan".
    if (failed.has("HH_OPPORTUNITY_CHECK")) payload.uydaEmasRad = true;
  } catch (err) {
    // Ma'lumotlarni olib bölmasa ham, umumiy maydonlar baribir töldiriladi
    // — xodim sabab bölimini töliq qölda töldiradi.
  }

  const fillReport = await fillLetterCommonFields(letterTabId, payload);
  return { template: "rad", payload, fillReport };
}

// "Tölov töxtatilgan" — sr.ihma.uz'da hali doimiy kriteriy-checkbox
// xaritasi yöq (sabablar juda xilma-xil: bandlik, sörovnoma va h.k.),
// şuning uçun bu shablon hamon tizimning tayyor jumlasini
// (assessment.rejectReasonText) töğridan-töğri erkin matn maydoniga
// qöyadi (qarang: reestr/templates/reestr/create.html "toxtatilganFields").
async function runToxtatilganFill(id, letterTabId, registration, token) {
  const payload = { ...commonLetterPayload(registration), tizimSababi: "" };

  try {
    const summary = await fetchCurrentSummary(id, token);
    payload.tizimSababi = (summary && summary.assessment && summary.assessment.rejectReasonText) || "";
  } catch (err) {
    // Sabab matnini olib bölmasa ham, umumiy maydonlar baribir töldiriladi.
  }

  const fillReport = await fillLetterCommonFields(letterTabId, payload);
  return { template: "toxtatilgan", payload, fillReport };
}

// ============================================================
// TASDIQLAŞ — tölov ma'lumotlari
// ============================================================
const UZ_OYLAR = [
  "Yanvar", "Fevral", "Mart", "Aprel", "May", "Iyun",
  "Iyul", "Avgust", "Sentabr", "Oktabr", "Noyabr", "Dekabr",
];

// "2026-09-25T10:19:55.183" -> "2026, Sentabr" (Django tarafidagi
// parse_year_month() kutayotgan "YYYY, OyNomi" formati — qarang:
// reestr/docx_generator.py).
function formatYearMonth(isoDateStr) {
  const m = String(isoDateStr || "").match(/^(\d{4})-(\d{2})-\d{2}/);
  if (!m) return "";
  const monthIdx = Number(m[2]) - 1;
  if (monthIdx < 0 || monthIdx > 11) return "";
  return `${m[1]}, ${UZ_OYLAR[monthIdx]}`;
}

// Ariza "Tasdiqlangan" (APPROVED, statusId=40) holatiga qaçon ötganini
// holatlar tarixidan topadi — bu "Tasdiqlaş sanasi" (tasdiq_davri) uçun
// aniq manba (assessment/summary'da bunday sana yöq).
// Şu bilan birga, xuddi şu tarixdan ariza QAYTA tekşiruvdan ötib
// tasdiqlanganmi (aksinça, birinçi marta örganilib tasdiqlanganmi)
// ekanligini ham aniqlaydi — bunday holatlarda tizim status yozuvining
// "note" maydoniga "Qayta tekşiruv" sözini qöşib qöyadi (real
// misolda körilgan: "Qayta tekşiruv (jamoa qarori 2026-09-12): ...").
async function fetchTasdiqlashHolati(id, token) {
  const history = await apiFetch(
    `${API_BASE}/Application/GetStatusHistory?id=${encodeURIComponent(id)}`,
    token
  );
  const rows = history || [];
  const approved = rows.find((h) => h.toStatusId === 40);
  const isQayta = rows.some((h) => /qayta tekshiruv/i.test(h.note || ""));
  return {
    tasdiqSanasi: approved ? formatYearMonth(approved.changedAt) : "",
    isQayta,
  };
}

// Arizaning tölov yozuvlarini (PayrollRegisterDetail/GetList) oladi va
// eng sönggisini (paidAt böyiça) qaytaradi. `applicationID` (katta ID)
// bu endpoint uçun boshqa endpointlardan farqli maxsus kalit nomi.
async function fetchLastPayment(id, token) {
  const data = await apiFetch(`${API_BASE}/PayrollRegisterDetail/GetList`, token, {
    method: "POST",
    body: {
      applicationID: Number(id),
      page: 1,
      pageSize: 20,
      search: "",
      sortBy: "",
      orderType: "",
    },
  });
  const rows = (data && data.rows) || [];
  if (!rows.length) return null;
  const sorted = rows.slice().sort((a, b) => new Date(a.paidAt) - new Date(b.paidAt));
  const last = sorted[sorted.length - 1];
  return {
    // "pan" — karta raqami, tizimning özi qisman berkitilgan holda beradi
    // (masalan "446614******9806") — şu körinişida işlatiladi.
    kartaRaqami: last.pan || "",
    tolovSum: last.totalSumm != null ? String(last.totalSumm) : "",
    tolovSanasi: formatYearMonth(last.paidAt),
  };
}

// "Tasdiqlaş" — umumiy maydonlardan taşqari tölov ma'lumotlarini ham
// (tasdiqlangan sana + eng sönggi tölov: karta raqami/summasi/sanasi)
// avtomatik oladi.
async function runTasdiqlandiFill(id, letterTabId, registration, token) {
  const payload = { ...commonLetterPayload(registration) };

  try {
    const holati = await fetchTasdiqlashHolati(id, token);
    payload.tasdiqSanasi = holati.tasdiqSanasi;
    payload.isQayta = holati.isQayta;
  } catch (err) {
    // Sana/holat topilmasa ham qolgan maydonlar töldiriladi.
  }

  try {
    const payment = await fetchLastPayment(id, token);
    if (payment) {
      payload.kartaRaqami = payment.kartaRaqami;
      payload.tolovSum = payment.tolovSum;
      payload.tolovSanasi = payment.tolovSanasi;
    }
  } catch (err) {
    // Tölov ma'lumotlarini olib bölmasa ham umumiy maydonlar töldiriladi
    // — xodim qolganini qölda kiritadi.
  }

  const fillReport = await fillLetterCommonFields(letterTabId, payload);
  return { template: "tasdiqlandi", payload, fillReport };
}

// sr.ihma.uz'dan kelgan holatga qarab qaysi xat shabloni mosligini aniqlaydi.
// Status kodlari (Reference/GetStatuses) eski tizimdagi bilan bir xil:
//   "APPROVED"          -> "tasdiqlandi"
//   "WAITING LIST"       -> "tayinlandi"
//   "PENDING APPROVAL"   -> "arizaKiritilgan"
//   "PAYMENT_SUSPENDED"  -> "toxtatilgan" (yangi: tölov töxtatilgan)
//   "REJECTED" / "RECHECK_REJECTED" (yoki içida "REJECT" sözi bölgan
//   boshqa variant) -> "rad"
// Heç biri mos kelmasa, eng neytral variant — "arizaKiritilgan" qaytariladi.
function decideTemplate(statusCode) {
  const code = String(statusCode || "").trim().toUpperCase();
  if (code === "APPROVED") return "tasdiqlandi";
  if (code === "WAITING LIST") return "tayinlandi";
  if (code === "PENDING APPROVAL") return "arizaKiritilgan";
  if (code === "PAYMENT_SUSPENDED") return "toxtatilgan";
  if (code.includes("REJECT")) return "rad";
  return "arizaKiritilgan";
}

// Entry point for the "Töldiriş" button. Self-sufficient given just the
// id: opens/finds the letter-create page, asks sr.ihma.uz what the
// ariza's real outcome is, clicks the matching template card on the page
// itself (so the user sees the same selection they'd have made by hand),
// then fills it from the matching source.
async function runSmartFill(id) {
  const token = await getAuthTokenFromCookie();
  const registration = await apiFetch(
    `${API_BASE}/Application/Get?id=${encodeURIComponent(id)}`,
    token
  );
  const statuses = await apiFetch(`${API_BASE}/Reference/GetStatuses`, token);
  const codeById = {};
  (statuses || []).forEach((s) => { codeById[s.id] = s.code; });
  const statusCode = codeById[registration.statusId] || "";
  const template = decideTemplate(statusCode);

  const letterTabId = await findOrOpenLetterTab();
  await ensureLetterPageReady(letterTabId);

  const cardInjection = await chrome.scripting.executeScript({
    target: { tabId: letterTabId },
    func: clickTemplateCard,
    args: [template],
  });
  const cardFound = cardInjection && cardInjection[0] && cardInjection[0].result;
  if (!cardFound) {
    throw new Error(
      `Şablon kartasi topilmadi (data-template="${template}"). ` +
      "Sahifani yangilab, qaytadan urinib köring."
    );
  }

  if (template === "rad") {
    return runRadFill(id, letterTabId, registration, statusCode, token);
  }
  if (template === "toxtatilgan") {
    return runToxtatilganFill(id, letterTabId, registration, token);
  }
  if (template === "tasdiqlandi") {
    return runTasdiqlandiFill(id, letterTabId, registration, token);
  }
  return runCommonFieldsFill(template, letterTabId, registration);
}

// ============================================================
// MESSAGE ROUTING
// ============================================================
function notifyPopup(message) {
  chrome.runtime.sendMessage(message, () => {
    // No popup listening right now — ignore "Receiving end does not exist".
    void chrome.runtime.lastError;
  });
}

chrome.runtime.onMessage.addListener((message, _sender, sendResponse) => {
  if (!message) return;

  if (message.type === "GET_ACTIVE_APPLICATION_ID") {
    findOpenRegistrationApplicationId().then((id) => {
      sendResponse({ id });
    });
    return true;
  }

  if (message.type === "RUN_AUTOFILL") {
    chrome.action.setBadgeText({ text: "..." });
    chrome.action.setBadgeBackgroundColor({ color: "#f39c12" });

    runSmartFill(message.id)
      .then((result) => {
        chrome.storage.local.set({
          lastAutofillId: message.id,
          lastAutofillResult: result,
          lastAutofillError: null,
        });
        chrome.action.setBadgeText({ text: "OK" });
        chrome.action.setBadgeBackgroundColor({ color: "#2e7d32" });
        notifyPopup({ type: "AUTOFILL_DONE", id: message.id, ...result });
      })
      .catch((err) => {
        chrome.storage.local.set({
          lastAutofillId: message.id,
          lastAutofillResult: null,
          lastAutofillError: err.message,
        });
        chrome.action.setBadgeText({ text: "!" });
        chrome.action.setBadgeBackgroundColor({ color: "#c0392b" });
        notifyPopup({ type: "AUTOFILL_ERROR", id: message.id, error: err.message });
      });

    sendResponse({ started: true });
    return true;
  }
});
