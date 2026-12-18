// Расширение только отправляет запросы и показывает ответы сервера.
// Все расчёты (конвертация, история, баланс, итог корзины) делает Python.
const API = "http://127.0.0.1:8000";

// Тема: выбор запоминается, по умолчанию как в системе
document.documentElement.dataset.theme = localStorage.getItem("theme")
  || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");

function applyTheme(theme) {
  document.documentElement.dataset.theme = theme;
  document.getElementById("theme-icon").src = theme === "dark" ? "icons/sun.png" : "icons/moon.png";
  document.getElementById("theme-btn").title = theme === "dark" ? "Светлая тема" : "Тёмная тема";
}

const $ = (id) => document.getElementById(id);

function setError(text) {
  $("error").textContent = text || "";
  $("error").hidden = !text;
}

// Запрос к серверу; токен берём из chrome.storage, если auth=true
async function request(method, path, { body = null, auth = false } = {}) {
  const headers = {};
  if (body) headers["Content-Type"] = "application/json";
  if (auth) {
    const { token } = await chrome.storage.local.get("token");
    if (!token) throw new Error("Войдите в аккаунт");
    headers["Authorization"] = "Bearer " + token;
  }

  let response;
  try {
    response = await fetch(API + path, {
      method,
      headers,
      body: body ? JSON.stringify(body) : undefined,
    });
  } catch (error) {
    throw new Error("Сервер не отвечает. Запущен ли uvicorn на 127.0.0.1:8000?");
  }

  const text = await response.text();
  let data = null;
  try { data = text ? JSON.parse(text) : null; } catch (error) { data = text; }

  if (response.status === 401 && auth) {
    await chrome.storage.local.clear();
    showLogin();
    throw new Error("Сессия закончилась. Войдите снова.");
  }
  if (!response.ok) {
    let message = "Ошибка " + response.status;
    if (data && data.detail) {
      message = Array.isArray(data.detail) ? data.detail.map((d) => d.msg).join("; ") : data.detail;
    }
    throw new Error(message);
  }
  return data;
}

// Обёртка: выводит ошибку в красной строке, а не падает молча
async function run(fn) {
  setError("");
  try {
    await fn();
  } catch (error) {
    setError(error.message);
  }
}

function fillSelect(select, items, valueKey, labelFn) {
  select.innerHTML = "";
  for (const item of items) {
    const option = document.createElement("option");
    option.value = item[valueKey];
    option.textContent = labelFn(item);
    select.appendChild(option);
  }
}

function showLogin() {
  $("main-view").hidden = true;
  $("login-view").hidden = false;
  $("session").innerHTML = "";
}

async function showMain() {
  const { user, role } = await chrome.storage.local.get(["user", "role"]);
  $("login-view").hidden = true;
  $("main-view").hidden = false;
  $("session").innerHTML = "<strong></strong> ";
  $("session").querySelector("strong").textContent = (user || "") + (role ? " (" + role + ")" : "");
  $("session").insertAdjacentHTML("beforeend", "<button id=\"logout-btn\" class=\"secondary\" type=\"button\">Выйти</button>");
  $("logout-btn").addEventListener("click", () => run(logout));
  await loadMarketplaces();
  await renderDraft();
}

// ---------- курсы: список валют с сервера ----------
async function loadRates() {
  const data = await request("GET", "/rates");
  const codes = data.rates.map((row) => row.code).sort();
  for (const id of ["from", "to", "from-free", "to-free", "history-code"]) {
    fillSelect($(id), codes.map((code) => ({ code })), "code", (item) => item.code);
  }
  $("from").value = "USD";
  $("to").value = "KZT";
  $("from-free").value = "USD";
  $("to-free").value = "KZT";
  $("history-code").value = "KZT";
}

// ---------- конвертер: считает сервер ----------
async function convert(amountId, fromId, toId, resultId, dateId) {
  const params = new URLSearchParams({
    amount: $(amountId).value.trim().replace(",", "."),
    from_code: $(fromId).value,
    to_code: $(toId).value,
  });
  const data = await request("GET", "/convert?" + params.toString());
  $(resultId).textContent = data.amount + " " + data.from + " = " + data.result + " " + data.to;
  if (dateId) $(dateId).textContent = "Курс на " + data.date;
}

// ---------- история: показываем то, что вернул сервер ----------
async function showHistory() {
  const params = new URLSearchParams({
    code: $("history-code").value,
    days: $("history-days").value.trim(),
  });
  const data = await request("GET", "/history?" + params.toString());
  const rows = data.history.map((row) =>
    "<tr><td>" + row.date + "</td><td class=\"num\">" + row.rate + "</td></tr>").join("");
  $("history-out").innerHTML = "<table><thead><tr><th>Дата</th><th class=\"num\">Курс к USD</th></tr></thead><tbody>"
    + rows + "</tbody></table>";
}

// ---------- баланс: список кошельков с сервера ----------
async function showBalance() {
  const rows = await request("GET", "/wallets", { auth: true });
  if (!rows.length) {
    $("balance-out").textContent = "Кошельков пока нет. Пополнить можно на сайте.";
    return;
  }
  $("balance-out").innerHTML = "<table><tbody>" + rows.map((w) =>
    "<tr><td>" + w.currency + "</td><td class=\"num\">" + w.balance + "</td></tr>").join("") + "</tbody></table>";
}

// ---------- магазины ----------
async function loadMarketplaces() {
  const rows = await request("GET", "/marketplaces", { auth: true });
  fillSelect($("cart-market"), rows, "id", (m) => m.name + " (" + m.currency + ")");
  // валюта по умолчанию берётся из ответа сервера
  const first = rows[0];
  if (first) $("cart-currency").value = first.currency;
}

// ---------- черновик корзины: просто список того, что вернул сервер ----------
async function getDraft() {
  const { draft } = await chrome.storage.local.get("draft");
  return draft || [];
}

async function setDraft(draft) {
  await chrome.storage.local.set({ draft });
  await renderDraft();
}

async function renderDraft() {
  const draft = await getDraft();
  if (!draft.length) {
    $("draft-out").innerHTML = "<p class=\"muted\">Позиций пока нет.</p>";
    return;
  }
  $("draft-out").innerHTML = "";
  draft.forEach((item, index) => {
    const line = document.createElement("div");
    line.className = "draft-item";
    const text = document.createElement("span");
    text.textContent = item.marketplace + ": " + item.name + " " + item.amount + " " + item.currency + " × " + item.quantity;
    const remove = document.createElement("button");
    remove.type = "button";
    remove.textContent = "Убрать";
    remove.className = "secondary";
    remove.addEventListener("click", () => run(async () => {
      const current = await getDraft();
      current.splice(index, 1);
      await setDraft(current);
    }));
    line.appendChild(text);
    line.appendChild(remove);
    $("draft-out").appendChild(line);
  });
}

// разбор текста делает сервер (ИИ), в черновик попадает только его ответ
async function parseText() {
  const text = $("cart-text").value.trim();
  if (!text) throw new Error("Опишите покупки текстом");
  const data = await request("POST", "/cart/parse", { body: { text }, auth: true });
  if (!data.items.length) {
    throw new Error("Ничего не распознано. Укажите цену, валюту и маркетплейс, например: батарейка 1200 KZT OLX");
  }
  await setDraft((await getDraft()).concat(data.items));
  if (data.skipped.length) setError("Не распознано: " + data.skipped.join("; "));
}

// ручное добавление: отправляем как есть, проверяет сервер
async function addManual() {
  const option = $("cart-market").selectedOptions[0];
  if (!option) throw new Error("Сначала выберите маркетплейс");
  const item = {
    marketplace_id: Number(option.value),
    marketplace: option.textContent.replace(/\s*\(.*\)$/, ""),
    name: $("cart-name").value.trim(),
    amount: Number($("cart-price").value.trim().replace(",", ".")),
    currency: $("cart-currency").value.trim().toUpperCase(),
    quantity: Number($("cart-qty").value.trim() || "1"),
  };
  await setDraft((await getDraft()).concat([item]));
  $("cart-name").value = "";
  $("cart-price").value = "";
  $("cart-qty").value = "1";
}

// сохранение: сервер считает итог и проверяет, хватает ли денег
async function saveCart() {
  const draft = await getDraft();
  if (!draft.length) throw new Error("Корзина пуста: добавьте позиции");
  const target = $("cart-target").value.trim().toUpperCase();
  const body = {
    target,
    items: draft.map((i) => ({ marketplace_id: i.marketplace_id, name: i.name, amount: i.amount, currency: i.currency, quantity: i.quantity })),
  };
  const data = await request("POST", "/cart", { body, auth: true });

  const lines = data.items.map((i) =>
    "<tr><td>" + i.name + "</td><td class=\"num\">" + i.amount + " " + i.currency + " × " + i.quantity
    + "</td><td class=\"num\">" + i.converted + " " + data.target + "</td></tr>").join("");
  const verdict = data.left >= 0
    ? "Хватает денег, останется " + data.left + " " + data.target + "."
    : "Не хватает " + (-data.left) + " " + data.target + ". В кошельках: " + data.wallets_total + " " + data.target + ".";
  $("cart-result").innerHTML = "<table><tbody>" + lines + "</tbody></table>"
    + "<p class=\"big\">Итог: " + data.total + " " + data.target + "</p><p>" + verdict + "</p>";
  await chrome.storage.local.set({ draft: [] });
  await renderDraft();
}

// ---------- вход ----------
async function login() {
  const data = await request("POST", "/login", {
    body: {
      username: $("login-name").value.trim().toLowerCase(),
      password: $("login-password").value,
    },
  });
  await chrome.storage.local.set({ token: data.token, user: data.user.login, role: data.user.role });
  $("login-password").value = "";
  await showMain();
}

async function logout() {
  await chrome.storage.local.clear();
  showLogin();
}

// ---------- запуск ----------
document.addEventListener("DOMContentLoaded", async () => {
  $("login-btn").addEventListener("click", () => run(login));
  applyTheme(document.documentElement.dataset.theme);
  $("theme-btn").addEventListener("click", () => {
    const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    localStorage.setItem("theme", next);
    applyTheme(next);
  });
  $("convert-free-btn").addEventListener("click", () => run(() => convert("amount", "from-free", "to-free", "result-free", null)));
  $("convert-btn").addEventListener("click", () => run(() => convert("amount-main", "from", "to", "result", "result-date")));
  $("history-btn").addEventListener("click", () => run(showHistory));
  $("balance-btn").addEventListener("click", () => run(showBalance));
  $("parse-btn").addEventListener("click", () => run(parseText));
  $("add-btn").addEventListener("click", () => run(addManual));
  $("save-btn").addEventListener("click", () => run(saveCart));

  await run(loadRates);
  const { token } = await chrome.storage.local.get("token");
  if (token) await run(showMain);
  else showLogin();
});
