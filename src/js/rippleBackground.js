/**
 * Outer-Space Sparse Starfield Background Canvas
 * - Organically scattered sparse stars (zero rigid grid, zero multi-colored concentric circles).
 * - Gentle independent twinkling and subtle depth parallax on pointer move.
 * - Pointer move/click on empty space emits an invisible cosmic wave that softly illuminates
 *   and nudges nearby stars (with only an ultra-faint monochrome starlight halo on click).
 * - Auto-pauses when tab is hidden or reduced-motion is enabled.
 */
export function initRippleBackground() {
  const canvas = document.getElementById('ripple-canvas');
  if (!canvas) return { setReduced() {}, destroy() {} };

  const ctx = canvas.getContext('2d');
  if (!ctx) return { setReduced() {}, destroy() {} };

  let width = 0;
  let height = 0;
  let dpr = 1;
  let rafId = null;
  let reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  let lastSpawnMs = 0;
  let lastX = -999;
  let lastY = -999;

  // Subtle smoothed pointer parallax offset (-1 .. +1)
  let targetNormX = 0;
  let targetNormY = 0;
  let normX = 0;
  let normY = 0;

  let stars = [];

  const MAX_WAVES = 14;
  const waves = Array.from({ length: MAX_WAVES }, () => ({
    active: false,
    x: 0,
    y: 0,
    radius: 0,
    maxRadius: 200,
    strength: 0,
    speed: 170,
    showHalo: false,
  }));

  function buildStars() {
    const area = Math.max(1, width * height);
    const count = Math.max(115, Math.min(185, Math.round(area / 9200)));

    // Deterministic PRNG for organic, stable star placement
    let seed = 918273645;
    const rand = () => {
      seed = (seed * 1664525 + 1013904223) >>> 0;
      return seed / 4294967296;
    };

    stars = Array.from({ length: count }, () => {
      const tier = rand();
      const radius = tier < 0.72 ? 0.55 + rand() * 0.45 : tier < 0.94 ? 1.0 + rand() * 0.4 : 1.45 + rand() * 0.4;
      const colorPick = rand();
      const rgb =
        colorPick < 0.68
          ? '244, 243, 238' // crisp starlight white/ivory
          : colorPick < 0.92
            ? '220, 230, 255' // cool distant blue-white
            : '242, 226, 184'; // rare faint warm starlight

      return {
        nx: rand(),
        ny: rand(),
        radius,
        depth: 0.2 + rand() * 0.8,
        baseAlpha: 0.22 + rand() * 0.52,
        phase: rand() * Math.PI * 2,
        twinkleSpeed: 0.65 + rand() * 1.45,
        rgb,
        crossSparkle: tier > 0.96,
      };
    });
  }

  function spawnWave(x, y, { burst = false } = {}) {
    if (reducedMotion || document.hidden) return;
    let slot = null;
    for (let i = 0; i < MAX_WAVES; i++) {
      if (!waves[i].active) {
        slot = waves[i];
        break;
      }
    }
    if (!slot) slot = waves[0];

    slot.active = true;
    slot.x = x;
    slot.y = y;
    slot.radius = burst ? 8 : 4;
    slot.maxRadius = burst ? 260 : 165;
    slot.strength = burst ? 1.0 : 0.55;
    slot.speed = burst ? 235 : 165;
    slot.showHalo = burst;
  }

  function resize() {
    dpr = Math.min(1.75, window.devicePixelRatio || 1);
    width = window.innerWidth;
    height = window.innerHeight;
    canvas.width = Math.round(width * dpr);
    canvas.height = Math.round(height * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    buildStars();
  }

  function isOnEmptyBackground(target) {
    if (!(target instanceof Element)) return true;
    return !target.closest('button, a, input, textarea, select, .spread-backdrop, .tarot-card-inner');
  }

  function onPointerMove(e) {
    if (width > 0 && height > 0) {
      targetNormX = (e.clientX / width - 0.5) * 2;
      targetNormY = (e.clientY / height - 0.5) * 2;
    }

    if (reducedMotion || !isOnEmptyBackground(e.target)) return;
    const now = performance.now();
    const dist = Math.hypot(e.clientX - lastX, e.clientY - lastY);
    if (dist > 28 && now - lastSpawnMs > 60) {
      lastSpawnMs = now;
      lastX = e.clientX;
      lastY = e.clientY;
      spawnWave(e.clientX, e.clientY, { burst: false });
    }
  }

  function onPointerDown(e) {
    if (reducedMotion || !isOnEmptyBackground(e.target)) return;
    spawnWave(e.clientX, e.clientY, { burst: true });
  }

  let lastFrame = performance.now();
  function render(now) {
    const dt = Math.min(0.05, (now - lastFrame) / 1000);
    const timeSec = now * 0.001;
    lastFrame = now;

    ctx.clearRect(0, 0, width, height);

    if (!reducedMotion) {
      const ease = 1 - Math.exp(-5.5 * dt);
      normX += (targetNormX - normX) * ease;
      normY += (targetNormY - normY) * ease;
    }

    // Advance invisible cosmic waves
    for (let i = 0; i < MAX_WAVES; i++) {
      const w = waves[i];
      if (!w.active) continue;
      w.radius += w.speed * dt;
      if (w.radius >= w.maxRadius) {
        w.active = false;
      } else if (w.showHalo) {
        const life = 1 - w.radius / w.maxRadius;
        const haloAlpha = 0.12 * life * life;
        ctx.strokeStyle = `rgba(240, 242, 255, ${haloAlpha.toFixed(3)})`;
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.arc(w.x, w.y, w.radius, 0, Math.PI * 2);
        ctx.stroke();
      }
    }

    // Draw sparse scattered stars
    for (let i = 0; i < stars.length; i++) {
      const s = stars[i];
      let sx = s.nx * width - (reducedMotion ? 0 : normX * 6 * s.depth);
      let sy = s.ny * height - (reducedMotion ? 0 : normY * 6 * s.depth);

      const twinkle = reducedMotion ? 1 : 0.72 + 0.28 * Math.sin(timeSec * s.twinkleSpeed + s.phase);
      let alpha = s.baseAlpha * twinkle;
      let r = s.radius;

      if (!reducedMotion) {
        for (let j = 0; j < MAX_WAVES; j++) {
          const w = waves[j];
          if (!w.active) continue;
          const dx = sx - w.x;
          const dy = sy - w.y;
          const d = Math.hypot(dx, dy);
          const band = Math.abs(d - w.radius);
          if (band < 42 && d > 1) {
            const life = 1 - w.radius / w.maxRadius;
            const inf = (1 - band / 42) * w.strength * life;
            sx += (dx / d) * inf * 8;
            sy += (dy / d) * inf * 8;
            alpha = Math.min(0.98, alpha + inf * 0.55);
            r += inf * 0.65;
          }
        }
      }

      ctx.fillStyle = `rgba(${s.rgb}, ${alpha.toFixed(3)})`;
      ctx.beginPath();
      ctx.arc(sx, sy, r, 0, Math.PI * 2);
      ctx.fill();

      // Subtle 4-point glint on the rarest ~4% brightest stars
      if (s.crossSparkle && alpha > 0.52) {
        const arm = r * 2.8;
        ctx.strokeStyle = `rgba(${s.rgb}, ${(alpha * 0.42).toFixed(3)})`;
        ctx.lineWidth = 0.75;
        ctx.beginPath();
        ctx.moveTo(sx - arm, sy);
        ctx.lineTo(sx + arm, sy);
        ctx.moveTo(sx, sy - arm);
        ctx.lineTo(sx, sy + arm);
        ctx.stroke();
      }
    }

    if (!document.hidden && !reducedMotion) {
      rafId = window.requestAnimationFrame(render);
    } else {
      rafId = null;
    }
  }

  function startLoop() {
    if (!rafId && !reducedMotion && !document.hidden) {
      lastFrame = performance.now();
      rafId = window.requestAnimationFrame(render);
    }
  }

  function drawStaticOnce() {
    if (rafId) {
      window.cancelAnimationFrame(rafId);
      rafId = null;
    }
    render(performance.now());
  }

  function onVisibilityChange() {
    if (document.hidden && rafId) {
      window.cancelAnimationFrame(rafId);
      rafId = null;
    } else if (!document.hidden && !reducedMotion) {
      startLoop();
    }
  }

  resize();
  if (reducedMotion) drawStaticOnce();
  else startLoop();

  window.addEventListener('resize', resize, { passive: true });
  window.addEventListener('pointermove', onPointerMove, { passive: true });
  window.addEventListener('pointerdown', onPointerDown, { passive: true });
  document.addEventListener('visibilitychange', onVisibilityChange);

  return {
    setReduced(nextReduced) {
      reducedMotion = Boolean(nextReduced);
      if (reducedMotion) {
        for (const w of waves) w.active = false;
        drawStaticOnce();
      } else {
        startLoop();
      }
    },
    destroy() {
      if (rafId) window.cancelAnimationFrame(rafId);
      window.removeEventListener('resize', resize);
      window.removeEventListener('pointermove', onPointerMove);
      window.removeEventListener('pointerdown', onPointerDown);
      document.removeEventListener('visibilitychange', onVisibilityChange);
    },
  };
}
