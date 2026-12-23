(() => {
  const canvas = document.getElementById("boba-physics-canvas");
  if (!canvas) return;
  const ctx = canvas.getContext("2d");
  if (!ctx) return;

  const slider = document.getElementById("boba-hours-slider");
  const hoursValEl = document.getElementById("boba-hours-val");
  const btnAuto = document.getElementById("btn-boba-autoplay");
  const btnPierce = document.getElementById("btn-boba-pierce");
  const statusLeft = document.getElementById("boba-status-left");
  const statusRight = document.getElementById("boba-status-right");

  const sim = {
    w: 760,
    h: 340,
    hours: 0.0,
    autoPlaying: false,
    visible: true,
    t: 0,
    pierceAnim: 1.0, // 0 -> 1 drop animation
    pointer: { active: false, x: 0, y: 0, vx: 0, vy: 0 },
    cups: [],
    splashes: [],
    pulpFlakes: [],
  };

  function makeCup(cx, topY, botY, topHalfW, botHalfW, isWanglai) {
    const liquidTopY = topY + 26;
    const pearls = [];
    for (let i = 0; i < 16; i++) {
      const col = i % 5;
      const row = Math.floor(i / 5);
      const r = 7 + (i % 3) * 0.7;
      pearls.push({
        x: cx - botHalfW + 18 + col * ((botHalfW * 2 - 36) / 4) + (row % 2) * 5,
        y: botY - 12 - row * 15,
        vx: (Math.random() - 0.5) * 0.6,
        vy: 0,
        r,
      });
    }
    const ices = [];
    for (let i = 0; i < 5; i++) {
      ices.push({
        x: cx - topHalfW + 30 + i * ((topHalfW * 2 - 60) / 4),
        y: liquidTopY + 14 + (i % 2) * 14,
        vx: (Math.random() - 0.5) * 0.5,
        vy: 0,
        size: 16 + (i % 2) * 3,
        angle: (Math.random() - 0.5) * 0.6,
        va: (Math.random() - 0.5) * 0.015,
      });
    }
    return {
      cx,
      topY,
      botY,
      topHalfW,
      botHalfW,
      liquidTopY,
      waveAmp: 2.2,
      isWanglai,
      pearls,
      ices,
    };
  }

  function layoutCups() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const rect = canvas.getBoundingClientRect();
    const cssW = Math.max(300, Math.round(rect.width || 760));
    const cssH = cssW < 540 ? 310 : 340;
    sim.w = cssW;
    sim.h = cssH;
    canvas.width = Math.round(cssW * dpr);
    canvas.height = Math.round(cssH * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

    const cupTopY = 108;
    const cupBotY = cssH - 28;
    const topHW = Math.min(82, cssW * 0.175);
    const botHW = topHW * 0.72;
    sim.cups = [
      makeCup(cssW * 0.27, cupTopY, cupBotY, topHW, botHW, false),
      makeCup(cssW * 0.73, cupTopY, cupBotY, topHW, botHW, true),
    ];
  }

  function cupHalfWidthAt(cup, y) {
    const ratio = Math.max(0, Math.min(1, (y - cup.topY) / (cup.botY - cup.topY)));
    return cup.topHalfW + (cup.botHalfW - cup.topHalfW) * ratio;
  }

  function triggerPierce() {
    sim.pierceAnim = 0.0;
    sim.splashes = [];
    sim.cups.forEach((cup) => {
      cup.waveAmp = 9.5;
      // Scatter pearls & bob ice cubes on straw impact
      cup.pearls.forEach((p) => {
        p.vx += (Math.random() - 0.5) * 4.5;
        p.vy -= 2.2 + Math.random() * 2.8;
      });
      cup.ices.forEach((ic) => {
        ic.vx += (Math.random() - 0.5) * 3.2;
        ic.vy += 2.2 + Math.random() * 1.5;
        ic.va += (Math.random() - 0.5) * 0.14;
      });
      for (let i = 0; i < 12; i++) {
        sim.splashes.push({
          x: cup.cx + (Math.random() - 0.5) * 18,
          y: cup.topY,
          vx: (Math.random() - 0.5) * 5.2,
          vy: -3.5 - Math.random() * 4.2,
          r: 2.2 + Math.random() * 2.8,
          life: 1.0,
        });
      }
    });
  }

  const BOBA_I18N = {
    "zh-TW": {
      unit: "小時",
      left0: "傳統紙吸管：剛插入（尚稱正常）",
      left1: "傳統紙吸管：⚠️ 30 分鐘開始軟化、紙味浮現",
      left2: "傳統紙吸管：❌ 螺旋接縫散開、管壁軟塌",
      left3: "傳統紙吸管：❌ 嚴重軟爛崩解、掉紙屑",
      right0: "旺萊無膠紙吸管：✅ 一戳即破封膜・硬挺順吸",
      right1: (h) => `旺萊無膠紙吸管：✅ 已浸泡 ${h} 小時・完全不軟化`,
      right2: (h) => `旺萊無膠紙吸管：✅ 實測 ${h} 小時依然硬挺・0% 白膠`,
      cupLeft: "市售傳統螺旋紙吸管",
      cupRight: "台灣旺萊無膠專利紙吸管",
    },
    en: {
      unit: "hrs",
      left0: "Legacy Straw: Just inserted (OK for now)",
      left1: "Legacy Straw: ⚠️ Softening at 30 min, papery taste",
      left2: "Legacy Straw: ❌ Spiral seams unravelling & drooping",
      left3: "Legacy Straw: ❌ Collapsed & shedding pulp flakes",
      right0: "Wang Lai Straw: ✅ Clean film pierce · Rigid & smooth",
      right1: (h) => `Wang Lai Straw: ✅ Soaked ${h}h · Zero softening`,
      right2: (h) => `Wang Lai Straw: ✅ Rigid at ${h}h · 0% Glue`,
      cupLeft: "Legacy Spiral Straw",
      cupRight: "Wang Lai Glue-Free Straw",
    },
    ja: {
      unit: "時間",
      left0: "従来紙ストロー：挿入直後（まだ正常）",
      left1: "従来紙ストロー：⚠️ 30分で軟化・紙臭が発生",
      left2: "従来紙ストロー：❌ 螺旋の継ぎ目が剥がれ折れ曲がる",
      left3: "従来紙ストロー：❌ 完全にふやけて崩壊",
      right0: "旺萊無接着ストロー：✅ フィルム一突き・しっかり硬い",
      right1: (h) => `旺萊無接着ストロー：✅ ${h}時間浸漬・全くふやけない`,
      right2: (h) => `旺萊無接着ストロー：✅ ${h}時間後も硬挺・接着剤0%`,
      cupLeft: "従来の螺旋紙ストロー",
      cupRight: "台湾旺萊 無接着特許ストロー",
    },
    ko: {
      unit: "시간",
      left0: "일반 종이빨대: 방금 삽입 (정상)",
      left1: "일반 종이빨대: ⚠️ 30분 만에 연화·종이 냄새",
      left2: "일반 종이빨대: ❌ 나선 이음새 풀림·휘어짐",
      left3: "일반 종이빨대: ❌ 심하게 눅눅해져 붕괴",
      right0: "왕라이 무접착 빨대: ✅ 필름 깔끔 관통·견고함",
      right1: (h) => `왕라이 무접착 빨대: ✅ ${h}시간 침지·연화 제로`,
      right2: (h) => `왕라이 무접착 빨대: ✅ ${h}시간 후에도 탄탄·접착제 0%`,
      cupLeft: "일반 나선 종이빨대",
      cupRight: "대만 왕라이 무접착 빨대",
    },
    vi: {
      unit: "giờ",
      left0: "Ống thường: Vừa cắm vào (tạm ổn)",
      left1: "Ống thường: ⚠️ 30 phút bắt đầu mềm, có mùi giấy",
      left2: "Ống thường: ❌ Bung mối xoắn, mềm gãy thân ống",
      left3: "Ống thường: ❌ Mềm rã hoàn toàn, rụng vụn giấy",
      right0: "Ống Wang Lai: ✅ Chọc màng cực nhẹ · Cứng vững",
      right1: (h) => `Ống Wang Lai: ✅ Đã ngâm ${h} giờ · Không hề mềm`,
      right2: (h) => `Ống Wang Lai: ✅ Thực nghiệm ${h} giờ vẫn cứng · 0% Keo`,
      cupLeft: "Ống hút giấy xoắn thường",
      cupRight: "Ống hút không keo Wang Lai",
    },
  };

  function getL() {
    const lang = document.documentElement.lang || "zh-TW";
    return BOBA_I18N[lang] || BOBA_I18N["zh-TW"];
  }

  function updateStatusBadges() {
    const h = sim.hours;
    const L = getL();
    if (hoursValEl) hoursValEl.textContent = `${h.toFixed(1)} ${L.unit}`;
    if (slider && Number(slider.value) !== h) slider.value = h.toFixed(1);

    if (statusLeft) {
      if (h < 0.4) {
        statusLeft.textContent = L.left0;
        statusLeft.className = "boba-badge neutral";
      } else if (h < 1.2) {
        statusLeft.textContent = L.left1;
        statusLeft.className = "boba-badge warn";
      } else if (h < 3.5) {
        statusLeft.textContent = L.left2;
        statusLeft.className = "boba-badge bad";
      } else {
        statusLeft.textContent = L.left3;
        statusLeft.className = "boba-badge bad";
      }
    }
    if (statusRight) {
      if (h < 0.5) statusRight.textContent = L.right0;
      else if (h < 4.0) statusRight.textContent = L.right1(h.toFixed(1));
      else statusRight.textContent = L.right2(h.toFixed(1));
      statusRight.className = "boba-badge good";
    }
  }
  window.addEventListener("wanglai:langchange", updateStatusBadges);

  function stepPhysics() {
    sim.t += 0.035;
    if (sim.pierceAnim < 1.0) {
      sim.pierceAnim = Math.min(1.0, sim.pierceAnim + 0.085);
    }

    if (sim.autoPlaying) {
      sim.hours += 0.022;
      if (sim.hours >= 8.0) {
        sim.hours = 8.0;
        sim.autoPlaying = false;
        if (btnAuto) btnAuto.textContent = "▶ 重新播放 0 → 8 小時";
      }
      updateStatusBadges();
    }

    // Spawn pulp flakes in traditional cup when hours >= 1.2
    const leftCup = sim.cups[0];
    if (leftCup && sim.hours >= 1.2 && Math.random() < Math.min(0.18, (sim.hours - 1.0) * 0.035)) {
      sim.pulpFlakes.push({
        x: leftCup.cx + (Math.random() - 0.5) * 14,
        y: leftCup.liquidTopY + 30 + Math.random() * 80,
        vx: (Math.random() - 0.5) * 0.5,
        vy: 0.25 + Math.random() * 0.35,
        r: 1.8 + Math.random() * 2.2,
        life: 1.0,
        cup: leftCup,
      });
    }

    // Update each cup's 2D physics (pearls + ice cubes)
    for (const cup of sim.cups) {
      cup.waveAmp = Math.max(1.8, cup.waveAmp * 0.96);

      // Pearls: gravity + liquid drag + pointer stir + wall & pearl collisions
      for (const p of cup.pearls) {
        p.vy += 0.22; // gravity
        p.vx *= 0.96;
        p.vy *= 0.96;

        if (sim.pointer.active) {
          const dx = p.x - sim.pointer.x;
          const dy = p.y - sim.pointer.y;
          const d2 = dx * dx + dy * dy;
          if (d2 < 3200 && d2 > 1) {
            const d = Math.sqrt(d2);
            const force = (1 - d / 56) * 0.95;
            p.vx += (dx / d) * force + sim.pointer.vx * 0.14;
            p.vy += (dy / d) * force + sim.pointer.vy * 0.14;
            cup.waveAmp = Math.min(7.5, cup.waveAmp + 0.35);
          }
        }

        p.x += p.vx;
        p.y += p.vy;

        // Cup bounds
        if (p.y + p.r > cup.botY - 3) {
          p.y = cup.botY - 3 - p.r;
          p.vy *= -0.35;
        }
        if (p.y - p.r < cup.liquidTopY + 8) {
          p.y = cup.liquidTopY + 8 + p.r;
          p.vy *= -0.3;
        }
        const hw = cupHalfWidthAt(cup, p.y) - 5;
        if (p.x - p.r < cup.cx - hw) {
          p.x = cup.cx - hw + p.r;
          p.vx *= -0.45;
        } else if (p.x + p.r > cup.cx + hw) {
          p.x = cup.cx + hw - p.r;
          p.vx *= -0.45;
        }
      }

      // Pearl-to-pearl elastic collision resolution
      for (let i = 0; i < cup.pearls.length; i++) {
        for (let j = i + 1; j < cup.pearls.length; j++) {
          const a = cup.pearls[i];
          const b = cup.pearls[j];
          const dx = b.x - a.x;
          const dy = b.y - a.y;
          const dist = Math.hypot(dx, dy) || 0.01;
          const minD = a.r + b.r;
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
              const imp = dot * 0.65;
              a.vx += imp * nx;
              a.vy += imp * ny;
              b.vx -= imp * nx;
              b.vy -= imp * ny;
            }
          }
        }
      }

      // Ice cubes: Archimedes buoyancy around liquidTopY
      for (const ic of cup.ices) {
        const targetY = cup.liquidTopY + 14 + Math.sin(sim.t * 1.4 + ic.x * 0.05) * 3;
        ic.vy += (targetY - ic.y) * 0.045; // buoyancy spring
        ic.vx *= 0.94;
        ic.vy *= 0.9;
        ic.va *= 0.94;

        if (sim.pointer.active) {
          const dx = ic.x - sim.pointer.x;
          const dy = ic.y - sim.pointer.y;
          const d2 = dx * dx + dy * dy;
          if (d2 < 3600 && d2 > 1) {
            const d = Math.sqrt(d2);
            const f = (1 - d / 60) * 1.2;
            ic.vx += (dx / d) * f + sim.pointer.vx * 0.16;
            ic.vy += (dy / d) * f + sim.pointer.vy * 0.16;
            ic.va += (sim.pointer.vx * 0.008);
          }
        }

        ic.x += ic.vx;
        ic.y += ic.vy;
        ic.angle += ic.va;

        const hw = cupHalfWidthAt(cup, ic.y) - ic.size * 0.65;
        if (ic.x < cup.cx - hw) {
          ic.x = cup.cx - hw;
          ic.vx *= -0.5;
        } else if (ic.x > cup.cx + hw) {
          ic.x = cup.cx + hw;
          ic.vx *= -0.5;
        }
      }
    }

    // Update splash droplets
    for (let i = sim.splashes.length - 1; i >= 0; i--) {
      const sp = sim.splashes[i];
      sp.vy += 0.28;
      sp.x += sp.vx;
      sp.y += sp.vy;
      sp.life -= 0.032;
      if (sp.life <= 0) sim.splashes.splice(i, 1);
    }

    // Update pulp flakes
    for (let i = sim.pulpFlakes.length - 1; i >= 0; i--) {
      const fl = sim.pulpFlakes[i];
      fl.x += fl.vx + Math.sin(sim.t + i) * 0.18;
      fl.y += fl.vy;
      fl.life -= 0.01;
      if (fl.life <= 0 || fl.y > fl.cup.botY - 12) sim.pulpFlakes.splice(i, 1);
    }

    sim.pointer.vx *= 0.6;
    sim.pointer.vy *= 0.6;
  }

  function drawCupAndStraw(cup) {
    const { cx, topY, botY, topHalfW, botHalfW, liquidTopY, isWanglai } = cup;

    // 1. Cup liquid clipped path
    ctx.save();
    ctx.beginPath();
    ctx.moveTo(cx - topHalfW, topY);
    ctx.lineTo(cx + topHalfW, topY);
    ctx.lineTo(cx + botHalfW, botY);
    ctx.lineTo(cx - botHalfW, botY);
    ctx.closePath();
    ctx.clip();

    // Milk tea liquid with gentle wave
    const teaGrad = ctx.createLinearGradient(cx, liquidTopY, cx, botY);
    teaGrad.addColorStop(0, "#e6c39c");
    teaGrad.addColorStop(0.55, "#d4a373");
    teaGrad.addColorStop(1, "#bc8352");
    ctx.fillStyle = teaGrad;
    ctx.beginPath();
    ctx.moveTo(cx - topHalfW - 6, botY + 4);
    ctx.lineTo(cx - topHalfW - 6, liquidTopY);
    for (let x = cx - topHalfW - 6; x <= cx + topHalfW + 6; x += 8) {
      const wy = liquidTopY + Math.sin(sim.t * 2.1 + x * 0.06) * cup.waveAmp;
      ctx.lineTo(x, wy);
    }
    ctx.lineTo(cx + topHalfW + 6, botY + 4);
    ctx.closePath();
    ctx.fill();

    // Ice cubes
    for (const ic of cup.ices) {
      ctx.save();
      ctx.translate(ic.x, ic.y);
      ctx.rotate(ic.angle);
      const s = ic.size;
      ctx.fillStyle = "rgba(255, 255, 255, 0.42)";
      ctx.strokeStyle = "rgba(255, 255, 255, 0.78)";
      ctx.lineWidth = 1.4;
      ctx.beginPath();
      ctx.roundRect(-s / 2, -s / 2, s, s, 4);
      ctx.fill();
      ctx.stroke();
      ctx.restore();
    }

    // Pulp flakes inside traditional cup
    if (!isWanglai) {
      for (const fl of sim.pulpFlakes) {
        ctx.fillStyle = `rgba(218, 198, 165, ${fl.life * 0.85})`;
        ctx.beginPath();
        ctx.arc(fl.x, fl.y, fl.r, 0, Math.PI * 2);
        ctx.fill();
      }
    }

    // Boba pearls
    for (const p of cup.pearls) {
      const pg = ctx.createRadialGradient(p.x - 2, p.y - 2, 1, p.x, p.y, p.r);
      pg.addColorStop(0, "#6b4226");
      pg.addColorStop(0.45, "#2b160c");
      pg.addColorStop(1, "#140905");
      ctx.fillStyle = pg;
      ctx.beginPath();
      ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
      ctx.fill();
      // Glossy highlight dot
      ctx.fillStyle = "rgba(255,255,255,0.45)";
      ctx.beginPath();
      ctx.arc(p.x - p.r * 0.3, p.y - p.r * 0.3, p.r * 0.22, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();

    // 2. Straw (drawn above & inside cup)
    const dropOffset = (1 - Math.pow(1 - sim.pierceAnim, 3)) * 120 - 120;
    const strawTopY = topY - 76 + dropOffset;
    const strawBotY = botY - 22 + dropOffset;

    if (isWanglai) {
      // Wang Lai 13mm Seamless Rigid Straw (stays 100% straight even at 8h!)
      ctx.save();
      const sw = 15;
      const sg = ctx.createLinearGradient(cx - sw / 2, 0, cx + sw / 2, 0);
      sg.addColorStop(0, "#c89f6d");
      sg.addColorStop(0.35, "#ebd0a7");
      sg.addColorStop(0.75, "#d8b17e");
      sg.addColorStop(1, "#b48652");
      ctx.fillStyle = sg;
      ctx.beginPath();
      ctx.moveTo(cx - sw / 2, strawTopY);
      ctx.lineTo(cx + sw / 2, strawTopY);
      ctx.lineTo(cx + sw / 2, strawBotY - 12);
      ctx.lineTo(cx - sw / 2, strawBotY); // 45° reinforced beveled boba tip!
      ctx.closePath();
      ctx.fill();
      ctx.strokeStyle = "rgba(120, 82, 40, 0.35)";
      ctx.lineWidth = 1;
      ctx.stroke();

      // Subtle emerald-gold shimmer ring on Wang Lai straw when >= 4h
      if (sim.hours >= 4.0) {
        const glowA = 0.25 + 0.25 * Math.sin(sim.t * 3);
        ctx.strokeStyle = `rgba(34, 197, 94, ${glowA})`;
        ctx.lineWidth = 3;
        ctx.strokeRect(cx - sw / 2 - 2, strawTopY - 1, sw + 4, (topY - strawTopY) + 2);
      }
      ctx.restore();
    } else {
      // Traditional Spiral Paper Straw: softens, droops, swells & unravels with hours!
      const soften = Math.max(0, Math.min(1, (sim.hours - 0.3) / 4.5));
      const droopX = soften * soften * 46;
      const droopY = soften * 26;
      const swell = 1 + soften * 0.28;
      const segs = 10;
      const pts = [];
      for (let i = 0; i <= segs; i++) {
        const u = i / segs; // 0 = top, 1 = bottom
        const yBase = strawTopY + (strawBotY - strawTopY) * u;
        let x = cx;
        let y = yBase;
        if (u < 0.45) {
          // Upper part above lid droops limply to the left
          const bend = Math.pow((0.45 - u) / 0.45, 1.8);
          x = cx - droopX * bend + Math.sin(sim.t * 2.2) * soften * 2.5 * bend;
          y = yBase + droopY * bend;
        } else {
          // Submerged part wobbles slightly & softens
          const sub = (u - 0.45) / 0.55;
          x = cx + Math.sin(sub * 4 + sim.t * 1.2) * soften * 7;
        }
        pts.push({ x, y, u });
      }

      ctx.save();
      ctx.lineCap = "round";
      ctx.lineJoin = "round";
      // Draw soft swollen body
      ctx.beginPath();
      ctx.moveTo(pts[0].x, pts[0].y);
      for (let i = 1; i < pts.length; i++) ctx.lineTo(pts[i].x, pts[i].y);
      ctx.strokeStyle = soften > 0.35 ? "#cfc0a8" : "#e5d5be";
      ctx.lineWidth = 14 * swell;
      ctx.stroke();

      // Spiral seam stripes (visibly unravelling as soften increases)
      ctx.strokeStyle = `rgba(145, 108, 72, ${0.42 + soften * 0.4})`;
      ctx.lineWidth = 1.6;
      for (let i = 1; i < pts.length - 1; i++) {
        const p = pts[i];
        const gap = soften * 6;
        ctx.beginPath();
        ctx.moveTo(p.x - 6 * swell, p.y - 4);
        ctx.lineTo(p.x + 6 * swell + gap, p.y + 4 + gap * 0.5);
        ctx.stroke();
      }
      ctx.restore();
    }

    // 3. Cup glass rim & sealing film
    ctx.save();
    ctx.strokeStyle = "rgba(15, 61, 46, 0.25)";
    ctx.lineWidth = 2.2;
    ctx.beginPath();
    ctx.moveTo(cx - topHalfW, topY);
    ctx.lineTo(cx + topHalfW, topY);
    ctx.lineTo(cx + botHalfW, botY);
    ctx.lineTo(cx - botHalfW, botY);
    ctx.closePath();
    ctx.stroke();

    // Top sealing film highlight
    ctx.fillStyle = "rgba(255, 255, 255, 0.75)";
    ctx.fillRect(cx - topHalfW - 4, topY - 4, topHalfW * 2 + 8, 7);
    ctx.strokeStyle = isWanglai ? "#15803d" : "#b45309";
    ctx.lineWidth = 1.6;
    ctx.strokeRect(cx - topHalfW - 4, topY - 4, topHalfW * 2 + 8, 7);

    // Subtle glass vertical reflection
    ctx.strokeStyle = "rgba(255,255,255,0.5)";
    ctx.lineWidth = 4;
    ctx.beginPath();
    ctx.moveTo(cx - topHalfW + 14, topY + 14);
    ctx.lineTo(cx - botHalfW + 12, botY - 16);
    ctx.stroke();

    // Label below cup
    ctx.fillStyle = isWanglai ? "#0f3d2e" : "#7c2d12";
    ctx.font = '700 13px "Plus Jakarta Sans", "Noto Sans TC", sans-serif';
    ctx.textAlign = "center";
    const L = getL();
    ctx.fillText(isWanglai ? L.cupRight : L.cupLeft, cx, botY + 20);
    ctx.restore();
  }

  function render() {
    ctx.clearRect(0, 0, sim.w, sim.h);

    // Warm tabletop shadow line
    ctx.fillStyle = "rgba(15, 61, 46, 0.045)";
    ctx.fillRect(0, sim.h - 32, sim.w, 32);

    // Center "VS" emblem
    ctx.save();
    ctx.fillStyle = "#0f3d2e";
    ctx.beginPath();
    ctx.arc(sim.w * 0.5, sim.h * 0.56, 20, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = "#fef08a";
    ctx.font = '800 13px "Plus Jakarta Sans", sans-serif';
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText("VS", sim.w * 0.5, sim.h * 0.56);
    ctx.restore();

    for (const cup of sim.cups) {
      drawCupAndStraw(cup);
    }

    // Draw splash droplets
    for (const sp of sim.splashes) {
      ctx.fillStyle = `rgba(212, 163, 115, ${sp.life})`;
      ctx.beginPath();
      ctx.arc(sp.x, sp.y, sp.r, 0, Math.PI * 2);
      ctx.fill();
    }
  }

  function loop() {
    if (sim.visible) {
      stepPhysics();
      render();
    }
    requestAnimationFrame(loop);
  }

  // Pointer interaction (stir boba & ice with mouse or touch)
  function updatePointer(clientX, clientY, isActive) {
    const rect = canvas.getBoundingClientRect();
    const nx = clientX - rect.left;
    const ny = clientY - rect.top;
    sim.pointer.vx = isActive ? nx - sim.pointer.x : 0;
    sim.pointer.vy = isActive ? ny - sim.pointer.y : 0;
    sim.pointer.x = nx;
    sim.pointer.y = ny;
    sim.pointer.active = isActive;
  }

  canvas.addEventListener("mousemove", (e) => updatePointer(e.clientX, e.clientY, true));
  canvas.addEventListener("mouseleave", () => { sim.pointer.active = false; });
  canvas.addEventListener("touchmove", (e) => {
    if (e.touches[0]) updatePointer(e.touches[0].clientX, e.touches[0].clientY, true);
  }, { passive: true });
  canvas.addEventListener("touchend", () => { sim.pointer.active = false; });

  // Controls
  slider?.addEventListener("input", () => {
    sim.autoPlaying = false;
    if (btnAuto) btnAuto.textContent = "▶ 自動快轉 0 → 8 小時";
    sim.hours = parseFloat(slider.value) || 0;
    updateStatusBadges();
  });

  btnAuto?.addEventListener("click", () => {
    if (sim.autoPlaying) {
      sim.autoPlaying = false;
      btnAuto.textContent = "▶ 繼續播放";
    } else {
      if (sim.hours >= 7.9) {
        sim.hours = 0;
        triggerPierce();
      }
      sim.autoPlaying = true;
      btnAuto.textContent = "⏸ 暫停快轉";
      updateStatusBadges();
    }
  });

  btnPierce?.addEventListener("click", () => {
    sim.hours = 0;
    sim.autoPlaying = false;
    if (btnAuto) btnAuto.textContent = "▶ 自動快轉 0 → 8 小時";
    triggerPierce();
    updateStatusBadges();
  });

  // Pause physics when scrolled off-screen to save battery
  if ("IntersectionObserver" in window) {
    const io = new IntersectionObserver(
      (entries) => { sim.visible = entries[0]?.isIntersecting ?? true; },
      { threshold: 0.05 }
    );
    io.observe(canvas);
  }

  window.addEventListener("resize", layoutCups);
  layoutCups();
  updateStatusBadges();
  triggerPierce();
  requestAnimationFrame(loop);
})();
