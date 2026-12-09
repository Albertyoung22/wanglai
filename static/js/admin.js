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
      document.getElementById("tab-settings").hidden = target !== "settings";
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
          <td><button type="button" class="btn-emerald btn-save-row">儲存</button></td>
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
  }

  if (isAuthed) {
    loadDashboard();
  }
})();
