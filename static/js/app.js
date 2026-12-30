(() => {
  const bootstrapEl = document.getElementById("bootstrap-data");
  if (!bootstrapEl) return;
  const DATA = JSON.parse(bootstrapEl.textContent);

  const state = {
    lang: DATA.lang || "zh-TW",
    route: DATA.initialRoute || "/",
    category: "all",
    search: "",
    cart: JSON.parse(localStorage.getItem("wanglai_rfq_cart") || "[]"),
    ttsPlaying: false,
    ttsCurrentUrl: null,
  };

  const audioPlayer = document.getElementById("tts-audio-player");

  // ---------- Helpers ----------
  function t(key) {
    return (DATA.ui[state.lang] && DATA.ui[state.lang][key]) || (DATA.ui["zh-TW"][key] || key);
  }

  function showToast(msg) {
    const container = document.getElementById("toast-container");
    if (!container) return;
    const el = document.createElement("div");
    el.className = "toast";
    el.textContent = msg;
    container.appendChild(el);
    setTimeout(() => el.remove(), 2600);
  }

  function saveCart() {
    localStorage.setItem("wanglai_rfq_cart", JSON.stringify(state.cart));
    renderCart();
    updateCartBadge();
  }

  function updateCartBadge() {
    const badge = document.getElementById("nav-rfq-count");
    if (badge) badge.textContent = String(state.cart.length);
  }

  // ---------- SPA History API Router ----------
  const ROUTE_TO_SECTION = {
    "/": "home",
    "/products": "products",
    "/tools": "tools",
    "/labs": "labs",
    "/certifications": "certifications",
    "/gallery": "products",
    "/about": "about",
    "/rfq": "rfq",
  };

  function sendPageTrack(trackPath, pageTitle = "") {
    try {
      const trackPayload = JSON.stringify({
        path: trackPath,
        lang: state.lang || "zh-TW",
        referrer: document.referrer || "",
        page_title: pageTitle || "",
      });
      if (navigator.sendBeacon) {
        navigator.sendBeacon("/api/track", new Blob([trackPayload], { type: "application/json" }));
      } else {
        fetch("/api/track", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: trackPayload,
          keepalive: true,
        }).catch(() => {});
      }
    } catch (_) {}
  }

  function activateRoute(path, push = true) {
    const cleanPath = ROUTE_TO_SECTION[path] ? path : "/";
    state.route = cleanPath;
    const section = ROUTE_TO_SECTION[cleanPath];

    if (push && window.location.pathname !== cleanPath) {
      window.history.pushState({ route: cleanPath }, "", cleanPath);
      sendPageTrack(cleanPath);
    }

    document.querySelectorAll(".spa-view").forEach((el) => {
      el.classList.toggle("active-view", el.dataset.view === section);
    });

    document.querySelectorAll(".nav-link[data-spa-route]").forEach((link) => {
      link.classList.toggle("active", link.dataset.spaRoute === cleanPath);
    });

    const routeMeta = DATA.routes[cleanPath];
    if (routeMeta) {
      document.title = routeMeta.title[state.lang] || routeMeta.title["zh-TW"];
      const descEl = document.getElementById("meta-desc");
      if (descEl) descEl.setAttribute("content", routeMeta.desc[state.lang] || "");
    }

    const nav = document.getElementById("main-nav");
    if (nav) nav.classList.remove("open");
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  window.addEventListener("popstate", () => {
    activateRoute(window.location.pathname, false);
  });

  document.addEventListener("click", (e) => {
    const spaLink = e.target.closest("[data-spa-route]");
    if (spaLink) {
      e.preventDefault();
      activateRoute(spaLink.getAttribute("data-spa-route"), true);
    }
    const quickSample = e.target.closest("[data-quick-sample]");
    if (quickSample) {
      e.preventDefault();
      const targetId = quickSample.getAttribute("data-quick-sample");
      const prod = DATA.products.find((p) => p.id === targetId) || DATA.products[0];
      if (prod) {
        addProductToCart(prod, prod.moq, "[Free Sample / 免費樣品實測申請]");
      }
      activateRoute("/rfq", true);
    }
    const jumpUrlCard = e.target.closest("[data-jump-url]");
    if (jumpUrlCard && !e.target.closest(".video-sound-toggle")) {
      const targetUrl = jumpUrlCard.getAttribute("data-jump-url");
      if (targetUrl) {
        window.location.href = targetUrl;
        return;
      }
    }
    const pillar = e.target.closest("[data-jump-cat]");
    if (pillar) {
      state.category = pillar.getAttribute("data-jump-cat");
      renderCategoryTabs();
      renderProducts();
      renderProductRealGallery();
      activateRoute("/products", true);
    }
  });

  // Mobile Menu
  const mobileBtn = document.getElementById("mobile-menu-btn");
  if (mobileBtn) {
    mobileBtn.addEventListener("click", () => {
      document.getElementById("main-nav")?.classList.toggle("open");
    });
  }

  // ---------- 4-Language Live i18n ----------
  function setLanguage(lang) {
    if (!DATA.ui[lang]) return;
    state.lang = lang;
    document.documentElement.lang = lang;
    document.cookie = `wanglai_lang=${lang}; path=/; max-age=31536000; SameSite=Lax`;

    document.querySelectorAll(".lang-btn").forEach((b) => {
      b.classList.toggle("active", b.dataset.lang === lang);
    });

    document.querySelectorAll("[data-i18n]").forEach((el) => {
      el.textContent = t(el.dataset.i18n);
    });
    document.querySelectorAll("[data-i18n-html]").forEach((el) => {
      el.innerHTML = t(el.dataset.i18nHtml);
    });
    document.querySelectorAll("[data-i18n-placeholder]").forEach((el) => {
      el.setAttribute("placeholder", t(el.dataset.i18nPlaceholder));
    });

    document.querySelectorAll("[data-company-short]").forEach((el) => {
      el.textContent = DATA.company.short_name[lang];
    });
    document.querySelectorAll("[data-company-full]").forEach((el) => {
      el.textContent = DATA.company.name[lang];
    });
    const chairmanEl = document.getElementById("info-chairman-val");
    if (chairmanEl) chairmanEl.textContent = DATA.company.contact_person[lang];
    const hqEl = document.getElementById("info-hq-val");
    if (hqEl) hqEl.textContent = DATA.company.address[lang];
    const showEl = document.getElementById("info-showroom-val");
    if (showEl) showEl.textContent = DATA.company.showroom[lang];

    // Update pillar titles
    DATA.categories.forEach((cat) => {
      const h = document.querySelector(`[data-cat-label="${cat.id}"]`);
      if (h) h.textContent = cat.label[lang];
    });

    const routeMeta = DATA.routes[state.route];
    if (routeMeta) {
      document.title = routeMeta.title[lang] || routeMeta.title["zh-TW"];
    }

    renderCategoryTabs();
    renderProducts();
    renderCertifications();
    renderFaqs();
    renderArticles();
    renderCart();
    recalcEstimator();
    initChatWelcome();
    window.dispatchEvent(new CustomEvent("wanglai:langchange", { detail: { lang } }));
  }

  document.querySelectorAll(".lang-btn").forEach((btn) => {
    btn.addEventListener("click", () => setLanguage(btn.dataset.lang));
  });

  // ---------- Edge TTS Voice Guide ----------
  function setVoiceButtonState(playing) {
    state.ttsPlaying = playing;
    const headerBtn = document.getElementById("header-tts-btn");
    if (headerBtn) {
      headerBtn.classList.toggle("playing", playing);
      const span = headerBtn.querySelector("[data-i18n]");
      if (span) span.textContent = playing ? t("btn_voice_stop") : t("btn_voice_guide");
    }
  }

  async function speakText(text) {
    if (!audioPlayer) return;
    if (state.ttsPlaying && !text) {
      audioPlayer.pause();
      audioPlayer.currentTime = 0;
      setVoiceButtonState(false);
      return;
    }

    try {
      setVoiceButtonState(true);
      const res = await fetch("/api/tts", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          text: text || DATA.company.tts_intro[state.lang],
          lang: state.lang,
        }),
      });
      if (!res.ok) throw new Error("TTS failed");
      const blob = await res.blob();
      if (state.ttsCurrentUrl) URL.revokeObjectURL(state.ttsCurrentUrl);
      state.ttsCurrentUrl = URL.createObjectURL(blob);
      audioPlayer.src = state.ttsCurrentUrl;
      await audioPlayer.play();
    } catch (err) {
      setVoiceButtonState(false);
      showToast("Voice guide unavailable right now.");
    }
  }

  if (audioPlayer) {
    audioPlayer.addEventListener("ended", () => setVoiceButtonState(false));
    audioPlayer.addEventListener("error", () => setVoiceButtonState(false));
  }

  document.getElementById("header-tts-btn")?.addEventListener("click", () => speakText(""));
  document.getElementById("hero-tts-btn")?.addEventListener("click", () => speakText(DATA.company.tts_intro[state.lang]));
  document.getElementById("about-tts-btn")?.addEventListener("click", () => speakText(DATA.company.tts_intro[state.lang]));

  // ---------- Product & Specification Center ----------
  function renderCategoryTabs() {
    const container = document.getElementById("category-tabs");
    if (!container) return;
    container.innerHTML = DATA.categories
      .map(
        (cat) =>
          `<button type="button" class="cat-tab ${state.category === cat.id ? "active" : ""}" data-cat="${cat.id}">${cat.icon} ${cat.label[state.lang]}</button>`
      )
      .join("");

    container.querySelectorAll(".cat-tab").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.category = btn.dataset.cat;
        renderCategoryTabs();
        renderProducts();
        renderProductRealGallery();
      });
    });
  }

  function renderProducts() {
    const grid = document.getElementById("products-grid");
    if (!grid) return;
    const kw = state.search.trim().toLowerCase();

    const filtered = DATA.products.filter((p) => {
      if (state.category !== "all" && p.category !== state.category) return false;
      if (!kw) return true;
      const hay = [
        p.sku,
        p.name[state.lang],
        p.summary[state.lang],
        ...(p.tags || []),
        ...(p.specs[state.lang] || []),
      ]
        .join(" ")
        .toLowerCase();
      return hay.includes(kw);
    });

    if (!filtered.length) {
      grid.innerHTML = `<div style="grid-column:1/-1;text-align:center;padding:3rem;color:var(--ink-soft);">${t("no_products_found")}</div>`;
      return;
    }

    const isSingle = filtered.length === 1;
    grid.innerHTML = filtered
      .map((p) => {
        const inCart = state.cart.some((c) => c.id === p.id);
        const mediaHtml = p.video
          ? `<video id="prod-vid-${p.id}" src="${p.video}" poster="${p.image}" autoplay loop muted playsinline preload="metadata"></video>
             <button type="button" class="pillar-video-sound-btn video-sound-toggle" data-video-target="prod-vid-${p.id}" aria-label="切換產品影片語音" title="點擊開啟語音介紹">
               <span class="sound-icon">🔇</span><span class="sound-label">語音</span>
             </button>`
          : `<img src="${p.image}" alt="${p.name[state.lang]}" loading="lazy" />`;
        const singleSpecsHtml = isSingle && p.specs && p.specs[state.lang]
          ? `<ul class="featured-spec-list">${p.specs[state.lang].slice(0, 4).map((s) => `<li>✓ ${s}</li>`).join("")}</ul>`
          : "";
        return `
        <article class="product-card${isSingle ? " is-featured-single" : ""}">
          <div class="product-img-wrap">
            ${mediaHtml}
            <span class="product-badge">${p.badge[state.lang]}</span>
          </div>
          <div class="product-body">
            <div class="product-sku">${t("label_sku")}: ${p.sku} · ${t("label_moq")}: ${p.moq.toLocaleString()}</div>
            <h3 class="product-title">${p.name[state.lang]}</h3>
            <p class="product-summary">${p.summary[state.lang]}</p>
            ${singleSpecsHtml}
            <div class="product-tags">
              ${p.tags.map((tag) => `<span class="tag-pill">${tag}</span>`).join("")}
            </div>
            <div class="product-actions">
              <button type="button" class="btn btn-sm btn-soft" data-action="specs" data-id="${p.id}">📋 ${t("btn_view_specs")}</button>
              <button type="button" class="btn btn-sm btn-soft" data-action="tts" data-id="${p.id}">🔊 ${t("btn_listen_product")}</button>
              <button type="button" class="btn btn-sm ${inCart ? "btn-gold" : "btn-primary"} btn-full-span" data-action="add-rfq" data-id="${p.id}">
                ${inCart ? "✓ " + t("btn_added_rfq") : "+ " + t("btn_add_rfq")}
              </button>
            </div>
          </div>
        </article>`;
      })
      .join("");

    grid.querySelectorAll("[data-action]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const p = DATA.products.find((x) => x.id === btn.dataset.id);
        if (!p) return;
        const action = btn.dataset.action;
        if (action === "specs") {
          openSpecModal(p);
        } else if (action === "tts") {
          speakText(`${p.name[state.lang]}。${p.summary[state.lang]}`);
        } else if (action === "add-rfq") {
          addProductToCart(p);
        }
      });
    });
  }

  document.getElementById("product-search")?.addEventListener("input", (e) => {
    state.search = e.target.value;
    renderProducts();
  });

  function openSpecModal(p) {
    const modal = document.getElementById("spec-modal");
    const body = document.getElementById("spec-modal-body");
    if (!modal || !body) return;
    const origPhotos = (DATA.originalArchive?.photos || []).filter((ph) => {
      if (p.category === "paper-straw") return ph.slug.includes("paper-straws") && (ph.filename.includes("comparison") || ph.filename.includes("specification") || ph.filename.includes("paper_straws_image"));
      if (p.category === "machinery") return ph.slug.includes("production-machine");
      if (p.id === "WL-FD-SOBA") return ph.slug === "buckwheat-noodles";
      if (p.id === "WL-FD-VIN24") return ph.slug === "fruit-vinegar";
      if (p.id === "WL-SP-SAKE") return ph.slug === "alcohol";
      if (p.id === "WL-TC-AGING") return ph.slug === "liquid-aging-device";
      return false;
    }).slice(0, 6);
    const realPhotosHtml = origPhotos.length
      ? `<div style="margin-top:0.8rem;"><strong style="font-size:0.86rem;color:var(--emerald);">📸 產品實景圖集（點擊放大）</strong><div class="modal-real-photos">${origPhotos.map((ph) => { const c = formatPhotoCaption(ph); return `<img src="${ph.file}" alt="${c}" data-lightbox-src="${ph.file}" data-lightbox-cap="${c}" loading="lazy" />`; }).join("")}</div></div>`
      : "";
    const modalMediaHtml = p.video
      ? `<video src="${p.video}" poster="${p.image}" controls autoplay muted loop playsinline style="width:100%;max-height:280px;object-fit:cover;border-radius:16px;margin-bottom:1rem;background:#000;"></video>`
      : `<img src="${p.image}" alt="${p.name[state.lang]}" style="width:100%;max-height:240px;object-fit:cover;border-radius:16px;margin-bottom:1rem;" />`;
    body.innerHTML = `
      ${modalMediaHtml}
      <div class="product-sku">${p.sku} · ${p.badge[state.lang]}</div>
      <h2 style="color:var(--emerald-deep);margin:0.3rem 0 0.7rem;">${p.name[state.lang]}</h2>
      <p style="color:var(--ink-soft);margin-bottom:1rem;">${p.summary[state.lang]}</p>
      <ul class="spec-list">
        ${p.specs[state.lang].map((s) => `<li>✓ ${s}</li>`).join("")}
      </ul>
      ${realPhotosHtml}
      <div style="display:flex;gap:0.75rem;flex-wrap:wrap;">
        <button type="button" class="btn btn-primary" id="modal-add-rfq">+ ${t("btn_add_rfq")}</button>
        <button type="button" class="btn btn-outline-voice" id="modal-tts">🔊 ${t("btn_listen_product")}</button>
      </div>
    `;
    modal.hidden = false;
    document.getElementById("modal-add-rfq")?.addEventListener("click", () => {
      addProductToCart(p);
      modal.hidden = true;
    });
    document.getElementById("modal-tts")?.addEventListener("click", () => {
      speakText(`${p.name[state.lang]}。${p.summary[state.lang]}`);
    });
  }

  document.getElementById("spec-modal-close")?.addEventListener("click", () => {
    document.getElementById("spec-modal").hidden = true;
  });
  document.getElementById("spec-modal")?.addEventListener("click", (e) => {
    if (e.target.id === "spec-modal") e.target.hidden = true;
  });

  function addProductToCart(p, customQty = null, customNote = "") {
    const existing = state.cart.find((c) => c.id === p.id && c.note === customNote);
    if (existing) {
      existing.qty = customQty || existing.qty + p.moq;
    } else {
      state.cart.push({
        id: p.id,
        sku: p.sku,
        name: p.name[state.lang],
        qty: customQty || p.moq,
        note: customNote,
      });
    }
    saveCart();
    renderProducts();
    showToast(`✓ ${t("toast_added")}: ${p.sku}`);
  }

  // ---------- Smart Spec & ESG Calculator ----------
  function recalcEstimator() {
    const dia = Number(document.getElementById("calc-diameter")?.value || 8);
    const len = Number(document.getElementById("calc-length")?.value || 210);
    const pack = document.getElementById("calc-packing")?.value || "bulk";
    const qty = Math.max(10000, Number(document.getElementById("calc-qty")?.value || 100000));

    const qtyDisplay = document.getElementById("calc-qty-display");
    if (qtyDisplay) qtyDisplay.textContent = qty.toLocaleString();

    const baseMap = { 8: 0.55, 13: 0.78 };
    let unit = baseMap[dia] || 0.55;
    if (len > 210) unit += 0.05;
    if (len < 190) unit -= 0.04;
    if (pack === "wrap") unit += 0.14;
    if (pack === "laser") unit += 0.24;

    // Volume tier discount
    if (qty >= 500000) unit *= 0.88;
    else if (qty >= 200000) unit *= 0.93;
    else if (qty >= 100000) unit *= 0.96;

    const total = Math.round(unit * qty);
    const pcsPerCarton = dia === 13 ? 2250 : 5000;
    const cartons = Math.ceil(qty / pcsPerCarton);
    const gramsPerPlasticStraw = dia === 13 ? 1.55 : 0.85;
    const plasticKg = (qty * gramsPerPlasticStraw) / 1000;
    const co2Kg = plasticKg * 2.5;

    const elUnit = document.getElementById("res-unit-price");
    const elTotal = document.getElementById("res-total-price");
    const elCartons = document.getElementById("res-cartons");
    const elPlastic = document.getElementById("res-plastic-saved");
    const elCo2 = document.getElementById("res-co2-saved");

    if (elUnit) elUnit.textContent = `NT$ ${unit.toFixed(2)}`;
    if (elTotal) elTotal.textContent = `NT$ ${total.toLocaleString()}`;
    if (elCartons) elCartons.textContent = `${cartons.toLocaleString()} CTN`;
    if (elPlastic) elPlastic.textContent = `${plasticKg.toFixed(1)} kg`;
    if (elCo2) elCo2.textContent = `${co2Kg.toFixed(1)} kg CO₂e`;
  }

  const calcRange = document.getElementById("calc-qty-range");
  const calcQty = document.getElementById("calc-qty");
  if (calcRange && calcQty) {
    calcRange.addEventListener("input", () => {
      calcQty.value = calcRange.value;
      recalcEstimator();
    });
    calcQty.addEventListener("input", () => {
      calcRange.value = Math.min(1000000, Math.max(30000, Number(calcQty.value) || 30000));
      recalcEstimator();
    });
  }
  ["calc-diameter", "calc-length", "calc-packing"].forEach((id) => {
    document.getElementById(id)?.addEventListener("change", recalcEstimator);
  });

  document.getElementById("btn-apply-calc")?.addEventListener("click", () => {
    const dia = document.getElementById("calc-diameter").value;
    const len = document.getElementById("calc-length").value;
    const pack = document.getElementById("calc-packing").value;
    const qty = Number(document.getElementById("calc-qty").value) || 100000;
    const prodId = dia === "13" ? "WL-PS-12" : "WL-PS-08";
    const prod = DATA.products.find((p) => p.id === prodId) || DATA.products[0];
    addProductToCart(prod, qty, `[Calc: Ø${dia}mm × ${len}mm, ${pack}]`);
    activateRoute("/rfq", true);
  });

  // ---------- Certifications & FAQ ----------
  function renderCertifications() {
    const grid = document.getElementById("certs-grid");
    if (!grid) return;
    grid.innerHTML = DATA.certifications
      .map(
        (c) => `
      <article class="cert-card">
        <div class="cert-icon-badge">${c.icon}</div>
        <div class="cert-code">${c.code} · ${c.issuer}</div>
        <h3>${c.title[state.lang]}</h3>
        <p>${c.desc[state.lang]}</p>
      </article>`
      )
      .join("");
  }

  function renderFaqs() {
    const list = document.getElementById("faq-list");
    if (!list) return;
    list.innerHTML = DATA.faqs
      .map(
        (f, idx) => `
      <div class="faq-item ${idx === 0 ? "open" : ""}">
        <button type="button" class="faq-q">
          <span>${f.q[state.lang]}</span>
          <span>＋</span>
        </button>
        <div class="faq-a">${f.a[state.lang]}</div>
      </div>`
      )
      .join("");

    list.querySelectorAll(".faq-q").forEach((btn) => {
      btn.addEventListener("click", () => {
        btn.parentElement.classList.toggle("open");
      });
    });
  }

  // ---------- RFQ Cart & Submission ----------
  function renderCart() {
    const list = document.getElementById("rfq-cart-list");
    if (!list) return;
    if (!state.cart.length) {
      list.innerHTML = `<p class="muted-text">${t("rfq_cart_empty")}</p>`;
      return;
    }
    list.innerHTML = state.cart
      .map(
        (item, idx) => `
      <div class="rfq-cart-item">
        <div>
          <strong style="font-size:0.9rem;color:var(--emerald-deep);">${item.name}</strong>
          <div style="font-size:0.76rem;color:var(--ink-soft);">${item.sku} ${item.note || ""}</div>
        </div>
        <div style="display:flex;align-items:center;gap:6px;">
          <input type="number" class="qty-mini" min="1" value="${item.qty}" data-cart-idx="${idx}" />
          <button type="button" class="btn-remove-mini" data-remove-idx="${idx}">✕</button>
        </div>
      </div>`
      )
      .join("");

    list.querySelectorAll(".qty-mini").forEach((inp) => {
      inp.addEventListener("change", () => {
        const i = Number(inp.dataset.cartIdx);
        state.cart[i].qty = Math.max(1, Number(inp.value) || 1);
        saveCart();
      });
    });
    list.querySelectorAll("[data-remove-idx]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.cart.splice(Number(btn.dataset.removeIdx), 1);
        saveCart();
        renderProducts();
        showToast(t("toast_removed"));
      });
    });
  }

  const rfqForm = document.getElementById("rfq-form");
  if (rfqForm) {
    rfqForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const btn = document.getElementById("rfq-submit-btn");
      const fb = document.getElementById("rfq-feedback");
      btn.disabled = true;
      btn.textContent = t("rfq_submitting");
      fb.hidden = true;

      try {
        const fd = new FormData(rfqForm);
        fd.append("lang", state.lang);
        fd.append("items", JSON.stringify(state.cart));

        const res = await fetch("/api/rfq", { method: "POST", body: fd });
        const json = await res.json();
        if (!res.ok || !json.ok) {
          throw new Error(json.error || "Submit failed");
        }
        fb.className = "rfq-feedback success";
        fb.textContent = t("rfq_success").replace("{id}", json.id);
        fb.hidden = false;
        wlTrack("generate_lead", { landing_page: "main_rfq", rfq_id: json.id || "", lang: state.lang });
        rfqForm.reset();
        state.cart = [];
        saveCart();
        renderProducts();
      } catch (err) {
        fb.className = "rfq-feedback error";
        fb.textContent = err.message;
        fb.hidden = false;
      } finally {
        btn.disabled = false;
        btn.textContent = t("rfq_submit");
      }
    });
  }

  // ---------- AI Assistant Widget ----------
  const aiPanel = document.getElementById("ai-chat-panel");
  const aiMsgs = document.getElementById("ai-chat-messages");
  const aiChips = document.getElementById("ai-quick-chips");

  const QUICK_PROMPTS = {
    "zh-TW": ["13mm 珍奶吸管會軟嗎？", "MOQ 與客製雷射", "1200W 成型機授權", "八大認證有哪些？"],
    en: ["Do 13mm boba straws get soggy?", "MOQ & laser branding", "1200W turnkey machine", "Global certifications"],
    ja: ["13mmストローはふやけますか？", "MOQとOEM", "1200W成形機", "8大認証"],
    ko: ["13mm 빨대는 눅눅해지나요?", "MOQ 및 맞춤 제작", "1200W 성형기", "8대 국제 인증"],
  };

  function appendChatMsg(text, sender) {
    if (!aiMsgs) return;
    const div = document.createElement("div");
    div.className = `chat-msg ${sender}`;
    div.textContent = text;
    aiMsgs.appendChild(div);
    aiMsgs.scrollTop = aiMsgs.scrollHeight;
  }

  function initChatWelcome() {
    if (!aiMsgs || !aiChips) return;
    aiMsgs.innerHTML = "";
    appendChatMsg(t("chat_welcome"), "bot");
    aiChips.innerHTML = (QUICK_PROMPTS[state.lang] || QUICK_PROMPTS["zh-TW"])
      .map((q) => `<button type="button" class="quick-chip">${q}</button>`)
      .join("");
    aiChips.querySelectorAll(".quick-chip").forEach((chip) => {
      chip.addEventListener("click", () => sendChatQuery(chip.textContent));
    });
  }

  async function sendChatQuery(text) {
    const q = text.trim();
    if (!q) return;
    appendChatMsg(q, "user");
    try {
      const res = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query: q, lang: state.lang }),
      });
      const data = await res.json();
      appendChatMsg(data.reply || "...", "bot");
    } catch {
      appendChatMsg("Network error, please try again.", "bot");
    }
  }

  document.getElementById("ai-fab")?.addEventListener("click", () => {
    aiPanel.hidden = !aiPanel.hidden;
  });
  document.getElementById("ai-close-btn")?.addEventListener("click", () => {
    aiPanel.hidden = true;
  });
  document.getElementById("ai-chat-form")?.addEventListener("submit", (e) => {
    e.preventDefault();
    const inp = document.getElementById("ai-chat-input");
    sendChatQuery(inp.value);
    inp.value = "";
  });

  // ---------- Human-Readable Labels & Distributed Real Photo Galleries ----------
  function formatPhotoCaption(ph) {
    const f = ph.filename || "";
    if (f.includes("ISO_en")) return "ISO 22000 食品安全認證（英文正本）";
    if (f.includes("ISO_tw")) return "ISO 22000 食品安全認證（中文正本）";
    if (f.includes("HACCP_en")) return "HACCP 危害分析認證（英文正本）";
    if (f.includes("HACCP_tw")) return "HACCP 危害分析認證（中文正本）";
    if (f.includes("American-invention-patent")) return "美國發明專利證書（US Invention Patent）";
    if (f.includes("China-invention-patent")) return "中國發明專利證書（CN Invention Patent）";
    if (f.includes("Taiwan-invention-patent")) return "台灣發明專利證書（TW Invention Patent）";
    if (f.includes("Utility-model-patent")) return "一體成型無膠紙吸管・新型專利證書";
    if (f.includes("PEFC")) return "PEFC 永續森林管理驗證報告";
    if (f.includes("PFAS")) return "無 PFAS 氟化物安全檢驗報告";
    if (f.includes("FDA")) return "美國 FDA 食品接觸安全認證報告";
    if (f.includes("BIO")) return "歐盟 BIO 生物分解與堆肥檢驗報告";
    if (f.includes("_37_") || f.includes("_39_") || f.includes("_40_")) return "國際第三方食品安全與無毒檢驗報告";
    if (f.includes("paper_straws_comparison")) return "旺萊一體成型紙吸管 vs. 傳統紙吸管實測對比";
    if (f.includes("different_point_comparison")) return "無膠單層結構 vs. 傳統纏繞分層對比實拍";
    if (f.includes("paper_straws_specification")) return "一體成型紙吸管標準尺寸與裝箱明細表";
    if (f.includes("paper_straws_image")) return "一體成型無膠專利紙吸管實品展示";
    if (f.includes("Bossway_one-piece_formed")) return "1200W 一體成型無膠紙吸管高速製造機";
    if (f.includes("human_machine_interface")) return "成型機特寫：智慧 HMI 人機觸控介面";
    if (f.includes("make_without_adhesive")) return "成型機特寫：0% 化學膠水無膠成型系統";
    if (f.includes("high_speed_forming")) return "成型機特寫：高速自動化精密成型模組";
    if (f.includes("food_grade_stainless")) return "成型機特寫：100% SUS 食品級不鏽鋼機身";
    if (f.includes("one_strip")) return "成型機特寫：單一紙條省料進紙設計";
    if (f.includes("adhesive-free_forming")) return "成型機特寫：加熱加壓一體成型機構";
    if (f.includes("cooling")) return "成型機特寫：專屬冷卻定型結構設計";
    if (f.includes("improve_productivity")) return "成型機特寫：高效穩定產能輸出";
    if (f.includes("Professor_huang")) return "台灣旺萊生技 研發技術領袖 黃教授";
    if (f.includes("Exhibition_Japan")) return "日本國際食品與永續包材展覽現場";
    if (f.includes("Exhibition_Vietnam")) return "越南國際貿易展覽現場紀實";
    if (f.includes("Exhibition_Malaysia")) return "馬來西亞國際清真與環保展覽現場";
    if (f.includes("bossway_paper_straws")) return "Bossway / 台灣旺萊生技品牌形象";
    if (f.includes("sustainability")) return "循環經濟與永續減塑品牌理念";
    if (f.includes("Guanmiao-Buckwheat")) return "關廟日曬養生蕎麥麵（經典原味）";
    if (f.includes("Guanmiao-Turmeric")) return "關廟日曬養生蕎麥麵（黃金薑黃）";
    if (f.includes("3Q-Noodles")) return "3Q 綜合養生麵（火龍果・薑黃・抹茶）";
    if (f.includes("noodle-sun-drying")) return "台南關廟竹托盤溫室日曬實景";
    if (f.includes("noodle-weighing")) return "日曬麵條嚴謹秤重與品質把關";
    if (f.includes("raw_vinegar")) return "24 個月自然熟成純天然生醋實拍";
    if (f.includes("Pineapple")) return "24 個月純釀果醋 — 台灣鳳梨口味";
    if (f.includes("Mango")) return "24 個月純釀果醋 — 產地芒果口味";
    if (f.includes("Lychee")) return "24 個月純釀果醋 — 鮮甜荔枝口味";
    if (f.includes("Apple")) return "24 個月純釀果醋 — 清香蘋果口味";
    if (f.includes("Orange")) return "24 個月純釀果醋 — 陽光柳橙口味";
    if (f.includes("Pear")) return "24 個月純釀果醋 — 甘潤水梨口味";
    if (f.includes("fruit-vinegar_1") || f.includes("fruit-vinegar_2")) return "24 個月古法純釀果醋系列實景";
    if (f.includes("Get_Drunk_Together_Sake")) return "一起醉・高雄 147 號香米台灣清酒";
    if (f.includes("Strong_Burdock_Whisky")) return "強蒡威士忌・台南在地牛蒡精華";
    if (f.includes("Pre-and-Post-Treatment")) return "Spinning Sufi 液體醇化裝置實驗數據前後對比";
    return ph.title || "台灣旺萊生技實景";
  }

  function mapPhotoToProductCategory(ph) {
    const f = ph.filename || "";
    if (/(ISO|HACCP|patent|PEFC|PFAS|FDA|BIO|_37_|_39_|_40_)/i.test(f)) return "cert";
    if (ph.slug === "home" || ph.slug === "about-us" || f.includes("Professor_huang")) return "about";
    if (ph.slug.includes("paper-straws")) return "paper-straw";
    if (ph.slug.includes("production-machine")) return "machinery";
    if (ph.slug === "buckwheat-noodles" || ph.slug === "fruit-vinegar") return "agro-food";
    if (ph.slug === "alcohol" || ph.slug === "liquid-aging-device") return "beverage-tech";
    return "about";
  }

  function openLightbox(src, caption) {
    const lb = document.getElementById("lightbox-modal");
    const img = document.getElementById("lightbox-img");
    const cap = document.getElementById("lightbox-caption");
    if (!lb || !img) return;
    img.src = src;
    if (cap) cap.textContent = caption || "";
    lb.hidden = false;
  }

  document.addEventListener("click", (e) => {
    const target = e.target.closest("[data-lightbox-src]");
    if (target) {
      openLightbox(target.getAttribute("data-lightbox-src"), target.getAttribute("data-lightbox-cap"));
    }
  });
  document.getElementById("lightbox-close")?.addEventListener("click", () => {
    document.getElementById("lightbox-modal").hidden = true;
  });
  document.getElementById("lightbox-modal")?.addEventListener("click", (e) => {
    if (e.target.id === "lightbox-modal") e.target.hidden = true;
  });

  function renderProductRealGallery() {
    const grid = document.getElementById("product-real-gallery");
    if (!grid) return;
    const photos = (DATA.originalArchive?.photos || []).filter((ph) => {
      const cat = mapPhotoToProductCategory(ph);
      if (cat === "cert" || cat === "about") return false;
      return state.category === "all" || cat === state.category;
    });
    grid.innerHTML = photos
      .map((ph) => {
        const cap = formatPhotoCaption(ph);
        return `
        <div class="photo-tile" data-lightbox-src="${ph.file}" data-lightbox-cap="${cap}">
          <img src="${ph.file}" alt="${cap}" loading="lazy" />
          <div class="photo-tile-caption">${cap}</div>
        </div>`;
      })
      .join("");
  }

  function renderDistributedSections() {
    const archive = DATA.originalArchive || { photos: [], pages: [], articles: [] };
    const photos = archive.photos || [];

    // 1. Product real photos (synced with category tabs in /products)
    renderProductRealGallery();

    // 2. Patent & Certification Scans inside /certifications
    const certScansEl = document.getElementById("cert-scans-grid");
    if (certScansEl) {
      const scans = photos.filter((ph) => mapPhotoToProductCategory(ph) === "cert");
      certScansEl.innerHTML = scans
        .map((ph) => {
          const cap = formatPhotoCaption(ph);
          return `
          <div class="photo-tile cert-scan" data-lightbox-src="${ph.file}" data-lightbox-cap="${cap}">
            <img src="${ph.file}" alt="${cap}" loading="lazy" />
            <div class="photo-tile-caption">📜 ${cap}</div>
          </div>`;
        })
        .join("");
    }

    // 3. Founder & International Exhibitions inside /about
    const aboutExEl = document.getElementById("about-exhibitions-grid");
    if (aboutExEl) {
      const exPhotos = photos.filter((ph) => mapPhotoToProductCategory(ph) === "about");
      aboutExEl.innerHTML = exPhotos
        .map((ph) => {
          const cap = formatPhotoCaption(ph);
          return `
          <div class="photo-tile" data-lightbox-src="${ph.file}" data-lightbox-cap="${cap}">
            <img src="${ph.file}" alt="${cap}" loading="lazy" />
            <div class="photo-tile-caption">${cap}</div>
          </div>`;
        })
        .join("");
    }

    // 4. Industry Insights & Technical Articles inside /tools (100% In-Site Reader Modal — 5-Language)
    renderArticles();
  }

  function renderArticles() {
    const artEl = document.getElementById("original-articles-grid");
    if (!artEl) return;
    const articles = DATA.originalArchive?.articles || [];
    artEl.innerHTML = articles
      .map((a, idx) => {
        const loc = (a.i18n && a.i18n[state.lang]) || null;
        const cat = loc ? loc.category : a.category;
        const title = loc ? loc.title : a.title;
        const excerpt = loc ? loc.excerpt : (a.excerpt || "");
        return `
        <article class="article-card">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:0.5rem;margin-bottom:0.35rem;">
            <span class="article-date">📅 ${a.date}</span>
            ${cat ? `<span class="tag-pill">${cat}</span>` : ""}
          </div>
          <h4>${title}</h4>
          <p>${excerpt}</p>
          <button type="button" class="article-link" data-article-idx="${idx}" style="background:none;border:none;padding:0;cursor:pointer;font-family:inherit;">${t("btn_read_article")}</button>
        </article>`;
      })
      .join("");

    artEl.querySelectorAll("[data-article-idx]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const art = articles[Number(btn.dataset.articleIdx)];
        if (!art) return;
        openArticleModal(art);
      });
    });
  }

  function openArticleModal(art) {
    if (art && art.title) {
      sendPageTrack(`/article/${art.id || art.slug || "read"}`, `📰 專文：${art.title}`);
    }
    const modal = document.getElementById("spec-modal");
    const body = document.getElementById("spec-modal-body");
    if (!modal || !body) return;
    const sectionsHtml = (art.sections || [])
      .map((sec) => {
        const pHtml = sec.p ? `<p style="color:var(--ink);line-height:1.75;margin:0.45rem 0 0.9rem;">${sec.p}</p>` : "";
        const bHtml = (sec.bullets || []).length
          ? `<ul class="spec-list" style="margin:0.45rem 0 1rem;">${sec.bullets.map((b) => `<li>✓ ${b}</li>`).join("")}</ul>`
          : "";
        return `<div style="margin-bottom:0.9rem;"><h3 style="font-size:1.04rem;color:var(--emerald-deep);margin-bottom:0.25rem;">${sec.h || ""}</h3>${pHtml}${bHtml}</div>`;
      })
      .join("");

    body.innerHTML = `
      <div style="display:flex;align-items:center;gap:0.6rem;flex-wrap:wrap;margin-bottom:0.4rem;">
        <span class="tag-pill">${art.category || "產業專欄"}</span>
        <span style="font-size:0.8rem;color:var(--ink-soft);">📅 ${art.date || ""} · 台灣旺萊生技技術團隊</span>
      </div>
      <h2 style="color:var(--emerald-deep);margin:0.2rem 0 0.75rem;line-height:1.35;">${art.title}</h2>
      <p style="color:var(--ink-soft);background:#f4fbf6;border-left:3px solid var(--emerald);padding:0.75rem 1rem;border-radius:10px;margin-bottom:1.15rem;font-size:0.92rem;">${art.excerpt || ""}</p>
      ${sectionsHtml}
      <div style="display:flex;gap:0.7rem;flex-wrap:wrap;margin-top:1.25rem;padding-top:1rem;border-top:1px solid var(--border);">
        <button type="button" class="btn btn-primary" id="art-modal-rfq">📩 申請免費樣品 / 線上詢價</button>
        <a href="${DATA.company.line_url}" target="_blank" rel="noopener" class="btn btn-line">💬 官方 LINE ${DATA.company.line_id}</a>
      </div>
    `;
    modal.hidden = false;
    document.getElementById("art-modal-rfq")?.addEventListener("click", () => {
      modal.hidden = true;
      activateRoute("/rfq", true);
      const msgEl = document.getElementById("rfq-message");
      if (msgEl && !msgEl.value.trim()) {
        msgEl.value = `您好，我剛閱讀完專文「${art.title}」，想進一步索取免費樣品與報價，謝謝！`;
      }
    });
  }

  // ---------- Homepage Interactive Highlight Tabs ----------
  document.querySelectorAll("#home-highlight-tabs .hl-tab").forEach((tab) => {
    tab.addEventListener("click", () => {
      const target = tab.dataset.hl;
      document.querySelectorAll("#home-highlight-tabs .hl-tab").forEach((tEl) => {
        tEl.classList.toggle("active", tEl.dataset.hl === target);
      });
      document.querySelectorAll(".hl-stage .hl-panel").forEach((panel) => {
        const isActive = panel.dataset.hlPanel === target;
        panel.classList.toggle("active", isActive);
        panel.querySelectorAll("video").forEach((v) => {
          if (isActive) {
            if (v.classList.contains("lazy-video")) {
              if (v.dataset.src && !v.getAttribute("src")) {
                v.src = v.dataset.src;
                v.load();
              }
              v.play().catch(() => {});
            }
          } else {
            v.pause();
          }
        });
      });
    });
  });

  // ---------- Interactive 3D Parallax on Animated Hero Mascot ----------
  const heroFrame = document.getElementById("hero-cinema-frame");
  if (heroFrame) {
    heroFrame.addEventListener("mousemove", (e) => {
      const rect = heroFrame.getBoundingClientRect();
      const x = (e.clientX - rect.left) / rect.width - 0.5;
      const y = (e.clientY - rect.top) / rect.height - 0.5;
      heroFrame.style.transform = `perspective(900px) rotateY(${(x * 7).toFixed(2)}deg) rotateX(${(-y * 6).toFixed(2)}deg)`;
    });
    heroFrame.addEventListener("mouseleave", () => {
      heroFrame.style.transform = "perspective(900px) rotateY(0deg) rotateX(0deg)";
    });
  }

  // ---------- Smooth Scroll Reveal Observer ----------
  function initScrollReveal() {
    const targets = document.querySelectorAll(".pillar-card, .hero-metrics-bar, .hl-stage, .cert-banner-card, .product-card, .cert-card, .photo-tile");
    if (!("IntersectionObserver" in window)) return;
    const io = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add("is-visible");
            io.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.08 }
    );
    targets.forEach((el, idx) => {
      if (!el.classList.contains("is-visible")) {
        el.classList.add("reveal-on-scroll");
        el.style.transitionDelay = `${Math.min((idx % 4) * 65, 220)}ms`;
        io.observe(el);
      }
    });
  }

  // ---------- Video Sound Toggle (Hero, Pillar Cards & Product Cards — mutually exclusive audio) ----------
  document.addEventListener("click", (e) => {
    const btn = e.target.closest(".video-sound-toggle");
    if (!btn) return;
    e.stopPropagation();
    const isHero = btn.classList.contains("hero-video-sound-btn");
    const targetId = btn.dataset.videoTarget;
    const vid = targetId ? document.getElementById(targetId) : null;
    if (!vid) return;
    if (vid.dataset.src && !vid.getAttribute("src")) {
      vid.src = vid.dataset.src;
      vid.load();
    }
    const willUnmute = vid.muted;

    // Mute all other videos first so voices never overlap
    document.querySelectorAll(".video-sound-toggle").forEach((otherBtn) => {
      const otherVid = document.getElementById(otherBtn.dataset.videoTarget);
      const otherIsHero = otherBtn.classList.contains("hero-video-sound-btn");
      if (otherVid && otherVid !== vid) {
        otherVid.muted = true;
        otherBtn.classList.remove("is-unmuted");
        otherBtn.innerHTML = otherIsHero
          ? '<span class="sound-icon">🔇</span><span class="sound-label">開啟影片語音</span>'
          : '<span class="sound-icon">🔇</span><span class="sound-label">語音</span>';
      }
    });

    vid.muted = !willUnmute;
    if (willUnmute) {
      vid.currentTime = 0;
      vid.play().catch(() => {});
      btn.classList.add("is-unmuted");
      btn.innerHTML = isHero
        ? '<span class="sound-icon">🔊</span><span class="sound-label">語音播放中</span>'
        : '<span class="sound-icon">🔊</span><span class="sound-label">播放中</span>';
    } else {
      btn.classList.remove("is-unmuted");
      btn.innerHTML = isHero
        ? '<span class="sound-icon">🔇</span><span class="sound-label">開啟影片語音</span>'
        : '<span class="sound-icon">🔇</span><span class="sound-label">語音</span>';
    }
  });

  // ---------- Lite YouTube Click-to-Play (Zero Page Overhead, Preserves Layout) ----------
  document.addEventListener("click", (e) => {
    const trigger = e.target.closest(".yt-lite-trigger");
    if (!trigger) return;
    const ytId = trigger.dataset.ytId;
    if (!ytId) return;

    // Mute any unmuted HTML5 videos so audio never overlaps
    document.querySelectorAll(".video-sound-toggle").forEach((otherBtn) => {
      const otherVid = document.getElementById(otherBtn.dataset.videoTarget);
      const otherIsHero = otherBtn.classList.contains("hero-video-sound-btn");
      if (otherVid && !otherVid.muted) {
        otherVid.muted = true;
        otherBtn.classList.remove("is-unmuted");
        otherBtn.innerHTML = otherIsHero
          ? '<span class="sound-icon">🔇</span><span class="sound-label">開啟影片語音</span>'
          : '<span class="sound-icon">🔇</span><span class="sound-label">語音</span>';
      }
    });

    const iframe = document.createElement("iframe");
    iframe.className = "yt-lite-iframe";
    iframe.src = `https://www.youtube-nocookie.com/embed/${encodeURIComponent(ytId)}?autoplay=1&rel=0`;
    iframe.title = trigger.dataset.ytTitle || "Taiwan Wang Lai YouTube Video";
    iframe.allow = "accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share";
    iframe.allowFullscreen = true;
    iframe.loading = "lazy";
    trigger.replaceWith(iframe);
  });

  // ---------- Smart Viewport Lazy Video Controller (Saves 70%+ Initial Bandwidth) ----------
  function initLazyVideos() {
    const lazyVideos = document.querySelectorAll("video.lazy-video");
    if (!lazyVideos.length) return;
    if (!("IntersectionObserver" in window)) {
      lazyVideos.forEach((v) => {
        if (v.dataset.src && !v.getAttribute("src")) {
          v.src = v.dataset.src;
          v.load();
        }
        v.play().catch(() => {});
      });
      return;
    }
    const io = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          const v = entry.target;
          const hiddenTab = v.closest(".hl-panel") && !v.closest(".hl-panel").classList.contains("active");
          const hiddenView = v.closest(".spa-view") && !v.closest(".spa-view").classList.contains("active-view");
          if (entry.isIntersecting && !hiddenTab && !hiddenView) {
            if (v.dataset.src && !v.getAttribute("src")) {
              v.src = v.dataset.src;
              v.load();
            }
            v.play().catch(() => {});
          } else {
            v.pause();
          }
        });
      },
      { rootMargin: "160px 0px", threshold: 0.05 }
    );
    lazyVideos.forEach((v) => io.observe(v));
  }

  // ---------- Conversion Tracking Helper (GA4 / GTM / Google Ads) ----------
  function wlTrack(eventName, params = {}) {
    try {
      if (typeof window.gtag === "function") {
        window.gtag("event", eventName, params);
      }
      window.dataLayer = window.dataLayer || [];
      window.dataLayer.push(Object.assign({ event: eventName }, params));
    } catch (_) {}
  }

  document.addEventListener("click", (e) => {
    const a = e.target.closest("a[href]");
    if (!a) return;
    const href = a.getAttribute("href") || "";
    if (href.includes("lin.ee/") || href.includes("line.me")) {
      wlTrack("click_line", { location: state.route || "/" });
    } else if (href.startsWith("mailto:")) {
      wlTrack("click_email", { location: state.route || "/" });
    } else if (href.includes("wa.me/")) {
      wlTrack("click_whatsapp", { location: state.route || "/" });
    }
  });

  // ---------- Boot ----------
  setLanguage(state.lang);
  renderDistributedSections();
  updateCartBadge();
  activateRoute(window.location.pathname || DATA.initialRoute, false);
  setTimeout(() => {
    initScrollReveal();
    initLazyVideos();
  }, 60);
})();
