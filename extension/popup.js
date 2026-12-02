const detectedEl = document.getElementById("detected");
const fillBtn = document.getElementById("fillBtn");
const statusEl = document.getElementById("status");

let lastId = null;

function showStatus(message, isError = false) {
  statusEl.textContent = message;
  statusEl.className = isError ? "error" : "ok";
}

const TEMPLATE_NOMLARI = {
  rad: "Rad etiş",
  toxtatilgan: "Tölov töxtatilgan",
  tasdiqlandi: "Tasdiqlaş",
  tayinlandi: "Tayinlaş",
  arizaKiritilgan: "Ariza kiritilgan",
};

// "Tasdiqlash" uchun avtomatik to'ldiriladigan to'lov maydonlari.
const TOLOV_MAYDON_NOMLARI = {
  tasdiqSanasi: "Tasdiqlaş sanasi",
  tolovSanasi: "Tölov sanasi",
  tolovSum: "Tölov summasi",
  kartaRaqami: "Karta raqami",
};

function describeFillResult(message) {
  const nom = TEMPLATE_NOMLARI[message.template];
  if (!nom) {
    return {
      text: `"${message.template}" şabloni uçun hali qöllab-quvvatlanmaydi.`,
      isError: true,
    };
  }

  const f = message.fillReport;
  const filled = (f && f.filled) || {};
  const parts = [];
  if (filled.arizaID) parts.push("Ariza raqami");
  if (filled.arizaMaqsadi) parts.push("Ariza Maqsadi");
  if (filled.arizaVaqti) parts.push("Ariza sanasi");
  if (filled.isQayta) parts.push("Holat");
  if (filled.tizimSababi) parts.push("Sabab matni");
  if (filled.radTizimSababi) parts.push("Tizim sababi");
  if (filled.avtoRad) parts.push(`Avtomobil (${filled.avtoRad} ta)`);
  if (filled.uyRad) parts.push(`Köçmas mulk (${filled.uyRad} ta)`);
  if (filled.rasmiyRad) parts.push(`Rasmiy daromad (${filled.rasmiyRad} ta)`);
  if (filled.uydaEmasRad) parts.push("Uyda bölmagan");
  const tolovMaydonlari = Object.keys(TOLOV_MAYDON_NOMLARI).filter((k) => filled[k]);
  tolovMaydonlari.forEach((k) => parts.push(TOLOV_MAYDON_NOMLARI[k]));

  if (!parts.length) {
    return { text: `Reestr tizimi (${nom}) oçildi, lekin heç qanday mos ma'lumot topilmadi.`, isError: true };
  }

  let ogohlantirish = "";
  if (message.template === "rad" && !filled.radTizimSababi && !filled.avtoRad && !filled.uyRad && !filled.rasmiyRad && !filled.uydaEmasRad) {
    ogohlantirish = " Avtomatik sabab topilmadi — sababni qölda kiriting.";
  } else if (message.template === "rad") {
    ogohlantirish = " Norasmiy bandlik sababi tizimdan olinmaydi — kerak bölsa qölda qöşing.";
  }
  if (message.template === "toxtatilgan" && !filled.tizimSababi) {
    ogohlantirish = " Sabab matni topilmadi — qölda kiriting.";
  }
  if (message.template === "tasdiqlandi" && !tolovMaydonlari.length) {
    ogohlantirish = " Tölov ma'lumotlari topilmadi — qölda kiriting.";
  }

  return {
    text: `Reestr tizimi (${nom}) töldirildi: ${parts.join(", ")}. Tekşirib çiqing va özingiz yuboring.${ogohlantirish}`,
    isError: false,
  };
}

// Asks the background service worker which applicationId is currently open
// on a sr.ihma.uz/applications/<id> tab. No manual id entry anymore —
// the user is expected to already have that ariza open.
function detectApplicationId() {
  return new Promise((resolve) => {
    chrome.runtime.sendMessage({ type: "GET_ACTIVE_APPLICATION_ID" }, (response) => {
      void chrome.runtime.lastError;
      resolve(response && response.id ? response.id : null);
    });
  });
}

async function init() {
  // Clear any "done" badge left from a background run.
  chrome.action.setBadgeText({ text: "" });

  const id = await detectApplicationId();
  lastId = id;

  if (!id) {
    detectedEl.textContent =
      "❌ Ariza sahifasi topilmadi. Avval sr.ihma.uz'da kerakli arizani oçing (/applications/<id>).";
    fillBtn.disabled = true;
  } else {
    detectedEl.innerHTML = `✅ Aniqlangan ID: <span class="id">${id}</span>`;
    fillBtn.disabled = false;
  }

  const stored = await chrome.storage.local.get([
    "lastAutofillId",
    "lastAutofillResult",
    "lastAutofillError",
  ]);

  // If a previous background run finished for this exact id, show it
  // immediately — this is what survives the popup being auto-closed when a
  // tab steals window focus.
  if (id && stored.lastAutofillId === id) {
    if (stored.lastAutofillResult) {
      const { text, isError } = describeFillResult(stored.lastAutofillResult);
      showStatus(text, isError);
    } else if (stored.lastAutofillError) {
      showStatus("Xatolik: " + stored.lastAutofillError, true);
    }
  }
}

fillBtn.addEventListener("click", () => {
  if (!lastId) return;
  const id = lastId;

  fillBtn.disabled = true;
  showStatus(
    "Ariza holati tekşirilmoqda, mos şablon avtomatik aniqlanmoqda va töldirilmoqda... (popup yopilib qolsa ham davom etadi, qayta oçing)"
  );

  // The actual work happens in the background service worker so it keeps
  // running even if this popup gets closed (Chrome auto-closes popups when
  // window focus shifts to the tab being opened/activated).
  chrome.runtime.sendMessage({ type: "RUN_AUTOFILL", id }, () => {
    void chrome.runtime.lastError;
    fillBtn.disabled = false;
  });
});

chrome.runtime.onMessage.addListener((message) => {
  if (!message || message.id !== lastId) return;

  if (message.type === "AUTOFILL_DONE") {
    fillBtn.disabled = false;
    const { text, isError } = describeFillResult(message);
    showStatus(text, isError);
  } else if (message.type === "AUTOFILL_ERROR") {
    fillBtn.disabled = false;
    showStatus("Xatolik: " + message.error, true);
  }
});

init();
