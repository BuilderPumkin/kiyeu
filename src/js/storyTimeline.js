import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import Lenis from 'lenis';

gsap.registerPlugin(ScrollTrigger);

const clamp01 = (v) => (v < 0 ? 0 : v > 1 ? 1 : v);
const lerp = (a, b, t) => a + (b - a) * t;
const smoothstep = (e0, e1, x) => {
  const t = clamp01((x - e0) / Math.max(0.0001, e1 - e0));
  return t * t * (3 - 2 * t);
};
const bell = (p, inStart, inEnd, outStart, outEnd) =>
  smoothstep(inStart, inEnd, p) * (1 - smoothstep(outStart, outEnd, p));

/**
 * Live Per-Section Geometry-Driven 3D Storytelling Controller
 * + Pentagram Scroll-to-Unfold Beat Dispatcher (Overview -> Beats 0..4)
 */
export function initStoryTimeline(world) {
  let lenis = null;
  let scrollCtx = null;
  let sectionObserver = null;
  let tickerFn = null;
  let resizeTimer = null;
  let isReduced = false;
  let lastBeatKey = '';

  const railBtns = [...document.querySelectorAll('.chapter-rail__item')];
  const sec0 = document.getElementById('chapter-prologue');
  const sec1 = document.getElementById('chapter-convergence');
  const sec2 = document.getElementById('chapter-stands');
  const sec3 = document.getElementById('chapter-epilogue');
  const sections = [sec0, sec1, sec2, sec3].filter(Boolean);

  const onResizeRefresh = () => {
    window.clearTimeout(resizeTimer);
    resizeTimer = window.setTimeout(() => {
      if (!isReduced) ScrollTrigger.refresh();
    }, 180);
  };
  window.addEventListener('resize', onResizeRefresh, { passive: true });

  const setActiveRail = (idx) => {
    railBtns.forEach((btn, i) => {
      const active = i === idx;
      btn.classList.toggle('is-active', active);
      btn.setAttribute('aria-current', active ? 'true' : 'false');
    });
    if (isReduced) world?.setStaticChapter?.(idx);
  };

  if ('IntersectionObserver' in window && sections.length) {
    sectionObserver = new IntersectionObserver(
      (entries) => {
        const best = entries
          .filter((en) => en.isIntersecting)
          .sort((a, b) => b.intersectionRatio - a.intersectionRatio)[0];
        if (!best) return;
        const idx = sections.indexOf(best.target);
        if (idx >= 0) setActiveRail(idx);
      },
      { threshold: [0.15, 0.4, 0.65], rootMargin: '-10% 0px -15% 0px' }
    );
    sections.forEach((sec) => sectionObserver.observe(sec));
  }

  const handleAnchorClick = (e) => {
    const a = e.target.closest('a[href^="#"]');
    if (!a) return;
    const id = a.getAttribute('href');
    if (!id || id === '#') return;
    const dest = document.querySelector(id);
    if (!dest) return;
    e.preventDefault();
    if (lenis && !isReduced) {
      lenis.scrollTo(dest, { offset: -12, duration: 1.0 });
    } else {
      dest.scrollIntoView({ behavior: isReduced ? 'auto' : 'smooth', block: 'start' });
    }
  };
  document.addEventListener('click', handleAnchorClick);

  const sectionProgress = (el, vh) => {
    if (!el) return 0;
    const r = el.getBoundingClientRect();
    return clamp01((vh - r.top) / Math.max(1, vh + r.height));
  };

  // Helper so buttons / Đăng kí ngay / Pentagram Compass can smoothly scroll to a specific Beat
  const scrollToPentagramBeat = (beatIndex) => {
    if (!sec2) return;
    const vh = Math.max(window.innerHeight, 1);
    const r2 = sec2.getBoundingClientRect();
    const docTop = window.scrollY + r2.top;
    const runway = Math.max(0, r2.height - vh);
    if (window.innerWidth <= 900 || runway < 80) {
      const y = Math.max(0, docTop - 16);
      if (lenis && !isReduced) lenis.scrollTo(y, { duration: 0.9 });
      else window.scrollTo({ top: y, behavior: 'smooth' });
      return;
    }
    const targetFrac = beatIndex < 0 ? 0.04 : 0.16 + ((beatIndex + 0.5) / 5) * 0.80;
    const y = Math.max(0, docTop + runway * targetFrac);
    if (lenis && !isReduced) lenis.scrollTo(y, { duration: 0.95 });
    else window.scrollTo({ top: y, behavior: 'smooth' });
  };

  window.addEventListener('request-pentagram-scroll', (e) => {
    const idx = e?.detail?.index ?? -1;
    scrollToPentagramBeat(idx);
  });

  const smoothed = { p0: 0, p1: 0, p2: 0, p3: 0, focusBlend: 0 };
  let firstSync = true;

  const updateWorldFromGeometry = (dt) => {
    if (!world || isReduced) return;
    const { targets } = world;
    const vh = Math.max(window.innerHeight, 1);
    const maxScroll = Math.max(1, document.documentElement.scrollHeight - vh);
    targets.scrollProgress = clamp01(window.scrollY / maxScroll);

    const r0 = sec0 ? sec0.getBoundingClientRect() : null;
    const r2 = sec2 ? sec2.getBoundingClientRect() : null;
    const r3 = sec3 ? sec3.getBoundingClientRect() : null;

    const rawP0 = r0 ? clamp01(-r0.top / Math.max(1, r0.height - vh * 0.25)) : 0;
    const rawP1 = sectionProgress(sec1, vh);
    const rawP2 = sectionProgress(sec2, vh);
    const rawP3 = r3 ? clamp01((vh - r3.top) / Math.max(1, r3.height * 0.85)) : 0;

    // Desktop sticky runway progress inside Chapter II (0 = entering top, 1 = leaving bottom)
    const isDesktopRunway = window.innerWidth > 900 && r2 && r2.height > vh * 1.4;
    const isInsideCh2 = r2 ? r2.top <= vh * 0.15 && r2.bottom >= vh * 0.6 : false;
    const p2Runway = isDesktopRunway && r2 ? clamp01(-r2.top / Math.max(1, r2.height - vh)) : 0;

    let beatMode = 'overview';
    let beatIdx = -1;
    if (isDesktopRunway && isInsideCh2) {
      if (p2Runway >= 0.14) {
        beatMode = 'focus';
        beatIdx = Math.min(4, Math.max(0, Math.floor(((p2Runway - 0.14) / 0.86) * 5)));
      }
      const nextKey = `${beatMode}:${beatIdx}`;
      if (nextKey !== lastBeatKey) {
        lastBeatKey = nextKey;
        window.dispatchEvent(new CustomEvent('pentagram-scroll-beat', { detail: { mode: beatMode, index: beatIdx } }));
      }
    } else if (!isInsideCh2 && lastBeatKey !== '') {
      lastBeatKey = '';
    }

    const k = firstSync ? 1 : Math.min(1, dt * 8.0);
    firstSync = false;
    smoothed.p0 = lerp(smoothed.p0, rawP0, k);
    smoothed.p1 = lerp(smoothed.p1, rawP1, k);
    smoothed.p2 = lerp(smoothed.p2, rawP2, k);
    smoothed.p3 = lerp(smoothed.p3, rawP3, k);
    smoothed.focusBlend = lerp(smoothed.focusBlend, beatMode === 'focus' ? 1 : 0, Math.min(1, dt * 5.0));

    const { p0, p1, p2, p3, focusBlend } = smoothed;

    // ---------------------------------------------------------
    // CHAPTER 00: Stand Arrow (Right half opposite left editorial hero)
    // ---------------------------------------------------------
    const aOpacity = 1 - smoothstep(0.5, 0.72, p0);
    const aZoom = smoothstep(0.0, 0.48, p0);
    const aExit = smoothstep(0.48, 1.0, p0);
    targets.arrow.x = lerp(2.95, 2.05, aZoom) + lerp(0, -4.8, aExit);
    targets.arrow.y = lerp(0.06, 0.14, aZoom) + lerp(0, 1.8, aExit);
    targets.arrow.z = lerp(-1.0, 1.35, aZoom) + lerp(0, 1.2, aExit);
    targets.arrow.rx = lerp(0.1, -0.14, aZoom) + lerp(0, 0.42, aExit);
    targets.arrow.ry = lerp(-0.35, Math.PI * 2 - 0.35, aZoom) + lerp(0, 1.1, aExit);
    targets.arrow.rz = lerp(-0.26, -0.38, aZoom) + lerp(0, -0.45, aExit);
    targets.arrow.scale = lerp(0.95, 1.38, aZoom) + lerp(0, 0.2, aExit);
    targets.arrow.opacity = aOpacity * 0.98;

    // ---------------------------------------------------------
    // CHAPTER I: Clockwork Astrolabe (Left half opposite airy 3-tier right time)
    // ---------------------------------------------------------
    const cOpacity = bell(p1, 0.08, 0.22, 0.62, 0.78);
    const cIn = smoothstep(0.08, 0.48, p1);
    const cOut = smoothstep(0.56, 0.95, p1);
    targets.clockwork.x = lerp(-4.75, -3.2, cIn) + lerp(0, -1.25, cOut);
    targets.clockwork.y = lerp(-0.65, 0.0, cIn) + lerp(0, 1.15, cOut);
    targets.clockwork.z = lerp(-3.8, 0.72, cIn) + lerp(0, 1.55, cOut);
    targets.clockwork.rx = lerp(0.28, 0.1, cIn) + lerp(0, -0.24, cOut);
    targets.clockwork.ry = lerp(-0.46, 0.38, smoothstep(0.1, 0.85, p1));
    targets.clockwork.rz = lerp(-0.22, 0.34, p1);
    targets.clockwork.scale = lerp(0.65, 1.2, cIn) + lerp(0, 0.12, cOut);
    targets.clockwork.opacity = cOpacity * 0.96;

    // ---------------------------------------------------------
    // CHAPTER II: 5-Pointed Star Arcane Ring (Upright facing viewer behind 5 cards!)
    // Overview: grand centered star; Focus: zooms closer & shifts left behind active Stand
    // ---------------------------------------------------------
    const sOpacity = r2
      ? smoothstep(0.14, 0.24, p2) * (1 - smoothstep(0.78, 0.88, p2))
      : 0;
    targets.arcaneRing.x = lerp(0.0, -2.65, focusBlend);
    targets.arcaneRing.y = lerp(-0.05, 0.0, focusBlend);
    targets.arcaneRing.z = lerp(-1.3, -0.35, focusBlend);
    targets.arcaneRing.rx = lerp(0.24, 0.16, focusBlend);
    targets.arcaneRing.ry = lerp(0.0, 0.08, focusBlend);
    targets.arcaneRing.rz = 0.0;
    targets.arcaneRing.scale = lerp(0.96, 0.78, focusBlend);
    targets.arcaneRing.opacity = sOpacity * lerp(0.92, 0.78, focusBlend);

    // Suggestion #5: Small ambient background Meteorite decoration (far Z layer!)
    const mOpacity = sOpacity * 0.42;
    targets.meteorite.x = lerp(4.2, 4.65, focusBlend);
    targets.meteorite.y = lerp(1.85, 2.25, p2);
    targets.meteorite.z = -5.6;
    targets.meteorite.rx = lerp(-0.2, 0.45, p2);
    targets.meteorite.ry = lerp(0.2, 1.8, p2);
    targets.meteorite.rz = 0.12;
    targets.meteorite.scale = 0.85;
    targets.meteorite.opacity = mOpacity;

    // ---------------------------------------------------------
    // CHAPTER III: 90s Memory DISC (Enters cleanly AFTER Chapter II star fades!)
    // ---------------------------------------------------------
    const dIn = smoothstep(0.22, 0.72, p3);
    targets.disc.x = lerp(5.1, 3.15, dIn);
    targets.disc.y = lerp(1.9, 1.28, dIn);
    targets.disc.z = lerp(-3.8, 0.45, dIn);
    targets.disc.rx = lerp(0.55, 0.18, dIn);
    targets.disc.ry = lerp(-Math.PI * 2 + 0.34, 0.34, dIn);
    targets.disc.rz = lerp(0.22, -0.12, dIn);
    targets.disc.scale = lerp(0.58, 1.22, dIn);
    targets.disc.opacity = smoothstep(0.24, 0.5, p3) * 0.98;

    const camZ =
      8.8 -
      Math.sin(p0 * Math.PI) * 1.15 +
      sOpacity * lerp(0.2, -0.45, focusBlend) -
      dIn * 0.55;
    targets.cameraZ = camZ;
    targets.cameraX = lerp(0, 0.28, Math.sin(p0 * Math.PI)) - lerp(0, 0.22, bell(p1, 0.2, 0.5, 0.6, 0.85)) + dIn * 0.22;
  };

  const buildTimelines = () => {
    if (!world || isReduced) return;
    firstSync = true;
    updateWorldFromGeometry(1);

    scrollCtx = gsap.context(() => {
      document.querySelectorAll('.floating-copy').forEach((copy) => {
        if (copy.classList.contains('floating-copy--compact')) return;
        gsap.fromTo(
          copy,
          { opacity: 0.18, y: 24, clipPath: 'inset(0% 0% 16% 0%)' },
          {
            opacity: 1,
            y: 0,
            clipPath: 'inset(0% 0% 0% 0%)',
            ease: 'power2.out',
            scrollTrigger: {
              trigger: copy,
              start: 'top 92%',
              end: 'top 56%',
              scrub: 0.5,
            },
          }
        );

        const rule = copy.querySelector('.editorial-rule');
        if (rule) {
          gsap.fromTo(
            rule,
            { scaleX: 0 },
            {
              scaleX: 1,
              ease: 'power2.out',
              scrollTrigger: {
                trigger: copy,
                start: 'top 90%',
                end: 'top 58%',
                scrub: 0.5,
              },
            }
          );
        }
      });
    });

    ScrollTrigger.refresh();
  };

  const startLenis = () => {
    if (lenis || isReduced) return;
    lenis = new Lenis({
      duration: 1.15,
      easing: (t) => Math.min(1, 1.001 - Math.pow(2, -10 * t)),
      smoothWheel: true,
      touchMultiplier: 1.4,
    });
    lenis.on('scroll', (e) => {
      if (world?.targets) world.targets.scrollVel = e?.velocity || 0;
      ScrollTrigger.update();
    });
    tickerFn = (time, deltaTime) => {
      lenis?.raf(time * 1000);
      updateWorldFromGeometry(Math.min((deltaTime || 16.6) * 0.001, 0.05));
    };
    gsap.ticker.add(tickerFn);
    gsap.ticker.lagSmoothing(0);
  };

  const stopLenis = () => {
    if (tickerFn) {
      gsap.ticker.remove(tickerFn);
      tickerFn = null;
    }
    lenis?.destroy();
    lenis = null;
  };

  return {
    setReduced(nextReduced) {
      isReduced = Boolean(nextReduced);
      world?.setReduced(isReduced);
      if (isReduced) {
        scrollCtx?.revert();
        scrollCtx = null;
        stopLenis();
      } else {
        startLenis();
        if (!scrollCtx) buildTimelines();
      }
    },
    dispose() {
      document.removeEventListener('click', handleAnchorClick);
      window.removeEventListener('resize', onResizeRefresh);
      window.clearTimeout(resizeTimer);
      sectionObserver?.disconnect();
      sectionObserver = null;
      scrollCtx?.revert();
      scrollCtx = null;
      stopLenis();
    },
  };
}
