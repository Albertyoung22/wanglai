(() => {
  /* ==========================================================================
     1. Web Audio API Procedural Sound Engine (Zero external MP3s, 0 bandwidth)
     2. Web Speech API Voice Input for WangLai AI Assistant (5 Languages)
     3. 3D Interactive Export & Exhibition Globe (Taiwan HQ -> Global Arcs)
     ========================================================================== */

  // ---------- 1. Web Audio API Procedural Micro-SFX (Auto-unlocks on first pointerdown) ----------
  let audioCtx = null;
  function ensureAudio() {
    if (!audioCtx) {
      const Ctx = window.AudioContext || window.webkitAudioContext;
      if (Ctx) audioCtx = new Ctx();
    }
    if (audioCtx && audioCtx.state === "suspended") {
      return audioCtx.resume().then(() => audioCtx).catch(() => audioCtx);
    }
    return Promise.resolve(audioCtx);
  }

  // Unlock Web Audio silently on the user's very first touch/click anywhere on the page
  const unlockOnce = () => {
    ensureAudio();
    window.removeEventListener("pointerdown", unlockOnce);
  };
  window.addEventListener("pointerdown", unlockOnce, { passive: true });

  const SFX = {
    playPop() {
      ensureAudio().then((ctx) => {
        if (!ctx) return;
        const now = ctx.currentTime;
        // Loud, unmistakable boba seal-pierce "POP!"
        const osc = ctx.createOscillator();
        const gain = ctx.createGain();
        osc.type = "sine";
        osc.frequency.setValueAtTime(640, now);
        osc.frequency.exponentialRampToValueAtTime(120, now + 0.12);
        gain.gain.setValueAtTime(0.45, now);
        gain.gain.exponentialRampToValueAtTime(0.001, now + 0.13);
        osc.connect(gain).connect(ctx.destination);
        osc.start(now);
        osc.stop(now + 0.14);

        // Sparkling ice-cube clink triad right after pop
        [1560, 1980].forEach((f, idx) => {
          const o2 = ctx.createOscillator();
          const g2 = ctx.createGain();
          const t0 = now + 0.08 + idx * 0.055;
          o2.type = "triangle";
          o2.frequency.setValueAtTime(f, t0);
          o2.frequency.exponentialRampToValueAtTime(f * 0.72, t0 + 0.12);
          g2.gain.setValueAtTime(0.22, t0);
          g2.gain.exponentialRampToValueAtTime(0.001, t0 + 0.13);
          o2.connect(g2).connect(ctx.destination);
          o2.start(t0);
          o2.stop(t0 + 0.14);
        });
      });
    },
    playBounce() {
      ensureAudio().then((ctx) => {
        if (!ctx) return;
        const now = ctx.currentTime;
        const osc = ctx.createOscillator();
        const gain = ctx.createGain();
        osc.type = "sine";
        osc.frequency.setValueAtTime(360, now);
        osc.frequency.exponentialRampToValueAtTime(780, now + 0.13);
        gain.gain.setValueAtTime(0.32, now);
        gain.gain.exponentialRampToValueAtTime(0.001, now + 0.15);
        osc.connect(gain).connect(ctx.destination);
        osc.start(now);
        osc.stop(now + 0.16);
      });
    },
    playChime() {
      ensureAudio().then((ctx) => {
        if (!ctx) return;
        const now = ctx.currentTime;
        [660, 990].forEach((freq, i) => {
          const osc = ctx.createOscillator();
          const gain = ctx.createGain();
          const t0 = now + i * 0.08;
          osc.type = "sine";
          osc.frequency.setValueAtTime(freq, t0);
          gain.gain.setValueAtTime(0.25, t0);
          gain.gain.exponentialRampToValueAtTime(0.001, t0 + 0.28);
          osc.connect(gain).connect(ctx.destination);
          osc.start(t0);
          osc.stop(t0 + 0.30);
        });
      });
    },
  };
  window.WanglaiSFX = SFX;

  // Hook clear micro-SFX to interactive physics & tab controls
  document.getElementById("btn-boba-pierce")?.addEventListener("click", () => SFX.playPop());
  document.getElementById("btn-boba-autoplay")?.addEventListener("click", () => SFX.playBounce());
  document.getElementById("btn-esg-shake")?.addEventListener("click", () => SFX.playBounce());
  document.getElementById("btn-vinegar-shake")?.addEventListener("click", () => SFX.playBounce());
  document.getElementById("btn-certs-shake")?.addEventListener("click", () => SFX.playBounce());
  document.getElementById("btn-m3d-pack")?.addEventListener("click", () => SFX.playChime());
  document.getElementById("btn-m3d-straw")?.addEventListener("click", () => SFX.playBounce());
  document.getElementById("btn-sufi-toggle")?.addEventListener("click", () => SFX.playChime());

  // ---------- 2. Web Speech API Voice Input for AI Chat ----------
  const micBtn = document.getElementById("ai-mic-btn");
  const chatInput = document.getElementById("ai-chat-input");
  const chatForm = document.getElementById("ai-chat-form");
  const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;

  if (micBtn && chatInput && chatForm) {
    if (!SpeechRec) {
      micBtn.title = "此瀏覽器不支援語音輸入（建議使用 Chrome / Edge）";
      micBtn.style.opacity = "0.45";
    } else {
      let recognition = null;
      let listening = false;
      const LANG_BCP47 = {
        "zh-TW": "zh-TW",
        en: "en-US",
        ja: "ja-JP",
        ko: "ko-KR",
        vi: "vi-VN",
      };

      micBtn.addEventListener("click", () => {
        if (listening && recognition) {
          recognition.stop();
          return;
        }
        SFX.playBounce();
        recognition = new SpeechRec();
        const curLang = document.documentElement.lang || "zh-TW";
        recognition.lang = LANG_BCP47[curLang] || "zh-TW";
        recognition.interimResults = false;
        recognition.maxAlternatives = 1;

        recognition.onstart = () => {
          listening = true;
          micBtn.classList.add("is-listening");
          chatInput.placeholder =
            curLang === "en" ? "Listening... speak your question" :
            curLang === "ja" ? "聞き取り中... 話しかけてください" :
            curLang === "ko" ? "듣는 중... 질문해 주세요" :
            curLang === "vi" ? "Đang nghe... hãy nói câu hỏi của bạn" :
            "🎤 聆聽中... 請直接說出您的問題";
        };
        recognition.onresult = (event) => {
          const transcript = event.results?.[0]?.[0]?.transcript || "";
          if (transcript.trim()) {
            chatInput.value = transcript.trim();
            chatForm.dispatchEvent(new Event("submit", { cancelable: true, bubbles: true }));
          }
        };
        recognition.onerror = () => {
          listening = false;
          micBtn.classList.remove("is-listening");
        };
        recognition.onend = () => {
          listening = false;
          micBtn.classList.remove("is-listening");
        };
        try {
          recognition.start();
        } catch {}
      });
    }
  }

  // ---------- 3. 3D Interactive Export & Exhibition Globe ----------
  const globeCanvas = document.getElementById("export-globe-canvas");
  if (!globeCanvas) return;
  const gctx = globeCanvas.getContext("2d");
  if (!gctx) return;

  const infoBox = document.getElementById("globe-node-info");
  const NODES = [
    {
      id: "tw",
      lat: 23.16,
      lon: 120.17,
      isHQ: true,
      flag: "🇹🇼",
      name: { "zh-TW": "台灣台南總部", en: "Tainan HQ, Taiwan", ja: "台湾・台南本社", ko: "대만 타이난 본사", vi: "Trụ sở Đài Nam, Đài Loan" },
      desc: {
        "zh-TW": "台灣旺萊生技總部與展示中心｜Bossway 專利單張熱壓無膠紙吸管與 1200W 成型機研發基地。",
        en: "Taiwan Wang Lai Biotech HQ & Showroom — R&D hub for patented glue-free paper straws & 1200W forming machines.",
        ja: "台湾旺萊生技の本社・ショールーム｜特許無接着紙ストローと1200W成形機の開発拠点。",
        ko: "대만 왕라이 바이오텍 본사 및 쇼룸 — 특허 무접착 종이빨대·1200W 성형기 R&D 거점.",
        vi: "Trụ sở & Showroom Taiwan Wang Lai Biotech — Trung tâm R&D ống hút không keo & máy 1200W.",
      },
    },
    {
      id: "jp",
      lat: 35.68,
      lon: 139.69,
      flag: "🇯🇵",
      name: { "zh-TW": "日本市場", en: "Japan", ja: "日本市場", ko: "일본 시장", vi: "Nhật Bản" },
      desc: {
        "zh-TW": "獲日本《產經新聞》專文報導，取得日本實用新案登錄證（登録第 3219199 号）並多次赴日參展。",
        en: "Featured in Japan's Sankei Shimbun, Utility Model Patent #3219199, and multiple Tokyo trade exhibitions.",
        ja: "《産経新聞》掲載・実用新案登録第3219199号取得、日本展示会へ多数出展。",
        ko: "일본 산케이신문 보도, 실용신안 제3219199호 등록 및 도쿄 국제 전시회 참가.",
        vi: "Được báo Sankei Shimbun đưa tin, Bằng sáng chế Nhật #3219199 và tham gia nhiều triển lãm tại Nhật.",
      },
    },
    {
      id: "vn",
      lat: 21.02,
      lon: 105.83,
      flag: "🇻🇳",
      name: { "zh-TW": "越南河內展", en: "Vietnam (Hanoi)", ja: "ベトナム展示会", ko: "베트남 전시회", vi: "Việt Nam (Hà Nội)" },
      desc: {
        "zh-TW": "2026 越南河內包裝印刷機械展熱烈展出，推廣 1200W 超節能成型機整廠輸出與東南亞代理。",
        en: "Exhibited at Hanoi Packaging & Print Machinery Expo — expanding 1200W turnkey licensing across ASEAN.",
        ja: "2026年ベトナム・ハノイ包装機械展に出展、1200W成形機のASEAN展開を推進。",
        ko: "2026 베트남 하노이 포장기계전 참가, 1200W 턴키 설비 동남아 진출 확대.",
        vi: "Tham gia Triển lãm Máy móc Bao bì Hà Nội 2026 — mở rộng chuyển giao máy 1200W tại ASEAN.",
      },
    },
    {
      id: "my",
      lat: 3.14,
      lon: 101.69,
      flag: "🇲🇾",
      name: { "zh-TW": "馬來西亞", en: "Malaysia & ASEAN", ja: "マレーシア", ko: "말레이시아", vi: "Malaysia" },
      desc: {
        "zh-TW": "具備印尼 MUI 清真認證（Halal），深入馬來西亞與東南亞連鎖茶飲及穆斯林友善市場。",
        en: "Backed by MUI Halal certification—serving bubble tea chains & Halal-compliant foodservice across Malaysia.",
        ja: "MUIハラール認証を取得し、マレーシア・東南アジアの飲食チェーンへ展開。",
        ko: "MUI 할랄 인증 보유로 말레이시아 및 동남아 할랄 식음료 시장 공략.",
        vi: "Đạt chứng nhận MUI Halal — cung ứng cho chuỗi F&B và thị trường Halal Malaysia & Đông Nam Á.",
      },
    },
    {
      id: "eu",
      lat: 50.11,
      lon: 8.68,
      flag: "🇪🇺",
      name: { "zh-TW": "歐盟認證", en: "European Union", ja: "EU 市場", ko: "유럽연합(EU)", vi: "Liên minh Châu Âu" },
      desc: {
        "zh-TW": "通過歐盟 TÜV OK compost HOME 家庭堆肥與 FLUSTIX 減塑認證，完全符合歐洲減塑與無 PFAS 規範。",
        en: "Certified by EU TÜV OK compost HOME & FLUSTIX—100% compliant with European plastic-reduction & PFAS-free laws.",
        ja: "EU TÜV OK compost HOME・FLUSTIX認証取得、欧州の脱プラ・PFAS規制に完全適合。",
        ko: "EU TÜV OK compost HOME 및 FLUSTIX 인증으로 유럽 탈플라스틱·무PFAS 규제 완벽 대응.",
        vi: "Đạt chứng nhận EU TÜV OK compost HOME & FLUSTIX — tuân thủ 100% quy định giảm nhựa & không PFAS Châu Âu.",
      },
    },
    {
      id: "us",
      lat: 37.77,
      lon: -122.42,
      flag: "🇺🇸",
      name: { "zh-TW": "美國專利與 FDA", en: "United States", ja: "米国市場", ko: "미국 시장", vi: "Hoa Kỳ" },
      desc: {
        "zh-TW": "擁有美國專利與 US FDA 食品接觸安全認證，滿足北美連鎖品牌嚴格環保與食安標準。",
        en: "US Patent & US FDA food-contact compliant—meeting strict North American sustainability & food safety standards.",
        ja: "米国特許および米国FDA食品接触安全認証を取得し、北米市場へ展開。",
        ko: "미국 특허 및 US FDA 식품접촉 안전 인증으로 북미 프랜차이즈 기준 충족.",
        vi: "Sở hữu Bằng sáng chế Mỹ & chứng nhận FDA Hoa Kỳ — đáp ứng tiêu chuẩn khắt khe tại Bắc Mỹ.",
      },
    },
  ];

  const globe = {
    w: 620,
    h: 320,
    visible: false,
    rotLon: -2.05, // Focus Asia/Pacific initially
    rotLat: 0.32,
    dragging: false,
    lastX: 0,
    lastY: 0,
    t: 0,
    screenNodes: [],
    selectedId: "tw",
  };

  function resizeGlobe() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const rect = globeCanvas.getBoundingClientRect();
    const cssW = Math.max(280, Math.round(rect.width || 620));
    const cssH = cssW < 520 ? 280 : 320;
    globe.w = cssW;
    globe.h = cssH;
    globeCanvas.width = Math.round(cssW * dpr);
    globeCanvas.height = Math.round(cssH * dpr);
    gctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }

  function latLonTo3D(latDeg, lonDeg, radius) {
    const lat = (latDeg * Math.PI) / 180;
    const lon = (lonDeg * Math.PI) / 180 + globe.rotLon;
    const x0 = Math.cos(lat) * Math.cos(lon) * radius;
    const y0 = -Math.sin(lat) * radius;
    const z0 = Math.cos(lat) * Math.sin(lon) * radius;
    const c = Math.cos(globe.rotLat), s = Math.sin(globe.rotLat);
    const y1 = y0 * c - z0 * s;
    const z1 = y0 * s + z0 * c;
    return { x: globe.w * 0.5 + x0, y: globe.h * 0.5 + y1, z: z1 };
  }

  function updateNodeInfo(node) {
    if (!infoBox || !node) return;
    globe.selectedId = node.id;
    const lang = document.documentElement.lang || "zh-TW";
    const nm = node.name[lang] || node.name["zh-TW"];
    const ds = node.desc[lang] || node.desc["zh-TW"];
    infoBox.innerHTML = `<strong>${node.flag} ${nm}</strong> — ${ds}`;
  }

  function drawGlobe() {
    globe.t += 0.02;
    if (!globe.dragging) globe.rotLon += 0.0045;

    gctx.clearRect(0, 0, globe.w, globe.h);
    const R = Math.min(globe.w, globe.h) * 0.41;
    const cx = globe.w * 0.5;
    const cy = globe.h * 0.5;

    // Deep space emerald halo
    const halo = gctx.createRadialGradient(cx, cy, R * 0.75, cx, cy, R * 1.25);
    halo.addColorStop(0, "rgba(34, 197, 94, 0.20)");
    halo.addColorStop(1, "rgba(15, 61, 46, 0)");
    gctx.fillStyle = halo;
    gctx.beginPath();
    gctx.arc(cx, cy, R * 1.25, 0, Math.PI * 2);
    gctx.fill();

    // Sphere body
    const sphereGrad = gctx.createRadialGradient(cx - R * 0.3, cy - R * 0.3, R * 0.1, cx, cy, R);
    sphereGrad.addColorStop(0, "#195c44");
    sphereGrad.addColorStop(0.65, "#0d3829");
    sphereGrad.addColorStop(1, "#071f16");
    gctx.fillStyle = sphereGrad;
    gctx.beginPath();
    gctx.arc(cx, cy, R, 0, Math.PI * 2);
    gctx.fill();
    gctx.strokeStyle = "rgba(134, 239, 172, 0.35)";
    gctx.lineWidth = 1.5;
    gctx.stroke();

    // Latitude & Longitude wireframe grid
    gctx.strokeStyle = "rgba(134, 239, 172, 0.13)";
    gctx.lineWidth = 1;
    for (let lat = -60; lat <= 60; lat += 30) {
      gctx.beginPath();
      let started = false;
      for (let lon = -180; lon <= 180; lon += 10) {
        const p = latLonTo3D(lat, lon, R);
        if (p.z > 0) {
          if (!started) { gctx.moveTo(p.x, p.y); started = true; }
          else gctx.lineTo(p.x, p.y);
        } else {
          started = false;
        }
      }
      gctx.stroke();
    }
    for (let lon = -180; lon < 180; lon += 30) {
      gctx.beginPath();
      let started = false;
      for (let lat = -80; lat <= 80; lat += 10) {
        const p = latLonTo3D(lat, lon, R);
        if (p.z > 0) {
          if (!started) { gctx.moveTo(p.x, p.y); started = true; }
          else gctx.lineTo(p.x, p.y);
        } else {
          started = false;
        }
      }
      gctx.stroke();
    }

    // Animated golden flight arcs from Taiwan HQ to global markets
    const hq = NODES[0];
    for (let i = 1; i < NODES.length; i++) {
      const dst = NODES[i];
      gctx.beginPath();
      let started = false;
      const steps = 28;
      let pulsePt = null;
      const pulseStep = Math.floor((globe.t * 14 + i * 5) % steps);
      for (let s = 0; s <= steps; s++) {
        const u = s / steps;
        const lat = hq.lat + (dst.lat - hq.lat) * u;
        let dLon = dst.lon - hq.lon;
        if (dLon > 180) dLon -= 360;
        if (dLon < -180) dLon += 360;
        const lon = hq.lon + dLon * u;
        const alt = R + Math.sin(u * Math.PI) * (R * 0.24);
        const p = latLonTo3D(lat, lon, alt);
        if (p.z > -R * 0.15) {
          if (!started) { gctx.moveTo(p.x, p.y); started = true; }
          else gctx.lineTo(p.x, p.y);
          if (s === pulseStep) pulsePt = p;
        } else {
          started = false;
        }
      }
      gctx.strokeStyle = "rgba(250, 204, 21, 0.55)";
      gctx.lineWidth = 1.6;
      gctx.stroke();

      if (pulsePt && pulsePt.z > 0) {
        gctx.fillStyle = "#fef08a";
        gctx.beginPath();
        gctx.arc(pulsePt.x, pulsePt.y, 3.2, 0, Math.PI * 2);
        gctx.fill();
      }
    }

    // Destination nodes
    globe.screenNodes = [];
    const lang = document.documentElement.lang || "zh-TW";
    for (const node of NODES) {
      const p = latLonTo3D(node.lat, node.lon, R);
      if (p.z > -10) {
        const isSel = node.id === globe.selectedId;
        const pulseR = (node.isHQ ? 8 : 6) + Math.sin(globe.t * 3.5) * 2.2;
        gctx.fillStyle = node.isHQ ? "rgba(250, 204, 21, 0.35)" : "rgba(74, 222, 128, 0.32)";
        gctx.beginPath();
        gctx.arc(p.x, p.y, pulseR, 0, Math.PI * 2);
        gctx.fill();

        gctx.fillStyle = node.isHQ || isSel ? "#facc15" : "#4ade80";
        gctx.strokeStyle = "#ffffff";
        gctx.lineWidth = 1.6;
        gctx.beginPath();
        gctx.arc(p.x, p.y, node.isHQ ? 5.5 : 4.5, 0, Math.PI * 2);
        gctx.fill();
        gctx.stroke();

        gctx.fillStyle = "#ffffff";
        gctx.font = '700 11.5px "Plus Jakarta Sans", "Noto Sans TC", sans-serif';
        gctx.textAlign = "left";
        gctx.fillText(`${node.flag} ${node.name[lang] || node.name["zh-TW"]}`, p.x + 8, p.y + 4);
        globe.screenNodes.push({ node, x: p.x, y: p.y });
      }
    }
  }

  function globeLoop() {
    if (globe.visible) drawGlobe();
    requestAnimationFrame(globeLoop);
  }

  globeCanvas.addEventListener("mousedown", (e) => {
    globe.dragging = true;
    globe.lastX = e.clientX;
    globe.lastY = e.clientY;
  });
  window.addEventListener("mouseup", () => { globe.dragging = false; });
  window.addEventListener("mousemove", (e) => {
    if (!globe.dragging) return;
    globe.rotLon += (e.clientX - globe.lastX) * 0.008;
    globe.rotLat = Math.max(-0.85, Math.min(0.85, globe.rotLat + (e.clientY - globe.lastY) * 0.006));
    globe.lastX = e.clientX;
    globe.lastY = e.clientY;
  });

  globeCanvas.addEventListener("click", (e) => {
    const rect = globeCanvas.getBoundingClientRect();
    const mx = e.clientX - rect.left;
    const my = e.clientY - rect.top;
    for (const sn of globe.screenNodes) {
      if (Math.hypot(mx - sn.x, my - sn.y) < 26) {
        SFX.playChime();
        updateNodeInfo(sn.node);
        break;
      }
    }
  });

  globeCanvas.addEventListener("touchstart", (e) => {
    if (!e.touches[0]) return;
    globe.dragging = true;
    globe.lastX = e.touches[0].clientX;
    globe.lastY = e.touches[0].clientY;
  }, { passive: true });
  globeCanvas.addEventListener("touchmove", (e) => {
    if (!globe.dragging || !e.touches[0]) return;
    globe.rotLon += (e.touches[0].clientX - globe.lastX) * 0.01;
    globe.rotLat = Math.max(-0.85, Math.min(0.85, globe.rotLat + (e.touches[0].clientY - globe.lastY) * 0.008));
    globe.lastX = e.touches[0].clientX;
    globe.lastY = e.touches[0].clientY;
  }, { passive: true });
  globeCanvas.addEventListener("touchend", () => { globe.dragging = false; });

  if ("IntersectionObserver" in window) {
    const io = new IntersectionObserver(
      (entries) => {
        globe.visible = Boolean(entries[0]?.isIntersecting);
        if (globe.visible) resizeGlobe();
      },
      { threshold: 0.05 }
    );
    io.observe(globeCanvas);
  } else {
    globe.visible = true;
  }

  window.addEventListener("resize", () => { if (globe.visible) resizeGlobe(); });
  window.addEventListener("wanglai:langchange", () => {
    const cur = NODES.find((n) => n.id === globe.selectedId) || NODES[0];
    updateNodeInfo(cur);
  });

  resizeGlobe();
  updateNodeInfo(NODES[0]);
  requestAnimationFrame(globeLoop);
})();
