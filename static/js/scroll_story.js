(() => {
  /* ==========================================================================
     Apple-Style Scroll Storytelling Engine (Zero External Dependencies)
     Scrubs 0% -> 100% as user scrolls:
       0.00 - 0.25: Flat PEFC Food-Grade Single Paper Sheet
       0.25 - 0.55: Glue-Free 3D Curl into Seamless Cylinder (0% Glue)
       0.55 - 0.82: 1,200W Thermo-Compression Golden Heat-Press Wave
       0.82 - 1.00: 45° Reinforced Beveled Boba Cut & 8h+ Finished Straw
     ========================================================================== */
  const track = document.getElementById("scroll-story-track");
  const canvas = document.getElementById("scroll-story-canvas");
  if (!track || !canvas) return;
  const ctx = canvas.getContext("2d");
  if (!ctx) return;

  const progFill = document.getElementById("story-prog-fill");
  const stepPills = Array.from(document.querySelectorAll(".story-step-pill"));
  const stepTitleEl = document.getElementById("story-step-title");
  const stepDescEl = document.getElementById("story-step-desc");

  const STEPS_I18N = {
    "zh-TW": [
      { t: "01｜單張食品級原紙進料", d: "嚴選 PEFC 永續森林原紙，無塑膠淋膜、無螢光劑、0% PFAS。" },
      { t: "02｜專利無膠捲合（0% 化學白膠）", d: "單張紙帶精準捲合成圓管，徹底告別傳統 3 層螺旋纏繞與白膠異味。" },
      { t: "03｜1,200W 超節能熱壓定型", d: "免膠水槽、免高耗能烘乾爐，僅需 1,200W 熱壓密合紙纖，省電 75%。" },
      { t: "04｜45° 強化斜口・耐泡 8 小時成品", d: "精準斜口一戳即破珍奶封膜，耐泡 8 小時不軟爛、100% 家庭堆肥分解。" },
    ],
    en: [
      { t: "01｜Single Food-Grade Paper Sheet", d: "PEFC-certified virgin paper with zero plastic lining, zero OBA, and 0% PFAS." },
      { t: "02｜Patented Glue-Free Curling (0% Glue)", d: "Curls cleanly from a single sheet—eliminating 3-ply spiral seams and chemical glue." },
      { t: "03｜1,200W Thermo-Compression Press", d: "No glue tank or drying oven—uses just 1,200W (-75% power) to lock fibers rigid." },
      { t: "04｜45° Beveled Cut · 8h+ Rigid Straw", d: "Cleanly pierces boba sealing film, stays crisp 8+ hours, 100% home compostable." },
    ],
    ja: [
      { t: "01｜食品グレード単紙原紙の供給", d: "PEFC認証原紙を使用。プラスチック・蛍光剤・PFAS完全ゼロ。" },
      { t: "02｜特許無接着カール成形（接着剤0%）", d: "1枚の紙から滑らかに筒状へ成形し、従来の螺旋継ぎ目と接着剤臭を解消。" },
      { t: "03｜1,200W 超省エネ熱圧定型", d: "接着槽・乾燥炉不要。わずか1,200Wで繊維を密着させ消費電力75%削減。" },
      { t: "04｜45°強化斜めカット・8時間耐久完成", d: "タピオカフィルムを一突き貫通、8時間ふやけず家庭用コンポスト100%分解。" },
    ],
    ko: [
      { t: "01｜단일 식품등급 원지 공급", d: "PEFC 지속가능 산림 원지 사용, 플라스틱 코팅·형광제·PFAS 0%." },
      { t: "02｜특허 무접착 원통 성형 (접착제 0%)", d: "단일 원지를 정밀하게 말아 기존 3겹 나선 풀림과 화학 접착제 냄새 제거." },
      { t: "03｜1,200W 초절전 열압착 정형", d: "접착조·건조로 없이 단 1,200W로 섬유를 단단히 압착해 전력 75% 절감." },
      { t: "04｜45° 강화 사선컷 · 8시간 내구 완성", d: "버블티 필름 원터치 관통, 8시간 견고함 유지 및 100% 가정 퇴비화 분해." },
    ],
    vi: [
      { t: "01｜Nạp 1 tờ giấy thực phẩm nguyên khối", d: "Giấy rừng bền vững PEFC — 0% màng nhựa, 0% huỳnh quang, 0% PFAS." },
      { t: "02｜Cuộn tròn không keo độc quyền (0% Keo)", d: "Cuộn trực tiếp từ 1 tờ giấy duy nhất, xóa bỏ mối xoắn 3 lớp và mùi keo dán." },
      { t: "03｜Ép nhiệt siêu tiết kiệm 1.200W", d: "Không bể keo, không lò sấy — chỉ 1.200W giúp tiết kiệm 75% điện năng." },
      { t: "04｜Cắt vát 45° · Ống hút bền trên 8 giờ", d: "Chọc thủng màng ly trà sữa cực dễ, cứng vững trên 8 giờ & phân hủy 100% tại nhà." },
    ],
  };

  const state = {
    w: 820,
    h: 330,
    progress: 0,
    smoothP: 0,
    activeStep: -1,
    visible: true,
    t: 0,
  };

  function resize() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const rect = canvas.getBoundingClientRect();
    if (!rect.width) return;
    const cssW = Math.max(300, Math.round(rect.width || 820));
    const cssH = cssW < 540 ? 270 : 330;
    state.w = cssW;
    state.h = cssH;
    canvas.width = Math.round(cssW * dpr);
    canvas.height = Math.round(cssH * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }
  if ("ResizeObserver" in window) {
    new ResizeObserver(() => resize()).observe(canvas);
  }

  function updateScrollProgress() {
    const scrollable = track.offsetHeight - window.innerHeight;
    if (scrollable <= 120) return; // Compact Lab mode: controlled by step pills
    const rect = track.getBoundingClientRect();
    const raw = (-rect.top) / scrollable;
    state.progress = Math.max(0, Math.min(1, raw));
  }

  function updateStepUI(stepIdx) {
    const lang = document.documentElement.lang || "zh-TW";
    const list = STEPS_I18N[lang] || STEPS_I18N["zh-TW"];
    const info = list[stepIdx] || list[0];
    if (stepTitleEl) stepTitleEl.textContent = info.t;
    if (stepDescEl) stepDescEl.textContent = info.d;
    stepPills.forEach((pill, i) => pill.classList.toggle("active", i === stepIdx));
  }

  function drawStage(p) {
    state.t += 0.03;
    const { w, h } = state;
    ctx.clearRect(0, 0, w, h);

    // Clean Apple-like sunlit studio gradient
    const bg = ctx.createRadialGradient(w * 0.5, h * 0.42, 18, w * 0.5, h * 0.5, w * 0.62);
    bg.addColorStop(0, "#ffffff");
    bg.addColorStop(0.65, "#f4faf6");
    bg.addColorStop(1, "#e6f3eb");
    ctx.fillStyle = bg;
    ctx.fillRect(0, 0, w, h);

    // Subtle engineering grid floor
    ctx.strokeStyle = "rgba(15, 61, 46, 0.055)";
    ctx.lineWidth = 1;
    for (let x = 40; x < w; x += 48) {
      ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, h); ctx.stroke();
    }
    for (let y = 40; y < h; y += 48) {
      ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(w, y); ctx.stroke();
    }

    const cx = w * 0.5;
    const cy = h * 0.52;
    const strawLen = Math.min(w * 0.62, 460);

    // Phase progress helpers
    const curlP = Math.max(0, Math.min(1, (p - 0.22) / 0.34));       // 0 -> 1 curling flat sheet to cylinder
    const heatP = Math.max(0, Math.min(1, (p - 0.54) / 0.26));       // 0 -> 1 thermo-compression wave
    const cutP = Math.max(0, Math.min(1, (p - 0.80) / 0.18));        // 0 -> 1 45° beveled cut & final shine

    // Soft studio shadow underneath
    ctx.fillStyle = "rgba(15, 61, 46, 0.08)";
    ctx.beginPath();
    ctx.ellipse(cx, cy + 72 - curlP * 14, strawLen * 0.46, 12, 0, 0, Math.PI * 2);
    ctx.fill();

    // Draw transforming paper sheet -> seamless cylinder
    const heightNow = 104 - curlP * 68; // Flat sheet height 104px curls into 36px diameter tube!
    const halfH = heightNow * 0.5;
    const leftX = cx - strawLen * 0.5;
    const rightX = cx + strawLen * 0.5;
    const bevelShift = cutP * 28; // 45° beveled right tip!

    const grad = ctx.createLinearGradient(0, cy - halfH, 0, cy + halfH);
    if (curlP < 0.15) {
      grad.addColorStop(0, "#ebd3ae");
      grad.addColorStop(0.5, "#dfc094");
      grad.addColorStop(1, "#cfb081");
    } else {
      // Cylindrical 3D shading deepens as paper curls into a seamless tube
      grad.addColorStop(0, "#b88a55");
      grad.addColorStop(0.28, "#f0d7b0");
      grad.addColorStop(0.58, "#d9b280");
      grad.addColorStop(1, "#9c6f3e");
    }

    ctx.save();
    ctx.fillStyle = grad;
    ctx.strokeStyle = "rgba(120, 82, 40, 0.42)";
    ctx.lineWidth = 1.6;
    ctx.beginPath();
    ctx.moveTo(leftX, cy - halfH);
    ctx.lineTo(rightX - bevelShift, cy - halfH);
    ctx.lineTo(rightX, cy + halfH); // Beveled 45° edge emerges smoothly at cutP!
    ctx.lineTo(leftX, cy + halfH);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();

    // During curl phase, show curved fold lines collapsing into zero-seam tube
    if (curlP > 0.05 && curlP < 0.95) {
      const a = Math.sin(curlP * Math.PI) * 0.55;
      ctx.strokeStyle = `rgba(21, 128, 61, ${a})`;
      ctx.setLineDash([6, 5]);
      ctx.lineWidth = 1.8;
      ctx.beginPath();
      ctx.moveTo(leftX + 16, cy);
      ctx.lineTo(rightX - 16, cy);
      ctx.stroke();
      ctx.setLineDash([]);
    }

    // Hollow 3D bore ellipse on left end as cylinder forms
    if (curlP > 0.35) {
      const boreA = Math.min(1, (curlP - 0.35) / 0.4);
      ctx.fillStyle = `rgba(110, 74, 38, ${boreA})`;
      ctx.beginPath();
      ctx.ellipse(leftX, cy, 7 * boreA, halfH * 0.82, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = `rgba(240, 215, 176, ${boreA})`;
      ctx.lineWidth = 1.6;
      ctx.stroke();
    }
    ctx.restore();

    // Phase 3: Dual 1200W Thermo-Compression Press Heads + Golden Heat Wave
    if (heatP > 0 && cutP < 0.9) {
      const pressAlpha = Math.min(1, heatP * 2.5) * (1 - cutP);
      const pressGap = halfH + 6 + (1 - Math.sin(Math.min(1, heatP) * Math.PI)) * 28;
      const waveX = leftX + heatP * strawLen;

      ctx.save();
      ctx.globalAlpha = pressAlpha;
      // Top & bottom stainless steel press blocks
      ctx.fillStyle = "#0f3d2e";
      ctx.beginPath();
      ctx.roundRect(cx - 88, cy - pressGap - 26, 176, 24, 8);
      ctx.roundRect(cx - 88, cy + pressGap + 2, 176, 24, 8);
      ctx.fill();

      // Golden thermal energy glow sweeping across the tube
      const glow = ctx.createRadialGradient(waveX, cy, 4, waveX, cy, 75);
      glow.addColorStop(0, "rgba(250, 204, 21, 0.65)");
      glow.addColorStop(0.5, "rgba(234, 179, 8, 0.25)");
      glow.addColorStop(1, "rgba(234, 179, 8, 0)");
      ctx.fillStyle = glow;
      ctx.beginPath();
      ctx.arc(waveX, cy, 75, 0, Math.PI * 2);
      ctx.fill();

      ctx.fillStyle = "#fef08a";
      ctx.font = '800 11px "Plus Jakarta Sans", "Noto Sans TC", sans-serif';
      ctx.textAlign = "center";
      ctx.fillText("⚡ 1,200W 無膠熱壓定型中 (-75% 電耗)", cx, cy - pressGap - 10);
      ctx.restore();
    }

    // Phase 4: Precision 45° Bevel Cut Flash & Final Sparkles
    if (cutP > 0.1) {
      ctx.save();
      // Diagonal laser/blade line at beveled tip
      if (cutP < 0.85) {
        ctx.strokeStyle = `rgba(34, 197, 94, ${Math.sin(cutP * Math.PI)})`;
        ctx.lineWidth = 3;
        ctx.beginPath();
        ctx.moveTo(rightX - bevelShift - 8, cy - halfH - 18);
        ctx.lineTo(rightX + 8, cy + halfH + 18);
        ctx.stroke();
      }
      // Celebration eco badges floating above finished straw
      const badgeA = Math.min(1, (cutP - 0.25) * 1.8);
      if (badgeA > 0) {
        ctx.globalAlpha = badgeA;
        const pills = ["✅ 0% 白膠", "✅ 8h+ 不軟爛", "✅ 100% 家庭堆肥"];
        pills.forEach((txt, idx) => {
          const px = cx + (idx - 1) * Math.min(148, w * 0.28);
          const py = cy - 66 + Math.sin(state.t * 2 + idx) * 3;
          ctx.fillStyle = "#0f3d2e";
          ctx.beginPath();
          ctx.roundRect(px - 60, py - 14, 120, 28, 14);
          ctx.fill();
          ctx.fillStyle = "#fef08a";
          ctx.font = '700 11.5px "Plus Jakarta Sans", "Noto Sans TC", sans-serif';
          ctx.textAlign = "center";
          ctx.textBaseline = "middle";
          ctx.fillText(txt, px, py);
        });
      }
      ctx.restore();
    }
  }

  function loop() {
    if (state.visible) {
      updateScrollProgress();
      // Silky spring lerp for Apple-like inertia
      state.smoothP += (state.progress - state.smoothP) * 0.14;
      if (progFill) progFill.style.width = `${(state.smoothP * 100).toFixed(1)}%`;

      const stepIdx = state.smoothP < 0.25 ? 0 : state.smoothP < 0.55 ? 1 : state.smoothP < 0.82 ? 2 : 3;
      if (stepIdx !== state.activeStep) {
        state.activeStep = stepIdx;
        updateStepUI(stepIdx);
      }
      drawStage(state.smoothP);
    }
    requestAnimationFrame(loop);
  }

  // Clickable step pills smoothly animate (compact mode) or scroll (tall track mode)
  stepPills.forEach((pill, idx) => {
    pill.addEventListener("click", () => {
      const targets = [0.08, 0.40, 0.70, 0.96];
      const scrollable = track.offsetHeight - window.innerHeight;
      if (scrollable <= 120) {
        state.progress = targets[idx];
      } else {
        const trackTop = track.getBoundingClientRect().top + window.scrollY;
        window.scrollTo({ top: trackTop + scrollable * targets[idx], behavior: "smooth" });
      }
      if (window.WanglaiSFX) window.WanglaiSFX.playBounce();
    });
  });

  if ("IntersectionObserver" in window) {
    const io = new IntersectionObserver(
      (entries) => {
        state.visible = Boolean(entries[0]?.isIntersecting);
        if (state.visible) resize();
      },
      { threshold: 0.01 }
    );
    io.observe(track);
  }

  window.addEventListener("resize", () => { if (state.visible) resize(); });
  window.addEventListener("wanglai:langchange", () => updateStepUI(Math.max(0, state.activeStep)));

  resize();
  updateStepUI(0);
  requestAnimationFrame(loop);
})();
