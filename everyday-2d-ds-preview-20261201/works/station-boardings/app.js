(function () {
  "use strict";

  var TAU = Math.PI * 2;
  var TRANSITION = 0.36;
  var VIEW_W = 1160;
  var VIEW_H = 340;

  var MODES = {
    morning: {
      label: "早高峰",
      counts: { west: 20, east: 80 },
      busier: "东 80 人",
      westDots: 2
    },
    evening: {
      label: "晚高峰",
      counts: { west: 70, east: 30 },
      busier: "西 70 人",
      westDots: 7
    }
  };

  var CURVES = {
    west: [[202, 132], [330, 132], [440, 168], [568, 212]],
    east: [[958, 132], [830, 132], [720, 168], [592, 212]]
  };

  var PALETTE = {
    west: { glow: "67, 220, 210", core: "#eafffd", ring: "125, 244, 235" },
    east: { glow: "255, 148, 96", core: "#fff2e2", ring: "255, 196, 146" }
  };

  var busierEl = document.getElementById("busier");
  var westCountEl = document.getElementById("west-count");
  var eastCountEl = document.getElementById("east-count");
  var modeChipEl = document.getElementById("mode-chip");
  var morningBtn = document.getElementById("morning");
  var eveningBtn = document.getElementById("evening");
  var canvas = document.getElementById("particles");
  var ctx = canvas.getContext("2d");

  var westFlow = document.getElementById("west-flow");
  var eastFlow = document.getElementById("east-flow");
  var westGlow = document.getElementById("west-glow");
  var eastGlow = document.getElementById("east-glow");

  var widths = { west: 31, east: 64 };
  var dots = [];
  for (var i = 0; i < 10; i++) {
    dots.push({ index: i, side: "east", t: 0.5, alpha: 1 });
  }
  var currentMode = "morning";

  window.__2D_STATE__ = {
    phase: "morning",
    counts: { east: 80, west: 20 },
    busier: "东 80 人",
    transitionMs: 360
  };

  function widthFor(count) {
    return 18 + count * 0.58;
  }

  function layoutFor(mode) {
    var m = MODES[mode];
    var plan = [];
    var westN = m.westDots;
    var eastN = 10 - westN;
    var k;
    for (k = 0; k < westN; k++) {
      plan.push({ side: "west", t: westN === 1 ? 0.5 : 0.15 + (k / (westN - 1)) * 0.66 });
    }
    for (k = 0; k < eastN; k++) {
      plan.push({ side: "east", t: eastN === 1 ? 0.5 : 0.15 + (k / (eastN - 1)) * 0.66 });
    }
    return plan;
  }

  function pointOnCurve(side, t) {
    var c = CURVES[side];
    var u = 1 - t;
    var uu = u * u;
    var tt = t * t;
    return {
      x: uu * u * c[0][0] + 3 * uu * t * c[1][0] + 3 * u * tt * c[2][0] + tt * t * c[3][0],
      y: uu * u * c[0][1] + 3 * uu * t * c[1][1] + 3 * u * tt * c[2][1] + tt * t * c[3][1]
    };
  }

  function drawDot(p, side, alpha) {
    var pal = PALETTE[side];
    var glow = ctx.createRadialGradient(p.x, p.y, 0, p.x, p.y, 17);
    glow.addColorStop(0, "rgba(" + pal.glow + "," + (0.44 * alpha) + ")");
    glow.addColorStop(0.42, "rgba(" + pal.glow + "," + (0.15 * alpha) + ")");
    glow.addColorStop(1, "rgba(" + pal.glow + ",0)");
    ctx.fillStyle = glow;
    ctx.beginPath();
    ctx.arc(p.x, p.y, 17, 0, TAU);
    ctx.fill();

    ctx.fillStyle = "rgba(255, 255, 255," + (0.9 * alpha) + ")";
    ctx.beginPath();
    ctx.arc(p.x, p.y, 2.9, 0, TAU);
    ctx.fill();

    ctx.strokeStyle = "rgba(" + pal.ring + "," + (0.72 * alpha) + ")";
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.arc(p.x, p.y, 4.8, 0, TAU);
    ctx.stroke();
  }

  function draw() {
    if (!ctx) return;
    var rect = canvas.getBoundingClientRect();
    var w = Math.max(1, Math.round(rect.width));
    var h = Math.max(1, Math.round(rect.height));
    var dpr = Math.min(window.devicePixelRatio || 1, 2);
    var bw = Math.round(w * dpr);
    var bh = Math.round(h * dpr);
    if (canvas.width !== bw || canvas.height !== bh) {
      canvas.width = bw;
      canvas.height = bh;
    }
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.clearRect(0, 0, bw, bh);
    var scale = Math.min(w / VIEW_W, h / VIEW_H);
    var ox = (w - VIEW_W * scale) / 2;
    var oy = (h - VIEW_H * scale) / 2;
    ctx.setTransform(scale * dpr, 0, 0, scale * dpr, ox * dpr, oy * dpr);

    for (var i = 0; i < dots.length; i++) {
      var d = dots[i];
      if (d.alpha <= 0.002) continue;
      drawDot(pointOnCurve(d.side, d.t), d.side, d.alpha);
    }
  }

  function applyWidths() {
    westFlow.setAttribute("stroke-width", widths.west.toFixed(2));
    eastFlow.setAttribute("stroke-width", widths.east.toFixed(2));
    westGlow.setAttribute("stroke-width", (widths.west * 2.15).toFixed(2));
    eastGlow.setAttribute("stroke-width", (widths.east * 2.15).toFixed(2));
  }

  function updateChrome(mode) {
    var m = MODES[mode];
    busierEl.textContent = m.busier;
    westCountEl.textContent = String(m.counts.west);
    eastCountEl.textContent = String(m.counts.east);
    modeChipEl.textContent = m.label;
    var morningActive = mode === "morning";
    morningBtn.classList.toggle("is-active", morningActive);
    eveningBtn.classList.toggle("is-active", !morningActive);
    morningBtn.setAttribute("aria-pressed", String(morningActive));
    eveningBtn.setAttribute("aria-pressed", String(!morningActive));
    window.__2D_STATE__.phase = mode;
    window.__2D_STATE__.counts = { east: m.counts.east, west: m.counts.west };
    window.__2D_STATE__.busier = m.busier;
    window.__2D_STATE__.visibleDots = { west: m.westDots, east: 10 - m.westDots };
  }

  function setMode(mode, instant) {
    currentMode = mode;
    var m = MODES[mode];
    var plan = layoutFor(mode);
    var targetWest = widthFor(m.counts.west);
    var targetEast = widthFor(m.counts.east);

    if (window.gsap) {
      gsap.killTweensOf(widths);
      for (var j = 0; j < dots.length; j++) gsap.killTweensOf(dots[j]);
    }

    updateChrome(mode);

    if (instant) {
      widths.west = targetWest;
      widths.east = targetEast;
      applyWidths();
      for (var k = 0; k < dots.length; k++) {
        dots[k].side = plan[k].side;
        dots[k].t = plan[k].t;
        dots[k].alpha = 1;
      }
      draw();
      return;
    }

    if (window.gsap) {
      gsap.to(widths, {
        west: targetWest,
        east: targetEast,
        duration: TRANSITION,
        ease: "power2.inOut",
        onUpdate: applyWidths,
        onComplete: function () {
          widths.west = targetWest;
          widths.east = targetEast;
          applyWidths();
        }
      });
      for (var n = 0; n < dots.length; n++) {
        (function (dot, target) {
          dot.side = target.side;
          dot.t = 0.03;
          dot.alpha = 0;
          gsap.to(dot, {
            t: target.t,
            alpha: 1,
            duration: 0.3,
            delay: 0.008 * dot.index,
            ease: "power2.out",
            onUpdate: draw,
            onComplete: function () {
              dot.t = target.t;
              dot.alpha = 1;
              draw();
            }
          });
        })(dots[n], plan[n]);
      }
      draw();
    } else {
      widths.west = targetWest;
      widths.east = targetEast;
      applyWidths();
      for (var q = 0; q < dots.length; q++) {
        dots[q].side = plan[q].side;
        dots[q].t = plan[q].t;
        dots[q].alpha = 1;
      }
      draw();
    }
  }

  morningBtn.addEventListener("click", function () {
    setMode("morning", true);
  });
  eveningBtn.addEventListener("click", function () {
    setMode("evening", false);
  });

  applyWidths();
  setMode("morning", true);

  if ("ResizeObserver" in window) {
    new ResizeObserver(function () { draw(); }).observe(canvas);
  }
  window.addEventListener("resize", draw);
  requestAnimationFrame(function () {
    draw();
    requestAnimationFrame(draw);
  });
})();
