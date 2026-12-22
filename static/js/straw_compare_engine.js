(() => {
  /* ==========================================================================
     Interactive Engineering Schematic: Bossway One-Piece vs. Others 3-Ply Spiral
     Replaces static diagram with live animated mandrel forming + water-soak test
     Supports 5 languages (zh-TW, en, ja, ko, vi) & Web Audio SFX
     ========================================================================== */
  const canvas = document.getElementById("straw-compare-canvas");
  if (!canvas) return;
  const ctx = canvas.getContext("2d");
  if (!ctx) return;

  const btnWater = document.getElementById("btn-cmp-water");
  const btnSpeed = document.getElementById("btn-cmp-speed");

  const I18N = {
    "zh-TW": {
      topTitle: "Bossway 一體成型無膠紙吸管（單張原紙熱壓）",
      botTitle: "Others 市售傳統螺旋紙吸管（3 條紙帶＋化學白膠）",
      glueLbl: "💧 化學白膠黏合",
      noGlueLbl: "⚡ 0% 白膠 · 熱壓密合",
      waterOk: "✅ 零接縫滲水 · 耐泡 8h+",
      waterFail: "❌ 接縫滲水開裂 · 白膠溶出",
      btnWaterOff: "💧 模擬泡水測試",
      btnWaterOn: "🔄 回到製程運轉",
      btnSlow: "🐢 慢動作看細節",
      btnFast: "⚡ 恢復正常速度",
    },
    en: {
      topTitle: "Bossway One-Piece Glue-Free (Single-Sheet Heat Press)",
      botTitle: "Others Legacy Spiral Straw (3-Ply Strips + Chemical Glue)",
      glueLbl: "💧 Chemical Glue",
      noGlueLbl: "⚡ 0% Glue · Heat-Sealed",
      waterOk: "✅ Zero Seam Leak · 8h+ Rigid",
      waterFail: "❌ Seams Unravel · Glue Leaches",
      btnWaterOff: "💧 Simulate Water Soak",
      btnWaterOn: "🔄 Back to Forming View",
      btnSlow: "🐢 Slow-Mo Details",
      btnFast: "⚡ Normal Speed",
    },
    ja: {
      topTitle: "Bossway 一体型無接着紙ストロー（単紙熱圧成形）",
      botTitle: "他社 従来の螺旋紙ストロー（3層紙帯＋化学接着剤）",
      glueLbl: "💧 化学接着剤",
      noGlueLbl: "⚡ 接着剤0%・熱圧密着",
      waterOk: "✅ 浸水ゼロ・8時間以上硬挺",
      waterFail: "❌ 継ぎ目から剥離・軟化",
      btnWaterOff: "💧 浸水テストを再生",
      btnWaterOn: "🔄 成形工程に戻る",
      btnSlow: "🐢 スロー再生",
      btnFast: "⚡ 通常速度",
    },
    ko: {
      topTitle: "Bossway 일체형 무접착 종이빨대 (단일 원지 열압착)",
      botTitle: "타사 일반 나선 종이빨대 (3겹 띠 + 화학 접착제)",
      glueLbl: "💧 화학 접착제",
      noGlueLbl: "⚡ 접착제 0% · 열압착",
      waterOk: "✅ 틈새 누수 제로 · 8시간+",
      waterFail: "❌ 이음새 풀림 · 접착제 용출",
      btnWaterOff: "💧 침지 테스트 시뮬레이션",
      btnWaterOn: "🔄 공정 보기로 복귀",
      btnSlow: "🐢 슬로우 모션",
      btnFast: "⚡ 일반 속도",
    },
    vi: {
      topTitle: "Bossway Nguyên Khối Không Keo (Ép Nhiệt 1 Tờ Giấy)",
      botTitle: "Ống Hút Xoắn Thường (3 Dải Giấy + Keo Hóa Học)",
      glueLbl: "💧 Keo hóa học",
      noGlueLbl: "⚡ 0% Keo · Ép nhiệt kín",
      waterOk: "✅ Không thấm kẽ · Bền 8h+",
      waterFail: "❌ Bung mối xoắn · Rã keo",
      btnWaterOff: "💧 Mô phỏng ngâm nước",
      btnWaterOn: "🔄 Về mô phỏng sản xuất",
      btnSlow: "🐢 Xem chậm chi tiết",
      btnFast: "⚡ Tốc độ thường",
    },
  };

  function getL() {
    const lang = document.documentElement.lang || "zh-TW";
    return I18N[lang] || I18N["zh-TW"];
  }

  const state = {
    w: 520,
    h: 310,
    visible: true,
    t: 0,
    slowMo: false,
    waterMode: false,
    waterProgress: 0,
    drops: [],
  };

  function resize() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const rect = canvas.getBoundingClientRect();
    const cssW = Math.max(280, Math.round(rect.width || 520));
    const cssH = cssW < 420 ? 290 : 310;
    state.w = cssW;
    state.h = cssH;
    canvas.width = Math.round(cssW * dpr);
    canvas.height = Math.round(cssH * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }

  function updateButtons() {
    const L = getL();
    if (btnWater) {
      btnWater.textContent = state.waterMode ? L.btnWaterOn : L.btnWaterOff;
      btnWater.classList.toggle("btn-primary", state.waterMode);
      btnWater.classList.toggle("btn-soft", !state.waterMode);
    }
    if (btnSpeed) {
      btnSpeed.textContent = state.slowMo ? L.btnFast : L.btnSlow;
    }
  }

  function drawMandrel(x0, x1, cy, r) {
    const g = ctx.createLinearGradient(0, cy - r, 0, cy + r);
    g.addColorStop(0, "#64748b");
    g.addColorStop(0.35, "#f1f5f9");
    g.addColorStop(0.7, "#94a3b8");
    g.addColorStop(1, "#475569");
    ctx.fillStyle = g;
    ctx.beginPath();
    ctx.roundRect(x0, cy - r, x1 - x0, r * 2, r);
    ctx.fill();
  }

  function drawArrow(x0, y0, x1, y1, color) {
    ctx.save();
    ctx.strokeStyle = color;
    ctx.fillStyle = color;
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(x0, y0);
    ctx.lineTo(x1, y1);
    ctx.stroke();
    const ang = Math.atan2(y1 - y0, x1 - x0);
    ctx.beginPath();
    ctx.moveTo(x1, y1);
    ctx.lineTo(x1 - 7 * Math.cos(ang - 0.5), y1 - 7 * Math.sin(ang - 0.5));
    ctx.lineTo(x1 - 7 * Math.cos(ang + 0.5), y1 - 7 * Math.sin(ang + 0.5));
    ctx.closePath();
    ctx.fill();
    ctx.restore();
  }

  function render() {
    const dt = state.slowMo ? 0.012 : 0.036;
    state.t += dt;
    if (state.waterMode) {
      state.waterProgress = Math.min(1, state.waterProgress + 0.015);
      if (Math.random() < 0.35) {
        state.drops.push({
          x: state.w * (0.58 + Math.random() * 0.34),
          y: 22,
          vy: 2.2 + Math.random() * 1.8,
          r: 2.5 + Math.random() * 1.8,
        });
      }
    } else {
      state.waterProgress = Math.max(0, state.waterProgress - 0.04);
    }

    const { w, h } = state;
    const L = getL();
    ctx.clearRect(0, 0, w, h);

    // Background
    ctx.fillStyle = "#fbfdfb";
    ctx.fillRect(0, 0, w, h);

    // Divider line
    ctx.strokeStyle = "#dce7e0";
    ctx.setLineDash([5, 5]);
    ctx.beginPath();
    ctx.moveTo(16, h * 0.5);
    ctx.lineTo(w - 16, h * 0.5);
    ctx.stroke();
    ctx.setLineDash([]);

    /* ==================== TOP: BOSSWAY ONE-PIECE ==================== */
    const topY = h * 0.27;
    ctx.fillStyle = "#0f3d2e";
    ctx.font = '800 12.5px "Plus Jakarta Sans", "Noto Sans TC", sans-serif';
    ctx.textAlign = "left";
    ctx.fillText(L.topTitle, 16, 22);

    // Central stainless mandrel
    drawMandrel(22, w * 0.62, topY, 9);

    // Single flat kraft paper sheet wrapping cleanly around mandrel -> seamless tube
    const wrapX = w * 0.56;
    const flowOffset = (state.t * 38) % 24;

    // Flat sheet top & bottom edges converging cleanly into cylinder
    ctx.fillStyle = "rgba(235, 208, 167, 0.72)";
    ctx.strokeStyle = "#0f3d2e";
    ctx.lineWidth = 1.6;
    ctx.beginPath();
    ctx.moveTo(22, topY - 22);
    ctx.lineTo(wrapX - 24, topY - 22);
    ctx.quadraticCurveTo(wrapX + 8, topY - 22, wrapX + 26, topY - 12);
    ctx.lineTo(w - 22, topY - 12);
    ctx.lineTo(w - 22, topY + 12);
    ctx.lineTo(wrapX + 26, topY + 12);
    ctx.quadraticCurveTo(wrapX + 8, topY + 22, wrapX - 24, topY + 22);
    ctx.lineTo(22, topY + 22);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    // Animated fiber flow ticks moving right along seamless tube
    ctx.strokeStyle = "rgba(180, 128, 70, 0.35)";
    ctx.lineWidth = 1.2;
    for (let x = wrapX + 24 + flowOffset; x < w - 26; x += 24) {
      ctx.beginPath();
      ctx.moveTo(x, topY - 8);
      ctx.lineTo(x + 8, topY - 8);
      ctx.stroke();
    }

    // Glowing golden heat-press node (0% Glue)
    const heatGlow = 0.55 + 0.45 * Math.sin(state.t * 4);
    const hg = ctx.createRadialGradient(wrapX + 22, topY, 2, wrapX + 22, topY, 26);
    hg.addColorStop(0, `rgba(250, 204, 21, ${0.7 * heatGlow})`);
    hg.addColorStop(1, "rgba(250, 204, 21, 0)");
    ctx.fillStyle = hg;
    ctx.beginPath();
    ctx.arc(wrapX + 22, topY, 26, 0, Math.PI * 2);
    ctx.fill();

    // Curved wrap arrows (matching original diagram!)
    ctx.strokeStyle = "#15803d";
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.arc(wrapX - 18, topY - 22, 11, Math.PI * 1.1, Math.PI * 1.9);
    ctx.stroke();
    ctx.beginPath();
    ctx.arc(wrapX - 18, topY + 22, 11, Math.PI * 0.1, Math.PI * 0.9);
    ctx.stroke();

    drawArrow(w * 0.68, topY + 24, w * 0.86, topY + 24, "#15803d");

    // Badge on right
    ctx.fillStyle = state.waterMode ? "#15803d" : "#0f3d2e";
    ctx.font = '700 11px "Plus Jakarta Sans", "Noto Sans TC", sans-serif';
    ctx.textAlign = "right";
    ctx.fillText(state.waterMode ? L.waterOk : L.noGlueLbl, w - 16, topY - 24);

    /* ==================== BOTTOM: OTHERS 3-PLY SPIRAL ==================== */
    const botY = h * 0.72;
    ctx.fillStyle = "#9a3412";
    ctx.font = '800 12.5px "Plus Jakarta Sans", "Noto Sans TC", sans-serif';
    ctx.textAlign = "left";
    ctx.fillText(L.botTitle, 16, h * 0.55);

    // Central mandrel
    drawMandrel(22, w - 22, botY, 9);

    // 3 diagonal paper strips feeding from bottom-left
    const stripBaseX = w * 0.24;
    ctx.strokeStyle = "#7c2d12";
    ctx.lineWidth = 1.6;
    for (let s = 0; s < 3; s++) {
      const sx = stripBaseX + s * 22;
      ctx.fillStyle = s % 2 === 0 ? "#f5ebd9" : "#e9d8be";
      ctx.beginPath();
      ctx.moveTo(sx - 58, botY + 52);
      ctx.lineTo(sx - 44, botY + 52);
      ctx.lineTo(sx + 10, botY + 11);
      ctx.lineTo(sx - 4, botY + 11);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
    }

    // Spirally wound tube with visible diagonal seams (peels open in waterMode!)
    const spiralStart = stripBaseX - 4;
    const spiralEnd = w - 42;
    const peel = state.waterProgress * 9;
    const segStep = 22;
    const shift = (state.t * 32) % segStep;

    ctx.save();
    for (let x = spiralStart - segStep + shift; x < spiralEnd; x += segStep) {
      const xA = Math.max(spiralStart, x);
      const xB = Math.min(spiralEnd, x + segStep - 1);
      if (xB <= xA) continue;
      const peelY = xA > w * 0.55 ? peel * ((xA - w * 0.55) / (w * 0.45)) : 0;
      ctx.fillStyle = state.waterProgress > 0.3 && xA > w * 0.55 ? "#d6c3a5" : "#ffffff";
      ctx.strokeStyle = state.waterProgress > 0.3 && xA > w * 0.55 ? "#dc2626" : "#7c2d12";
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.moveTo(xA, botY - 12 - peelY);
      ctx.lineTo(xB, botY - 12 - peelY * 0.4);
      ctx.lineTo(xB + 8, botY + 12 + peelY * 0.5);
      ctx.lineTo(xA + 8, botY + 12 + peelY);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
    }
    ctx.restore();

    drawArrow(w * 0.55, botY + 26, w * 0.74, botY + 26, "#b45309");

    // Glue / Water failure label
    ctx.fillStyle = state.waterMode ? "#dc2626" : "#b45309";
    ctx.font = '700 11px "Plus Jakarta Sans", "Noto Sans TC", sans-serif';
    ctx.textAlign = "right";
    ctx.fillText(state.waterMode ? L.waterFail : L.glueLbl, w - 16, botY - 24);

    // Animated water droplets during water soak simulation
    for (let i = state.drops.length - 1; i >= 0; i--) {
      const d = state.drops[i];
      d.y += d.vy;
      ctx.fillStyle = "rgba(56, 189, 248, 0.75)";
      ctx.beginPath();
      ctx.arc(d.x, d.y, d.r, 0, Math.PI * 2);
      ctx.fill();
      if (d.y > h - 10) state.drops.splice(i, 1);
    }
  }

  function loop() {
    if (state.visible) render();
    requestAnimationFrame(loop);
  }

  btnWater?.addEventListener("click", () => {
    state.waterMode = !state.waterMode;
    if (window.WanglaiSFX) {
      state.waterMode ? window.WanglaiSFX.playPop() : window.WanglaiSFX.playBounce();
    }
    updateButtons();
  });

  btnSpeed?.addEventListener("click", () => {
    state.slowMo = !state.slowMo;
    if (window.WanglaiSFX) window.WanglaiSFX.playBounce();
    updateButtons();
  });

  if ("IntersectionObserver" in window) {
    const io = new IntersectionObserver(
      (entries) => {
        state.visible = Boolean(entries[0]?.isIntersecting);
        if (state.visible) resize();
      },
      { threshold: 0.04 }
    );
    io.observe(canvas);
  }

  window.addEventListener("resize", () => { if (state.visible) resize(); });
  window.addEventListener("wanglai:langchange", updateButtons);

  resize();
  updateButtons();
  requestAnimationFrame(loop);
})();
