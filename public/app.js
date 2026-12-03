(() => {
  const API_ORIGIN = "https://api.uzautotrailer.uz";
  const API_PATH = `${API_ORIGIN}/products`;
  const telegram = window.Telegram && window.Telegram.WebApp;

  const words = {
    uz: {
      eyebrow: "Rasmiy katalog",
      headline: "Bizning mahsulotlar",
      subheadline: "Sizga mos texnikani tanlang va mutaxassislarimizga ariza yuboring.",
      catalogEyebrow: "UzAuto TRAILER",
      catalogTitle: "Katalog",
      search: "Mahsulotni qidiring",
      all: "Barchasi",
      productCount: count => `${count} ta mahsulot`,
      details: "Batafsil ko‘rish",
      price: "Narxi",
      order: "Ariza qoldirish",
      loading: "Mahsulotlar yuklanmoqda…",
      loadError: "Katalogni yuklab bo‘lmadi. Internetni tekshirib, qayta urinib ko‘ring.",
      empty: "Bu qidiruv bo‘yicha mahsulot topilmadi.",
      noSpecs: "Texnik tavsiflar hozircha kiritilmagan.",
      contactEyebrow: "Savollaringiz bormi?",
      contactTitle: "Biz bilan bog‘laning",
      contactText: "Mutaxassislarimiz sizga yordam berishga tayyor.",
      call: "Qo‘ng‘iroq",
      footer: "UzAuto TRAILER · Rasmiy mahsulotlar katalogi",
      closed: "Arizani botda davom ettiring.",
      openInTelegram: "Ariza yuborish uchun Telegram ichida oching.",
      language: "Tilni almashtirish",
      section: "Bo‘lim",
      close: "Yopish"
    },
    ru: {
      eyebrow: "Официальный каталог",
      headline: "Наша продукция",
      subheadline: "Выберите технику и отправьте заявку нашим специалистам.",
      catalogEyebrow: "UzAuto TRAILER",
      catalogTitle: "Каталог",
      search: "Поиск продукции",
      all: "Все",
      productCount: count => `${count} товаров`,
      details: "Подробнее",
      price: "Цена",
      order: "Оставить заявку",
      loading: "Загружаем продукцию…",
      loadError: "Не удалось загрузить каталог. Проверьте интернет и попробуйте ещё раз.",
      empty: "По вашему запросу ничего не найдено.",
      noSpecs: "Технические характеристики пока не добавлены.",
      contactEyebrow: "Остались вопросы?",
      contactTitle: "Свяжитесь с нами",
      contactText: "Наши специалисты готовы помочь.",
      call: "Позвонить",
      footer: "UzAuto TRAILER · Официальный каталог продукции",
      closed: "Продолжите оформление заявки в боте.",
      openInTelegram: "Откройте приложение в Telegram, чтобы отправить заявку.",
      language: "Сменить язык",
      section: "Раздел",
      close: "Закрыть"
    }
  };

  const elements = {
    languageButton: document.getElementById("languageButton"),
    eyebrow: document.getElementById("eyebrow"),
    headline: document.getElementById("headline"),
    subheadline: document.getElementById("subheadline"),
    catalogEyebrow: document.getElementById("catalogEyebrow"),
    catalogTitle: document.getElementById("catalogTitle"),
    searchInput: document.getElementById("searchInput"),
    clearSearch: document.getElementById("clearSearch"),
    categoryList: document.getElementById("categoryList"),
    productGrid: document.getElementById("productGrid"),
    productCount: document.getElementById("productCount"),
    statusMessage: document.getElementById("statusMessage"),
    contactEyebrow: document.getElementById("contactEyebrow"),
    contactTitle: document.getElementById("contactTitle"),
    contactText: document.getElementById("contactText"),
    contactLink: document.getElementById("contactLink"),
    footerNote: document.getElementById("footerNote"),
    sheetBackdrop: document.getElementById("sheetBackdrop"),
    sheetClose: document.getElementById("sheetClose"),
    sheetContent: document.getElementById("sheetContent"),
    toast: document.getElementById("toast")
  };

  const state = { lang: initialLanguage(), products: [], categories: [], activeCategory: "all", query: "", selectedProduct: null };
  let toastTimer;

  function initialLanguage() {
    try {
      const saved = localStorage.getItem("uat-miniapp-language");
      if (saved === "uz" || saved === "ru") return saved;
    } catch (_) { /* Local storage may be unavailable in private webviews. */ }
    return "ru";
  }

  function t() { return words[state.lang]; }

  function make(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function localize(product, field) {
    return product && (product[`${field}${state.lang === "uz" ? "Uz" : "Ru"}`] || product[`${field}Ru`] || product[field] || "");
  }

  function productCategory(product) {
    if (product.category && typeof product.category === "object") return product.category;
    return state.categories.find(category => String(category.id) === String(product.categoryId)) || null;
  }

  function categoryName(category) {
    return localize(category, "title") || (state.lang === "uz" ? "Boshqa" : "Другое");
  }

  function money(value) {
    if (value === null || value === undefined || value === "") return "—";
    const numeric = Number(value);
    if (!Number.isFinite(numeric)) return String(value);
    return `${new Intl.NumberFormat(state.lang === "uz" ? "uz-UZ" : "ru-RU", { maximumFractionDigits: 0 }).format(numeric)} ${state.lang === "uz" ? "so‘m" : "сум"}`;
  }

  function imageUrl(product) {
    const path = product && product.image;
    if (!path) return "";
    if (/^https?:\/\//i.test(path)) return path;
    return `${API_ORIGIN}/${String(path).replace(/^\/+/, "")}`;
  }

  function addImage(container, product) {
    const url = imageUrl(product);
    if (!url) {
      container.append(make("span", "placeholder", "🚛"));
      return;
    }
    const img = document.createElement("img");
    img.src = url;
    img.alt = localize(product, "title") || "UzAutoTrailer";
    img.loading = "lazy";
    img.onerror = () => {
      img.remove();
      if (!container.querySelector(".placeholder")) container.append(make("span", "placeholder", "🚛"));
    };
    container.append(img);
  }

  function renderLanguage() {
    const text = t();
    document.documentElement.lang = state.lang;
    elements.languageButton.innerHTML = `${state.lang.toUpperCase()} <span aria-hidden="true">⌄</span>`;
    elements.languageButton.setAttribute("aria-label", text.language);
    elements.eyebrow.textContent = text.eyebrow;
    elements.headline.textContent = text.headline;
    elements.subheadline.textContent = text.subheadline;
    elements.catalogEyebrow.textContent = text.catalogEyebrow;
    elements.catalogTitle.textContent = text.catalogTitle;
    elements.searchInput.placeholder = text.search;
    elements.searchInput.setAttribute("aria-label", text.search);
    elements.clearSearch.setAttribute("aria-label", state.lang === "uz" ? "Qidiruvni tozalash" : "Очистить поиск");
    elements.contactEyebrow.textContent = text.contactEyebrow;
    elements.contactTitle.textContent = text.contactTitle;
    elements.contactText.textContent = text.contactText;
    elements.contactLink.firstChild.textContent = text.call;
    elements.footerNote.textContent = text.footer;
    elements.sheetClose.setAttribute("aria-label", text.close);
    renderCategories();
    renderProducts();
  }

  function renderCategories() {
    const text = t();
    elements.categoryList.replaceChildren();
    const all = make("button", `category-chip${state.activeCategory === "all" ? " active" : ""}`, text.all);
    all.type = "button";
    all.onclick = () => { state.activeCategory = "all"; renderCategories(); renderProducts(); };
    elements.categoryList.append(all);
    state.categories.forEach(category => {
      const id = String(category.id);
      const chip = make("button", `category-chip${state.activeCategory === id ? " active" : ""}`, categoryName(category));
      chip.type = "button";
      chip.onclick = () => { state.activeCategory = id; renderCategories(); renderProducts(); };
      elements.categoryList.append(chip);
    });
  }

  function visibleProducts() {
    const query = state.query.trim().toLocaleLowerCase(state.lang === "uz" ? "uz-UZ" : "ru-RU");
    return state.products.filter(product => {
      const category = productCategory(product);
      const matchesCategory = state.activeCategory === "all" || String(product.categoryId || (category && category.id)) === state.activeCategory;
      const matchesText = !query || `${localize(product, "title")} ${categoryName(category)}`.toLocaleLowerCase().includes(query);
      return matchesCategory && matchesText;
    });
  }

  function renderProducts() {
    const matches = visibleProducts();
    elements.productCount.textContent = t().productCount(matches.length);
    elements.productGrid.replaceChildren();
    if (elements.statusMessage.dataset.loading === "true") return;
    if (!matches.length) {
      elements.productGrid.append(make("div", "empty-state", t().empty));
      return;
    }
    matches.forEach(product => {
      const category = productCategory(product);
      const card = make("article", "product-card");
      card.tabIndex = 0;
      card.setAttribute("role", "button");
      card.setAttribute("aria-label", `${localize(product, "title")}, ${t().details}`);
      const photo = make("div", "product-photo");
      addImage(photo, product);
      const body = make("div", "product-card-body");
      body.append(make("span", "product-category", categoryName(category)));
      body.append(make("h3", "product-title", localize(product, "title") || (state.lang === "uz" ? "Mahsulot" : "Продукция")));
      body.append(make("div", "product-price", money(product.price)));
      body.append(make("span", "product-open", t().details));
      card.append(photo, body);
      card.addEventListener("click", () => openProduct(product));
      card.addEventListener("keydown", event => {
        if (event.key === "Enter" || event.key === " ") { event.preventDefault(); openProduct(product); }
      });
      elements.productGrid.append(card);
    });
  }

  function renderSpecs(product) {
    const specs = Array.isArray(product.techSpecs) ? product.techSpecs : [];
    if (!specs.length) return make("p", "empty-state", t().noSpecs);
    const groups = new Map();
    specs.forEach(spec => {
      const section = spec.section || {};
      const sectionName = localize(section, "title") || t().section;
      const key = localize(spec, "key");
      const value = localize(spec, "val");
      if (!key || !value) return;
      if (!groups.has(sectionName)) groups.set(sectionName, []);
      groups.get(sectionName).push([key, value]);
    });
    const fragment = document.createDocumentFragment();
    groups.forEach((rows, heading) => {
      const section = make("section", "spec-section");
      section.append(make("h3", "", heading));
      rows.forEach(([key, value]) => {
        const row = make("div", "spec-row");
        row.append(make("span", "", key), make("span", "", value));
        section.append(row);
      });
      fragment.append(section);
    });
    return fragment.childNodes.length ? fragment : make("p", "empty-state", t().noSpecs);
  }

  function openProduct(product) {
    state.selectedProduct = product;
    const text = t();
    const category = productCategory(product);
    elements.sheetContent.replaceChildren();
    const photo = make("div", "sheet-photo");
    addImage(photo, product);
    elements.sheetContent.append(photo);
    elements.sheetContent.append(make("span", "sheet-category", categoryName(category)));
    elements.sheetContent.append(make("h2", "sheet-title", localize(product, "title") || (state.lang === "uz" ? "Mahsulot" : "Продукция")));
    elements.sheetContent.append(make("p", "sheet-price", `${text.price}: ${money(product.price)}`));
    elements.sheetContent.append(renderSpecs(product));
    const order = make("button", "order-button", text.order);
    order.type = "button";
    order.onclick = () => submitOrder(product);
    elements.sheetContent.append(order);
    elements.sheetBackdrop.hidden = false;
    document.body.style.overflow = "hidden";
    elements.sheetClose.focus();
  }

  function closeProduct() {
    elements.sheetBackdrop.hidden = true;
    document.body.style.overflow = "";
    state.selectedProduct = null;
  }

  function showToast(message) {
    elements.toast.textContent = message;
    elements.toast.classList.add("show");
    window.clearTimeout(toastTimer);
    toastTimer = window.setTimeout(() => elements.toast.classList.remove("show"), 2600);
  }

  function submitOrder(product) {
    if (!telegram || typeof telegram.sendData !== "function") {
      showToast(t().openInTelegram);
      return;
    }
    const payload = JSON.stringify({ action: "order", product_id: String(product.id) });
    telegram.sendData(payload);
    closeProduct();
    showToast(t().closed);
  }

  async function loadProducts() {
    elements.statusMessage.dataset.loading = "true";
    elements.statusMessage.setAttribute("aria-busy", "true");
    elements.statusMessage.textContent = t().loading;
    try {
      const response = await fetch(API_PATH, { headers: { Accept: "application/json" }, cache: "no-store" });
      if (!response.ok) throw new Error("catalog request failed");
      const payload = await response.json();
      if (!Array.isArray(payload)) throw new Error("catalog response was invalid");
      state.products = payload.filter(product => product && product.isActive === true);
      const unique = new Map();
      state.products.forEach(product => {
        const category = productCategory(product);
        if (category && category.id !== undefined) unique.set(String(category.id), category);
      });
      state.categories = [...unique.values()];
      elements.statusMessage.dataset.loading = "false";
      elements.statusMessage.setAttribute("aria-busy", "false");
      elements.statusMessage.textContent = "";
      renderCategories();
      renderProducts();
    } catch (_) {
      elements.statusMessage.dataset.loading = "false";
      elements.statusMessage.setAttribute("aria-busy", "false");
      elements.statusMessage.textContent = t().loadError;
      elements.productGrid.replaceChildren();
      const retry = make("button", "order-button", state.lang === "uz" ? "Qayta urinish" : "Повторить");
      retry.type = "button";
      retry.onclick = loadProducts;
      elements.productGrid.append(retry);
    }
  }

  elements.languageButton.addEventListener("click", () => {
    state.lang = state.lang === "uz" ? "ru" : "uz";
    try { localStorage.setItem("uat-miniapp-language", state.lang); } catch (_) { /* Continue without persistence. */ }
    renderLanguage();
  });
  elements.searchInput.addEventListener("input", () => {
    state.query = elements.searchInput.value;
    elements.clearSearch.hidden = !state.query;
    renderProducts();
  });
  elements.clearSearch.addEventListener("click", () => {
    elements.searchInput.value = "";
    state.query = "";
    elements.clearSearch.hidden = true;
    renderProducts();
    elements.searchInput.focus();
  });
  elements.sheetClose.addEventListener("click", closeProduct);
  elements.sheetBackdrop.addEventListener("click", event => {
    if (event.target === elements.sheetBackdrop) closeProduct();
  });
  document.addEventListener("keydown", event => {
    if (event.key === "Escape" && !elements.sheetBackdrop.hidden) closeProduct();
  });

  if (telegram) {
    telegram.ready();
    telegram.expand();
    const theme = telegram.themeParams || {};
    ["bg_color", "secondary_bg_color", "text_color", "hint_color"].forEach(key => {
      if (theme[key]) document.documentElement.style.setProperty(`--tg-theme-${key.replaceAll("_", "-")}`, theme[key]);
    });
  }

  renderLanguage();
  loadProducts();
})();
