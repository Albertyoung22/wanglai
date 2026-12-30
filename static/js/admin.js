(() => {
  const isAuthed = document.body.dataset.authenticated === "true";

  // Login
  document.getElementById("admin-login-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const pwd = document.getElementById("admin-password").value;
    const errEl = document.getElementById("login-error");
    errEl.hidden = true;
    const res = await fetch("/api/admin/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ password: pwd }),
    });
    const data = await res.json();
    if (!res.ok || !data.ok) {
      errEl.textContent = "密碼錯誤，請再試一次。";
      errEl.hidden = false;
      return;
    }
    document.getElementById("login-screen").hidden = true;
    document.getElementById("crm-console").hidden = false;
    loadDashboard();
  });

  // Logout
  document.getElementById("btn-logout")?.addEventListener("click", async () => {
    await fetch("/api/admin/logout", { method: "POST" });
    window.location.reload();
  });

  // Tabs
  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      const target = btn.dataset.tab;
      document.getElementById("tab-rfqs").hidden = target !== "rfqs";
      const tabLeads = document.getElementById("tab-leads");
      if (tabLeads) tabLeads.hidden = target !== "leads";
      document.getElementById("tab-analytics").hidden = target !== "analytics";
      document.getElementById("tab-fb").hidden = target !== "fb";
      document.getElementById("tab-settings").hidden = target !== "settings";
      if (target === "leads") loadLeads();
      if (target === "analytics") loadAnalytics();
      if (target === "fb") loadFbStatus();
    });
  });

  // Load RFQs
  async function loadRfqs() {
    const status = document.getElementById("status-filter")?.value || "all";
    const res = await fetch(`/api/admin/rfqs?status=${encodeURIComponent(status)}`);
    if (res.status === 401) return;
    const data = await res.json();
    const items = data.items || [];

    document.getElementById("kpi-total").textContent = items.length;
    document.getElementById("kpi-new").textContent = items.filter((i) => i.status === "new").length;
    document.getElementById("kpi-quoted").textContent = items.filter((i) => i.status === "quoted").length;

    const tbody = document.getElementById("rfq-tbody");
    if (!items.length) {
      tbody.innerHTML = `<tr><td colspan="6" style="text-align:center;padding:2rem;color:#64748b;">尚無詢價單資料</td></tr>`;
      return;
    }

    tbody.innerHTML = items
      .map((r) => {
        const itemsHtml = (r.items || [])
          .map((it) => `<div>• ${it.name || it.sku} × <strong>${it.qty}</strong> ${it.note || ""}</div>`)
          .join("");
        const attachHtml = r.attachment_stored
          ? `<a href="/api/admin/rfqs/${r.id}/attachment" class="btn-outline" style="font-size:0.78rem;">📎 ${r.attachment_name}</a>`
          : `<span style="color:#94a3b8;">無</span>`;
        return `
        <tr data-rfq-id="${r.id}">
          <td><strong>${r.id}</strong><div style="font-size:0.76rem;color:#64748b;">${r.created_at}</div><div style="font-size:0.74rem;color:#15803d;">${r.lang}</div></td>
          <td><strong>${r.company}</strong><div>${r.contact_name}</div><div>${r.email}</div><div>${r.phone} (${r.country || "-"})</div></td>
          <td>${itemsHtml || "<em>一般洽詢</em>"}<div style="margin-top:6px;color:#475569;">${r.message || ""}</div></td>
          <td>${attachHtml}</td>
          <td>
            <select class="row-status">
              ${["new", "in_progress", "quoted", "won", "archived"]
                .map((s) => `<option value="${s}" ${r.status === s ? "selected" : ""}>${s}</option>`)
                .join("")}
            </select>
            <textarea class="row-notes" rows="2" placeholder="撰寫業務追蹤備註..." style="margin-top:6px;">${r.admin_notes || ""}</textarea>
          </td>
          <td>
            <div style="display:flex;flex-direction:column;gap:6px;">
              <button type="button" class="btn-emerald btn-save-row">儲存</button>
              <button type="button" class="btn-danger btn-del-rfq" style="font-size:0.78rem;padding:4px 8px;">🗑️ 刪除</button>
            </div>
          </td>
        </tr>`;
      })
      .join("");

    tbody.querySelectorAll(".btn-save-row").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const tr = btn.closest("tr");
        const id = tr.dataset.rfqId;
        const newStatus = tr.querySelector(".row-status").value;
        const newNotes = tr.querySelector(".row-notes").value;
        btn.textContent = "儲存中...";
        const res = await fetch(`/api/admin/rfqs/${id}`, {
          method: "PATCH",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ status: newStatus, admin_notes: newNotes }),
        });
        btn.textContent = res.ok ? "✓ 已儲存" : "失敗";
        setTimeout(() => (btn.textContent = "儲存"), 1600);
      });
    });

    tbody.querySelectorAll(".btn-del-rfq").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const tr = btn.closest("tr");
        const id = tr.dataset.rfqId;
        if (!window.confirm(`確定要永久刪除詢價單 ${id} 嗎？（例如垃圾機器人詢價）`)) return;
        btn.disabled = true;
        btn.textContent = "刪除中...";
        const res = await fetch(`/api/admin/rfqs/${id}`, { method: "DELETE" });
        if (res.ok) {
          loadRfqs();
        } else {
          btn.disabled = false;
          btn.textContent = "🗑️ 刪除";
          alert("刪除失敗，請稍後再試。");
        }
      });
    });
  }

  // Load Settings
  async function loadSettings() {
    const res = await fetch("/api/admin/settings");
    if (!res.ok) return;
    const { settings } = await res.json();
    document.getElementById("set-smtp-enabled").checked = Boolean(settings.smtp_enabled);
    document.getElementById("set-smtp-tls").checked = Boolean(settings.smtp_use_tls);
    document.getElementById("set-smtp-host").value = settings.smtp_host || "";
    document.getElementById("set-smtp-port").value = settings.smtp_port || 587;
    document.getElementById("set-smtp-user").value = settings.smtp_username || "";
    document.getElementById("set-smtp-pass").value = settings.smtp_password || "";
    document.getElementById("set-from-name").value = settings.smtp_from_name || "";
    document.getElementById("set-admin-email").value = settings.admin_notify_email || "";

    const backupTxt = settings.github_backup_configured
      ? `已連線 (${settings.last_backup_status || "ready"})`
      : "本地模式 (未設 GITHUB_TOKEN)";
    document.getElementById("kpi-backup").textContent = backupTxt;
  }

  document.getElementById("settings-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const payload = {
      smtp_enabled: document.getElementById("set-smtp-enabled").checked,
      smtp_use_tls: document.getElementById("set-smtp-tls").checked,
      smtp_host: document.getElementById("set-smtp-host").value,
      smtp_port: Number(document.getElementById("set-smtp-port").value || 587),
      smtp_username: document.getElementById("set-smtp-user").value,
      smtp_password: document.getElementById("set-smtp-pass").value,
      smtp_from_name: document.getElementById("set-from-name").value,
      admin_notify_email: document.getElementById("set-admin-email").value,
    };
    const res = await fetch("/api/admin/settings", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const msg = document.getElementById("settings-msg");
    msg.textContent = res.ok ? "✓ 郵件與系統設定已儲存並觸發非同步備份！" : "儲存失敗";
    msg.hidden = false;
  });

  document.getElementById("btn-backup-now")?.addEventListener("click", async () => {
    const btn = document.getElementById("btn-backup-now");
    btn.textContent = "備份中...";
    const res = await fetch("/api/admin/backup", { method: "POST" });
    const data = await res.json();
    alert(data.ok ? `備份成功！已上傳：${(data.uploaded || []).join(", ")}` : `備份狀態：${data.status || data.error}`);
    btn.textContent = "☁️ 立即備份至 GitHub";
    loadSettings();
  });

  document.getElementById("status-filter")?.addEventListener("change", loadRfqs);
  document.getElementById("btn-refresh")?.addEventListener("click", loadRfqs);

  function loadDashboard() {
    loadRfqs();
    loadSettings();
    loadAnalytics();
    loadFbStatus();
  }

  // ---------- Built-in Traffic & Pageview Analytics ----------
  const LANG_LABELS = {
    "zh-TW": "🇹🇼 繁體中文",
    en: "🇺🇸 English",
    ja: "🇯🇵 日本語",
    ko: "🇰🇷 한국어",
    vi: "🇻🇳 Tiếng Việt",
  };

  const DEVICE_LABELS = {
    mobile: "📱 手機 (Mobile)",
    desktop: "💻 桌機 (Desktop)",
    tablet: "📟 平板 (Tablet)",
  };

  function renderBarList(containerId, items, labelKey, countKey, labelMap = null) {
    const el = document.getElementById(containerId);
    if (!el) return;
    if (!items || !items.length) {
      el.innerHTML = `<div style="color:#64748b;font-size:0.84rem;">尚無流量紀錄，請先瀏覽官網頁面即可自動累計。</div>`;
      return;
    }
    const total = items.reduce((acc, it) => acc + (it[countKey] || 0), 0) || 1;
    const maxVal = Math.max(...items.map((it) => it[countKey] || 0), 1);
    el.innerHTML = items
      .map((it) => {
        const rawLbl = String(it[labelKey] || "-");
        const lbl = (labelMap && labelMap[rawLbl]) || rawLbl.replace(/</g, "&lt;");
        const val = it[countKey] || 0;
        const pct = Math.round((val / total) * 100);
        const wPct = Math.max(4, Math.round((val / maxVal) * 100));
        const extraUv = it.uv !== undefined ? ` <span style="color:#64748b;font-weight:500;">(${it.uv} UV)</span>` : "";
        return `
        <div class="bar-item">
          <div class="bar-item-head">
            <span class="bar-item-label">${lbl}</span>
            <span class="bar-item-val"><strong>${val}</strong>${extraUv} · ${pct}%</span>
          </div>
          <div class="bar-track"><div class="bar-fill" style="width:${wPct}%"></div></div>
        </div>`;
      })
      .join("");
  }

  async function loadAnalytics() {
    const days = document.getElementById("analytics-days")?.value || "14";
    const res = await fetch(`/api/admin/analytics?days=${encodeURIComponent(days)}`);
    if (!res.ok) return;
    const data = await res.json();
    if (!data.ok) return;

    const k = data.kpi || {};
    const fmt = (obj) => `${(obj?.pv || 0).toLocaleString()} / ${(obj?.uv || 0).toLocaleString()}`;
    const elTodayPv = document.getElementById("kpi-today-pv");
    if (elTodayPv) elTodayPv.textContent = (k.today?.pv || 0).toLocaleString();
    const setT = (id, v) => {
      const e = document.getElementById(id);
      if (e) e.textContent = v;
    };
    setT("an-today", fmt(k.today));
    setT("an-7d", fmt(k.last_7d));
    setT("an-30d", fmt(k.last_30d));
    setT("an-all", fmt(k.all_time));
    setT("analytics-updated", `最後更新：${data.generated_at || ""}`);

    // Trend chart
    const trendEl = document.getElementById("analytics-trend-chart");
    const trend = data.daily_trend || [];
    if (trendEl) {
      const maxPv = Math.max(...trend.map((d) => d.pv), 1);
      trendEl.innerHTML = trend
        .map((d) => {
          const pvH = Math.max(d.pv > 0 ? 6 : 2, Math.round((d.pv / maxPv) * 130));
          const uvH = Math.max(d.uv > 0 ? 4 : 0, Math.round((d.uv / maxPv) * 130));
          return `
          <div class="trend-col" title="${d.day}｜瀏覽 ${d.pv} 次 / 獨立訪客 ${d.uv} 人">
            <div class="trend-val">${d.pv || ""}</div>
            <div class="trend-bars">
              <div class="trend-bar-pv" style="height:${pvH}px"></div>
              <div class="trend-bar-uv" style="height:${uvH}px"></div>
            </div>
            <div class="trend-lbl">${d.label}</div>
          </div>`;
        })
        .join("");
    }

    renderBarList(
      "analytics-top-pages",
      (data.top_pages || []).map((p) => ({
        ...p,
        display: p.label && p.label !== p.path ? `${p.label} (${p.path})` : p.path,
      })),
      "display",
      "pv"
    );
    renderBarList("analytics-langs", data.by_lang, "lang", "pv", LANG_LABELS);
    renderBarList("analytics-referrers", data.by_referrer, "referrer", "pv");
    renderBarList("analytics-devices", data.by_device, "device", "pv", DEVICE_LABELS);

    const tbody = document.getElementById("analytics-recent-tbody");
    if (tbody) {
      const rows = data.recent || [];
      if (!rows.length) {
        tbody.innerHTML = `<tr><td colspan="6" style="text-align:center;padding:1.5rem;color:#64748b;">尚無造訪紀錄</td></tr>`;
      } else {
        tbody.innerHTML = rows
          .map((r) => {
            const pPath = String(r.path || "/").replace(/</g, "&lt;");
            const pLbl = String(r.page_label || pPath).replace(/</g, "&lt;");
            const pageHtml =
              pLbl !== pPath
                ? `<strong>${pLbl}</strong> <span style="font-size:0.76rem;color:#64748b;">(${pPath})</span>`
                : `<strong>${pPath}</strong>`;
            const ipStr = String(r.ip || "-").replace(/</g, "&lt;");
            return `
          <tr>
            <td style="white-space:nowrap;">${r.ts}</td>
            <td>${pageHtml}</td>
            <td style="font-family:monospace;font-size:0.82rem;color:#0f3d2e;white-space:nowrap;">${ipStr}</td>
            <td>${LANG_LABELS[r.lang] || r.lang}</td>
            <td>${DEVICE_LABELS[r.device] || r.device}</td>
            <td>${String(r.referrer || "-").replace(/</g, "&lt;")}</td>
          </tr>`;
          })
          .join("");
      }
    }
  }

  document.getElementById("analytics-days")?.addEventListener("change", loadAnalytics);
  document.getElementById("btn-analytics-refresh")?.addEventListener("click", loadAnalytics);

  // ---------- Facebook Auto-Post Console ----------
  const FB_PRESETS = {
    straw_8h: {
      title: "台灣旺萊生技｜無膠專利紙吸管 8 小時珍奶耐泡實測",
      media: "static/videos/cg_straw_8h.mp4",
      message: `喝珍珠奶茶最怕紙吸管泡不到 30 分鐘就軟爛、滿口紙漿味？
台灣旺萊生技（Taiwan Wang Lai Biotech）獨家 Bossway 專利單張熱壓技術，徹底顛覆您對紙吸管的印象！

✅ 實測耐泡 8 小時以上：從早喝到晚依然挺立、不軟化、不散開
✅ 0% 化學白膠、0% 塑膠淋膜、0% PFAS：單張食品級原紙一體成型，無紙味更安心
✅ 13mm 強化斜口設計：專為珍珠奶茶打造，一戳即破封膜、珍珠不卡管
✅ 國際環保認證：通過 OK compost HOME、FLUSTIX 等多項認證，100% 家庭堆肥分解
✅ 主力規格供應：8mm（咖啡／果汁／手搖茶飲／冰沙）、13mm（珍珠奶茶／配料飲品），支援 18cm / 21cm 與平口／斜口客製

📩 連鎖餐飲採購、企業 ESG 減塑、海外代理與免費樣品實測申請：
💬 官方 LINE（@742mmdwz）：https://lin.ee/uocyRne
🌐 台灣旺萊生技官網：https://fapolu.com.tw/wanglai/

#台灣旺萊生技 #無膠紙吸管 #一體成型紙吸管 #珍奶吸管 #環保紙吸管 #手搖飲必備 #PFASFree #ESG永續 #台灣專利`,
    },
    straw_compost: {
      title: "100% 家庭堆肥分解｜台灣旺萊無膠紙吸管，回歸大地不留負擔",
      media: "static/videos/cg_straw_compost.mp4",
      message: `一支紙吸管的終點，不該是塑膠微粒或化學殘留，而是回歸土壤、孕育新芽 🌱

台灣旺萊生技獨家單張原紙熱壓成型技術：
✅ 0% 化學白膠、0% 塑膠淋膜、0% PFAS
✅ 通過歐盟 TÜV OK compost HOME 家庭堆肥認證 & FLUSTIX 減塑認證
✅ 室溫可保存 2 年、冷熱飲耐泡 8 小時以上

📩 企業 ESG 減塑採購／免費樣品實測：
💬 官方 LINE（@742mmdwz）：https://lin.ee/uocyRne
🌐 官網：https://fapolu.com.tw/wanglai/

#台灣旺萊生技 #家庭堆肥 #OKcompostHOME #FLUSTIX #PFASFree #無膠紙吸管 #ESG永續`,
    },
    machine: {
      title: "台灣旺萊 1200W 超節能無膠紙吸管成型機｜全球整廠授權",
      media: "static/videos/cg_machine.mp4",
      message: `顛覆傳統高耗能 5000W 濕式捲管機！⚙️
台灣旺萊生技專利一體成型無膠紙吸管高速製造機：

✅ 額定功率僅 1,200W（省電 75% 以上）
✅ 精巧佔地 700 × 150 cm（省下 70% 廠房空間）
✅ 免膠水槽、免烘乾爐，100% 食品級不鏽鋼機身
✅ 擁有美國、台灣、中國多國發明與新型專利，支援全球整廠輸出與專利授權

📩 整廠設備評估與海外代理洽詢：
💬 官方 LINE（@742mmdwz）：https://lin.ee/uocyRne
🌐 官網：https://fapolu.com.tw/wanglai/

#台灣旺萊生技 #紙吸管成型機 #整廠輸出 #節能設備 #台灣專利 #ESG`,
    },
  };

  async function loadFbStatus() {
    const res = await fetch("/api/admin/fb/status");
    if (!res.ok) return;
    const data = await res.json();
    const pidInput = document.getElementById("fb-page-id");
    const tokInput = document.getElementById("fb-access-token");
    if (pidInput && data.page_id) pidInput.value = data.page_id;
    if (tokInput && data.token_configured && !tokInput.value) {
      tokInput.placeholder = "已設定 Token（留空或 ******** 維持原設定）";
    }

    const mediaBox = document.getElementById("fb-builtin-media-list");
    if (mediaBox) {
      mediaBox.innerHTML = (data.builtin_media || [])
        .map(
          (m) => `
        <label class="fb-media-chip">
          <input type="checkbox" name="builtin_pick" value="${m.path}" data-type="${m.type}" />
          <span>${m.label}</span>
        </label>`
        )
        .join("");
    }

    const histBox = document.getElementById("fb-history-list");
    if (histBox) {
      const rows = data.history || [];
      if (!rows.length) {
        histBox.innerHTML = `<div style="color:#64748b;font-size:0.84rem;">尚無發文紀錄</div>`;
      } else {
        histBox.innerHTML = rows
          .slice(0, 8)
          .map((h) => {
            const badge =
              h.status === "published"
                ? `<span class="fb-badge ok">已發布</span>`
                : h.status === "scheduled"
                ? `<span class="fb-badge sched">已排程 ${h.scheduled_for || ""}</span>`
                : `<span class="fb-badge err">失敗</span>`;
            const link = h.post_url
              ? `<a href="${h.post_url}" target="_blank" rel="noopener" style="color:#1877f2;font-weight:700;">查看貼文 ↗</a>`
              : "";
            const errTxt = h.error ? `<div style="color:#b91c1c;font-size:0.78rem;margin-top:3px;">${h.error}</div>` : "";
            return `
            <div class="fb-history-item">
              <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;">
                ${badge}
                <span style="font-size:0.75rem;color:#64748b;">${h.created_at || ""}</span>
              </div>
              <div style="font-size:0.82rem;color:#1e293b;margin-top:4px;">${(h.message_preview || "").replace(/</g, "&lt;")}</div>
              ${errTxt}
              ${link ? `<div style="margin-top:4px;font-size:0.78rem;">${link}</div>` : ""}
            </div>`;
          })
          .join("");
      }
    }
  }

  document.querySelectorAll(".btn-fb-preset").forEach((btn) => {
    btn.addEventListener("click", () => {
      const p = FB_PRESETS[btn.dataset.preset];
      if (!p) return;
      document.getElementById("fb-post-message").value = p.message;
      document.getElementById("fb-post-title").value = p.title;
      document.querySelectorAll('input[name="builtin_pick"]').forEach((cb) => {
        cb.checked = cb.value === p.media;
      });
    });
  });

  document.getElementById("fb-config-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const btn = document.getElementById("btn-fb-verify");
    const fbMsg = document.getElementById("fb-config-feedback");
    btn.disabled = true;
    btn.textContent = "連線驗證中...";
    fbMsg.hidden = true;
    try {
      const res = await fetch("/api/admin/fb/config", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          fb_page_id: document.getElementById("fb-page-id").value.trim(),
          fb_page_access_token: document.getElementById("fb-access-token").value.trim(),
          verify: true,
        }),
      });
      const data = await res.json();
      fbMsg.className = data.ok ? "success-msg" : "error-msg";
      fbMsg.textContent = data.ok
        ? `✓ 連線成功！粉專名稱：${data.page_name || data.page_id}`
        : `✕ ${data.error || "驗證失敗"}`;
      fbMsg.hidden = false;
      if (data.ok) {
        document.getElementById("fb-access-token").value = "";
        loadFbStatus();
      }
    } finally {
      btn.disabled = false;
      btn.textContent = "✅ 儲存並測試粉專連線";
    }
  });

  document.getElementById("fb-post-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const btn = document.getElementById("btn-fb-publish");
    const msgEl = document.getElementById("fb-post-feedback");
    btn.disabled = true;
    btn.textContent = "上傳與發布中（影片約需 10–30 秒）...";
    msgEl.hidden = true;

    try {
      const fd = new FormData();
      fd.append("message", document.getElementById("fb-post-message").value);
      fd.append("title", document.getElementById("fb-post-title").value);
      fd.append("scheduled_time", document.getElementById("fb-scheduled-time").value);

      const selectedBuiltins = Array.from(document.querySelectorAll('input[name="builtin_pick"]:checked')).map(
        (cb) => cb.value
      );
      if (selectedBuiltins.length) {
        fd.append("builtin_media", JSON.stringify(selectedBuiltins));
      }

      const fileInput = document.getElementById("fb-media-files");
      for (const file of fileInput.files || []) {
        fd.append("media_files", file);
      }

      const res = await fetch("/api/admin/fb/post", { method: "POST", body: fd });
      const data = await res.json();
      msgEl.className = data.ok ? "success-msg" : "error-msg";
      msgEl.innerHTML = data.ok
        ? `✓ ${data.status === "scheduled" ? "排程成功" : "發布成功"}！ <a href="${data.post_url}" target="_blank" rel="noopener" style="color:#0f3d2e;text-decoration:underline;">立即檢視貼文 ↗</a>`
        : `✕ ${data.error || "發布失敗"}`;
      msgEl.hidden = false;
      if (data.ok) {
        fileInput.value = "";
        loadFbStatus();
      }
    } catch (err) {
      msgEl.className = "error-msg";
      msgEl.textContent = `✕ 網路錯誤：${err}`;
      msgEl.hidden = false;
    } finally {
      btn.disabled = false;
      btn.textContent = "🚀 發布／排程至 Facebook 粉專";
    }
  });

  // =========================================================================
  // Autonomous B2B Lead Hunter & Outreach Autopilot (客群獵線與推展巡航)
  // =========================================================================
  let cachedLeads = [];
  let activeModalLeadId = null;
  let leadsCurrentPage = 1;
  let leadsPageSize = 15;

  function escLead(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;")
      .replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }

  const PRODUCT_LINE_BADGES = {
    machine: { label: "⚙️ 1200W 成型機", bg: "#e0f2fe", fg: "#0369a1" },
    straw: { label: "🧋 無膠紙吸管", bg: "#dcfce7", fg: "#15803d" },
    noodles: { label: "🍜 關廟日曬麵", bg: "#fef3c7", fg: "#b45309" },
    vinegar: { label: "🍍 純釀鮮果醋", bg: "#ffedd5", fg: "#c2410c" },
    spirits: { label: "🍶 職人酒品", bg: "#f3e8ff", fg: "#7e22ce" },
  };

  async function loadLeads() {
    const productLine = document.getElementById("lead-product-line-filter")?.value || "all";
    const status = document.getElementById("lead-status-filter")?.value || "all";
    const industry = document.getElementById("lead-industry-filter")?.value || "all";
    const q = document.getElementById("lead-search")?.value || "";
    const res = await fetch(
      `/api/admin/leads?product_line=${encodeURIComponent(productLine)}&status=${encodeURIComponent(status)}&industry=${encodeURIComponent(industry)}&q=${encodeURIComponent(q)}`
    );
    if (!res.ok) return;
    const data = await res.json();
    cachedLeads = data.items || [];
    const kpi = data.kpi || {};
    const cfg = data.config || {};

    const setT = (id, v) => { const el = document.getElementById(id); if (el) el.textContent = v; };
    setT("ld-kpi-total", kpi.total ?? 0);
    setT("ld-kpi-discovered", kpi.discovered ?? 0);
    setT("ld-kpi-sent", kpi.total_emails_sent ?? 0);
    setT("ld-kpi-won", (kpi.replied || 0) + (kpi.won || 0));

    const pill = document.getElementById("autopilot-status-pill");
    const badge = document.getElementById("tab-leads-badge");
    if (pill) {
      if (cfg.enabled) {
        pill.textContent = "🟢 四大產品線全自動客群獵線與推展巡航中";
        pill.style.background = "#15803d";
      } else {
        pill.textContent = "⏸️ 自動巡航已暫停";
        pill.style.background = "#b45309";
      }
    }
    if (badge) badge.textContent = cfg.enabled ? `巡航中 (${kpi.total || 0})` : `已暫停 (${kpi.total || 0})`;

    const smtpPill = document.getElementById("autopilot-smtp-pill");
    if (smtpPill) {
      const byPl = kpi.by_product_line || {};
      const plSummary = `⚙️機台 ${byPl.machine || 0} · 🧋吸管 ${byPl.straw || 0} · 🍜關廟麵 ${byPl.noodles || 0} · 🍍果醋 ${byPl.vinegar || 0} · 🍶酒品 ${byPl.spirits || 0}`;
      smtpPill.textContent = cfg.smtp_ready
        ? `✅ SMTP 就緒｜${plSummary}`
        : `⚠️ 尚未設定 SMTP｜${plSummary}`;
    }

    const elEn = document.getElementById("ap-enabled");
    const elAe = document.getElementById("ap-auto-email");
    const elIv = document.getElementById("ap-interval");
    const elBt = document.getElementById("ap-batch");
    const elPl = document.getElementById("ap-product-line");
    if (elEn) elEn.checked = !!cfg.enabled;
    if (elAe) elAe.checked = !!cfg.auto_email;
    if (elIv && cfg.interval_hours) elIv.value = String(cfg.interval_hours);
    if (elBt && cfg.batch_size) elBt.value = String(cfg.batch_size);
    if (elPl && cfg.target_product_line) elPl.value = String(cfg.target_product_line);

    renderLeadsPage();

    const logsEl = document.getElementById("autopilot-logs-list");
    const logs = data.logs || [];
    if (logsEl) {
      logsEl.innerHTML = logs.length
        ? logs.map((lg) => `<div style="padding:4px 0;border-bottom:1px dashed #e2e8f0;"><code style="color:#64748b;">[${escLead(lg.run_at)}]</code> <span style="font-weight:700;color:#0f4c3a;">(${escLead(lg.trigger_source)})</span> ${escLead(lg.summary)}</div>`).join("")
        : `<div style="color:#94a3b8;">尚無巡航執行紀錄</div>`;
    }
  }

  function renderLeadsPage() {
    const tbody = document.getElementById("leads-tbody");
    const infoEl = document.getElementById("leads-page-info");
    const btnsEl = document.getElementById("leads-page-btns");
    if (!tbody) return;

    const total = cachedLeads.length;
    const totalPages = Math.max(1, Math.ceil(total / leadsPageSize));
    if (leadsCurrentPage > totalPages) leadsCurrentPage = totalPages;
    if (leadsCurrentPage < 1) leadsCurrentPage = 1;

    if (!total) {
      tbody.innerHTML = `<tr><td colspan="6" style="text-align:center;padding:2rem;color:#64748b;">目前沒有符合條件的客群名單，請點「🚀 立即執行一輪巡航」或「🌐 載入 100 家四大產品線名單」自動獵獲！</td></tr>`;
      if (infoEl) infoEl.textContent = "共 0 筆名單";
      if (btnsEl) btnsEl.innerHTML = "";
      return;
    }

    const startIdx = (leadsCurrentPage - 1) * leadsPageSize;
    const endIdx = Math.min(total, startIdx + leadsPageSize);
    const pageRows = cachedLeads.slice(startIdx, endIdx);

    tbody.innerHTML = pageRows.map((l) => {
      const plInfo = PRODUCT_LINE_BADGES[l.product_line] || PRODUCT_LINE_BADGES.machine;
      return `
      <tr data-lead-id="${l.id}">
        <td>
          <span style="display:inline-block;padding:2px 8px;border-radius:999px;font-size:0.72rem;font-weight:800;background:${plInfo.bg};color:${plInfo.fg};margin-bottom:4px;">${plInfo.label}</span><br/>
          <strong>${escLead(l.company_name)}</strong>
          <div style="font-size:0.76rem;color:#64748b;">📍 ${escLead(l.region || "台灣")}</div>
          ${l.website ? `<a href="${escLead(l.website)}" target="_blank" rel="noopener" style="font-size:0.75rem;color:#15803d;">🌐 官網 ↗</a>` : ""}
        </td>
        <td>
          <div style="font-weight:700;color:#0f4c3a;font-size:0.82rem;">${escLead(l.industry_name)}</div>
          <div style="font-size:0.76rem;color:#475569;margin-top:4px;">${escLead(l.recommended_product)}</div>
        </td>
        <td style="font-size:0.82rem;color:#334155;">${escLead(l.pain_point || "—")}</td>
        <td style="font-size:0.8rem;">
          <div>✉️ ${escLead(l.contact_email || "未填")}</div>
          <div>📞 ${escLead(l.contact_phone || "—")}</div>
          <div style="margin-top:5px;">
            ${
              (l.outreach_count || 0) > 0
                ? `<span style="display:inline-block;padding:2px 8px;border-radius:999px;background:#dcfce7;color:#15803d;font-weight:800;font-size:0.74rem;">✅ 已寄出 ${l.outreach_count} 次</span>`
                : l.last_outreach_error
                ? `<span style="display:inline-block;padding:2px 8px;border-radius:999px;background:#fee2e2;color:#b91c1c;font-weight:800;font-size:0.74rem;">❌ 寄送失敗</span>`
                : `<span style="display:inline-block;padding:2px 8px;border-radius:999px;background:#fef3c7;color:#b45309;font-weight:800;font-size:0.74rem;">⏳ 尚未寄出</span>`
            }
            ${l.last_outreach_at ? `<div style="font-size:0.73rem;color:#64748b;margin-top:2px;">🕒 ${escLead(l.last_outreach_at)}</div>` : ""}
            ${l.last_outreach_error ? `<div style="font-size:0.73rem;color:#b91c1c;margin-top:2px;">原因：${escLead(l.last_outreach_error)}</div>` : ""}
          </div>
        </td>
        <td>
          <select class="lead-row-status" style="width:100%;margin-bottom:6px;">
            <option value="discovered" ${l.status === "discovered" ? "selected" : ""}>🔍 新獵獲</option>
            <option value="contacted" ${l.status === "contacted" ? "selected" : ""}>✉️ 已聯繫</option>
            <option value="replied" ${l.status === "replied" ? "selected" : ""}>💬 已回覆</option>
            <option value="won" ${l.status === "won" ? "selected" : ""}>🏆 已成交</option>
          </select>
          <input type="text" class="lead-row-notes" value="${escLead(l.notes || "")}" placeholder="內部備註..." style="width:100%;font-size:0.78rem;padding:4px 6px;border:1px solid #cbd5e1;border-radius:6px;" />
        </td>
        <td>
          <div style="display:flex;flex-direction:column;gap:5px;">
            <button type="button" class="btn-outline btn-lead-preview" style="font-size:0.76rem;padding:4px 8px;">👁️ 開發信／寄信</button>
            <button type="button" class="btn-emerald btn-lead-save" style="font-size:0.76rem;padding:4px 8px;">💾 儲存狀態</button>
            <button type="button" class="btn-danger btn-lead-del" style="font-size:0.74rem;padding:3px 8px;">🗑️ 刪除</button>
          </div>
        </td>
      </tr>
    `;
    }).join("");

    if (infoEl) {
      infoEl.textContent = `顯示第 ${startIdx + 1}–${endIdx} 筆，共 ${total} 筆（第 ${leadsCurrentPage} / ${totalPages} 頁）`;
    }

    if (btnsEl) {
      const mkBtn = (label, page, disabled = false, active = false) =>
        `<button type="button" class="${active ? "btn-emerald" : "btn-outline"} btn-lead-page" data-page="${page}" ${disabled ? "disabled" : ""} style="padding:4px 10px;font-size:0.8rem;${disabled ? "opacity:0.45;cursor:not-allowed;" : ""}">${label}</button>`;
      const parts = [];
      parts.push(mkBtn("⏮️ 首頁", 1, leadsCurrentPage <= 1));
      parts.push(mkBtn("◀ 上一頁", leadsCurrentPage - 1, leadsCurrentPage <= 1));

      let pStart = Math.max(1, leadsCurrentPage - 2);
      let pEnd = Math.min(totalPages, pStart + 4);
      pStart = Math.max(1, pEnd - 4);
      for (let p = pStart; p <= pEnd; p++) {
        parts.push(mkBtn(String(p), p, false, p === leadsCurrentPage));
      }

      parts.push(mkBtn("下一頁 ▶", leadsCurrentPage + 1, leadsCurrentPage >= totalPages));
      parts.push(mkBtn("末頁 ⏭️", totalPages, leadsCurrentPage >= totalPages));
      btnsEl.innerHTML = parts.join("");
    }
  }

  document.getElementById("leads-page-btns")?.addEventListener("click", (e) => {
    const btn = e.target.closest(".btn-lead-page");
    if (!btn || btn.disabled) return;
    const p = Number(btn.dataset.page || 1);
    if (p >= 1) {
      leadsCurrentPage = p;
      renderLeadsPage();
      document.getElementById("leads-tbody")?.closest(".table-wrap")?.scrollIntoView({ behavior: "smooth", block: "nearest" });
    }
  });

  document.getElementById("leads-page-size")?.addEventListener("change", (e) => {
    leadsPageSize = Number(e.target.value || 15);
    leadsCurrentPage = 1;
    renderLeadsPage();
  });

  document.getElementById("lead-product-line-filter")?.addEventListener("change", () => { leadsCurrentPage = 1; loadLeads(); });
  document.getElementById("lead-status-filter")?.addEventListener("change", () => { leadsCurrentPage = 1; loadLeads(); });
  document.getElementById("lead-industry-filter")?.addEventListener("change", () => { leadsCurrentPage = 1; loadLeads(); });
  document.getElementById("lead-search")?.addEventListener("input", () => {
    clearTimeout(window.__wlLeadSearchTimer);
    window.__wlLeadSearchTimer = setTimeout(() => { leadsCurrentPage = 1; loadLeads(); }, 220);
  });
  document.getElementById("btn-leads-refresh")?.addEventListener("click", loadLeads);

  document.getElementById("btn-autopilot-run")?.addEventListener("click", async (e) => {
    const btn = e.currentTarget;
    const fb = document.getElementById("ap-feedback");
    btn.disabled = true;
    btn.textContent = "🛰️ 四大產品線巡航中...";
    try {
      const res = await fetch("/api/admin/leads/autopilot/run", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          batch_size: Number(document.getElementById("ap-batch")?.value || 4),
          auto_email: !!document.getElementById("ap-auto-email")?.checked,
          product_line: document.getElementById("ap-product-line")?.value || "all",
        }),
      });
      const data = await res.json();
      if (fb) fb.textContent = data.summary || "巡航完成！";
      loadLeads();
    } finally {
      btn.disabled = false;
      btn.textContent = "🚀 立即執行一輪巡航";
    }
  });

  function showBulkSendReport(data) {
    const modal = document.getElementById("bulk-send-report-modal");
    const sumEl = document.getElementById("bulk-report-summary");
    const bodyEl = document.getElementById("bulk-report-body");
    if (!modal || !sumEl || !bodyEl) return;

    sumEl.textContent = data.summary || `成功 ${data.sent_count || 0} 封 / 失敗 ${data.failed_count || 0} 封 / 略過 ${data.skipped_count || 0} 筆`;

    const sent = data.sent_list || [];
    const failed = data.failed_list || [];
    const skipped = data.skipped_list || [];
    const sections = [];

    if (sent.length) {
      sections.push(`
        <div style="margin-bottom:14px;">
          <h4 style="margin:0 0 6px;color:#15803d;">✅ 成功寄出（${sent.length} 家）</h4>
          <div style="max-height:220px;overflow:auto;border:1px solid #dcfce7;border-radius:8px;padding:8px 10px;background:#f8fff9;">
            ${sent.map((x, i) => `<div style="padding:3px 0;border-bottom:1px dashed #e2e8f0;">${i + 1}. <strong>${escLead(x.company_name)}</strong> <span style="color:#64748b;">(${escLead(x.contact_email)})</span> · <span style="color:#15803d;">${escLead(x.sent_at || "")}</span></div>`).join("")}
          </div>
        </div>
      `);
    }
    if (failed.length) {
      sections.push(`
        <div style="margin-bottom:14px;">
          <h4 style="margin:0 0 6px;color:#b91c1c;">❌ 寄送失敗（${failed.length} 家）</h4>
          <div style="max-height:200px;overflow:auto;border:1px solid #fecaca;border-radius:8px;padding:8px 10px;background:#fff5f5;">
            ${failed.map((x, i) => `<div style="padding:3px 0;border-bottom:1px dashed #fecaca;">${i + 1}. <strong>${escLead(x.company_name)}</strong> (${escLead(x.contact_email)}) — <span style="color:#b91c1c;">${escLead(x.error || "寄送失敗")}</span></div>`).join("")}
          </div>
        </div>
      `);
    }
    if (skipped.length) {
      sections.push(`
        <div style="margin-bottom:6px;">
          <h4 style="margin:0 0 6px;color:#b45309;">⏭️ 略過未寄（${skipped.length} 家）</h4>
          <div style="max-height:160px;overflow:auto;border:1px solid #fde68a;border-radius:8px;padding:8px 10px;background:#fffbeb;">
            ${skipped.map((x, i) => `<div style="padding:3px 0;border-bottom:1px dashed #fde68a;">${i + 1}. <strong>${escLead(x.company_name)}</strong> (${escLead(x.contact_email)}) — ${escLead(x.reason || "")}</div>`).join("")}
          </div>
        </div>
      `);
    }
    if (!sections.length) {
      sections.push(`<div style="color:#64748b;padding:12px 0;">本次沒有需要寄出的待發名單（所有目標企業皆已寄過信）。</div>`);
    }

    bodyEl.innerHTML = sections.join("");
    modal.hidden = false;
  }

  document.getElementById("btn-close-bulk-report")?.addEventListener("click", () => {
    const m = document.getElementById("bulk-send-report-modal");
    if (m) m.hidden = true;
  });

  document.getElementById("btn-leads-send-all")?.addEventListener("click", async (e) => {
    const btn = e.currentTarget;
    const fb = document.getElementById("ap-feedback");
    const activePl = document.getElementById("lead-product-line-filter")?.value || "all";
    const plLabel = activePl === "all" ? "全部四大產品線" : (PRODUCT_LINE_BADGES[activePl]?.label || activePl);
    const pendingCount = Number(document.getElementById("ld-kpi-discovered")?.textContent || "0");
    const msg = pendingCount > 0
      ? `確定要一次寄出【${plLabel}】尚未寄信的待聯繫企業專屬開發信嗎？（成型機發英文提案、吸管／關廟麵／果醋發中文專屬提案）`
      : `確定要檢查並一次寄出【${plLabel}】所有尚未寄信的開發信嗎？`;
    if (!window.confirm(msg)) return;
    btn.disabled = true;
    btn.textContent = "📨 批量寄送中，請稍候...";
    if (fb) fb.textContent = `正在透過 SMTP 逐封寄出【${plLabel}】專屬開發信...`;
    try {
      const res = await fetch("/api/admin/leads/send-all", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ include_contacted: false, product_line: activePl }),
      });
      const data = await res.json();
      if (!res.ok || !data.ok) {
        if (fb) {
          fb.style.color = "#b91c1c";
          fb.textContent = data.error || "批量寄送失敗";
        }
      } else {
        if (fb) {
          fb.style.color = "#15803d";
          fb.textContent = data.summary || `已完成批量寄送（${data.sent_count || 0} 封）`;
        }
        showBulkSendReport(data);
        loadLeads();
      }
    } catch (err) {
      if (fb) {
        fb.style.color = "#b91c1c";
        fb.textContent = "連線錯誤，請稍後再試";
      }
    } finally {
      btn.disabled = false;
      btn.textContent = "📨 一次寄出全部待發名單";
    }
  });

  document.getElementById("btn-leads-reset-machinery")?.addEventListener("click", async (e) => {
    const btn = e.currentTarget;
    const fb = document.getElementById("ap-feedback");
    if (!window.confirm("確定要一次載入 100 家四大產品線精選名單（⚙️1200W 成型機 25 家＋🧋紙吸管 25 家＋🍜關廟麵 25 家＋🍍鮮果果醋 25 家，會保留既有聯絡紀錄不覆蓋）嗎？")) return;
    btn.disabled = true;
    btn.textContent = "🌐 匯入 100 家名單中...";
    try {
      const res = await fetch("/api/admin/leads/reset-machinery", { method: "POST" });
      const data = await res.json();
      if (fb) {
        fb.style.color = "#15803d";
        fb.textContent = data.summary || "已載入 100 家四大產品線名單！";
      }
      loadLeads();
    } finally {
      btn.disabled = false;
      btn.textContent = "🌐 載入 100 家四大產品線名單";
    }
  });

  document.getElementById("btn-ap-save-cfg")?.addEventListener("click", async () => {
    const fb = document.getElementById("ap-feedback");
    const res = await fetch("/api/admin/leads/autopilot/config", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        enabled: !!document.getElementById("ap-enabled")?.checked,
        auto_email: !!document.getElementById("ap-auto-email")?.checked,
        interval_hours: Number(document.getElementById("ap-interval")?.value || 4),
        batch_size: Number(document.getElementById("ap-batch")?.value || 4),
        target_product_line: document.getElementById("ap-product-line")?.value || "all",
      }),
    });
    const data = await res.json();
    if (fb) fb.textContent = data.ok ? "✅ 四大產品線巡航設定已儲存！" : "✕ 儲存失敗";
    loadLeads();
  });

  document.getElementById("btn-lead-add-toggle")?.addEventListener("click", () => {
    const f = document.getElementById("lead-add-form");
    if (f) f.hidden = !f.hidden;
  });
  document.getElementById("btn-lead-add-cancel")?.addEventListener("click", () => {
    const f = document.getElementById("lead-add-form");
    if (f) f.hidden = true;
  });

  document.getElementById("lead-add-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const res = await fetch("/api/admin/leads", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        company_name: document.getElementById("new-lead-company").value,
        product_line: document.getElementById("new-lead-product-line").value,
        industry_key: document.getElementById("new-lead-industry").value,
        contact_email: document.getElementById("new-lead-email").value,
        contact_phone: document.getElementById("new-lead-phone").value,
        region: document.getElementById("new-lead-region").value,
        website: document.getElementById("new-lead-website").value,
        pain_point: document.getElementById("new-lead-pain").value,
      }),
    });
    const data = await res.json();
    if (data.ok) {
      e.target.reset();
      e.target.hidden = true;
      loadLeads();
    } else {
      alert(data.error || "新增失敗");
    }
  });

  document.getElementById("leads-tbody")?.addEventListener("click", async (e) => {
    const tr = e.target.closest("tr[data-lead-id]");
    if (!tr) return;
    const id = Number(tr.dataset.leadId);
    if (e.target.classList.contains("btn-lead-save")) {
      const status = tr.querySelector(".lead-row-status")?.value;
      const notes = tr.querySelector(".lead-row-notes")?.value;
      await fetch(`/api/admin/leads/${id}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ status, notes }),
      });
      e.target.textContent = "✅ 已儲存";
      setTimeout(() => { e.target.textContent = "💾 儲存狀態"; }, 1200);
      loadLeads();
    } else if (e.target.classList.contains("btn-lead-del")) {
      if (!confirm("確定要刪除此筆目標企業嗎？")) return;
      await fetch(`/api/admin/leads/${id}`, { method: "DELETE" });
      loadLeads();
    } else if (e.target.classList.contains("btn-lead-preview")) {
      const lead = cachedLeads.find((x) => x.id === id);
      if (!lead) return;
      activeModalLeadId = id;
      document.getElementById("modal-lead-to").value = lead.contact_email || "";
      document.getElementById("modal-lead-subject").value = lead.email_subject || "";
      document.getElementById("modal-lead-preview").innerHTML = lead.email_body_html || "";
      const fb = document.getElementById("modal-lead-feedback");
      if (fb) fb.hidden = true;
      document.getElementById("lead-email-modal").hidden = false;
    }
  });

  document.getElementById("btn-close-lead-modal")?.addEventListener("click", () => {
    document.getElementById("lead-email-modal").hidden = true;
  });

  document.getElementById("btn-modal-save-subject")?.addEventListener("click", async () => {
    if (!activeModalLeadId) return;
    const fb = document.getElementById("modal-lead-feedback");
    const res = await fetch(`/api/admin/leads/${activeModalLeadId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        contact_email: document.getElementById("modal-lead-to").value,
        email_subject: document.getElementById("modal-lead-subject").value,
      }),
    });
    const d = await res.json();
    if (fb) {
      fb.className = d.ok ? "success-msg" : "error-msg";
      fb.textContent = d.ok ? "✅ 已更新收件人與主旨" : "✕ 更新失敗";
      fb.hidden = false;
    }
    loadLeads();
  });

  document.getElementById("btn-modal-send-now")?.addEventListener("click", async (e) => {
    if (!activeModalLeadId) return;
    const btn = e.currentTarget;
    const fb = document.getElementById("modal-lead-feedback");
    btn.disabled = true;
    btn.textContent = "寄送中...";
    try {
      await fetch(`/api/admin/leads/${activeModalLeadId}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          contact_email: document.getElementById("modal-lead-to").value,
          email_subject: document.getElementById("modal-lead-subject").value,
        }),
      });
      const res = await fetch(`/api/admin/leads/${activeModalLeadId}/send-email`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: document.getElementById("modal-lead-to").value }),
      });
      const d = await res.json();
      if (fb) {
        fb.className = d.ok ? "success-msg" : "error-msg";
        fb.textContent = d.ok ? `✅ 已成功寄出至 ${d.sent_to}（${d.sent_at}）` : `✕ ${d.error || "寄送失敗"}`;
        fb.hidden = false;
      }
      if (d.ok) loadLeads();
    } finally {
      btn.disabled = false;
      btn.textContent = "🚀 立即寄出此封開發信";
    }
  });

  if (isAuthed) {
    loadDashboard();
    loadLeads();
  }
})();
