(() => {
  const canvas = document.getElementById("esg-physics-canvas");
  if (!canvas) return;
  const ctx = canvas.getContext("2d");
  if (!ctx) return;

  const qtyRange = document.getElementById("calc-qty-range");
  const qtyInput = document.getElementById("calc-qty");
  const diaSelect = document.getElementById("calc-diameter");
  const btnShake = document.getElementById("btn-esg-shake");
  const captionEl = document.getElementById("esg-physics-caption");

  const TOKENS = [
    { kind: "straw", bg: "#0f3d2e", border: "#eab308", label: "0%膠", fg: "#fef08a" },
    { kind: "leaf", bg: "#15803d", border: "#86efac", label: "🌿", fg: "#ffffff" },
    { kind: "eco", bg: "#dcfce7", border: "#15803d", label: "♻️", fg: "#0f3d2e" },
    { kind: "boba", bg: "#fef9c3", border: "#ca8a04", label: "🧋", fg: "#713f12" },
    { kind: "earth", bg: "#ecfdf5", border: "#22c55e", label: "🌱", fg: "#0f3d2e" },
  ];

  const sim = {
    w: 520,
    h: 220,
    visible: false,
    bodies: [],
    targetCount: 10,
    pointer: { active: false, x: 0, y: 0, vx: 0, vy: 0 },
  };

  function resize() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const rect = canvas.getBoundingClientRect();
    const cssW = Math.max(260, Math.round(rect.width || 520));
    const cssH = cssW < 420 ? 200 : 220;
    sim.w = cssW;
    sim.h = cssH;
    canvas.width = Math.round(cssW * dpr);
    canvas.height = Math.round(cssH * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }

  function spawnToken(fromTop = true) {
    const tpl = TOKENS[Math.floor(Math.random() * TOKENS.length)];
    const r = 16 + Math.random() * 5;
    sim.bodies.push({
      x: r + 14 + Math.random() * Math.max(20, sim.w - r * 2 - 28),
      y: fromTop ? -r - Math.random() * 60 : sim.h * 0.35 + Math.random() * 40,
      vx: (Math.random() - 0.5) * 2.4,
      vy: fromTop ? 1.2 + Math.random() * 2.0 : -1.5,
      r,
      angle: (Math.random() - 0.5) * 0.5,
      va: (Math.random() - 0.5) * 0.05,
      tpl,
    });
  }

  function syncFromCalculator() {
    const qty = Math.max(10000, Number(qtyInput?.value || qtyRange?.value || 100000));
    const dia = Number(diaSelect?.value || 8);
    // Scale smoothly: 30k -> 6 balls, 100k -> 12 balls, 500k -> 30 balls, 1M+ -> 48 balls
    const count = Math.max(5, Math.min(50, Math.round(4 + Math.sqrt(qty / 10000) * 4.4)));
    sim.targetCount = count;

    // Weight factor by diameter (6mm: 0.72g, 8mm: 0.85g, 12mm: 1.25g plastic avoided)
    const gramPerStraw = dia >= 12 ? 1.25 : dia <= 6 ? 0.72 : 0.85;
    const totalKg = (qty * gramPerStraw) / 1000;
    const kgPerBall = totalKg / count;
    if (captionEl) {
      const lang = document.documentElement.lang || "zh-TW";
      const msgs = {
        "zh-TW": `目前累積 ${count} 顆減塑能量球（每顆 ≈ 減少 ${kgPerBall.toFixed(1)} kg 塑膠垃圾）· 滑鼠可撥動推疊！`,
        en: `${count} eco-impact orbs stacked (~${kgPerBall.toFixed(1)} kg plastic avoided each) · Flick or shake!`,
        ja: `${count} 個の脱プラボールが積載中（1個あたり約 ${kgPerBall.toFixed(1)} kg 削減）· マウスで動かせます！`,
        ko: `현재 ${count}개의 친환경 볼 적재 (개당 약 ${kgPerBall.toFixed(1)} kg 플라스틱 절감) · 마우스로 밀어보세요!`,
        vi: `Đang tích lũy ${count} bóng năng lượng xanh (mỗi bóng ≈ giảm ${kgPerBall.toFixed(1)} kg rác nhựa) · Kéo chuột để tương tác!`,
      };
      captionEl.textContent = msgs[lang] || msgs["zh-TW"];
    }

    while (sim.bodies.length < sim.targetCount) {
      spawnToken(true);
    }
    if (sim.bodies.length > sim.targetCount) {
      sim.bodies.splice(sim.targetCount);
    }
  }

  function shakeStack() {
    for (const b of sim.bodies) {
      b.vy -= 5.5 + Math.random() * 5.0;
      b.vx += (Math.random() - 0.5) * 7.0;
      b.va += (Math.random() - 0.5) * 0.22;
    }
  }

  function step() {
    const g = 0.34;
    const damp = 0.985;
    for (const b of sim.bodies) {
      b.vy += g;
      b.vx *= damp;
      b.vy *= damp;
      b.va *= 0.96;

      if (sim.pointer.active) {
        const dx = b.x - sim.pointer.x;
        const dy = b.y - sim.pointer.y;
        const d2 = dx * dx + dy * dy;
        const hitR = b.r + 36;
        if (d2 < hitR * hitR && d2 > 1) {
          const d = Math.sqrt(d2);
          const push = (1 - d / hitR) * 1.85;
          b.vx += (dx / d) * push + sim.pointer.vx * 0.2;
          b.vy += (dy / d) * push + sim.pointer.vy * 0.2;
          b.va += sim.pointer.vx * 0.01;
        }
      }

      b.x += b.vx;
      b.y += b.vy;
      b.angle += b.va;

      // Floor & walls
      if (b.y + b.r > sim.h - 4) {
        b.y = sim.h - 4 - b.r;
        b.vy *= -0.42;
        b.vx *= 0.88;
        b.va += b.vx * 0.008;
      }
      if (b.x - b.r < 4) {
        b.x = 4 + b.r;
        b.vx *= -0.5;
      } else if (b.x + b.r > sim.w - 4) {
        b.x = sim.w - 4 - b.r;
        b.vx *= -0.5;
      }
    }

    // 2 iterations of circle-circle collision for crisp stacking
    for (let iter = 0; iter < 2; iter++) {
      for (let i = 0; i < sim.bodies.length; i++) {
        for (let j = i + 1; j < sim.bodies.length; j++) {
          const a = sim.bodies[i];
          const b = sim.bodies[j];
          const dx = b.x - a.x;
          const dy = b.y - a.y;
          const dist = Math.hypot(dx, dy) || 0.01;
          const minD = a.r + b.r + 1;
          if (dist < minD) {
            const overlap = (minD - dist) * 0.5;
            const nx = dx / dist;
            const ny = dy / dist;
            a.x -= nx * overlap;
            a.y -= ny * overlap;
            b.x += nx * overlap;
            b.y += ny * overlap;
            const dvx = b.vx - a.vx;
            const dvy = b.vy - a.vy;
            const dot = dvx * nx + dvy * ny;
            if (dot < 0) {
              const imp = dot * 0.58;
              a.vx += imp * nx;
              a.vy += imp * ny;
              b.vx -= imp * nx;
              b.vy -= imp * ny;
            }
          }
        }
      }
    }

    sim.pointer.vx *= 0.6;
    sim.pointer.vy *= 0.6;
  }

  function render() {
    ctx.clearRect(0, 0, sim.w, sim.h);

    // Subtle measurement grid lines inside eco container
    ctx.strokeStyle = "rgba(21, 128, 61, 0.08)";
    ctx.lineWidth = 1;
    for (let y = 44; y < sim.h; y += 44) {
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.lineTo(sim.w, y);
      ctx.stroke();
    }

    for (const b of sim.bodies) {
      ctx.save();
      ctx.translate(b.x, b.y);
      ctx.rotate(b.angle);

      // Token circle
      ctx.fillStyle = b.tpl.bg;
      ctx.strokeStyle = b.tpl.border;
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.arc(0, 0, b.r, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();

      // Label / emoji
      ctx.fillStyle = b.tpl.fg;
      ctx.font = b.tpl.kind === "straw"
        ? `800 ${Math.round(b.r * 0.58)}px "Plus Jakarta Sans", "Noto Sans TC", sans-serif`
        : `${Math.round(b.r * 0.92)}px sans-serif`;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(b.tpl.label, 0, 1);
      ctx.restore();
    }
  }

  function loop() {
    if (sim.visible) {
      step();
      render();
    }
    requestAnimationFrame(loop);
  }

  function updatePointer(clientX, clientY, active) {
    const rect = canvas.getBoundingClientRect();
    const nx = clientX - rect.left;
    const ny = clientY - rect.top;
    sim.pointer.vx = active ? nx - sim.pointer.x : 0;
    sim.pointer.vy = active ? ny - sim.pointer.y : 0;
    sim.pointer.x = nx;
    sim.pointer.y = ny;
    sim.pointer.active = active;
  }

  canvas.addEventListener("mousemove", (e) => updatePointer(e.clientX, e.clientY, true));
  canvas.addEventListener("mouseleave", () => { sim.pointer.active = false; });
  canvas.addEventListener("touchmove", (e) => {
    if (e.touches[0]) updatePointer(e.touches[0].clientX, e.touches[0].clientY, true);
  }, { passive: true });
  canvas.addEventListener("touchend", () => { sim.pointer.active = false; });

  qtyRange?.addEventListener("input", syncFromCalculator);
  qtyInput?.addEventListener("input", syncFromCalculator);
  diaSelect?.addEventListener("change", syncFromCalculator);
  btnShake?.addEventListener("click", shakeStack);
  window.addEventListener("wanglai:langchange", syncFromCalculator);

  // Also resize & trigger fresh drop when user navigates to /tools SPA view
  if ("IntersectionObserver" in window) {
    const io = new IntersectionObserver(
      (entries) => {
        const isVis = entries[0]?.isIntersecting ?? false;
        sim.visible = isVis;
        if (isVis) {
          resize();
          if (!sim.bodies.length) syncFromCalculator();
        }
      },
      { threshold: 0.05 }
    );
    io.observe(canvas);
  } else {
    sim.visible = true;
  }

  window.addEventListener("resize", () => {
    if (sim.visible) resize();
  });

  resize();
  syncFromCalculator();
  requestAnimationFrame(loop);
})();
