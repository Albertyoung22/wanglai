(() => {
  /* ==========================================================================
     Interactive Physics & 3D Exhibits (#3, #4, #5) — Zero External Dependencies
     - #3A: 6-Fruit Vinegar Bouncing Gravity Jar (click opens lightbox!)
     - #3B: 8 Global Certifications Bouncing Gravity Jar
     - #4 : Spinning Sufi Vortex Particle Field (Zeldovich rotational aging)
     - #5 : 360° 3D Seamless Paper Straw Viewer + 1200W Chute Packing Physics
     ========================================================================== */

  // Shared helper: open existing page photo lightbox if available
  function openLightbox(src, cap) {
    const modal = document.getElementById("lightbox-modal");
    const img = document.getElementById("lightbox-img");
    const caption = document.getElementById("lightbox-caption");
    if (!modal || !img) return;
    img.src = src;
    if (caption) caption.textContent = cap || "";
    modal.hidden = false;
  }

  // Shared helper: observe visibility so hidden tabs/offscreen canvases use 0% CPU
  function watchVisible(el, cb) {
    if (!("IntersectionObserver" in window)) {
      cb(true);
      return;
    }
    const io = new IntersectionObserver(
      (entries) => cb(Boolean(entries[0]?.isIntersecting)),
      { threshold: 0.04 }
    );
    io.observe(el);
  }

  /* --------------------------------------------------------------------------
     #3 REUSABLE BOUNCING GRAVITY JAR (6 Fruit Vinegars & 8 Certifications)
     -------------------------------------------------------------------------- */
  function initBouncingJar(canvasId, shakeBtnId, items, onItemClick) {
    const canvas = document.getElementById(canvasId);
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    const shakeBtn = document.getElementById(shakeBtnId);

    const state = {
      w: 560,
      h: 240,
      visible: false,
      balls: [],
      gx: 0,
      gy: 0.34,
      pointer: { active: false, down: false, x: 0, y: 0, vx: 0, vy: 0, downX: 0, downY: 0 },
    };

    function resize() {
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      const rect = canvas.getBoundingClientRect();
      const cssW = Math.max(260, Math.round(rect.width || 560));
      const cssH = cssW < 480 ? 220 : 240;
      state.w = cssW;
      state.h = cssH;
      canvas.width = Math.round(cssW * dpr);
      canvas.height = Math.round(cssH * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    }

    function spawnBalls() {
      const baseR = state.w < 460 ? 26 : 31;
      state.balls = items.map((it, i) => ({
        x: 44 + ((i + 0.5) / items.length) * Math.max(120, state.w - 88),
        y: 34 + (i % 2) * 32,
        vx: (Math.random() - 0.5) * 3.5,
        vy: Math.random() * 1.5,
        r: baseR,
        angle: (Math.random() - 0.5) * 0.35,
        va: (Math.random() - 0.5) * 0.04,
        item: it,
      }));
    }

    function shake() {
      for (const b of state.balls) {
        b.vy -= 6.5 + Math.random() * 5.0;
        b.vx += (Math.random() - 0.5) * 8.5;
        b.va += (Math.random() - 0.5) * 0.2;
      }
    }

    function step() {
      for (const b of state.balls) {
        b.vx += state.gx;
        b.vy += state.gy;
        b.vx *= 0.988;
        b.vy *= 0.988;
        b.va *= 0.96;

        if (state.pointer.active) {
          const dx = b.x - state.pointer.x;
          const dy = b.y - state.pointer.y;
          const d2 = dx * dx + dy * dy;
          const hit = b.r + 34;
          if (d2 < hit * hit && d2 > 1) {
            const d = Math.sqrt(d2);
            const push = (1 - d / hit) * 1.9;
            b.vx += (dx / d) * push + state.pointer.vx * 0.22;
            b.vy += (dy / d) * push + state.pointer.vy * 0.22;
            b.va += state.pointer.vx * 0.008;
          }
        }

        b.x += b.vx;
        b.y += b.vy;
        b.angle += b.va;

        if (b.y + b.r > state.h - 4) {
          b.y = state.h - 4 - b.r;
          b.vy *= -0.52;
          b.vx *= 0.9;
        }
        if (b.y - b.r < 4) {
          b.y = 4 + b.r;
          b.vy *= -0.45;
        }
        if (b.x - b.r < 4) {
          b.x = 4 + b.r;
          b.vx *= -0.55;
        } else if (b.x + b.r > state.w - 4) {
          b.x = state.w - 4 - b.r;
          b.vx *= -0.55;
        }
      }

      for (let iter = 0; iter < 2; iter++) {
        for (let i = 0; i < state.balls.length; i++) {
          for (let j = i + 1; j < state.balls.length; j++) {
            const a = state.balls[i];
            const b = state.balls[j];
            const dx = b.x - a.x;
            const dy = b.y - a.y;
            const dist = Math.hypot(dx, dy) || 0.01;
            const minD = a.r + b.r + 2;
            if (dist < minD) {
              const ov = (minD - dist) * 0.5;
              const nx = dx / dist;
              const ny = dy / dist;
              a.x -= nx * ov;
              a.y -= ny * ov;
              b.x += nx * ov;
              b.y += ny * ov;
              const dot = (b.vx - a.vx) * nx + (b.vy - a.vy) * ny;
              if (dot < 0) {
                const imp = dot * 0.68;
                a.vx += imp * nx;
                a.vy += imp * ny;
                b.vx -= imp * nx;
                b.vy -= imp * ny;
              }
            }
          }
        }
      }

      state.pointer.vx *= 0.6;
      state.pointer.vy *= 0.6;
    }

    function render() {
      ctx.clearRect(0, 0, state.w, state.h);
      for (const b of state.balls) {
        ctx.save();
        ctx.translate(b.x, b.y);
        ctx.rotate(b.angle);

        // Soft drop shadow
        ctx.fillStyle = "rgba(15, 61, 46, 0.08)";
        ctx.beginPath();
        ctx.arc(2, 4, b.r, 0, Math.PI * 2);
        ctx.fill();

        // Main glossy orb
        const grad = ctx.createRadialGradient(-b.r * 0.3, -b.r * 0.3, 3, 0, 0, b.r);
        grad.addColorStop(0, "#ffffff");
        grad.addColorStop(0.45, b.item.bg);
        grad.addColorStop(1, b.item.bgDeep || b.item.bg);
        ctx.fillStyle = grad;
        ctx.strokeStyle = b.item.border;
        ctx.lineWidth = 2.2;
        ctx.beginPath();
        ctx.arc(0, 0, b.r, 0, Math.PI * 2);
        ctx.fill();
        ctx.stroke();

        // Emoji + short label
        ctx.font = `${Math.round(b.r * 0.68)}px sans-serif`;
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(b.item.icon, 0, -6);

        ctx.fillStyle = b.item.fg || "#0f3d2e";
        ctx.font = `800 ${b.r < 28 ? 9.5 : 10.5}px "Plus Jakarta Sans", "Noto Sans TC", sans-serif`;
        ctx.fillText(b.item.label, 0, b.r * 0.45);
        ctx.restore();
      }
    }

    function loop() {
      if (state.visible) {
        step();
        render();
      }
      requestAnimationFrame(loop);
    }

    function getPos(clientX, clientY) {
      const rect = canvas.getBoundingClientRect();
      return { x: clientX - rect.left, y: clientY - rect.top };
    }

    canvas.addEventListener("mousemove", (e) => {
      const p = getPos(e.clientX, e.clientY);
      state.pointer.vx = state.pointer.active ? p.x - state.pointer.x : 0;
      state.pointer.vy = state.pointer.active ? p.y - state.pointer.y : 0;
      state.pointer.x = p.x;
      state.pointer.y = p.y;
      state.pointer.active = true;
    });
    canvas.addEventListener("mouseleave", () => { state.pointer.active = false; });

    canvas.addEventListener("click", (e) => {
      const p = getPos(e.clientX, e.clientY);
      for (const b of state.balls) {
        if (Math.hypot(p.x - b.x, p.y - b.y) <= b.r + 4) {
          b.vy -= 5.2;
          onItemClick?.(b.item);
          break;
        }
      }
    });

    canvas.addEventListener("touchmove", (e) => {
      if (!e.touches[0]) return;
      const p = getPos(e.touches[0].clientX, e.touches[0].clientY);
      state.pointer.vx = state.pointer.active ? p.x - state.pointer.x : 0;
      state.pointer.vy = state.pointer.active ? p.y - state.pointer.y : 0;
      state.pointer.x = p.x;
      state.pointer.y = p.y;
      state.pointer.active = true;
    }, { passive: true });
    canvas.addEventListener("touchend", () => { state.pointer.active = false; });

    // Mobile gyroscope shake support (Android / permitted iOS)
    window.addEventListener("devicemotion", (e) => {
      if (!state.visible) return;
      const acc = e.accelerationIncludingGravity;
      if (!acc) return;
      if (Math.abs(acc.x || 0) + Math.abs(acc.y || 0) > 22) shake();
    });

    shakeBtn?.addEventListener("click", shake);

    watchVisible(canvas, (vis) => {
      state.visible = vis;
      if (vis) {
        resize();
        if (!state.balls.length) spawnBalls();
      }
    });
    window.addEventListener("resize", () => {
      if (state.visible) resize();
    });

    resize();
    spawnBalls();
    requestAnimationFrame(loop);
  }

  // Initialize #3A: 6 Fruit Vinegars Bouncing Jar
  initBouncingJar(
    "vinegar-balls-canvas",
    "btn-vinegar-shake",
    [
      { icon: "🍍", label: "鳳梨", bg: "#fef9c3", bgDeep: "#fde047", border: "#ca8a04", img: "/static/images/original/fruit-vinegar_10_fruit-vinegar_1_Pineapple.png", cap: "24個月純釀鳳梨果醋" },
      { icon: "🥭", label: "芒果", bg: "#ffedd5", bgDeep: "#fdba74", border: "#ea580c", img: "/static/images/original/fruit-vinegar_11_fruit-vinegar_2_Mango.png", cap: "24個月純釀芒果果醋" },
      { icon: "🍒", label: "荔枝", bg: "#ffe4e6", bgDeep: "#fda4af", border: "#e11d48", img: "/static/images/original/fruit-vinegar_12_fruit-vinegar_3_Lychee.png", cap: "24個月純釀荔枝果醋" },
      { icon: "🍎", label: "蘋果", bg: "#fee2e2", bgDeep: "#fca5a5", border: "#dc2626", img: "/static/images/original/fruit-vinegar_13_fruit-vinegar_4_Apple.png", cap: "24個月純釀蘋果果醋" },
      { icon: "🍊", label: "柳橙", bg: "#fef3c7", bgDeep: "#fbbf24", border: "#d97706", img: "/static/images/original/fruit-vinegar_14_fruit-vinegar_5_Orange.png", cap: "24個月純釀柳橙果醋" },
      { icon: "🍐", label: "水梨", bg: "#ecfccb", bgDeep: "#bef264", border: "#65a30d", img: "/static/images/original/fruit-vinegar_15_fruit-vinegar_6_Pear.png", cap: "24個月純釀水梨果醋" },
    ],
    (item) => {
      // Respect current page CDN prefix if running on Render/Fapolu
      const sampleImg = document.querySelector('.flavor-pill img');
      const prefix = sampleImg && sampleImg.src.includes("fapolu.com.tw/wanglai") ? "https://fapolu.com.tw/wanglai" : "";
      openLightbox(prefix + item.img, item.cap);
    }
  );

  // Initialize #3B: 8 Global Certifications Bouncing Jar
  initBouncingJar(
    "certs-balls-canvas",
    "btn-certs-shake",
    [
      { icon: "🌱", label: "HOME", bg: "#dcfce7", bgDeep: "#86efac", border: "#15803d", info: "TÜV OK compost HOME 歐盟家庭堆肥認證：無需工業高溫，一般居家堆肥環境即可 100% 生物分解。" },
      { icon: "♻️", label: "FLUSTIX", bg: "#d1fae5", bgDeep: "#6ee7b7", border: "#047857", info: "FLUSTIX 歐洲減塑無塑認證：經權威驗證不含塑膠淋膜與塑化劑。" },
      { icon: "🇺🇸", label: "FDA", bg: "#dbeafe", bgDeep: "#93c5fd", border: "#1d4ed8", info: "美國 FDA 食品接觸安全認證：符合國際最高等級食品級接觸材料規範。" },
      { icon: "🌲", label: "PEFC", bg: "#ecfccb", bgDeep: "#bef264", border: "#4d7c0f", info: "PEFC 國際永續森林原紙認證：原紙來自永續管理林業，兼顧地球生態。" },
      { icon: "🧪", label: "PFAS 0%", bg: "#fef9c3", bgDeep: "#fde047", border: "#b45309", info: "SGS PFAS-Free 無毒檢測：未檢出含氟化合物 PFAS、螢光劑與重金屬。" },
      { icon: "🛡️", label: "ISO22000", bg: "#e0e7ff", bgDeep: "#a5b4fc", border: "#4338ca", info: "ISO 22000 國際食品安全管理系統認證工廠生產。" },
      { icon: "✅", label: "HACCP", bg: "#f0fdf4", bgDeep: "#bbf7d0", border: "#16a34a", info: "HACCP 危害分析重要管制點驗證，全程把關食安衛生。" },
      { icon: "☪️", label: "HALAL", bg: "#fef3c7", bgDeep: "#fcd34d", border: "#d97706", info: "印尼 MUI 清真認證（Halal）：助品牌無障礙進軍東南亞與穆斯林市場。" },
    ],
    (item) => {
      const tip = document.getElementById("certs-balls-info");
      if (tip) {
        tip.textContent = `${item.icon} ${item.label} — ${item.info}`;
        tip.classList.add("is-active");
      }
    }
  );

  /* --------------------------------------------------------------------------
     #4 SPINNING SUFI VORTEX PARTICLE FIELD (Zeldovich Rotational Aging)
     -------------------------------------------------------------------------- */
  function initSufiVortex() {
    const canvas = document.getElementById("sufi-vortex-canvas");
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const btnToggle = document.getElementById("btn-sufi-toggle");
    const statusEl = document.getElementById("sufi-vortex-status");

    const state = {
      w: 560,
      h: 250,
      visible: false,
      harmonized: true,
      t: 0,
      particles: [],
      pointer: { active: false, x: 280, y: 125 },
    };

    function resize() {
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      const rect = canvas.getBoundingClientRect();
      const cssW = Math.max(260, Math.round(rect.width || 560));
      const cssH = 250;
      state.w = cssW;
      state.h = cssH;
      canvas.width = Math.round(cssW * dpr);
      canvas.height = Math.round(cssH * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    }

    function initParticles() {
      state.particles = [];
      for (let i = 0; i < 150; i++) {
        const ring = 22 + (i % 5) * 19 + Math.random() * 12;
        const ang = Math.random() * Math.PI * 2;
        state.particles.push({
          x: state.w / 2 + Math.cos(ang) * ring,
          y: state.h / 2 + Math.sin(ang) * ring * 0.72,
          vx: (Math.random() - 0.5) * 2.4,
          vy: (Math.random() - 0.5) * 2.4,
          ring,
          ang,
          speed: 0.018 + (5 - (i % 5)) * 0.006,
          size: 1.8 + (i % 3) * 0.9,
          hue: i % 2 === 0 ? "gold" : "emerald",
        });
      }
    }

    function stepAndDraw() {
      state.t += 0.025;
      // Trail fade effect
      ctx.fillStyle = "rgba(10, 32, 24, 0.22)";
      ctx.fillRect(0, 0, state.w, state.h);

      const cx = state.pointer.active ? state.w * 0.5 + (state.pointer.x - state.w * 0.5) * 0.35 : state.w * 0.5;
      const cy = state.pointer.active ? state.h * 0.5 + (state.pointer.y - state.h * 0.5) * 0.35 : state.h * 0.5;

      // Subtle glowing center energy rings when harmonized
      if (state.harmonized) {
        for (let r = 28; r <= 96; r += 34) {
          ctx.strokeStyle = `rgba(250, 204, 21, ${0.14 + 0.06 * Math.sin(state.t * 2 + r)})`;
          ctx.lineWidth = 1;
          ctx.beginPath();
          ctx.ellipse(cx, cy, r * 1.25, r * 0.78, 0, 0, Math.PI * 2);
          ctx.stroke();
        }
      }

      for (const p of state.particles) {
        if (state.harmonized) {
          // Zeldovich ordered rotational harmony
          p.ang += p.speed;
          const tx = cx + Math.cos(p.ang) * p.ring * 1.25;
          const ty = cy + Math.sin(p.ang) * p.ring * 0.78;
          p.vx += (tx - p.x) * 0.065;
          p.vy += (ty - p.y) * 0.065;
          p.vx *= 0.84;
          p.vy *= 0.84;
        } else {
          // Unaged chaotic sharp collision state
          p.vx += (Math.random() - 0.5) * 0.85;
          p.vy += (Math.random() - 0.5) * 0.85;
          p.vx *= 0.97;
          p.vy *= 0.97;
          if (p.x < 10 || p.x > state.w - 10) p.vx *= -1;
          if (p.y < 10 || p.y > state.h - 10) p.vy *= -1;
        }

        p.x += p.vx;
        p.y += p.vy;

        ctx.fillStyle = state.harmonized
          ? (p.hue === "gold" ? "#fde047" : "#4ade80")
          : "#fb923c";
        ctx.beginPath();
        ctx.arc(p.x, p.y, p.size, 0, Math.PI * 2);
        ctx.fill();
      }
    }

    function loop() {
      if (state.visible) stepAndDraw();
      requestAnimationFrame(loop);
    }

    function updateUi() {
      if (btnToggle) {
        btnToggle.textContent = state.harmonized
          ? "🔀 切換觀看：未醇化（凌亂辛辣）"
          : "🌀 啟動 Spinning Sufi 旋轉醇化";
      }
      if (statusEl) {
        statusEl.textContent = state.harmonized
          ? "✨ 醇化中：澤爾多維奇旋轉動能場引導分子圓潤有序排列（滑鼠移動可牽引氣場）"
          : "⚡ 醇化前：酒體分子呈無序劇烈碰撞狀態，口感較辛辣刺喉";
      }
    }

    btnToggle?.addEventListener("click", () => {
      state.harmonized = !state.harmonized;
      updateUi();
    });

    canvas.addEventListener("mousemove", (e) => {
      const rect = canvas.getBoundingClientRect();
      state.pointer.x = e.clientX - rect.left;
      state.pointer.y = e.clientY - rect.top;
      state.pointer.active = true;
    });
    canvas.addEventListener("mouseleave", () => { state.pointer.active = false; });

    watchVisible(canvas, (vis) => {
      state.visible = vis;
      if (vis) {
        resize();
        if (!state.particles.length) initParticles();
      }
    });
    window.addEventListener("resize", () => {
      if (state.visible) resize();
    });

    resize();
    initParticles();
    updateUi();
    requestAnimationFrame(loop);
  }
  initSufiVortex();

  /* --------------------------------------------------------------------------
     #5 3D SEAMLESS PAPER STRAW 360° VIEWER + 1200W CHUTE PACKING PHYSICS
     -------------------------------------------------------------------------- */
  function initMachine3DLab() {
    const canvas = document.getElementById("machine-3d-canvas");
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const btnStrawMode = document.getElementById("btn-m3d-straw");
    const btnPackMode = document.getElementById("btn-m3d-pack");
    const counterEl = document.getElementById("m3d-counter");

    const state = {
      w: 640,
      h: 270,
      visible: false,
      mode: "straw", // "straw" (360° 3D cylinder) | "pack" (1200W chute physics)
      rotY: 0.4,
      rotX: 0.28,
      dragging: false,
      lastX: 0,
      lastY: 0,
      t: 0,
      packedCount: 0,
      straws: [],
      spawnTimer: 0,
    };

    function resize() {
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      const rect = canvas.getBoundingClientRect();
      const cssW = Math.max(280, Math.round(rect.width || 640));
      const cssH = 270;
      state.w = cssW;
      state.h = cssH;
      canvas.width = Math.round(cssW * dpr);
      canvas.height = Math.round(cssH * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    }

    function project3D(x, y, z) {
      // Rotate around Y then X
      const cy = Math.cos(state.rotY), sy = Math.sin(state.rotY);
      const x1 = x * cy + z * sy;
      const z1 = -x * sy + z * cy;
      const cx = Math.cos(state.rotX), sx = Math.sin(state.rotX);
      const y2 = y * cx - z1 * sx;
      const z2 = y * sx + z1 * cx;
      const fov = 420;
      const scale = fov / (fov + z2 + 220);
      return {
        x: state.w * 0.5 + x1 * scale,
        y: state.h * 0.52 + y2 * scale,
        z: z2,
        scale,
      };
    }

    function draw3DStraw() {
      if (!state.dragging) state.rotY += 0.012;
      ctx.clearRect(0, 0, state.w, state.h);

      // Clean studio grid floor glow
      const bg = ctx.createRadialGradient(state.w * 0.5, state.h * 0.5, 10, state.w * 0.5, state.h * 0.5, state.w * 0.55);
      bg.addColorStop(0, "#ffffff");
      bg.addColorStop(1, "#edf6f0");
      ctx.fillStyle = bg;
      ctx.fillRect(0, 0, state.w, state.h);

      // Build 3D cylinder mesh (24 radial facets, 45° beveled bottom tip!)
      const segs = 24;
      const R = 36;
      const halfLen = 118;
      const quads = [];

      for (let i = 0; i < segs; i++) {
        const a0 = (i / segs) * Math.PI * 2;
        const a1 = ((i + 1) / segs) * Math.PI * 2;
        const x0 = Math.cos(a0) * R, z0 = Math.sin(a0) * R;
        const x1 = Math.cos(a1) * R, z1 = Math.sin(a1) * R;
        // 45° beveled cut at bottom end (y depends on x)
        const botY0 = halfLen + x0 * 0.72;
        const botY1 = halfLen + x1 * 0.72;

        const p0 = project3D(x0, -halfLen, z0);
        const p1 = project3D(x1, -halfLen, z1);
        const p2 = project3D(x1, botY1, z1);
        const p3 = project3D(x0, botY0, z0);

        const midA = (a0 + a1) * 0.5 + state.rotY;
        const light = 0.55 + 0.45 * Math.cos(midA - 0.6);
        quads.push({
          pts: [p0, p1, p2, p3],
          z: (p0.z + p1.z + p2.z + p3.z) * 0.25,
          light,
          isSeam: i === 0,
        });
      }

      quads.sort((a, b) => b.z - a.z);
      for (const q of quads) {
        const r = Math.round(186 + q.light * 52);
        const g = Math.round(145 + q.light * 55);
        const b = Math.round(98 + q.light * 48);
        ctx.fillStyle = `rgb(${r},${g},${b})`;
        ctx.strokeStyle = q.isSeam ? "rgba(21,128,61,0.45)" : `rgba(${r - 12},${g - 12},${b - 12},0.35)`;
        ctx.lineWidth = q.isSeam ? 1.5 : 0.6;
        ctx.beginPath();
        ctx.moveTo(q.pts[0].x, q.pts[0].y);
        ctx.lineTo(q.pts[1].x, q.pts[1].y);
        ctx.lineTo(q.pts[2].x, q.pts[2].y);
        ctx.lineTo(q.pts[3].x, q.pts[3].y);
        ctx.closePath();
        ctx.fill();
        ctx.stroke();
      }

      // Inner bore ring at top end
      ctx.beginPath();
      for (let i = 0; i <= segs; i++) {
        const a = (i / segs) * Math.PI * 2;
        const pt = project3D(Math.cos(a) * (R * 0.82), -halfLen, Math.sin(a) * (R * 0.82));
        if (i === 0) ctx.moveTo(pt.x, pt.y);
        else ctx.lineTo(pt.x, pt.y);
      }
      ctx.fillStyle = "#8a6239";
      ctx.fill();

      // Floating 3D engineering callouts
      const pins = [
        { p: project3D(R + 10, -60, 0), text: "單張原紙無膠熱壓（無螺旋縫）", align: "left" },
        { p: project3D(-R - 10, 5, 0), text: "0% 化學白膠 · 0% PFAS", align: "right" },
        { p: project3D(R + 8, 92, 0), text: "45° 強化斜口・一戳破膜", align: "left" },
      ];
      ctx.font = '700 12px "Plus Jakarta Sans", "Noto Sans TC", sans-serif';
      for (const pin of pins) {
        ctx.fillStyle = "#15803d";
        ctx.beginPath();
        ctx.arc(pin.p.x, pin.p.y, 4.5, 0, Math.PI * 2);
        ctx.fill();
        const tx = pin.align === "left" ? pin.p.x + 12 : pin.p.x - 12;
        ctx.textAlign = pin.align;
        ctx.fillStyle = "#0f3d2e";
        ctx.fillText(pin.text, tx, pin.p.y + 4);
      }

      ctx.textAlign = "center";
      ctx.fillStyle = "#476258";
      ctx.font = '600 12px "Plus Jakarta Sans", "Noto Sans TC", sans-serif';
      ctx.fillText("🖱️ 拖曳可 360° 旋轉檢視 12mm 無膠一體成型紙吸管結構", state.w * 0.5, state.h - 14);
    }

    function stepAndDrawPacking() {
      ctx.clearRect(0, 0, state.w, state.h);
      ctx.fillStyle = "#f6fbf8";
      ctx.fillRect(0, 0, state.w, state.h);

      const chuteX = state.w * 0.34;
      const chuteY = 92;
      const boxLeft = state.w * 0.44;
      const boxRight = state.w * 0.88;
      const boxTop = 128;
      const boxBot = state.h - 22;

      // Spawn a freshly formed straw every 16 frames (up to 42 stacked, then cycle)
      state.spawnTimer++;
      if (state.spawnTimer >= 16) {
        state.spawnTimer = 0;
        if (state.straws.length >= 42) {
          state.straws.splice(0, 12);
        }
        state.straws.push({
          x: chuteX,
          y: chuteY,
          vx: 3.1 + Math.random() * 1.4,
          vy: -0.6 + Math.random() * 0.6,
          r: 9,
          color: Math.random() > 0.25 ? "#d8b17e" : "#f5f5f4",
        });
        state.packedCount += 1;
        if (counterEl) {
          counterEl.textContent = `⚙️ 1200W 高速出料中 · 已完成裝箱：${state.packedCount} 支（省電 75%）`;
        }
      }

      // Physics for rolling paper straw cross-sections into export carton
      for (const s of state.straws) {
        s.vy += 0.32;
        s.vx *= 0.985;
        s.vy *= 0.985;
        s.x += s.vx;
        s.y += s.vy;

        if (s.y + s.r > boxBot - 3) {
          s.y = boxBot - 3 - s.r;
          s.vy *= -0.35;
          s.vx *= 0.88;
        }
        if (s.y > boxTop && s.x - s.r < boxLeft + 3 && s.x > chuteX + 8) {
          s.x = boxLeft + 3 + s.r;
          s.vx *= -0.45;
        }
        if (s.x + s.r > boxRight - 3) {
          s.x = boxRight - 3 - s.r;
          s.vx *= -0.45;
        }
      }

      // Circle-circle stacking
      for (let it = 0; it < 2; it++) {
        for (let i = 0; i < state.straws.length; i++) {
          for (let j = i + 1; j < state.straws.length; j++) {
            const a = state.straws[i], b = state.straws[j];
            const dx = b.x - a.x, dy = b.y - a.y;
            const d = Math.hypot(dx, dy) || 0.01;
            const minD = a.r + b.r + 0.5;
            if (d < minD) {
              const ov = (minD - d) * 0.5;
              const nx = dx / d, ny = dy / d;
              a.x -= nx * ov; a.y -= ny * ov;
              b.x += nx * ov; b.y += ny * ov;
            }
          }
        }
      }

      // Draw 1200W stainless-steel conveyor chute on left
      ctx.fillStyle = "#0f3d2e";
      ctx.beginPath();
      ctx.roundRect(18, 44, chuteX - 18, 66, 12);
      ctx.fill();
      ctx.fillStyle = "#fef08a";
      ctx.font = '800 13px "Plus Jakarta Sans", "Noto Sans TC", sans-serif';
      ctx.textAlign = "center";
      ctx.fillText("1200W 成型機", 18 + (chuteX - 18) * 0.5, 72);
      ctx.fillStyle = "#bbf7d0";
      ctx.font = '600 11px "Plus Jakarta Sans", "Noto Sans TC", sans-serif';
      ctx.fillText("無膠熱壓出料口 ▶", 18 + (chuteX - 18) * 0.5, 92);

      // Export carton box
      ctx.fillStyle = "rgba(234, 179, 8, 0.12)";
      ctx.fillRect(boxLeft, boxTop, boxRight - boxLeft, boxBot - boxTop);
      ctx.strokeStyle = "#b45309";
      ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.moveTo(boxLeft, boxTop);
      ctx.lineTo(boxLeft, boxBot);
      ctx.lineTo(boxRight, boxBot);
      ctx.lineTo(boxRight, boxTop);
      ctx.stroke();

      // Draw straws (end-view rings with hollow bore)
      for (const s of state.straws) {
        ctx.fillStyle = s.color;
        ctx.strokeStyle = "#92623a";
        ctx.lineWidth = 1.6;
        ctx.beginPath();
        ctx.arc(s.x, s.y, s.r, 0, Math.PI * 2);
        ctx.fill();
        ctx.stroke();
        ctx.fillStyle = "#ffffff";
        ctx.beginPath();
        ctx.arc(s.x, s.y, s.r * 0.48, 0, Math.PI * 2);
        ctx.fill();
      }

      ctx.fillStyle = "#92400e";
      ctx.font = '700 12px "Plus Jakarta Sans", "Noto Sans TC", sans-serif';
      ctx.textAlign = "center";
      ctx.fillText("Bossway 外銷標準紙箱（2,250 支／箱）", (boxLeft + boxRight) * 0.5, boxBot + 16);
    }

    function loop() {
      if (state.visible) {
        if (state.mode === "straw") draw3DStraw();
        else stepAndDrawPacking();
      }
      requestAnimationFrame(loop);
    }

    btnStrawMode?.addEventListener("click", () => {
      state.mode = "straw";
      btnStrawMode.classList.add("btn-primary");
      btnStrawMode.classList.remove("btn-soft");
      btnPackMode?.classList.add("btn-soft");
      btnPackMode?.classList.remove("btn-primary");
      if (counterEl) counterEl.textContent = "🖱️ 拖曳上方吸管可 360° 旋轉檢視無接縫結構";
    });

    btnPackMode?.addEventListener("click", () => {
      state.mode = "pack";
      state.straws = [];
      state.packedCount = 0;
      btnPackMode.classList.add("btn-primary");
      btnPackMode.classList.remove("btn-soft");
      btnStrawMode?.classList.add("btn-soft");
      btnStrawMode?.classList.remove("btn-primary");
    });

    canvas.addEventListener("mousedown", (e) => {
      state.dragging = true;
      state.lastX = e.clientX;
      state.lastY = e.clientY;
    });
    window.addEventListener("mouseup", () => { state.dragging = false; });
    window.addEventListener("mousemove", (e) => {
      if (!state.dragging || state.mode !== "straw") return;
      state.rotY += (e.clientX - state.lastX) * 0.012;
      state.rotX = Math.max(-0.9, Math.min(0.9, state.rotX + (e.clientY - state.lastY) * 0.01));
      state.lastX = e.clientX;
      state.lastY = e.clientY;
    });
    canvas.addEventListener("touchstart", (e) => {
      if (!e.touches[0]) return;
      state.dragging = true;
      state.lastX = e.touches[0].clientX;
      state.lastY = e.touches[0].clientY;
    }, { passive: true });
    canvas.addEventListener("touchmove", (e) => {
      if (!state.dragging || state.mode !== "straw" || !e.touches[0]) return;
      state.rotY += (e.touches[0].clientX - state.lastX) * 0.014;
      state.rotX = Math.max(-0.9, Math.min(0.9, state.rotX + (e.touches[0].clientY - state.lastY) * 0.01));
      state.lastX = e.touches[0].clientX;
      state.lastY = e.touches[0].clientY;
    }, { passive: true });
    canvas.addEventListener("touchend", () => { state.dragging = false; });

    watchVisible(canvas, (vis) => {
      state.visible = vis;
      if (vis) resize();
    });
    window.addEventListener("resize", () => {
      if (state.visible) resize();
    });

    resize();
    requestAnimationFrame(loop);
  }
  initMachine3DLab();
})();
