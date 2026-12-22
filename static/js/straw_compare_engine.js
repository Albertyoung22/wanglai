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

    // Flat sheet top & bottom edges converging cleanly into cylinder (Bossway schematic)
    ctx.fillStyle = "rgba(255, 253, 248, 0.94)";
    ctx.strokeStyle = "#0f3d2e";
    ctx.lineWidth = 1.9;
    ctx.beginPath();
    ctx.moveTo(22, topY - 22);
    ctx.lineTo(wrapX - 18, topY - 22);
    ctx.quadraticCurveTo(wrapX + 10, topY - 22, wrapX + 28, topY - 12);
    ctx.lineTo(w - 22, topY - 12);
    ctx.lineTo(w - 22, topY + 12);
    ctx.lineTo(wrapX + 28, topY + 12);
    ctx.quadraticCurveTo(wrapX + 10, topY + 22, wrapX - 18, topY + 22);
    ctx.lineTo(22, topY + 22);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    // Inner mandrel visible through open left side before wrap
    drawMandrel(22, wrapX + 12, topY, 9);

    // Tapered front wrap fold lines (exact match to Bossway original schematic)
    ctx.strokeStyle = "#0f3d2e";
    ctx.lineWidth = 1.8;
    ctx.beginPath();
    ctx.moveTo(wrapX - 18, topY - 22);
    ctx.quadraticCurveTo(wrapX + 6, topY - 12, wrapX + 28, topY);
    ctx.quadraticCurveTo(wrapX + 6, topY + 12, wrapX - 18, topY + 22);
    ctx.stroke();

    // Central seamless heat-sealed line on the formed right tube
    ctx.strokeStyle = state.waterMode ? "#15803d" : "#0f3d2e";
    ctx.lineWidth = 1.6;
    ctx.beginPath();
    ctx.moveTo(wrapX + 28, topY);
    ctx.lineTo(w - 22, topY);
    ctx.stroke();

    // Animated fiber flow chevrons moving right along seamless tube
    ctx.strokeStyle = "rgba(21, 128, 61, 0.32)";
    ctx.lineWidth = 1.3;
    for (let x = wrapX + 30 + flowOffset; x < w - 28; x += 24) {
      ctx.beginPath();
      ctx.moveTo(x, topY - 7);
      ctx.lineTo(x + 6, topY - 7);
      ctx.moveTo(x, topY + 7);
      ctx.lineTo(x + 6, topY + 7);
      ctx.stroke();
    }

    // Glowing golden heat-press node (0% Glue)
    const heatGlow = 0.55 + 0.45 * Math.sin(state.t * 4);
    const hg = ctx.createRadialGradient(wrapX + 28, topY, 2, wrapX + 28, topY, 26);
    hg.addColorStop(0, `rgba(250, 204, 21, ${0.75 * heatGlow})`);
    hg.addColorStop(1, "rgba(250, 204, 21, 0)");
    ctx.fillStyle = hg;
    ctx.beginPath();
    ctx.arc(wrapX + 28, topY, 26, 0, Math.PI * 2);
    ctx.fill();

    // Animated curved wrap arrows with arrowheads (matching original Bossway diagram!)
    const wrapPulse = Math.sin(state.t * 4.5) * 2.5;
    ctx.strokeStyle = "#b91c1c";
    ctx.fillStyle = "#b91c1c";
    ctx.lineWidth = 2;
    // Top curved arrow wrapping downward into mandrel
    ctx.beginPath();
    ctx.arc(wrapX - 24, topY - 19, 12, Math.PI * 1.15, Math.PI * 1.95);
    ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(wrapX - 12, topY - 15 + wrapPulse * 0.4);
    ctx.lineTo(wrapX - 17, topY - 22 + wrapPulse * 0.4);
    ctx.lineTo(wrapX - 8, topY - 21 + wrapPulse * 0.4);
    ctx.closePath();
    ctx.fill();
    // Bottom curved arrow wrapping upward into mandrel
    ctx.beginPath();
    ctx.arc(wrapX - 24, topY + 19, 12, Math.PI * 0.05, Math.PI * 0.85);
    ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(wrapX - 12, topY + 15 - wrapPulse * 0.4);
    ctx.lineTo(wrapX - 17, topY + 22 - wrapPulse * 0.4);
    ctx.lineTo(wrapX - 8, topY + 21 - wrapPulse * 0.4);
    ctx.closePath();
    ctx.fill();

    // Animated output direction arrow on right
    const arrowSlide = (state.t * 14) % 10;
    drawArrow(w * 0.67 + arrowSlide * 0.4, topY + 24, w * 0.86 + arrowSlide * 0.4, topY + 24, "#b91c1c");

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

    // 3 diagonal paper strips feeding from bottom-left + animated feed arrows (matching original schematic!)
    const stripBaseX = w * 0.24;
    ctx.strokeStyle = "#334155";
    ctx.lineWidth = 1.6;
    for (let s = 0; s < 3; s++) {
      const sx = stripBaseX + s * 24;
      ctx.fillStyle = s % 2 === 0 ? "#ffffff" : "#f8f4ec";
      ctx.beginPath();
      ctx.moveTo(sx - 66, botY + 54);
      ctx.lineTo(sx - 50, botY + 54);
      ctx.lineTo(sx + 10, botY + 11);
      ctx.lineTo(sx - 6, botY + 11);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();

      // Animated feed arrow along each strip
      const feedP = ((state.t * 0.7 + s * 0.33) % 1);
      const ax0 = sx - 52 + feedP * 28;
      const ay0 = botY + 46 - feedP * 20;
      drawArrow(ax0, ay0, ax0 + 13, ay0 - 9.5, "#b91c1c");
    }

    // Spirally wound tube with visible diagonal seams (peels open in waterMode!)
    const spiralStart = stripBaseX - 6;
    const spiralEnd = w - 64;
    const peel = state.waterProgress * 10;
    const segStep = 22;
    const shift = (state.t * 32) % segStep;

    ctx.save();
    for (let x = spiralStart - segStep + shift; x < spiralEnd; x += segStep) {
      const xA = Math.max(spiralStart, x);
      const xB = Math.min(spiralEnd, x + segStep - 1);
      if (xB <= xA) continue;
      const peelY = xA > w * 0.52 ? peel * ((xA - w * 0.52) / (w * 0.48)) : 0;
      ctx.fillStyle = state.waterProgress > 0.3 && xA > w * 0.52 ? "#e2cfb2" : "#ffffff";
      ctx.strokeStyle = state.waterProgress > 0.3 && xA > w * 0.52 ? "#dc2626" : "#1e293b";
      ctx.lineWidth = 1.6;
      ctx.beginPath();
      ctx.moveTo(xA, botY - 12 - peelY);
      ctx.lineTo(xB, botY - 12 - peelY * 0.4);
      ctx.lineTo(xB + 8, botY + 12 + peelY * 0.5);
      ctx.lineTo(xA + 8, botY + 12 + peelY);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();

      // Subtle white-glue bead indicator along spiral seam
      if (!state.waterMode && xA > spiralStart + 6) {
        ctx.fillStyle = "rgba(245, 158, 11, 0.55)";
        ctx.beginPath();
        ctx.arc(xA + 4, botY, 2.2, 0, Math.PI * 2);
        ctx.fill();
      }
    }
    ctx.restore();

    drawArrow(w * 0.54 + arrowSlide * 0.4, botY + 28, w * 0.72 + arrowSlide * 0.4, botY + 28, "#b91c1c");

    // Bold "Others" label on lower-right (matching original schematic)
    ctx.fillStyle = "#475569";
    ctx.font = '800 15px "Plus Jakarta Sans", sans-serif';
    ctx.textAlign = "right";
    ctx.fillText("Others", w - 16, botY + 34);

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

  canvas.style.cursor = "pointer";
  canvas.addEventListener("click", () => {
    state.waterMode = !state.waterMode;
    if (window.WanglaiSFX) {
      state.waterMode ? window.WanglaiSFX.playPop() : window.WanglaiSFX.playBounce();
    }
    updateButtons();
  });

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
