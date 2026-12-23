(() => {
  /* ==========================================================================
     Wang Lai Pro B2B Interactive Lab Engines (Zero Dependencies, 60fps)
       Engine 05: Live Laser Engraving Custom Straw Studio (#lab-laser-canvas)
       Engine 06: 1200W vs 5000W Factory Energy & Floor-Space ROI (#lab-roi-canvas)
       Engine 07: 45° Beveled Tip Interactive Cup-Seal Piercing Lab (#lab-pierce-canvas)
     ========================================================================== */

  function isLabsVisible() {
    const view = document.getElementById("view-labs");
    return !!(view && view.classList.contains("active-view"));
  }

  function bindCanvasResize(canvas, onResize, hDesktop = 340, hMobile = 290) {
    const run = () => {
      const rect = canvas.getBoundingClientRect();
      if (!rect.width) return;
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      const w = Math.max(300, Math.round(rect.width));
      const h = w < 540 ? hMobile : hDesktop;
      canvas.width = Math.round(w * dpr);
      canvas.height = Math.round(h * dpr);
      const ctx = canvas.getContext("2d");
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      onResize(w, h, ctx);
    };
    window.addEventListener("resize", run);
    if ("ResizeObserver" in window) {
      new ResizeObserver(() => run()).observe(canvas);
    }
    run();
    return run;
  }

  // Lightweight Web Audio SFX (unlocked on first user click)
  let _ac = null;
  function playSfx(type) {
    try {
      const AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return;
      if (!_ac) _ac = new AC();
      if (_ac.state === "suspended") _ac.resume();
      const now = _ac.currentTime;
      const osc = _ac.createOscillator();
      const gain = _ac.createGain();
      osc.connect(gain);
      gain.connect(_ac.destination);
      if (type === "pop") {
        osc.type = "triangle";
        osc.frequency.setValueAtTime(220, now);
        osc.frequency.exponentialRampToValueAtTime(760, now + 0.08);
        gain.gain.setValueAtTime(0.22, now);
        gain.gain.exponentialRampToValueAtTime(0.001, now + 0.14);
        osc.start(now);
        osc.stop(now + 0.15);
      } else if (type === "bend") {
        osc.type = "sawtooth";
        osc.frequency.setValueAtTime(160, now);
        osc.frequency.exponentialRampToValueAtTime(75, now + 0.18);
        gain.gain.setValueAtTime(0.14, now);
        gain.gain.exponentialRampToValueAtTime(0.001, now + 0.2);
        osc.start(now);
        osc.stop(now + 0.22);
      } else if (type === "laser") {
        osc.type = "sine";
        osc.frequency.setValueAtTime(980, now);
        osc.frequency.linearRampToValueAtTime(1420, now + 0.12);
        gain.gain.setValueAtTime(0.07, now);
        gain.gain.exponentialRampToValueAtTime(0.001, now + 0.15);
        osc.start(now);
        osc.stop(now + 0.16);
      }
    } catch (_) {}
  }

  /* --------------------------------------------------------------------------
     ENGINE 05: Live Laser Engraving Custom Straw Studio
     -------------------------------------------------------------------------- */
  function initLaserEngine() {
    const canvas = document.getElementById("lab-laser-canvas");
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    const brandInput = document.getElementById("laser-brand-input");
    const sizeSelect = document.getElementById("laser-size-select");
    const colorSelect = document.getElementById("laser-color-select");
    const tipSelect = document.getElementById("laser-tip-select");
    const btnScan = document.getElementById("btn-laser-scan");
    const btnApply = document.getElementById("btn-laser-rfq");
    const statusEl = document.getElementById("laser-lab-status");

    const st = {
      w: 820,
      h: 320,
      brand: "WANG LAI TEA",
      size: "13",
      color: "kraft",
      tip: "beveled",
      scanP: 1, // 0 -> 1 laser engraving progress
      scanning: false,
      sparks: [],
    };

    bindCanvasResize(canvas, (w, h) => {
      st.w = w;
      st.h = h;
    }, 320, 270);

    function triggerScan() {
      st.scanP = 0;
      st.scanning = true;
      st.sparks.length = 0;
      playSfx("laser");
    }

    if (brandInput) {
      brandInput.addEventListener("input", () => {
        st.brand = (brandInput.value || "WANG LAI").trim().slice(0, 22);
        triggerScan();
      });
    }
    if (sizeSelect) {
      sizeSelect.addEventListener("change", () => {
        st.size = sizeSelect.value;
        triggerScan();
      });
    }
    if (colorSelect) {
      colorSelect.addEventListener("change", () => {
        st.color = colorSelect.value;
        triggerScan();
      });
    }
    if (tipSelect) {
      tipSelect.addEventListener("change", () => {
        st.tip = tipSelect.value;
        triggerScan();
      });
    }
    if (btnScan) btnScan.addEventListener("click", triggerScan);

    if (btnApply) {
      btnApply.addEventListener("click", () => {
        const prodId = st.size === "13" ? "WL-PS-12" : "WL-PS-08";
        const colorTxt = st.color === "kraft" ? "原色牛皮紙" : "純白食品紙";
        const tipTxt = st.tip === "beveled" ? "45°強化斜口" : "平口";
        const note = `[雷射客製預覽: "${st.brand}" | Ø${st.size}mm | ${colorTxt} | ${tipTxt}]`;
        // Bridge to main app's quick-sample or RFQ route
        const rfqMsg = document.getElementById("rfq-message");
        if (rfqMsg && !rfqMsg.value.includes(note)) {
          rfqMsg.value = (rfqMsg.value ? rfqMsg.value + "\n" : "") + note;
        }
        const fakeBtn = document.querySelector(`[data-quick-sample]`);
        if (fakeBtn) {
          const orig = fakeBtn.getAttribute("data-quick-sample");
          fakeBtn.setAttribute("data-quick-sample", prodId);
          fakeBtn.click();
          fakeBtn.setAttribute("data-quick-sample", orig);
        } else {
          window.location.href = "/rfq";
        }
      });
    }

    function frame() {
      requestAnimationFrame(frame);
      if (!isLabsVisible()) return;

      if (st.scanning) {
        st.scanP = Math.min(1, st.scanP + 0.022);
        if (st.scanP >= 1) st.scanning = false;
      }

      ctx.clearRect(0, 0, st.w, st.h);
      // Dark precision optical workbench background
      const bg = ctx.createLinearGradient(0, 0, 0, st.h);
      bg.addColorStop(0, "#0b1713");
      bg.addColorStop(1, "#132a21");
      ctx.fillStyle = bg;
      ctx.fillRect(0, 0, st.w, st.h);

      // Subtle laser grid
      ctx.strokeStyle = "rgba(134, 239, 172, 0.08)";
      ctx.lineWidth = 1;
      for (let gx = 0; gx < st.w; gx += 36) {
        ctx.beginPath(); ctx.moveTo(gx, 0); ctx.lineTo(gx, st.h); ctx.stroke();
      }
      for (let gy = 0; gy < st.h; gy += 36) {
        ctx.beginPath(); ctx.moveTo(0, gy); ctx.lineTo(st.w, gy); ctx.stroke();
      }

      const cx = st.w * 0.5;
      const cy = st.h * 0.58;
      const strawLen = Math.min(540, st.w * 0.78);
      const strawH = st.size === "13" ? 64 : 42;
      const x0 = cx - strawLen / 2;
      const x1 = cx + strawLen / 2;
      const y0 = cy - strawH / 2;

      // Soft shadow under straw
      ctx.fillStyle = "rgba(0, 0, 0, 0.38)";
      ctx.beginPath();
      ctx.ellipse(cx, cy + strawH / 2 + 18, strawLen * 0.47, 11, 0, 0, Math.PI * 2);
      ctx.fill();

      // Draw cylindrical 3D-shaded straw body
      const sg = ctx.createLinearGradient(0, y0, 0, y0 + strawH);
      if (st.color === "kraft") {
        sg.addColorStop(0, "#b68f5c");
        sg.addColorStop(0.28, "#e8cfa6");
        sg.addColorStop(0.55, "#d7b685");
        sg.addColorStop(1, "#8c673a");
      } else {
        sg.addColorStop(0, "#cbd5e1");
        sg.addColorStop(0.28, "#ffffff");
        sg.addColorStop(0.6, "#f1f5f9");
        sg.addColorStop(1, "#94a3b8");
      }

      ctx.save();
      ctx.fillStyle = sg;
      ctx.beginPath();
      ctx.moveTo(x0, y0);
      if (st.tip === "beveled") {
        ctx.lineTo(x1 - strawH * 0.55, y0);
        ctx.lineTo(x1, y0 + strawH);
      } else {
        ctx.lineTo(x1, y0);
        ctx.lineTo(x1, y0 + strawH);
      }
      ctx.lineTo(x0, y0 + strawH);
      ctx.closePath();
      ctx.fill();

      // Inner bore ellipse on left opening
      ctx.fillStyle = st.color === "kraft" ? "#6c4e2a" : "#64748b";
      ctx.beginPath();
      ctx.ellipse(x0, cy, 8, strawH / 2, 0, 0, Math.PI * 2);
      ctx.fill();

      // Engraved brand text clipped by scan progress
      const textStartX = x0 + strawLen * 0.14;
      const textEndX = x1 - strawLen * 0.2;
      const revealX = textStartX + (textEndX - textStartX) * st.scanP;

      ctx.save();
      ctx.beginPath();
      ctx.rect(textStartX - 10, y0, revealX - textStartX + 10, strawH);
      ctx.clip();
      ctx.font = `800 ${st.size === "13" ? 26 : 19}px 'Plus Jakarta Sans', 'Noto Sans TC', sans-serif`;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillStyle = st.color === "kraft" ? "rgba(74, 41, 14, 0.88)" : "rgba(105, 68, 34, 0.84)";
      ctx.fillText(st.brand || "WANG LAI", cx - 12, cy + 1);
      ctx.restore();
      ctx.restore();

      // Laser emitter nozzle at top
      const headX = st.scanning ? revealX : cx;
      ctx.fillStyle = "#334155";
      ctx.beginPath();
      ctx.roundRect(headX - 24, 14, 48, 34, 6);
      ctx.fill();
      ctx.fillStyle = "#94a3b8";
      ctx.fillRect(headX - 8, 48, 16, 10);

      // Active laser beam + sparks while scanning
      if (st.scanning) {
        ctx.save();
        ctx.strokeStyle = "rgba(250, 204, 21, 0.92)";
        ctx.lineWidth = 3;
        ctx.shadowColor = "#f59e0b";
        ctx.shadowBlur = 14;
        ctx.beginPath();
        ctx.moveTo(headX, 58);
        ctx.lineTo(revealX, cy);
        ctx.stroke();

        // Glow spot
        ctx.fillStyle = "#fef08a";
        ctx.beginPath();
        ctx.arc(revealX, cy, 6, 0, Math.PI * 2);
        ctx.fill();
        ctx.restore();

        for (let i = 0; i < 3; i++) {
          st.sparks.push({
            x: revealX,
            y: cy,
            vx: (Math.random() - 0.5) * 4.5,
            vy: -1.5 - Math.random() * 3.5,
            life: 1,
          });
        }
      }

      // Update sparks
      for (let i = st.sparks.length - 1; i >= 0; i--) {
        const sp = st.sparks[i];
        sp.x += sp.vx;
        sp.y += sp.vy;
        sp.vy += 0.18;
        sp.life -= 0.05;
        if (sp.life <= 0) {
          st.sparks.splice(i, 1);
          continue;
        }
        ctx.fillStyle = `rgba(253, 224, 71, ${sp.life.toFixed(2)})`;
        ctx.beginPath();
        ctx.arc(sp.x, sp.y, 2.2, 0, Math.PI * 2);
        ctx.fill();
      }

      // Spec HUD
      ctx.textAlign = "left";
      ctx.font = "700 12px 'Plus Jakarta Sans', 'Noto Sans TC', sans-serif";
      ctx.fillStyle = "#86efac";
      ctx.fillText(`0% 油墨・純物理雷射微雕 ｜ Ø ${st.size}mm × 210mm`, 20, st.h - 16);

      if (statusEl) {
        const colorName = st.color === "kraft" ? "原色牛皮紙" : "純白食品紙";
        const tipName = st.tip === "beveled" ? "45° 強化斜口" : "平口";
        statusEl.textContent = `目前預覽：「${st.brand}」｜ Ø ${st.size}mm ${colorName}（${tipName}）｜ 0% 油墨、0% 膠水、安全符合 FDA 標準`;
      }
    }
    requestAnimationFrame(frame);
  }

  /* --------------------------------------------------------------------------
     ENGINE 06: 1200W vs 5000W Factory Energy & Floor-Space ROI Engine
     -------------------------------------------------------------------------- */
  function initRoiEngine() {
    const canvas = document.getElementById("lab-roi-canvas");
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    const machinesSlider = document.getElementById("roi-machines-slider");
    const hoursSlider = document.getElementById("roi-hours-slider");
    const rateSlider = document.getElementById("roi-rate-slider");
    const machinesVal = document.getElementById("roi-machines-val");
    const hoursVal = document.getElementById("roi-hours-val");
    const rateVal = document.getElementById("roi-rate-val");
    const readout = document.getElementById("roi-lab-readout");
    const btnRfq = document.getElementById("btn-roi-rfq");

    const st = { w: 820, h: 340, machines: 2, hours: 16, rate: 4.5, t: 0 };

    bindCanvasResize(canvas, (w, h) => {
      st.w = w;
      st.h = h;
    });

    const syncInputs = () => {
      st.machines = Number(machinesSlider?.value || 2);
      st.hours = Number(hoursSlider?.value || 16);
      st.rate = Number(rateSlider?.value || 4.5);
      if (machinesVal) machinesVal.textContent = `${st.machines} 台`;
      if (hoursVal) hoursVal.textContent = `${st.hours} 小時/日`;
      if (rateVal) rateVal.textContent = `NT$ ${st.rate.toFixed(1)}/度`;
    };
    [machinesSlider, hoursSlider, rateSlider].forEach((el) => el?.addEventListener("input", syncInputs));
    syncInputs();

    if (btnRfq) {
      btnRfq.addEventListener("click", () => {
        const savedKwh = Math.round(st.machines * (5.0 - 1.2) * st.hours * 300);
        const savedNtd = Math.round(savedKwh * st.rate);
        const rfqMsg = document.getElementById("rfq-message");
        const note = `[1200W 成型機 ROI 試算: ${st.machines} 台 × ${st.hours}h/日，預估年省電費 NT$ ${savedNtd.toLocaleString()} (${savedKwh.toLocaleString()} 度)]`;
        if (rfqMsg && !rfqMsg.value.includes(note)) {
          rfqMsg.value = (rfqMsg.value ? rfqMsg.value + "\n" : "") + note;
        }
        const fakeBtn = document.querySelector(`[data-quick-sample]`);
        if (fakeBtn) {
          const orig = fakeBtn.getAttribute("data-quick-sample");
          fakeBtn.setAttribute("data-quick-sample", "WL-MC-1200");
          fakeBtn.click();
          fakeBtn.setAttribute("data-quick-sample", orig);
        } else {
          window.location.href = "/rfq";
        }
      });
    }

    function drawGauge(cx, cy, r, pct, kw, label, color) {
      // Background arc
      ctx.lineWidth = 14;
      ctx.lineCap = "round";
      ctx.strokeStyle = "#e2e8f0";
      ctx.beginPath();
      ctx.arc(cx, cy, r, Math.PI * 0.8, Math.PI * 2.2);
      ctx.stroke();

      // Active arc
      const endAng = Math.PI * 0.8 + Math.PI * 1.4 * pct;
      ctx.strokeStyle = color;
      ctx.beginPath();
      ctx.arc(cx, cy, r, Math.PI * 0.8, endAng);
      ctx.stroke();

      // Animated needle jitter
      const needleAng = endAng + Math.sin(st.t * 5) * 0.02;
      ctx.strokeStyle = "#0f172a";
      ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.moveTo(cx, cy);
      ctx.lineTo(cx + Math.cos(needleAng) * (r - 12), cy + Math.sin(needleAng) * (r - 12));
      ctx.stroke();

      ctx.textAlign = "center";
      ctx.fillStyle = "#0f172a";
      ctx.font = "800 18px 'Plus Jakarta Sans', sans-serif";
      ctx.fillText(`${kw.toFixed(1)} kW`, cx, cy + 28);
      ctx.fillStyle = color;
      ctx.font = "700 12px 'Plus Jakarta Sans', 'Noto Sans TC', sans-serif";
      ctx.fillText(label, cx, cy + 48);
    }

    function frame() {
      requestAnimationFrame(frame);
      if (!isLabsVisible()) return;
      st.t += 0.03;

      const oldKw = st.machines * 5.0;
      const newKw = st.machines * 1.2;
      const annualDays = 300;
      const savedKwh = Math.round((oldKw - newKw) * st.hours * annualDays);
      const savedNtd = Math.round(savedKwh * st.rate);
      const savedCo2 = Math.round(savedKwh * 0.495);

      ctx.clearRect(0, 0, st.w, st.h);
      ctx.fillStyle = "#f8fbf9";
      ctx.fillRect(0, 0, st.w, st.h);

      const lx = st.w * 0.26;
      const rx = st.w * 0.74;

      // Top gauges
      drawGauge(lx, 96, 56, 0.92, oldKw, "傳統 5000W 捲管機＋烘乾爐", "#dc2626");
      drawGauge(rx, 96, 56, 0.24, newKw, "旺萊 1200W 一體成型機（省 75%）", "#15803d");

      // Center savings badge
      ctx.fillStyle = "#0f3d2e";
      ctx.beginPath();
      ctx.roundRect(st.w * 0.5 - 64, 58, 128, 52, 14);
      ctx.fill();
      ctx.textAlign = "center";
      ctx.fillStyle = "#fef08a";
      ctx.font = "800 17px 'Plus Jakarta Sans', sans-serif";
      ctx.fillText("-75% 耗電", st.w * 0.5, 81);
      ctx.fillStyle = "#ffffff";
      ctx.font = "700 11px 'Plus Jakarta Sans', 'Noto Sans TC', sans-serif";
      ctx.fillText("-70% 廠房面積", st.w * 0.5, 100);

      // Bottom 2D factory floorplan comparison
      const fpY = 178;
      const fpH = st.h - fpY - 24;
      const boxW = st.w * 0.4;

      // Left floorplan (700 x 500 cm)
      ctx.fillStyle = "#fef2f2";
      ctx.strokeStyle = "#fca5a5";
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.roundRect(lx - boxW / 2, fpY, boxW, fpH, 12);
      ctx.fill();
      ctx.stroke();

      ctx.fillStyle = "rgba(220, 38, 38, 0.2)";
      ctx.fillRect(lx - boxW * 0.42, fpY + 26, boxW * 0.84, fpH - 46);
      ctx.fillStyle = "#991b1b";
      ctx.font = "700 12px 'Plus Jakarta Sans', 'Noto Sans TC', sans-serif";
      ctx.fillText("傳統產線佔地：700 × 500 cm（含膠槽與烘乾隧道）", lx, fpY + fpH / 2 + 6);

      // Right floorplan (700 x 150 cm)
      ctx.fillStyle = "#ecfdf5";
      ctx.strokeStyle = "#86efac";
      ctx.beginPath();
      ctx.roundRect(rx - boxW / 2, fpY, boxW, fpH, 12);
      ctx.fill();
      ctx.stroke();

      const slimH = Math.max(24, (fpH - 46) * 0.32);
      ctx.fillStyle = "rgba(21, 128, 61, 0.35)";
      ctx.fillRect(rx - boxW * 0.42, fpY + 28, boxW * 0.84, slimH);
      ctx.fillStyle = "#0f3d2e";
      ctx.fillText("旺萊機台：700 × 150 cm（多出 70% 倉儲空間）", rx, fpY + 28 + slimH + 22);

      if (readout) {
        readout.textContent = `以 ${st.machines} 台・每日 ${st.hours}h・年運轉 300 天估算：每年省電 ${savedKwh.toLocaleString()} 度 ｜ 年省電費 NT$ ${savedNtd.toLocaleString()} ｜ 年減碳 ${savedCo2.toLocaleString()} kg CO₂e`;
      }
    }
    requestAnimationFrame(frame);
  }

  /* --------------------------------------------------------------------------
     ENGINE 07: 45° Beveled Tip Interactive Cup-Seal Piercing Lab
     -------------------------------------------------------------------------- */
  function initPierceEngine() {
    const canvas = document.getElementById("lab-pierce-canvas");
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    const btnModeTrad = document.getElementById("btn-pierce-trad");
    const btnModeWl = document.getElementById("btn-pierce-wl");
    const btnAuto = document.getElementById("btn-pierce-go");
    const statusEl = document.getElementById("pierce-lab-status");

    const st = {
      w: 820,
      h: 340,
      mode: "wanglai", // "wanglai" | "traditional"
      push: 0, // 0..1
      targetPush: 0,
      dragging: false,
      dragStartY: 0,
      pierced: false,
      buckled: false,
      splashes: [],
      t: 0,
    };

    bindCanvasResize(canvas, (w, h) => {
      st.w = w;
      st.h = h;
    });

    function resetState() {
      st.push = 0;
      st.targetPush = 0;
      st.pierced = false;
      st.buckled = false;
      st.splashes.length = 0;
    }

    function setMode(m) {
      st.mode = m;
      btnModeTrad?.classList.toggle("active", m === "traditional");
      btnModeWl?.classList.toggle("active", m === "wanglai");
      resetState();
    }

    btnModeTrad?.addEventListener("click", () => setMode("traditional"));
    btnModeWl?.addEventListener("click", () => setMode("wanglai"));
    btnAuto?.addEventListener("click", () => {
      resetState();
      st.targetPush = 1;
    });

    // Direct mouse / touch drag downward on canvas
    canvas.style.cursor = "grab";
    canvas.addEventListener("pointerdown", (e) => {
      st.dragging = true;
      st.dragStartY = e.clientY;
      canvas.style.cursor = "grabbing";
      canvas.setPointerCapture?.(e.pointerId);
    });
    canvas.addEventListener("pointermove", (e) => {
      if (!st.dragging) return;
      const dy = Math.max(0, e.clientY - st.dragStartY);
      st.targetPush = Math.min(1, dy / 130);
    });
    const endDrag = () => {
      st.dragging = false;
      canvas.style.cursor = "grab";
      if (!st.pierced && !st.buckled) st.targetPush = 0;
    };
    canvas.addEventListener("pointerup", endDrag);
    canvas.addEventListener("pointercancel", endDrag);

    function frame() {
      requestAnimationFrame(frame);
      if (!isLabsVisible()) return;
      st.t += 0.04;
      st.push += (st.targetPush - st.push) * 0.14;

      // Trigger outcome threshold
      if (st.mode === "wanglai" && st.push > 0.62 && !st.pierced) {
        st.pierced = true;
        playSfx("pop");
        for (let i = 0; i < 16; i++) {
          st.splashes.push({
            x: st.w * 0.5 + (Math.random() - 0.5) * 20,
            y: st.h * 0.52,
            vx: (Math.random() - 0.5) * 6,
            vy: -3 - Math.random() * 5,
            r: 2.5 + Math.random() * 3,
            life: 1,
          });
        }
      } else if (st.mode === "traditional" && st.push > 0.52 && !st.buckled) {
        st.buckled = true;
        playSfx("bend");
      }

      ctx.clearRect(0, 0, st.w, st.h);
      ctx.fillStyle = "#f8fbf9";
      ctx.fillRect(0, 0, st.w, st.h);

      const cx = st.w * 0.5;
      const cupTop = st.h * 0.52;
      const cupW = 156;
      const cupH = st.h - cupTop - 22;

      // Milk tea cup body
      const teaG = ctx.createLinearGradient(cx, cupTop, cx, cupTop + cupH);
      teaG.addColorStop(0, "#e2b887");
      teaG.addColorStop(1, "#b07c49");
      ctx.fillStyle = teaG;
      ctx.beginPath();
      ctx.moveTo(cx - cupW / 2 + 4, cupTop + 6);
      ctx.lineTo(cx + cupW / 2 - 4, cupTop + 6);
      ctx.lineTo(cx + cupW / 2 - 18, cupTop + cupH);
      ctx.lineTo(cx - cupW / 2 + 18, cupTop + cupH);
      ctx.closePath();
      ctx.fill();

      // Boba pearls at bottom
      ctx.fillStyle = "#2b160c";
      for (let i = 0; i < 11; i++) {
        const px = cx - 44 + (i % 6) * 17 + (i >= 6 ? 8 : 0);
        const py = cupTop + cupH - 14 - (i >= 6 ? 14 : 0);
        ctx.beginPath();
        ctx.arc(px, py, 7, 0, Math.PI * 2);
        ctx.fill();
      }

      // Sealing film (deflects downward until pierced!)
      const filmDip = st.pierced ? 0 : Math.min(18, st.push * 26);
      ctx.strokeStyle = st.pierced ? "#15803d" : "#0f3d2e";
      ctx.lineWidth = 4;
      ctx.beginPath();
      if (st.pierced) {
        ctx.moveTo(cx - cupW / 2 - 4, cupTop);
        ctx.lineTo(cx - 14, cupTop);
        ctx.lineTo(cx - 8, cupTop + 14);
        ctx.moveTo(cx + cupW / 2 + 4, cupTop);
        ctx.lineTo(cx + 14, cupTop);
        ctx.lineTo(cx + 8, cupTop + 14);
      } else {
        ctx.moveTo(cx - cupW / 2 - 4, cupTop);
        ctx.quadraticCurveTo(cx, cupTop + filmDip * 2, cx + cupW / 2 + 4, cupTop);
      }
      ctx.stroke();

      // Draw straw descending
      const strawW = 20;
      const strawLen = 150;
      const tipY = st.pierced
        ? cupTop + 88
        : st.buckled
        ? cupTop + 10
        : cupTop - 68 + st.push * 84;

      ctx.save();
      if (st.buckled) {
        // Bent/crushed traditional paper straw
        ctx.strokeStyle = "#d97706";
        ctx.lineWidth = strawW;
        ctx.lineCap = "round";
        ctx.beginPath();
        ctx.moveTo(cx, tipY - strawLen + 26);
        ctx.lineTo(cx + 28, tipY - strawLen * 0.45);
        ctx.lineTo(cx, tipY);
        ctx.stroke();
      } else {
        const sg = ctx.createLinearGradient(cx - strawW / 2, 0, cx + strawW / 2, 0);
        if (st.mode === "wanglai") {
          sg.addColorStop(0, "#b8935c");
          sg.addColorStop(0.45, "#f3e3c6");
          sg.addColorStop(1, "#9c7542");
        } else {
          sg.addColorStop(0, "#d6cbbd");
          sg.addColorStop(0.5, "#f5f0e8");
          sg.addColorStop(1, "#c2b39f");
        }
        ctx.fillStyle = sg;
        ctx.beginPath();
        ctx.moveTo(cx - strawW / 2, tipY - strawLen);
        ctx.lineTo(cx + strawW / 2, tipY - strawLen);
        ctx.lineTo(cx + strawW / 2, tipY - (st.mode === "wanglai" ? 18 : 0));
        ctx.lineTo(cx - strawW / 2, tipY);
        ctx.closePath();
        ctx.fill();
      }
      ctx.restore();

      // Splash particles when pierced
      for (let i = st.splashes.length - 1; i >= 0; i--) {
        const sp = st.splashes[i];
        sp.x += sp.vx;
        sp.y += sp.vy;
        sp.vy += 0.25;
        sp.life -= 0.03;
        if (sp.life <= 0) {
          st.splashes.splice(i, 1);
          continue;
        }
        ctx.fillStyle = `rgba(21, 128, 61, ${sp.life.toFixed(2)})`;
        ctx.beginPath();
        ctx.arc(sp.x, sp.y, sp.r, 0, Math.PI * 2);
        ctx.fill();
      }

      // Live force gauge on left
      const forceN = Math.round(st.push * 18);
      ctx.fillStyle = "#ffffff";
      ctx.strokeStyle = "#cbd5e1";
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.roundRect(22, 24, 152, 74, 12);
      ctx.fill();
      ctx.stroke();
      ctx.textAlign = "left";
      ctx.fillStyle = "#475569";
      ctx.font = "700 11px 'Plus Jakarta Sans', 'Noto Sans TC', sans-serif";
      ctx.fillText("即時下壓戳膜應力", 34, 45);
      ctx.fillStyle = st.buckled ? "#dc2626" : "#0f3d2e";
      ctx.font = "800 22px 'Plus Jakarta Sans', sans-serif";
      ctx.fillText(`${forceN} N`, 34, 76);

      // Drag hint
      if (!st.pierced && !st.buckled) {
        ctx.textAlign = "center";
        ctx.fillStyle = "#475569";
        ctx.font = "700 12px 'Plus Jakarta Sans', 'Noto Sans TC', sans-serif";
        ctx.fillText("👇 按住畫面往下拖曳，或點上方「一鍵實測戳膜」", cx, 26);
      }

      if (statusEl) {
        if (st.pierced) {
          statusEl.textContent = "✅ 啵！旺萊 13mm 45° 強化斜口乾脆刺破封膜，管壁 100% 完好不變形！";
        } else if (st.buckled) {
          statusEl.textContent = "❌ 傳統螺旋紙吸管耐壓不足，戳到 9N 即發生彎折塌陷，無法刺破封膜！";
        } else {
          statusEl.textContent = st.mode === "wanglai"
            ? "目前測試：旺萊 13mm 45° 強化斜口紙吸管 — 請往下拖曳或點擊實測"
            : "目前測試：傳統螺旋紙吸管 — 請往下拖曳或點擊實測";
        }
      }
    }
    requestAnimationFrame(frame);
  }

  initLaserEngine();
  initRoiEngine();
  initPierceEngine();
})();
