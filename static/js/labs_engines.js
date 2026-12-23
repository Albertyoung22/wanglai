(() => {
  /* ==========================================================================
     Wang Lai Interactive Multi-Engine Lab Suite (Zero Dependencies, 60fps)
       Engine A: Carbonation Fluid & CO2 Nucleation Simulator (#lab-coke-canvas)
       Engine B: Cantilever Beam Load-Bending Physics Engine (#lab-weight-canvas)
       Engine C: 180-Day Home Compost Biodegradation Ecosystem (#lab-compost-canvas)
     ========================================================================== */

  function isLabsVisible() {
    const view = document.getElementById("view-labs");
    return !!(view && view.classList.contains("active-view"));
  }

  function bindCanvasResize(canvas, onResize) {
    const run = () => {
      const rect = canvas.getBoundingClientRect();
      if (!rect.width) return;
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      const w = Math.max(300, Math.round(rect.width));
      const h = w < 540 ? 280 : 340;
      canvas.width = Math.round(w * dpr);
      canvas.height = Math.round(h * dpr);
      const ctx = canvas.getContext("2d");
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      onResize(w, h, ctx);
    };
    window.addEventListener("resize", run);
    if ("ResizeObserver" in window) {
      const ro = new ResizeObserver(() => run());
      ro.observe(canvas);
    }
    run();
    return run;
  }

  /* --------------------------------------------------------------------------
     ENGINE A: Carbonation Fluid & CO2 Bubble Nucleation Engine
     -------------------------------------------------------------------------- */
  function initCokeEngine() {
    const canvas = document.getElementById("lab-coke-canvas");
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    const btnDrop = document.getElementById("btn-coke-drop");
    const btnMicro = document.getElementById("btn-coke-micro");
    const sliderTemp = document.getElementById("coke-temp-slider");
    const tempValEl = document.getElementById("coke-temp-val");
    const statusEl = document.getElementById("coke-lab-status");

    const st = {
      w: 820,
      h: 340,
      inserted: true,
      insertAnim: 1,
      microMode: false,
      temp: 12, // 4°C iced -> 25°C warm (higher CO2 agitation)
      foamLeft: 28,
      foamRight: 5,
      bubblesL: [],
      bubblesR: [],
      t: 0,
    };

    const spawnBubble = (side) => {
      const isLeft = side === "L";
      return {
        x: (Math.random() - 0.5) * (isLeft ? 34 : 20),
        y: 120 + Math.random() * 95,
        r: isLeft ? 2.2 + Math.random() * 4.5 : 1.2 + Math.random() * 2.1,
        vy: isLeft ? 1.4 + Math.random() * 2.4 : 0.6 + Math.random() * 1.1,
        wobble: Math.random() * Math.PI * 2,
      };
    };

    bindCanvasResize(canvas, (w, h) => {
      st.w = w;
      st.h = h;
    });

    if (btnDrop) {
      btnDrop.addEventListener("click", () => {
        st.inserted = !st.inserted;
        btnDrop.textContent = st.inserted ? "⬆️ 取出吸管重置" : "🥤 投入紙吸管實測";
        if (!st.inserted) {
          st.foamLeft = 4;
          st.foamRight = 3;
          st.bubblesL.length = 0;
          st.bubblesR.length = 0;
        }
      });
    }
    if (btnMicro) {
      btnMicro.addEventListener("click", () => {
        st.microMode = !st.microMode;
        btnMicro.classList.toggle("active", st.microMode);
        btnMicro.textContent = st.microMode ? "🔬 關閉微觀表面檢視" : "🔬 開啟微觀表面檢視";
      });
    }
    if (sliderTemp) {
      sliderTemp.addEventListener("input", () => {
        st.temp = Number(sliderTemp.value) || 12;
        if (tempValEl) tempValEl.textContent = `${st.temp}°C`;
      });
    }

    function drawGlass(cx, topY, gw, gh, foamH, isLeft) {
      const botY = topY + gh;
      const liqTop = topY + 34;

      // Cola liquid
      const grad = ctx.createLinearGradient(cx, liqTop, cx, botY);
      grad.addColorStop(0, "#5b2108");
      grad.addColorStop(0.35, "#3b1204");
      grad.addColorStop(1, "#1c0702");
      ctx.save();
      ctx.beginPath();
      ctx.moveTo(cx - gw / 2 + 5, liqTop);
      ctx.lineTo(cx + gw / 2 - 5, liqTop);
      ctx.lineTo(cx + gw / 2 - 14, botY - 4);
      ctx.lineTo(cx - gw / 2 + 14, botY - 4);
      ctx.closePath();
      ctx.fillStyle = grad;
      ctx.fill();
      ctx.restore();

      // Straw inside glass
      const slideY = (1 - st.insertAnim) * 140;
      ctx.save();
      ctx.translate(cx + 6, topY - 46 - slideY);
      ctx.rotate(isLeft ? -0.14 : 0.12);
      const sw = 15;
      const sh = gh + 32;
      if (isLeft) {
        ctx.fillStyle = "#e8dfd1";
        ctx.fillRect(-sw / 2, 0, sw, sh);
        // Spiral rough seams
        ctx.strokeStyle = "rgba(180,83,9,0.55)";
        ctx.lineWidth = 1.6;
        for (let sy = 10; sy < sh - 8; sy += 18) {
          ctx.beginPath();
          ctx.moveTo(-sw / 2, sy);
          ctx.lineTo(sw / 2, sy + 10);
          ctx.stroke();
        }
      } else {
        const sg = ctx.createLinearGradient(-sw / 2, 0, sw / 2, 0);
        sg.addColorStop(0, "#d4b483");
        sg.addColorStop(0.45, "#f3e3c6");
        sg.addColorStop(1, "#b8935c");
        ctx.fillStyle = sg;
        ctx.fillRect(-sw / 2, 0, sw, sh);
      }
      ctx.restore();

      // Rising CO2 bubbles
      const arr = isLeft ? st.bubblesL : st.bubblesR;
      const agitate = (st.temp - 2) / 23;
      const rate = st.inserted ? (isLeft ? 2 + Math.floor(agitate * 4) : (Math.random() < 0.35 + agitate * 0.25 ? 1 : 0)) : 0;
      for (let i = 0; i < rate; i++) {
        if (arr.length < (isLeft ? 95 : 22)) arr.push(spawnBubble(isLeft ? "L" : "R"));
      }
      ctx.fillStyle = isLeft ? "rgba(254, 243, 199, 0.72)" : "rgba(255, 255, 255, 0.45)";
      for (let i = arr.length - 1; i >= 0; i--) {
        const b = arr[i];
        b.y -= b.vy * (0.7 + agitate * 0.8);
        b.wobble += 0.12;
        const bx = cx + b.x + Math.sin(b.wobble) * (isLeft ? 3.5 : 1.2);
        const by = topY + b.y;
        if (by < liqTop - foamH + 4) {
          arr.splice(i, 1);
          continue;
        }
        ctx.beginPath();
        ctx.arc(bx, by, b.r, 0, Math.PI * 2);
        ctx.fill();
      }

      // Foam cap (overflows on left!)
      const foamTop = liqTop - foamH;
      const fg = ctx.createLinearGradient(cx, foamTop, cx, liqTop + 8);
      fg.addColorStop(0, "#fffbeb");
      fg.addColorStop(1, "#d6b28d");
      ctx.fillStyle = fg;
      ctx.beginPath();
      ctx.roundRect(cx - gw / 2 + 2, foamTop, gw - 4, foamH + 10, 12);
      ctx.fill();

      // Overflow foam drips on traditional side when foam > 34
      if (isLeft && foamH > 34) {
        ctx.fillStyle = "#fef3c7";
        const drip = Math.min(55, (foamH - 34) * 2.2 + Math.sin(st.t * 3) * 4);
        ctx.beginPath();
        ctx.roundRect(cx - gw / 2 - 4, topY - 4, 12, drip, 6);
        ctx.roundRect(cx + gw / 2 - 8, topY - 4, 11, drip * 0.75, 6);
        ctx.fill();
      }

      // Glass outline
      ctx.strokeStyle = "rgba(15, 61, 46, 0.32)";
      ctx.lineWidth = 2.5;
      ctx.beginPath();
      ctx.moveTo(cx - gw / 2, topY);
      ctx.lineTo(cx - gw / 2 + 11, botY);
      ctx.lineTo(cx + gw / 2 - 11, botY);
      ctx.lineTo(cx + gw / 2, topY);
      ctx.stroke();
    }

    function drawMicroLoupe(cx, cy, isLeft) {
      ctx.save();
      ctx.beginPath();
      ctx.arc(cx, cy, 44, 0, Math.PI * 2);
      ctx.fillStyle = isLeft ? "#fef2f2" : "#ecfdf5";
      ctx.fill();
      ctx.lineWidth = 3;
      ctx.strokeStyle = isLeft ? "#dc2626" : "#15803d";
      ctx.stroke();
      ctx.clip();

      // Fiber surface line
      ctx.strokeStyle = isLeft ? "#991b1b" : "#166534";
      ctx.lineWidth = 2;
      ctx.beginPath();
      for (let x = cx - 44; x <= cx + 44; x += 4) {
        const y = isLeft
          ? cy + 12 + Math.sin(x * 0.7) * 9 + Math.cos(x * 1.9) * 5
          : cy + 14 + Math.sin(x * 0.15) * 1.2;
        if (x === cx - 44) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      }
      ctx.stroke();

      // Nucleation bubbles
      ctx.fillStyle = isLeft ? "rgba(220,38,38,0.45)" : "rgba(21,128,61,0.28)";
      const cnt = isLeft ? 16 : 3;
      for (let i = 0; i < cnt; i++) {
        const bx = cx - 30 + ((i * 19) % 60);
        const by = cy + 6 - ((st.t * (isLeft ? 38 : 14) + i * 11) % 38);
        ctx.beginPath();
        ctx.arc(bx, by, isLeft ? 3.5 : 2, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();
    }

    function frame() {
      requestAnimationFrame(frame);
      if (!isLabsVisible()) return;
      st.t += 0.016;
      st.insertAnim += ((st.inserted ? 1 : 0) - st.insertAnim) * 0.1;

      const agitate = (st.temp - 2) / 23;
      const targetL = st.inserted ? 32 + agitate * 26 + Math.sin(st.t * 4) * 2.5 : 4;
      const targetR = st.inserted ? 6 + agitate * 4 : 3;
      st.foamLeft += (targetL - st.foamLeft) * 0.06;
      st.foamRight += (targetR - st.foamRight) * 0.06;

      ctx.clearRect(0, 0, st.w, st.h);
      ctx.fillStyle = "#f8fbf9";
      ctx.fillRect(0, 0, st.w, st.h);

      const lx = st.w * 0.27;
      const rx = st.w * 0.73;
      const topY = 92;
      const gw = Math.min(132, st.w * 0.22);
      const gh = st.h - 140;

      // Center divider
      ctx.strokeStyle = "#dbe7e0";
      ctx.setLineDash([5, 5]);
      ctx.beginPath();
      ctx.moveTo(st.w / 2, 24);
      ctx.lineTo(st.w / 2, st.h - 24);
      ctx.stroke();
      ctx.setLineDash([]);

      drawGlass(lx, topY, gw, gh, st.foamLeft, true);
      drawGlass(rx, topY, gw, gh, st.foamRight, false);

      if (st.microMode) {
        drawMicroLoupe(lx + gw * 0.56, topY + 54, true);
        drawMicroLoupe(rx - gw * 0.56, topY + 54, false);
      }

      // Labels
      ctx.textAlign = "center";
      ctx.font = "700 13px 'Plus Jakarta Sans', 'Noto Sans TC', sans-serif";
      ctx.fillStyle = "#b91c1c";
      ctx.fillText("傳統螺旋白膠紙吸管（粗糙接縫・狂冒泡溢出）", lx, st.h - 16);
      ctx.fillStyle = "#0f3d2e";
      ctx.fillText("旺萊 0% 膠熱壓紙吸管（緻密光滑・氣泡平穩）", rx, st.h - 16);

      if (statusEl) {
        const overflow = st.foamLeft > 36 ? "⚠️ 溢出警報" : "冒泡偏高";
        statusEl.textContent = st.inserted
          ? `傳統氣泡高度：${Math.round(st.foamLeft)}mm（${overflow}） ｜ 旺萊氣泡高度：${Math.round(st.foamRight)}mm（正常平穩）`
          : "請點擊「投入紙吸管實測」觀察碳酸可樂氣泡成核差異";
      }
    }
    requestAnimationFrame(frame);
  }

  /* --------------------------------------------------------------------------
     ENGINE B: Cantilever Beam Load-Bending Physics Engine (Weight Ring Test)
     -------------------------------------------------------------------------- */
  function initWeightEngine() {
    const canvas = document.getElementById("lab-weight-canvas");
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    const weightSlider = document.getElementById("weight-load-slider");
    const soakSlider = document.getElementById("weight-soak-slider");
    const weightVal = document.getElementById("weight-load-val");
    const soakVal = document.getElementById("weight-soak-val");
    const readout = document.getElementById("weight-lab-readout");

    const st = { w: 820, h: 340, grams: 200, soakMin: 60, curDefL: 0, curDefR: 0, t: 0 };

    bindCanvasResize(canvas, (w, h) => {
      st.w = w;
      st.h = h;
    });

    if (weightSlider) {
      weightSlider.addEventListener("input", () => {
        st.grams = Number(weightSlider.value) || 0;
        if (weightVal) weightVal.textContent = `${st.grams} g`;
      });
    }
    if (soakSlider) {
      soakSlider.addEventListener("input", () => {
        st.soakMin = Number(soakSlider.value) || 0;
        if (soakVal) soakVal.textContent = `${st.soakMin} 分鐘`;
      });
    }

    function drawBeam(x0, y0, len, defl, collapsed, label, isWanglai) {
      // Clamp block
      ctx.fillStyle = "#334155";
      ctx.fillRect(x0 - 24, y0 - 22, 24, 44);
      ctx.fillStyle = "#94a3b8";
      ctx.fillRect(x0 - 20, y0 - 16, 6, 32);

      // Cantilever straw curve
      const tipX = x0 + len - (collapsed ? 35 : defl * 0.14);
      const tipY = y0 + defl;

      ctx.save();
      ctx.lineWidth = 15;
      ctx.lineCap = "round";
      const grad = ctx.createLinearGradient(x0, y0, tipX, tipY);
      if (isWanglai) {
        grad.addColorStop(0, "#15803d");
        grad.addColorStop(0.55, "#d4b483");
        grad.addColorStop(1, "#e9d4b0");
      } else {
        grad.addColorStop(0, collapsed ? "#dc2626" : "#d97706");
        grad.addColorStop(0.5, "#e5d5c3");
        grad.addColorStop(1, "#cbb8a0");
      }
      ctx.strokeStyle = grad;
      ctx.beginPath();
      ctx.moveTo(x0, y0);
      if (collapsed) {
        // Buckled kink in the middle
        ctx.lineTo(x0 + len * 0.42, y0 + 18);
        ctx.lineTo(tipX, tipY);
      } else {
        ctx.quadraticCurveTo(x0 + len * 0.55, y0 + defl * 0.25, tipX, tipY);
      }
      ctx.stroke();
      ctx.restore();

      // Hanging weight ring & block
      if (st.grams > 0) {
        const ringX = x0 + (collapsed ? len * 0.68 : len * 0.82);
        const ringY = y0 + (collapsed ? defl * 0.72 : defl * 0.74);
        ctx.strokeStyle = "#1d4ed8";
        ctx.lineWidth = 3;
        ctx.beginPath();
        ctx.moveTo(ringX, ringY + 6);
        ctx.lineTo(ringX, ringY + 34);
        ctx.stroke();

        const bw = 38 + (st.grams / 500) * 26;
        const bh = 26 + (st.grams / 500) * 16;
        ctx.fillStyle = "#1e293b";
        ctx.beginPath();
        ctx.roundRect(ringX - bw / 2, ringY + 34, bw, bh, 6);
        ctx.fill();
        ctx.fillStyle = "#f8fafc";
        ctx.font = "800 12px 'Plus Jakarta Sans', sans-serif";
        ctx.textAlign = "center";
        ctx.fillText(`${st.grams}g`, ringX, ringY + 34 + bh / 2 + 4);
      }

      // Label
      ctx.textAlign = "left";
      ctx.font = "700 13px 'Plus Jakarta Sans', 'Noto Sans TC', sans-serif";
      ctx.fillStyle = isWanglai ? "#0f3d2e" : "#b91c1c";
      ctx.fillText(label, x0, y0 - 30);
    }

    function frame() {
      requestAnimationFrame(frame);
      if (!isLabsVisible()) return;
      st.t += 0.04;

      // Traditional stiffness drops rapidly after 20-30 min soaking
      const tradIntegrity = Math.max(0.08, 1 - (st.soakMin / 45) * 0.88);
      const tradDefl = Math.min(108, (st.grams / 500) * (24 / tradIntegrity));
      const tradCollapsed = tradDefl > 58;

      // Wang Lai retains >92% stiffness even at 480 min (8 hours)
      const wlIntegrity = Math.max(0.88, 1 - (st.soakMin / 480) * 0.1);
      const wlDefl = Math.min(22, (st.grams / 500) * (14 / wlIntegrity));

      st.curDefL += (tradDefl - st.curDefL) * 0.14;
      st.curDefR += (wlDefl - st.curDefR) * 0.14;

      ctx.clearRect(0, 0, st.w, st.h);
      ctx.fillStyle = "#f8fbf9";
      ctx.fillRect(0, 0, st.w, st.h);

      // Subtle engineering grid
      ctx.strokeStyle = "rgba(15, 61, 46, 0.06)";
      ctx.lineWidth = 1;
      for (let gx = 0; gx < st.w; gx += 32) {
        ctx.beginPath(); ctx.moveTo(gx, 0); ctx.lineTo(gx, st.h); ctx.stroke();
      }
      for (let gy = 0; gy < st.h; gy += 32) {
        ctx.beginPath(); ctx.moveTo(0, gy); ctx.lineTo(st.w, gy); ctx.stroke();
      }

      const beamLen = Math.min(270, st.w * 0.34);
      drawBeam(52, 110, beamLen, st.curDefL, tradCollapsed, "傳統螺旋紙吸管（浸泡後纖維鬆脫）", false);
      drawBeam(st.w * 0.54, 110, beamLen, st.curDefR, false, "旺萊單張熱壓無膠吸管（高剛性挺立）", true);

      if (readout) {
        const tradStatus = tradCollapsed ? "❌ 已軟爛折斷" : `下垂 ${Math.round(st.curDefL)} mm`;
        readout.textContent = `浸泡 ${st.soakMin} 分鐘・吊重 ${st.grams}g ｜ 傳統吸管：${tradStatus} ｜ 旺萊吸管：✅ 僅微彎 ${st.curDefR.toFixed(1)} mm（結構完整）`;
      }
    }
    requestAnimationFrame(frame);
  }

  /* --------------------------------------------------------------------------
     ENGINE C: 180-Day Home Compost Cellular Biodegradation Ecosystem
     -------------------------------------------------------------------------- */
  function initCompostEngine() {
    const canvas = document.getElementById("lab-compost-canvas");
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    const daySlider = document.getElementById("compost-day-slider");
    const dayVal = document.getElementById("compost-day-val");
    const btnAuto = document.getElementById("btn-compost-auto");
    const statusEl = document.getElementById("compost-lab-status");

    const st = { w: 820, h: 340, day: 0, auto: false, microbes: [], t: 0 };

    for (let i = 0; i < 42; i++) {
      st.microbes.push({
        x: Math.random(),
        y: Math.random(),
        vx: (Math.random() - 0.5) * 0.0025,
        vy: (Math.random() - 0.5) * 0.0025,
        r: 2 + Math.random() * 2.5,
      });
    }

    bindCanvasResize(canvas, (w, h) => {
      st.w = w;
      st.h = h;
    });

    if (daySlider) {
      daySlider.addEventListener("input", () => {
        st.auto = false;
        if (btnAuto) btnAuto.textContent = "▶ 自動模擬 180 天";
        st.day = Number(daySlider.value) || 0;
        if (dayVal) dayVal.textContent = `第 ${st.day} 天`;
      });
    }
    if (btnAuto) {
      btnAuto.addEventListener("click", () => {
        st.auto = !st.auto;
        if (st.auto && st.day >= 180) st.day = 0;
        btnAuto.textContent = st.auto ? "⏸ 暫停縮時" : "▶ 自動模擬 180 天";
      });
    }

    function frame() {
      requestAnimationFrame(frame);
      if (!isLabsVisible()) return;
      st.t += 0.025;
      if (st.auto) {
        st.day = Math.min(180, st.day + 0.45);
        if (daySlider) daySlider.value = String(Math.round(st.day));
        if (dayVal) dayVal.textContent = `第 ${Math.round(st.day)} 天`;
        if (st.day >= 180) {
          st.auto = false;
          if (btnAuto) btnAuto.textContent = "↻ 重新模擬 180 天";
        }
      }

      const p = st.day / 180; // 0 -> 1
      ctx.clearRect(0, 0, st.w, st.h);

      // Sky + rich soil split
      const soilY = st.h * 0.38;
      const skyG = ctx.createLinearGradient(0, 0, 0, soilY);
      skyG.addColorStop(0, "#ecfdf5");
      skyG.addColorStop(1, "#d1fae5");
      ctx.fillStyle = skyG;
      ctx.fillRect(0, 0, st.w, soilY);

      const soilG = ctx.createLinearGradient(0, soilY, 0, st.h);
      soilG.addColorStop(0, "#5c3d28");
      soilG.addColorStop(1, "#2f1e13");
      ctx.fillStyle = soilG;
      ctx.fillRect(0, soilY, st.w, st.h - soilY);

      // Center divider
      ctx.strokeStyle = "rgba(255,255,255,0.22)";
      ctx.setLineDash([6, 6]);
      ctx.beginPath();
      ctx.moveTo(st.w / 2, 16);
      ctx.lineTo(st.w / 2, st.h - 16);
      ctx.stroke();
      ctx.setLineDash([]);

      // Left: Plastic straw (0% degradation even at Day 180!)
      const lx = st.w * 0.25;
      const strawY = soilY + 88;
      ctx.fillStyle = "#f43f5e";
      ctx.beginPath();
      ctx.roundRect(lx - 85, strawY - 9, 170, 18, 5);
      ctx.fill();
      ctx.fillStyle = "rgba(255,255,255,0.35)";
      ctx.fillRect(lx - 80, strawY - 5, 160, 4);

      // Right: Wang Lai 0% Glue Paper Straw decomposing into organic cells
      const rx = st.w * 0.75;
      const remain = Math.max(0, 1 - p * 1.08);
      if (remain > 0.02) {
        const segs = 14;
        const segW = 170 / segs;
        for (let i = 0; i < segs; i++) {
          const thresh = (i % 5) * 0.16;
          const alpha = Math.max(0, Math.min(1, (remain - thresh * 0.45) * 1.4));
          if (alpha <= 0.02) continue;
          ctx.fillStyle = `rgba(229, 207, 173, ${alpha.toFixed(2)})`;
          const jitter = p * 14 * Math.sin(i * 2.1);
          ctx.beginPath();
          ctx.roundRect(rx - 85 + i * segW, strawY - 9 + jitter * 0.35, segW - 1.5, 18 * Math.max(0.25, alpha), 3);
          ctx.fill();
        }
      }

      // Animated green microbes breaking down right-side cellulose
      st.microbes.forEach((m) => {
        m.x = (m.x + m.vx + 1) % 1;
        m.y = (m.y + m.vy + 1) % 1;
        const mx = st.w * 0.54 + m.x * (st.w * 0.42);
        const my = soilY + 24 + m.y * (st.h - soilY - 56);
        ctx.fillStyle = `rgba(134, 239, 172, ${(0.25 + p * 0.55).toFixed(2)})`;
        ctx.beginPath();
        ctx.arc(mx, my, m.r, 0, Math.PI * 2);
        ctx.fill();
      });

      // Sprouting seedling on right as compost completes (p > 0.45)
      if (p > 0.42) {
        const grow = Math.min(1, (p - 0.42) / 0.55);
        const stemH = 52 * grow;
        ctx.strokeStyle = "#16a34a";
        ctx.lineWidth = 4;
        ctx.beginPath();
        ctx.moveTo(rx, soilY + 4);
        ctx.quadraticCurveTo(rx - 6, soilY - stemH * 0.5, rx, soilY - stemH);
        ctx.stroke();

        // Leaves
        ctx.fillStyle = "#22c55e";
        ctx.beginPath();
        ctx.ellipse(rx - 14 * grow, soilY - stemH + 4, 15 * grow, 7 * grow, -0.45, 0, Math.PI * 2);
        ctx.ellipse(rx + 14 * grow, soilY - stemH + 4, 15 * grow, 7 * grow, 0.45, 0, Math.PI * 2);
        ctx.fill();
      }

      // Labels
      ctx.textAlign = "center";
      ctx.font = "800 13px 'Plus Jakarta Sans', 'Noto Sans TC', sans-serif";
      ctx.fillStyle = "#fecaca";
      ctx.fillText(`塑膠吸管：已分解 0%（殘留 450 年以上）`, lx, st.h - 16);
      ctx.fillStyle = "#bbf7d0";
      const pct = Math.min(100, Math.round(p * 100));
      ctx.fillText(`旺萊 0% 膠紙吸管：已分解 ${pct}%（OK compost HOME）`, rx, st.h - 16);

      if (statusEl) {
        statusEl.textContent =
          pct >= 95
            ? "✅ 第 180 天：旺萊 0% 膠紙吸管已 100% 轉化為有機堆肥養分，零微塑膠殘留！"
            : `目前進度：第 ${Math.round(st.day)} 天 ｜ 旺萊紙吸管生物分解率 ${pct}% ｜ 塑膠吸管分解率 0%`;
      }
    }
    requestAnimationFrame(frame);
  }

  initCokeEngine();
  initWeightEngine();
  initCompostEngine();
})();
