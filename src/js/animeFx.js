import gsap from 'gsap';

/**
 * Option B Luxury Summon VFX & Procedural Web Audio Engine
 * - Audio enabled by default; unlocks automatically on the first user interaction (zero sound button).
 * - Zero ambient drone; every sound is event-driven and crisp.
 * - Option B Explosion: luminous radial shockwave bloom, spinning SVG magic circle,
 *   tapered speedlines, subtle 3px micro-impulse, manga SFX, and 64 Stand-colored particles
 *   (NO harsh negative inversion strobe).
 */
export function createAnimeFx() {
  const overlay = document.getElementById('anime-fx-overlay');
  const speedSvg = document.getElementById('fx-speedlines-svg');
  const summonCircle = document.getElementById('fx-summon-circle');
  const impactEl = document.getElementById('fx-impact-flash');
  const sfxEl = document.getElementById('fx-sfx-burst');
  const burstCanvas = document.getElementById('rsvp-burst-canvas');

  let reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  let audioCtx = null;
  let noiseBuffer = null;

  function ensureAudio() {
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    if (!AudioCtx) return null;
    try {
      if (!audioCtx) audioCtx = new AudioCtx();
      if (audioCtx.state === 'suspended') audioCtx.resume().catch(() => {});
      if (!noiseBuffer && audioCtx) {
        const len = Math.floor(audioCtx.sampleRate * 0.45);
        noiseBuffer = audioCtx.createBuffer(1, len, audioCtx.sampleRate);
        const ch = noiseBuffer.getChannelData(0);
        for (let i = 0; i < len; i++) ch[i] = Math.random() * 2 - 1;
      }
      return audioCtx;
    } catch {
      return null;
    }
  }

  // Unlock audio automatically on very first pointer or keyboard gesture
  const unlockOnce = () => {
    ensureAudio();
    window.removeEventListener('pointerdown', unlockOnce);
    window.removeEventListener('keydown', unlockOnce);
  };
  window.addEventListener('pointerdown', unlockOnce, { passive: true });
  window.addEventListener('keydown', unlockOnce, { passive: true });

  // Populate 110 crisp radial speedlines once
  if (speedSvg) {
    const ns = 'http://www.w3.org/2000/svg';
    const cx = 600;
    const cy = 400;
    const count = 110;
    let seed = 42817;
    const rand = () => {
      seed = (seed * 1664525 + 1013904223) >>> 0;
      return seed / 4294967296;
    };

    speedSvg.innerHTML = '';
    for (let i = 0; i < count; i++) {
      const ang = (i / count) * Math.PI * 2 + (rand() - 0.5) * 0.028;
      const innerR = 210 + rand() * 195;
      const outerR = 980;
      const half = 0.0045 + rand() * 0.011;
      const poly = document.createElementNS(ns, 'polygon');
      poly.setAttribute('class', 'fx-speed-wedge');
      poly.setAttribute(
        'points',
        `${(cx + Math.cos(ang) * innerR).toFixed(1)},${(cy + Math.sin(ang) * innerR).toFixed(1)} ` +
          `${(cx + Math.cos(ang - half) * outerR).toFixed(1)},${(cy + Math.sin(ang - half) * outerR).toFixed(1)} ` +
          `${(cx + Math.cos(ang + half) * outerR).toFixed(1)},${(cy + Math.sin(ang + half) * outerR).toFixed(1)}`
      );
      speedSvg.appendChild(poly);
    }
  }

  // ---------------------------------------------------------
  // 5 Layered Procedural Web Audio Sounds
  // ---------------------------------------------------------
  function playCarouselTick() {
    const ctx = ensureAudio();
    if (!ctx) return;
    const now = ctx.currentTime;
    const osc = ctx.createOscillator();
    const g = ctx.createGain();
    osc.type = 'triangle';
    osc.frequency.setValueAtTime(820, now);
    osc.frequency.exponentialRampToValueAtTime(300, now + 0.042);
    g.gain.setValueAtTime(0.001, now);
    g.gain.exponentialRampToValueAtTime(0.11, now + 0.006);
    g.gain.exponentialRampToValueAtTime(0.0001, now + 0.048);
    osc.connect(g).connect(ctx.destination);
    osc.start(now);
    osc.stop(now + 0.055);
  }

  function playRarityPing() {
    const ctx = ensureAudio();
    if (!ctx) return;
    const now = ctx.currentTime;
    const osc = ctx.createOscillator();
    const g = ctx.createGain();
    osc.type = 'sine';
    osc.frequency.setValueAtTime(1180, now);
    osc.frequency.exponentialRampToValueAtTime(1560, now + 0.085);
    g.gain.setValueAtTime(0.001, now);
    g.gain.exponentialRampToValueAtTime(0.075, now + 0.008);
    g.gain.exponentialRampToValueAtTime(0.0001, now + 0.14);
    osc.connect(g).connect(ctx.destination);
    osc.start(now);
    osc.stop(now + 0.16);
  }

  function playSummonCharge() {
    const ctx = ensureAudio();
    if (!ctx) return;
    const now = ctx.currentTime;

    const osc1 = ctx.createOscillator();
    const osc2 = ctx.createOscillator();
    const filter = ctx.createBiquadFilter();
    const g = ctx.createGain();

    osc1.type = 'triangle';
    osc2.type = 'sine';
    osc1.frequency.setValueAtTime(55, now);
    osc1.frequency.exponentialRampToValueAtTime(195, now + 0.28);
    osc2.frequency.setValueAtTime(110, now);
    osc2.frequency.exponentialRampToValueAtTime(380, now + 0.28);

    filter.type = 'lowpass';
    filter.frequency.setValueAtTime(220, now);
    filter.frequency.exponentialRampToValueAtTime(1800, now + 0.28);

    g.gain.setValueAtTime(0.001, now);
    g.gain.exponentialRampToValueAtTime(0.18, now + 0.24);
    g.gain.exponentialRampToValueAtTime(0.0001, now + 0.30);

    osc1.connect(filter);
    osc2.connect(filter);
    filter.connect(g).connect(ctx.destination);
    osc1.start(now);
    osc2.start(now);
    osc1.stop(now + 0.32);
    osc2.stop(now + 0.32);
  }

  function playSummonExplosion() {
    const ctx = ensureAudio();
    if (!ctx) return;
    const now = ctx.currentTime;

    // 1. Sub-bass punch drop ("Za Warudo / Stand Summon")
    const sub = ctx.createOscillator();
    const subG = ctx.createGain();
    sub.type = 'sine';
    sub.frequency.setValueAtTime(142, now);
    sub.frequency.exponentialRampToValueAtTime(34, now + 0.36);
    subG.gain.setValueAtTime(0.001, now);
    subG.gain.exponentialRampToValueAtTime(0.32, now + 0.015);
    subG.gain.exponentialRampToValueAtTime(0.0001, now + 0.44);
    sub.connect(subG).connect(ctx.destination);
    sub.start(now);
    sub.stop(now + 0.46);

    // 2. Filtered air shockwave burst
    if (noiseBuffer) {
      const noise = ctx.createBufferSource();
      noise.buffer = noiseBuffer;
      const bp = ctx.createBiquadFilter();
      bp.type = 'bandpass';
      bp.frequency.setValueAtTime(2400, now);
      bp.frequency.exponentialRampToValueAtTime(420, now + 0.34);
      bp.Q.value = 1.2;
      const ng = ctx.createGain();
      ng.gain.setValueAtTime(0.001, now);
      ng.gain.exponentialRampToValueAtTime(0.16, now + 0.02);
      ng.gain.exponentialRampToValueAtTime(0.0001, now + 0.36);
      noise.connect(bp).connect(ng).connect(ctx.destination);
      noise.start(now);
      noise.stop(now + 0.38);
    }

    // 3. SSR Gacha harmonic sparkle chord
    [523.25, 659.25, 783.99, 1046.5, 1318.5].forEach((freq, i) => {
      const osc = ctx.createOscillator();
      const g = ctx.createGain();
      osc.type = 'triangle';
      const t = now + 0.03 + i * 0.038;
      osc.frequency.setValueAtTime(freq, t);
      g.gain.setValueAtTime(0.001, t);
      g.gain.exponentialRampToValueAtTime(0.068, t + 0.015);
      g.gain.exponentialRampToValueAtTime(0.0001, t + 0.56);
      osc.connect(g).connect(ctx.destination);
      osc.start(t);
      osc.stop(t + 0.6);
    });
  }

  function playUnlockChime() {
    const ctx = ensureAudio();
    if (!ctx) return;
    const now = ctx.currentTime;
    [523.25, 659.25, 783.99, 1046.5].forEach((freq, idx) => {
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = 'sine';
      const t = now + idx * 0.07;
      osc.frequency.setValueAtTime(freq, t);
      gain.gain.setValueAtTime(0.001, t);
      gain.gain.exponentialRampToValueAtTime(0.12, t + 0.02);
      gain.gain.exponentialRampToValueAtTime(0.0001, t + 0.48);
      osc.connect(gain).connect(ctx.destination);
      osc.start(t);
      osc.stop(t + 0.52);
    });
  }

  // ---------------------------------------------------------
  // Particle Burst Engine (64 luminous radial particles)
  // ---------------------------------------------------------
  function fireParticleBurst(accentHex = '#E8C56E', count = 64, originYRatio = 0.5) {
    if (reducedMotion || !burstCanvas) return;
    const ctx = burstCanvas.getContext('2d');
    if (!ctx) return;

    burstCanvas.width = window.innerWidth;
    burstCanvas.height = window.innerHeight;
    const cx = burstCanvas.width / 2;
    const cy = burstCanvas.height * originYRatio;

    const palette = [accentHex, '#F4D88C', '#EFECE6'];
    const particles = Array.from({ length: count }, (_, i) => {
      const ang = (i / count) * Math.PI * 2 + (Math.random() - 0.5) * 0.18;
      const spd = 3.2 + Math.random() * 11.5;
      return {
        x: cx,
        y: cy,
        vx: Math.cos(ang) * spd,
        vy: Math.sin(ang) * spd,
        r: 1.8 + Math.random() * 3.8,
        color: palette[i % palette.length],
        drag: 0.92 + Math.random() * 0.04,
      };
    });

    const start = performance.now();
    const dur = 1150;

    const draw = (now) => {
      const p = Math.min(1, (now - start) / dur);
      ctx.clearRect(0, 0, burstCanvas.width, burstCanvas.height);

      for (const pt of particles) {
        pt.x += pt.vx;
        pt.y += pt.vy;
        pt.vx *= pt.drag;
        pt.vy *= pt.drag;
        const alpha = (1 - p) * (1 - p);
        ctx.globalAlpha = alpha;
        ctx.fillStyle = pt.color;
        ctx.shadowColor = pt.color;
        ctx.shadowBlur = 10;
        ctx.beginPath();
        ctx.arc(pt.x, pt.y, pt.r * (1 - p * 0.45), 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.shadowBlur = 0;
      ctx.globalAlpha = 1;

      if (p < 1) window.requestAnimationFrame(draw);
      else ctx.clearRect(0, 0, burstCanvas.width, burstCanvas.height);
    };
    window.requestAnimationFrame(draw);
  }

  // ---------------------------------------------------------
  // Option B Summon Explosion Sequence (~1.0s smooth luxury bloom)
  // ---------------------------------------------------------
  function triggerSummonBurst({ accentHex = '#E8C56E', sfxText = 'ゴゴゴ' } = {}) {
    playSummonCharge();

    if (reducedMotion || !overlay) {
      window.setTimeout(() => playSummonExplosion(), 220);
      return;
    }

    overlay.style.setProperty('--burst-accent', accentHex);
    if (sfxEl) sfxEl.textContent = sfxText;
    overlay.classList.add('is-active');

    const tl = gsap.timeline({
      onComplete: () => {
        overlay.classList.remove('is-active');
        gsap.set(document.querySelector('.site-shell'), { clearProps: 'transform' });
      },
    });

    // Phase 1: Magic circle charges & spins rapidly (0 -> 0.28s)
    if (summonCircle) {
      tl.fromTo(
        summonCircle,
        { opacity: 0, scale: 0.45, rotation: 0 },
        { opacity: 0.9, scale: 1.05, rotation: 95, duration: 0.28, ease: 'power2.in' },
        0
      );
    }

    // Phase 2: Luminous radial shockwave bloom + Bass drop + richer 92-particle burst (0.28s)
    tl.add(() => {
      playSummonExplosion();
      fireParticleBurst(accentHex, 92, 0.52);
    }, 0.28);

    if (impactEl) {
      tl.fromTo(
        impactEl,
        { opacity: 0, scale: 0.4 },
        { opacity: 0.92, scale: 1.35, duration: 0.14, ease: 'power3.out' },
        0.28
      ).to(impactEl, { opacity: 0, scale: 1.7, duration: 0.46, ease: 'power2.out' }, 0.42);
    }

    if (speedSvg) {
      tl.fromTo(
        speedSvg,
        { opacity: 0, scale: 1.08 },
        { opacity: 1, scale: 1, duration: 0.12, ease: 'power2.out' },
        0.28
      ).to(speedSvg, { opacity: 0, duration: 0.42, ease: 'power2.in' }, 0.46);
    }

    // Subtle 3px micro-impulse shake (Option B — punchy yet comfortable)
    const shell = document.querySelector('.site-shell');
    if (shell) {
      tl.to(shell, { x: -3, y: 2, duration: 0.045 }, 0.28)
        .to(shell, { x: 3, y: -2, duration: 0.045 }, 0.325)
        .to(shell, { x: -1.5, y: 1, duration: 0.04 }, 0.37)
        .to(shell, { x: 0, y: 0, duration: 0.06 }, 0.41);
    }

    if (summonCircle) {
      tl.to(summonCircle, { opacity: 0, scale: 1.48, rotation: 165, duration: 0.52, ease: 'power2.out' }, 0.28);
    }

    if (sfxEl) {
      tl.fromTo(
        sfxEl,
        { opacity: 0, scale: 0.65, y: 16 },
        { opacity: 1, scale: 1.08, y: 0, duration: 0.18, ease: 'back.out(2.1)' },
        0.30
      ).to(sfxEl, { opacity: 0, y: -20, duration: 0.34, ease: 'power2.in' }, 0.60);
    }
  }

  function playTimeStop() {
    const ctx = ensureAudio();
    if (!ctx) return;
    const now = ctx.currentTime;

    // Sub-bass downward sweep (classic Time Stop drop)
    const sub = ctx.createOscillator();
    const subGain = ctx.createGain();
    sub.type = 'sawtooth';
    sub.frequency.setValueAtTime(140, now);
    sub.frequency.exponentialRampToValueAtTime(36, now + 0.55);
    const lp = ctx.createBiquadFilter();
    lp.type = 'lowpass';
    lp.frequency.setValueAtTime(420, now);
    lp.frequency.exponentialRampToValueAtTime(90, now + 0.55);
    subGain.gain.setValueAtTime(0.001, now);
    subGain.gain.linearRampToValueAtTime(0.18, now + 0.03);
    subGain.gain.exponentialRampToValueAtTime(0.0001, now + 0.62);
    sub.connect(lp).connect(subGain).connect(ctx.destination);
    sub.start(now);
    sub.stop(now + 0.65);

    // Crisp descending clock tick
    const tick = ctx.createOscillator();
    const tickGain = ctx.createGain();
    tick.type = 'triangle';
    tick.frequency.setValueAtTime(640, now);
    tick.frequency.exponentialRampToValueAtTime(220, now + 0.14);
    tickGain.gain.setValueAtTime(0.001, now);
    tickGain.gain.exponentialRampToValueAtTime(0.12, now + 0.008);
    tickGain.gain.exponentialRampToValueAtTime(0.0001, now + 0.18);
    tick.connect(tickGain).connect(ctx.destination);
    tick.start(now);
    tick.stop(now + 0.2);
  }

  function triggerCelebrationBurst() {
    playUnlockChime();
    fireParticleBurst('#E8C56E', 52, 0.56);
  }

  return {
    setReduced(next) {
      reducedMotion = Boolean(next);
    },
    playCarouselTick,
    playRarityPing,
    playUnlockChime,
    playTimeStop,
    triggerSummonBurst,
    triggerCelebrationBurst,
  };
}
