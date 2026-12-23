import gsap from 'gsap';

const OPENED_KEY = 'thiep_tarot_flipped_v3';

function getByPath(obj, path) {
  return path.split('.').reduce((acc, part) => (acc && acc[part] !== undefined ? acc[part] : undefined), obj);
}

function loadFlippedSet() {
  try {
    const raw = localStorage.getItem(OPENED_KEY);
    return new Set(raw ? JSON.parse(raw) : []);
  } catch {
    return new Set();
  }
}

function saveFlippedSet(set) {
  try {
    localStorage.setItem(OPENED_KEY, JSON.stringify([...set]));
  } catch {}
}

/**
 * 5-Point Star Pentagram Scroll-to-Unfold Constellation Stage
 * - Overview: 5 Tarot cards anchored at the 5 vertices of arcane-ring.glb (72° apart)
 * - Focus: Active Stand zooms left & flips open with Option B burst + 3D shockwave,
 *   while borderless interactive info floats directly over deep space on the right!
 * - Includes: Constellation Tether SVG, Dynamic Atmosphere Nebula Glow,
 *   Overview Toggle, Interactive Mini Pentagram Compass, & 5-Stand VIP Pass PNG.
 */
export function initTarotDeck({ data, animeFx, rsvpService, world3d, initialGuestName = '' }) {
  const carouselWrapEl = document.getElementById('tarot-carousel-wrap');
  const stageArenaEl = document.getElementById('pentagram-stage-arena');
  const carouselEl = document.getElementById('tarot-carousel');
  const compassEl = document.getElementById('pentagram-compass');
  const mobileNavEl = document.getElementById('mobile-stand-nav');
  const atmosphereEl = document.getElementById('stand-atmosphere-glow');
  const welcomePillEl = document.getElementById('guest-welcome-pill');

  // Borderless Floating Stand Info (directly over deep space!)
  const floatingInfoEl = document.getElementById('floating-stand-info');
  const infoEyebrowEl = document.getElementById('floating-info-eyebrow');
  const infoRarityEl = document.getElementById('floating-info-rarity');
  const infoTitleEl = document.getElementById('floating-info-title');
  const infoLeadEl = document.getElementById('floating-info-lead');
  const infoBodyEl = document.getElementById('floating-info-body');

  const quickViewEl = document.getElementById('quick-read-view');
  const quickToggleBtn = document.getElementById('btn-toggle-quickread');
  const heroRsvpBtn = document.getElementById('btn-hero-rsvp');
  const ambientBackdrop = document.getElementById('ambient-backdrop');
  const ambientImg = document.getElementById('ambient-backdrop-img');

  const vipWrap = document.getElementById('secret-vip-wrap');
  const vipPicker = document.getElementById('vip-stand-picker');
  const vipNameInput = document.getElementById('vip-guest-name');
  const vipCanvas = document.getElementById('vip-pass-canvas');
  const vipDownloadBtn = document.getElementById('btn-download-vip');
  const vipStatusEl = document.getElementById('vip-download-status');
  const vipGachaBtn = document.getElementById('btn-gacha-stand');
  const vipFortuneEl = document.getElementById('vip-stand-fortune');

  const cards = Array.isArray(data?.cards) ? data.cards : [];
  const flippedSet = loadFlippedSet();
  let stageMode = 'overview'; // 'overview' | 'focus'
  let activeIdx = 0;
  let isQuickRead = false;
  let selectedVipStandId = cards[0]?.id || '';
  const standImageCache = new Map();
  let lastBurstMs = 0;
  let burstDebounceTimer = 0;
  let cachedCardEls = [];
  let cachedCx = 0;
  let cachedCy = 0;
  let cardStates = [];
  let sectionEl = document.getElementById('chapter-stands');

  const updateCarouselCache = () => {
    if (!carouselEl) return;
    const rect = carouselEl.getBoundingClientRect();
    cachedCx = rect.left + rect.width / 2;
    cachedCy = rect.top + rect.height / 2;
  };
  window.addEventListener('resize', updateCarouselCache, { passive: true });
  window.addEventListener('scroll', updateCarouselCache, { passive: true });

  if (data?.meta?.pageTitle) document.title = data.meta.pageTitle;
  document.querySelectorAll('[data-bind]').forEach((el) => {
    const val = getByPath(data, el.getAttribute('data-bind'));
    if (typeof val === 'string') el.textContent = val;
  });

  const buildCalendarUrl = () => {
    const start = new Date(data.event?.isoDate || '');
    if (Number.isNaN(start.getTime())) return '#';
    const end = new Date(start.getTime() + 3 * 3600 * 1000);
    const fmt = (d) => d.toISOString().replace(/[-:]/g, '').split('.')[0] + 'Z';
    const params = new URLSearchParams({
      action: 'TEMPLATE',
      text: data.event.calendarTitle || 'Lễ Kỷ Yếu K28',
      dates: `${fmt(start)}/${fmt(end)}`,
      location: data.event.calendarLocation || data.event.venueAddress || '',
      details: data.event.calendarDetails || '',
    });
    return `https://calendar.google.com/calendar/render?${params.toString()}`;
  };

  if (initialGuestName) {
    if (welcomePillEl) {
      welcomePillEl.textContent = `✦ Thiệp mời dành riêng cho ${initialGuestName} · A3K28 ✦`;
      welcomePillEl.hidden = false;
    }
    if (vipNameInput) vipNameInput.value = initialGuestName;
  }

  const downloadIcsFile = () => {
    const start = new Date(data.event?.isoDate || '');
    if (Number.isNaN(start.getTime())) return;
    const end = new Date(start.getTime() + 3 * 3600 * 1000);
    const fmt = (d) => d.toISOString().replace(/[-:]/g, '').split('.')[0] + 'Z';
    const esc = (s) => String(s || '').replace(/([,;\\])/g, '\\$1').replace(/\n/g, '\\n');
    const ics = [
      'BEGIN:VCALENDAR',
      'VERSION:2.0',
      'PRODID:-//A3K28//Thiep Tarot Ky Yeu K28//VI',
      'CALSCALE:GREGORIAN',
      'METHOD:PUBLISH',
      'BEGIN:VEVENT',
      `UID:k28-ky-yeu-${start.getTime()}@builderpumkin.github.io`,
      `DTSTAMP:${fmt(new Date())}`,
      `DTSTART:${fmt(start)}`,
      `DTEND:${fmt(end)}`,
      `SUMMARY:${esc(data.event?.calendarTitle || 'Lễ Kỷ Yếu K28 — Ngô Quang Thành Hưng')}`,
      `LOCATION:${esc(data.event?.calendarLocation || data.event?.venueAddress || '')}`,
      `DESCRIPTION:${esc(data.event?.calendarDetails || '')}`,
      'BEGIN:VALARM',
      'TRIGGER:-PT60M',
      'ACTION:DISPLAY',
      'DESCRIPTION:Sắp đến giờ Lễ Kỷ Yếu A3K28!',
      'END:VALARM',
      'END:VEVENT',
      'END:VCALENDAR',
    ].join('\r\n');
    const blob = new Blob([ics], { type: 'text/calendar;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'Le-Ky-Yeu-K28.ics';
    document.body.appendChild(a);
    a.click();
    a.remove();
    window.setTimeout(() => URL.revokeObjectURL(url), 4000);
  };

  startCountdown(data.event?.isoDate, { animeFx, world3d });
  setupCopyLinkButton();

  // ---------------------------------------------------------
  // Borderless Floating Content Builders
  // ---------------------------------------------------------
  function buildCardContent(cardId, targetEl) {
    targetEl.innerHTML = '';

    if (cardId === 'the-world-over-heaven') {
      const ol = document.createElement('ol');
      ol.className = 'timeline-list timeline-list--cosmic';
      for (const item of data.schedule?.items || []) {
        const li = document.createElement('li');
        li.className = 'timeline-item timeline-item--cosmic';
        li.innerHTML = `
          <div class="timeline-item__time"></div>
          <h4 class="timeline-item__title"></h4>
          <p class="timeline-item__desc"></p>
        `;
        li.querySelector('.timeline-item__time').textContent = item.time;
        li.querySelector('.timeline-item__title').textContent = item.title;
        li.querySelector('.timeline-item__desc').textContent = item.desc;
        ol.appendChild(li);
      }
      targetEl.appendChild(ol);
      return;
    }

    if (cardId === 'star-platinum-requiem') {
      const box = document.createElement('div');
      box.className = 'venue-box venue-box--cosmic';
      box.innerHTML = `
        <strong class="v-name venue-cosmic__name"></strong>
        <p class="v-addr venue-cosmic__addr"></p>
        <p class="v-coords venue-cosmic__coords"></p>
        <div class="venue-actions">
          <a class="btn btn--primary btn--sm v-map" target="_blank" rel="noopener noreferrer" data-cursor-lock>Mở Google Maps</a>
          <a class="btn btn--ghost btn--sm v-cal" target="_blank" rel="noopener noreferrer" data-cursor-lock>Google Calendar</a>
          <button type="button" class="btn btn--ghost btn--sm v-ics" data-cursor-lock>Lưu lịch (.ics)</button>
          <button type="button" class="btn btn--ghost btn--sm v-copy" data-cursor-lock>Sao chép địa chỉ</button>
        </div>
        <p class="copy-feedback v-fb" hidden role="status"></p>
      `;
      box.querySelector('.v-name').textContent = data.event?.venueName || '';
      box.querySelector('.v-addr').textContent = data.event?.venueAddress || '';
      box.querySelector('.v-coords').textContent = `${data.event?.displayTime || ''} · ${data.event?.coordinates || ''}`;
      box.querySelector('.v-map').href = data.event?.mapUrl || '#';
      box.querySelector('.v-cal').href = buildCalendarUrl();
      box.querySelector('.v-ics').addEventListener('click', () => {
        downloadIcsFile();
        const fb = box.querySelector('.v-fb');
        fb.textContent = '✓ Đã tải file lịch Le-Ky-Yeu-K28.ics — mở để thêm vào Apple/Google Calendar.';
        fb.hidden = false;
      });
      box.querySelector('.v-copy').addEventListener('click', async () => {
        const fb = box.querySelector('.v-fb');
        try {
          await navigator.clipboard.writeText(`${data.event?.venueName} — ${data.event?.venueAddress}`);
          fb.textContent = '✓ Đã sao chép địa chỉ.';
        } catch {
          fb.textContent = data.event?.venueAddress || '';
        }
        fb.hidden = false;
      });
      targetEl.appendChild(box);
      return;
    }

    if (cardId === 'silver-chariot-requiem') {
      const summary = document.createElement('p');
      summary.style.cssText = 'margin:0 0 18px;color:var(--ink-secondary);';
      summary.textContent = data.dressCode?.summary || '';
      targetEl.appendChild(summary);

      const swatches = document.createElement('ul');
      swatches.className = 'dress-orbs';
      for (const sw of data.dressCode?.swatches || []) {
        const li = document.createElement('li');
        li.className = 'dress-orb';
        const dot = document.createElement('span');
        dot.className = 'dress-orb__sphere';
        dot.style.backgroundColor = sw.hex;
        const nm = document.createElement('span');
        nm.className = 'dress-orb__name';
        nm.textContent = sw.name;
        const rl = document.createElement('span');
        rl.className = 'dress-orb__role';
        rl.textContent = sw.role;
        li.append(dot, nm, rl);
        swatches.appendChild(li);
      }
      targetEl.appendChild(swatches);
      return;
    }

    if (cardId === 'wonder-of-u') {
      const standBox = document.createElement('div');
      standBox.className = 'stand-block stand-block--cosmic';
      standBox.innerHTML = `
        <h4 class="st-name stand-cosmic__name"></h4>
        <div class="stand-pills"></div>
        <p class="stand-stat-note" aria-live="polite"></p>
        <div class="radar-wrap radar-wrap--cosmic">
          <svg class="stand-radar-svg" viewBox="0 0 500 380" role="img" aria-label="Stand 6-axis stat radar"></svg>
        </div>
      `;
      standBox.querySelector('.st-name').textContent = `${data.standProfile?.standName || ''} — ${data.standProfile?.standMaster || ''}`;
      renderStandRadar(
        standBox.querySelector('.stand-radar-svg'),
        standBox.querySelector('.stand-pills'),
        standBox.querySelector('.stand-stat-note'),
        data.standProfile
      );
      targetEl.appendChild(standBox);
      return;
    }

    if (cardId === 'made-in-heaven') {
      rsvpService.mountRsvpSection(targetEl);
    }
  }

  function updateProgress() {}

  function setAtmosphere(accentHex, accentGlow) {
    if (!stageArenaEl || !accentHex) return;
    stageArenaEl.style.setProperty('--card-accent', accentHex);
    stageArenaEl.style.setProperty('--card-accent-glow', accentGlow || 'rgba(232,197,110,0.3)');
    if (atmosphereEl) {
      atmosphereEl.style.setProperty('--atmo-color', accentGlow || 'rgba(232,197,110,0.28)');
    }
  }

  // ---------------------------------------------------------
  // Position 5 Cards on 5 Star Vertices (Overview vs Focus)
  // ---------------------------------------------------------
  // Update DOM classes, attributes, compass & floating info ONLY when mode/activeIdx changes
  function syncPentagramMeta() {
    if (!carouselEl || !stageArenaEl) return;
    const isNarrow = window.innerWidth <= 900;
    const effectiveMode = isNarrow ? 'focus' : stageMode;
    stageArenaEl.setAttribute('data-mode', effectiveMode);

    const total = cachedCardEls.length || 5;
    cachedCardEls.forEach((el, i) => {
      if (effectiveMode === 'overview') {
        el.setAttribute('data-offset', 'vertex');
        el.setAttribute('aria-current', 'false');
        el.style.setProperty('--side-dim', '0');
        el.style.zIndex = String(10 + i);
      } else if (i === activeIdx) {
        el.setAttribute('data-offset', '0');
        el.setAttribute('aria-current', 'true');
        el.style.setProperty('--side-dim', '0');
        el.style.zIndex = '24';
      } else {
        const rel = (i - activeIdx + total) % total;
        el.setAttribute('data-offset', String(rel));
        el.setAttribute('aria-current', 'false');
        el.style.setProperty('--side-dim', '0.38');
        el.style.zIndex = String(8 - rel);
      }

      // Clean mobile fallback positioning (<= 900px)
      if (isNarrow) {
        if (i === activeIdx) {
          el.style.transform = 'translate3d(0px, 0px, 40px) scale(0.95)';
        } else {
          const rel = (i - activeIdx + total) % total;
          const mx = rel <= 2 ? -155 : 155;
          const my = rel % 2 === 0 ? 40 : -35;
          el.style.transform = `translate3d(${mx}px, ${my}px, -80px) scale(0.42)`;
        }
      }
    });

    if (compassEl) {
      compassEl.querySelectorAll('.compass-vertex').forEach((v, i) => {
        const active = effectiveMode === 'focus' && i === activeIdx;
        const lit = flippedSet.has(cards[i]?.id);
        v.classList.toggle('is-active', active);
        v.classList.toggle('is-opened', lit);
        v.setAttribute('aria-selected', active ? 'true' : 'false');
      });
    }

    if (mobileNavEl) {
      mobileNavEl.querySelectorAll('.mobile-stand-pill').forEach((btn, i) => {
        const active = i === activeIdx;
        const lit = flippedSet.has(cards[i]?.id);
        btn.classList.toggle('is-active', active);
        btn.classList.toggle('is-opened', lit);
        btn.setAttribute('aria-selected', active ? 'true' : 'false');
      });
    }

    if (floatingInfoEl) {
      floatingInfoEl.hidden = effectiveMode === 'overview';
    }
    updateCarouselCache();
  }

  // Fallback 5-point pentagon coordinates when arcane-ring.glb is still loading or WebGL is unavailable
  function computeFallbackVertices(vw, vh, isFocus) {
    const r = Math.min(vw, vh) * (isFocus ? 0.21 : 0.30);
    const cx = isFocus ? vw * 0.28 : vw * 0.5;
    const cy = vh * 0.5;
    const spinDeg = isFocus ? -activeIdx * 72 : 0;
    return Array.from({ length: 5 }, (_, i) => {
      const ang = ((-90 + i * 72 + spinDeg) * Math.PI) / 180;
      return {
        x: cx + Math.cos(ang) * r,
        y: cy + Math.sin(ang) * r,
        z: 0,
      };
    });
  }

  // Zero-thrash GPU-only per-card interpolation driven synchronously by world3d.renderFrame!
  function onWorldVertices(verts, ready, dt) {
    if (!carouselEl || !cachedCardEls.length || isQuickRead || window.innerWidth <= 900) return;

    const secRect = sectionEl ? sectionEl.getBoundingClientRect() : null;
    const vh = Math.max(window.innerHeight, 1);
    const vw = Math.max(window.innerWidth, 1);
    const inView = secRect ? secRect.top <= vh * 0.28 && secRect.bottom >= vh * 0.45 : false;
    const nextVis = inView ? 'visible' : 'hidden';
    if (carouselEl.style.visibility !== nextVis) {
      carouselEl.style.visibility = nextVis;
    }
    if (!inView) {
      carouselEl.style.opacity = '0';
      return;
    }
    const enterAlpha = Math.max(0, Math.min(1, (vh * 0.28 - secRect.top) / (vh * 0.22)));
    carouselEl.style.opacity = enterAlpha.toFixed(3);

    updateCarouselCache();
    const isOverview = stageMode === 'overview';
    const activeVerts = ready && verts?.length === 5 ? verts : computeFallbackVertices(vw, vh, !isOverview);
    const heroX = vw >= 1440 ? -365 : -270;
    const vEase = 1 - Math.exp(-11.0 * dt);
    const hEase = 1 - Math.exp(-8.5 * dt);

    for (let i = 0; i < cachedCardEls.length; i++) {
      const el = cachedCardEls[i];
      const st = cardStates[i];
      const v = activeVerts[i];
      if (!st || !v) continue;

      const isHero = !isOverview && i === activeIdx;
      const tx = isHero ? heroX : v.x - cachedCx;
      const ty = isHero ? 0 : v.y - cachedCy;
      const ts = isOverview ? 0.45 : isHero ? 0.88 : 0.28;

      if (!st.ready) {
        st.x = tx;
        st.y = ty;
        st.s = ts;
        st.ready = true;
      } else {
        const k = isHero ? hEase : vEase;
        st.x += (tx - st.x) * k;
        st.y += (ty - st.y) * k;
        st.s += (ts - st.s) * k;
      }

      el.style.transform = `translate3d(${st.x.toFixed(1)}px, ${st.y.toFixed(1)}px, ${isHero ? 40 : 0}px) scale(${st.s.toFixed(3)})`;
    }
  }

  if (world3d?.setVertexListener) {
    world3d.setVertexListener(onWorldVertices);
  } else {
    let lastFallbackTs = performance.now();
    let fallbackRaf = 0;
    const stepFallback = (now) => {
      if (document.hidden) {
        fallbackRaf = 0;
        return;
      }
      const dt = Math.min((now - lastFallbackTs) * 0.001, 0.05);
      lastFallbackTs = now;
      onWorldVertices(null, false, dt);
      fallbackRaf = requestAnimationFrame(stepFallback);
    };
    document.addEventListener('visibilitychange', () => {
      if (document.hidden && fallbackRaf) {
        cancelAnimationFrame(fallbackRaf);
        fallbackRaf = 0;
      } else if (!document.hidden && !fallbackRaf) {
        lastFallbackTs = performance.now();
        fallbackRaf = requestAnimationFrame(stepFallback);
      }
    });
    fallbackRaf = requestAnimationFrame(stepFallback);
  }
  const syncPentagramLayout = syncPentagramMeta;

  function renderFloatingInfo(index) {
    const card = cards[index];
    if (!card || !floatingInfoEl) return;
    setAtmosphere(card.accentHex, card.accentGlow);
    if (infoEyebrowEl) infoEyebrowEl.textContent = `${card.roman} · ${card.arcana}`;
    if (infoRarityEl) infoRarityEl.textContent = `${card.rarityCode} · ${card.rarityName}`;
    if (infoTitleEl) infoTitleEl.textContent = card.titleEn;
    if (infoLeadEl) infoLeadEl.textContent = card.lead;
    if (infoBodyEl) {
      infoBodyEl.innerHTML = '';
      buildCardContent(card.id, infoBodyEl);
    }

    // Staggered cosmic entrance
    const items = infoBodyEl?.querySelectorAll('.timeline-item, .venue-box, .dress-orb, .stat-pill, .rsvp-layout > *');
    gsap.fromTo(
      floatingInfoEl,
      { opacity: 0, x: 24 },
      { opacity: 1, x: 0, duration: 0.42, ease: 'power3.out' }
    );
    if (items && items.length) {
      gsap.fromTo(
        items,
        { opacity: 0, y: 12 },
        { opacity: 1, y: 0, duration: 0.36, stagger: 0.045, ease: 'power2.out', delay: 0.08 }
      );
    }
  }

  function triggerCardBurst(index, cardEl, forceExplosion = false) {
    const card = cards[index];
    if (!card || !cardEl) return;
    const alreadyFlipped = flippedSet.has(card.id) && !forceExplosion;
    const now = performance.now();

    if (!alreadyFlipped && now - lastBurstMs > 700) {
      lastBurstMs = now;
      animeFx?.triggerSummonBurst({ accentHex: card.accentHex, sfxText: card.sfxText });
      window.dispatchEvent(new CustomEvent('stand-summon-burst', { detail: { accentHex: card.accentHex } }));
      gsap.timeline()
        .to(cardEl, { y: -8, duration: 0.14, ease: 'power2.out' })
        .to(cardEl, { y: 0, duration: 0.28, ease: 'power2.out' });
      window.setTimeout(() => {
        flippedSet.add(card.id);
        saveFlippedSet(flippedSet);
        cardEl.classList.add('is-flipped');
        updateProgress();
        syncPentagramLayout();
      }, 240);
    } else if (!flippedSet.has(card.id)) {
      flippedSet.add(card.id);
      saveFlippedSet(flippedSet);
      cardEl.classList.add('is-flipped');
      updateProgress();
    }
  }

  function focusStand(index, { allowBurst = true, scrollSync = false } = {}) {
    if (!cards.length) return;
    const resolved = ((index % cards.length) + cards.length) % cards.length;
    const changed = stageMode !== 'focus' || activeIdx !== resolved;
    stageMode = 'focus';
    activeIdx = resolved;
    const card = cards[activeIdx];

    syncPentagramLayout();
    renderFloatingInfo(activeIdx);

    window.dispatchEvent(
      new CustomEvent('stand-carousel-change', {
        detail: { index: activeIdx, accentHex: card?.accentHex || '#E8C56E' },
      })
    );

    window.clearTimeout(burstDebounceTimer);
    const cardEl = cachedCardEls[activeIdx];
    if (allowBurst && cardEl) {
      if (scrollSync) {
        triggerCardBurst(activeIdx, cardEl, false);
      } else {
        // 160ms settle debounce during rapid scrolling so Option B burst stays buttery
        burstDebounceTimer = window.setTimeout(() => {
          if (stageMode === 'focus' && activeIdx === resolved) {
            triggerCardBurst(resolved, cardEl, false);
          }
        }, 160);
      }
    } else if (changed) {
      animeFx?.playCarouselTick();
    }

    if (scrollSync && window.innerWidth > 900) {
      window.dispatchEvent(new CustomEvent('request-pentagram-scroll', { detail: { index: activeIdx } }));
    }
  }

  function enterOverview({ scrollSync = false } = {}) {
    stageMode = 'overview';
    setAtmosphere('#E8C56E', 'rgba(232,197,110,0.2)');
    syncPentagramLayout();
    animeFx?.playCarouselTick();
    if (scrollSync && window.innerWidth > 900) {
      window.dispatchEvent(new CustomEvent('request-pentagram-scroll', { detail: { index: -1 } }));
    }
  }

  // Listen to live scroll beats inside Chapter II sticky runway
  window.addEventListener('pentagram-scroll-beat', (e) => {
    const { mode, index } = e.detail || {};
    if (isQuickRead) return;
    if (mode === 'overview') {
      if (stageMode !== 'overview') enterOverview({ scrollSync: false });
    } else if (mode === 'focus' && typeof index === 'number') {
      if (stageMode !== 'focus' || activeIdx !== index) {
        focusStand(index, { allowBurst: true, scrollSync: false });
      }
    }
  });

  function renderMiniPentagramCompass() {
    if (!compassEl) return;
    compassEl.innerHTML = '';
    const ns = 'http://www.w3.org/2000/svg';
    const svg = document.createElementNS(ns, 'svg');
    svg.setAttribute('viewBox', '0 0 120 120');
    svg.setAttribute('class', 'compass-svg');

    const cx = 60;
    const cy = 60;
    const r = 44;
    const pts = cards.map((_, i) => {
      const a = ((-90 + i * 72) * Math.PI) / 180;
      return { x: cx + Math.cos(a) * r, y: cy + Math.sin(a) * r };
    });

    // Subtle outer ring & 5-pointed star chords (0->2->4->1->3->0)
    const ring = document.createElementNS(ns, 'circle');
    ring.setAttribute('cx', String(cx));
    ring.setAttribute('cy', String(cy));
    ring.setAttribute('r', String(r));
    ring.setAttribute('class', 'compass-ring');
    svg.appendChild(ring);

    const starOrder = [0, 2, 4, 1, 3];
    const poly = document.createElementNS(ns, 'polygon');
    poly.setAttribute('points', starOrder.map((k) => `${pts[k].x.toFixed(1)},${pts[k].y.toFixed(1)}`).join(' '));
    poly.setAttribute('class', 'compass-star');
    svg.appendChild(poly);

    // 5 clickable vertex dots
    pts.forEach((p, i) => {
      const btn = document.createElementNS(ns, 'g');
      btn.setAttribute('class', 'compass-vertex');
      btn.setAttribute('role', 'tab');
      btn.setAttribute('tabindex', '0');
      btn.setAttribute('aria-label', `Mở Stand ${cards[i].roman}: ${cards[i].titleEn}`);
      btn.style.setProperty('--v-accent', cards[i].accentHex);

      const hit = document.createElementNS(ns, 'circle');
      hit.setAttribute('cx', p.x.toFixed(1));
      hit.setAttribute('cy', p.y.toFixed(1));
      hit.setAttribute('r', '14');
      hit.setAttribute('fill', 'transparent');

      const dot = document.createElementNS(ns, 'circle');
      dot.setAttribute('cx', p.x.toFixed(1));
      dot.setAttribute('cy', p.y.toFixed(1));
      dot.setAttribute('r', '5.5');
      dot.setAttribute('class', 'compass-dot');

      btn.append(hit, dot);
      btn.addEventListener('click', () => focusStand(i, { allowBurst: true, scrollSync: true }));
      btn.addEventListener('keydown', (ev) => {
        if (ev.key === 'Enter' || ev.key === ' ') {
          ev.preventDefault();
          focusStand(i, { allowBurst: true, scrollSync: true });
        }
      });
      svg.appendChild(btn);
    });

    compassEl.appendChild(svg);

    if (mobileNavEl) {
      mobileNavEl.innerHTML = '';
      cards.forEach((card, i) => {
        const pill = document.createElement('button');
        pill.type = 'button';
        pill.className = 'mobile-stand-pill';
        pill.setAttribute('role', 'tab');
        pill.setAttribute('aria-label', `Mở Stand ${card.roman}: ${card.titleEn}`);
        pill.style.setProperty('--v-accent', card.accentHex);
        pill.textContent = card.roman;
        pill.addEventListener('click', () => {
          focusStand(i, { allowBurst: true, scrollSync: false });
        });
        mobileNavEl.appendChild(pill);
      });
    }
  }

  function renderCarousel() {
    if (!carouselEl) return;
    carouselEl.innerHTML = '';

    cards.forEach((card, index) => {
      const isFlipped = flippedSet.has(card.id);
      const el = document.createElement('div');
      el.setAttribute('role', 'button');
      el.setAttribute('tabindex', '0');
      el.className = 'tarot-card tarot-card--star' + (isFlipped ? ' is-flipped' : '');
      el.style.setProperty('--card-accent', card.accentHex);
      el.style.setProperty('--card-accent-glow', card.accentGlow);
      el.style.setProperty('--char-scale', String(card.charScale ?? 1.04));
      el.style.setProperty('--char-y', `${card.charOffsetY ?? 0}px`);
      el.setAttribute('data-card-id', card.id);
      el.setAttribute('data-cursor-lock', '');
      el.setAttribute('aria-label', `${card.roman} ${card.arcana} — ${card.titleEn}`);

      el.innerHTML = `
        <div class="card-flipper">
          <div class="card-face card-face--back">
            <img class="card-back-art" src="./images/gacha-back.webp" alt="" aria-hidden="true" loading="eager" />
            <div class="card-back-top">
              <span class="card-roman">${card.roman}</span>
              <span class="rarity-badge">${card.rarityCode}</span>
            </div>
            <div class="card-back-bottom">
              <span class="card-arcana" translate="no">${card.arcana}</span>
              <span class="card-title-vi">${card.titleEn}</span>
              <span class="card-flip-cta">CLICK TO SUMMON</span>
            </div>
            <div class="card-dim-overlay" aria-hidden="true"></div>
          </div>

          <div class="card-face card-face--front">
            <div class="card-frame">
              <div class="card-foil" aria-hidden="true"></div>
              <div class="card-frame__top">
                <div class="card-top-left">
                  <span class="card-roman">${card.roman}</span>
                  <button type="button" class="card-replay-btn" aria-label="Xem lại hiệu ứng mở thẻ" data-cursor-lock>
                    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                      <path d="M21 12a9 9 0 1 1-3-6.7L21 8" />
                      <polyline points="21 3 21 8 16 8" />
                    </svg>
                  </button>
                </div>

                <div class="rarity-wrap">
                  <button type="button" class="rarity-badge" aria-label="Giám định cấp độ ${card.rarityName}" data-cursor-lock>
                    ${card.rarityCode}
                  </button>
                  <div class="rarity-tooltip" role="tooltip">
                    <span class="rarity-tooltip__tier">${card.rarityName}</span>
                    <span class="rarity-tooltip__desc">${card.rarityDesc}</span>
                  </div>
                </div>
              </div>
            </div>
            <div class="card-character-wrap" aria-hidden="true">
              <img class="card-character" src="${card.characterImg}" alt="" loading="eager" />
            </div>
            <span class="card-sfx" aria-hidden="true" translate="no">${card.sfxText}</span>
            <div class="card-plaque">
              <span class="card-arcana" translate="no">${card.arcana}</span>
              <span class="card-title-vi">${card.titleEn}</span>
              <span class="card-sub-vi">${card.subtitleEn}</span>
            </div>
            <div class="card-dim-overlay" aria-hidden="true"></div>
          </div>
        </div>
      `;

      const rarityBtn = el.querySelector('.rarity-wrap .rarity-badge');
      rarityBtn?.addEventListener('pointerenter', () => animeFx?.playRarityPing());
      rarityBtn?.addEventListener('click', (e) => {
        e.stopPropagation();
        animeFx?.playRarityPing();
      });

      const replayBtn = el.querySelector('.card-replay-btn');
      replayBtn?.addEventListener('click', (e) => {
        e.stopPropagation();
        el.classList.remove('is-flipped');
        void el.offsetWidth;
        triggerCardBurst(index, el, true);
      });

      el.addEventListener('pointerenter', () => {
        if (stageMode === 'focus' && index === activeIdx && el.classList.contains('is-flipped')) {
          if (ambientImg && ambientBackdrop) {
            ambientImg.src = card.characterImg;
            ambientBackdrop.classList.add('is-active');
          }
        }
      });

      el.addEventListener('pointermove', (e) => {
        if (stageMode !== 'focus' || index !== activeIdx) return;
        const rect = el.getBoundingClientRect();
        if (!rect.width || !rect.height) return;
        el.style.setProperty('--px', (((e.clientX - rect.left) / rect.width - 0.5) * 2).toFixed(3));
        el.style.setProperty('--py', (((e.clientY - rect.top) / rect.height - 0.5) * 2).toFixed(3));
      });

      el.addEventListener('pointerleave', () => {
        el.style.setProperty('--px', '0');
        el.style.setProperty('--py', '0');
        ambientBackdrop?.classList.remove('is-active');
      });

      const activateCard = () => {
        if (stageMode === 'overview' || index !== activeIdx) {
          focusStand(index, { allowBurst: true, scrollSync: true });
        } else if (!el.classList.contains('is-flipped')) {
          triggerCardBurst(index, el, true);
        }
      };

      el.addEventListener('click', activateCard);
      el.addEventListener('keydown', (e) => {
        if (e.target === el && (e.key === 'Enter' || e.key === ' ')) {
          e.preventDefault();
          activateCard();
        }
      });

      carouselEl.appendChild(el);
    });

    cachedCardEls = [...carouselEl.querySelectorAll('.tarot-card')];
    cardStates = cachedCardEls.map(() => ({ x: 0, y: 0, s: 0.43, ready: false }));
    renderMiniPentagramCompass();
    updateCarouselCache();
    syncPentagramMeta();
    updateProgress();
    if (window.innerWidth <= 900) {
      focusStand(0, { allowBurst: false, scrollSync: false });
    }
  }

  window.addEventListener('keydown', (e) => {
    if (isQuickRead || e.target instanceof HTMLInputElement || e.target instanceof HTMLTextAreaElement) return;
    if (e.key === 'ArrowLeft') focusStand(activeIdx - 1, { allowBurst: true, scrollSync: true });
    else if (e.key === 'ArrowRight') focusStand(activeIdx + 1, { allowBurst: true, scrollSync: true });
    else if (e.key === 'Escape' && stageMode === 'focus') enterOverview({ scrollSync: true });
  });

  window.addEventListener('resize', () => {
    syncPentagramLayout();
  }, { passive: true });

  // Touch swipe navigation & gyroscope holographic foil tilt on mobile
  if (window.matchMedia?.('(pointer: coarse)').matches && 'DeviceOrientationEvent' in window) {
    window.addEventListener(
      'deviceorientation',
      (e) => {
        if (isQuickRead || stageMode !== 'focus') return;
        const activeEl = cachedCardEls[activeIdx];
        if (!activeEl || !activeEl.classList.contains('is-flipped')) return;
        const gamma = typeof e.gamma === 'number' ? e.gamma : 0;
        const beta = typeof e.beta === 'number' ? e.beta - 45 : 0;
        const px = Math.max(-1, Math.min(1, gamma / 30));
        const py = Math.max(-1, Math.min(1, beta / 30));
        activeEl.style.setProperty('--px', px.toFixed(3));
        activeEl.style.setProperty('--py', py.toFixed(3));
      },
      { passive: true }
    );
  }

  if (carouselEl) {
    let swipeStartX = 0;
    let swipeStartY = 0;
    let swiping = false;
    carouselEl.addEventListener('touchstart', (e) => {
      if (isQuickRead || !e.touches?.length) return;
      swipeStartX = e.touches[0].clientX;
      swipeStartY = e.touches[0].clientY;
      swiping = true;
    }, { passive: true });
    carouselEl.addEventListener('touchend', (e) => {
      if (!swiping || isQuickRead || !e.changedTouches?.length) return;
      swiping = false;
      const dx = e.changedTouches[0].clientX - swipeStartX;
      const dy = e.changedTouches[0].clientY - swipeStartY;
      if (Math.abs(dx) > 40 && Math.abs(dx) > Math.abs(dy) * 1.2) {
        if (dx < 0) focusStand(activeIdx + 1, { allowBurst: true, scrollSync: false });
        else focusStand(activeIdx - 1, { allowBurst: true, scrollSync: false });
      }
    }, { passive: true });
  }

  heroRsvpBtn?.addEventListener('click', () => {
    if (isQuickRead) {
      const rsvpArticle = quickViewEl?.querySelector('[data-card-id="made-in-heaven"]');
      if (rsvpArticle) {
        rsvpArticle.scrollIntoView({ behavior: 'smooth', block: 'start' });
        window.setTimeout(() => {
          rsvpArticle.querySelector('input[name="name"]')?.focus({ preventScroll: true });
        }, 450);
      }
      return;
    }
    const rsvpIdx = cards.findIndex((c) => c.id === 'made-in-heaven');
    if (rsvpIdx < 0) return;
    if (window.innerWidth <= 900) {
      focusStand(rsvpIdx, { allowBurst: true, scrollSync: false });
      window.setTimeout(() => {
        floatingInfoEl?.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }, 120);
      return;
    }
    focusStand(rsvpIdx, { allowBurst: true, scrollSync: true });
  });

  // ---------------------------------------------------------
  // Quick-Read All Mode
  // ---------------------------------------------------------
  function renderQuickReadAll() {
    if (!quickViewEl) return;
    quickViewEl.innerHTML = '';
    for (const card of cards) {
      const article = document.createElement('article');
      article.className = 'quick-read-card';
      article.setAttribute('data-card-id', card.id);
      article.style.setProperty('--card-accent', card.accentHex);

      const head = document.createElement('div');
      head.className = 'quick-read-card__head';
      head.innerHTML = `
        <div>
          <p style="margin:0;font-family:var(--font-mono);font-size:var(--text-xs);color:${card.accentHex};">${card.roman} · ${card.arcana} · [${card.rarityName}]</p>
          <h3 style="margin:2px 0 0;font-family:var(--font-display);font-size:1.5rem;">${card.titleEn}</h3>
        </div>
        <span style="font-family:var(--font-mono);font-size:var(--text-xs);color:var(--ink-muted);">${card.characterName}</span>
      `;
      const body = document.createElement('div');
      buildCardContent(card.id, body);
      article.append(head, body);
      quickViewEl.appendChild(article);
    }
  }

  quickToggleBtn?.addEventListener('click', () => {
    isQuickRead = !isQuickRead;
    quickToggleBtn.setAttribute('aria-pressed', isQuickRead ? 'true' : 'false');
    quickToggleBtn.querySelector('span').textContent = isQuickRead ? 'Quay lại Ngôi sao' : 'Đọc nhanh';
    if (carouselWrapEl) carouselWrapEl.hidden = isQuickRead;
    if (quickViewEl) {
      if (isQuickRead) renderQuickReadAll();
      else quickViewEl.innerHTML = '';
      quickViewEl.hidden = !isQuickRead;
    }
    document.getElementById('chapter-stands')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
  });

  // ---------------------------------------------------------
  // Selectable 5-Stand VIP Pass Generator (PNG Export)
  // ---------------------------------------------------------
  function loadStandImage(url) {
    if (standImageCache.has(url)) return Promise.resolve(standImageCache.get(url));
    return new Promise((resolve) => {
      const img = new Image();
      img.crossOrigin = 'anonymous';
      img.onload = () => {
        standImageCache.set(url, img);
        resolve(img);
      };
      img.onerror = () => resolve(null);
      img.src = url;
    });
  }

  async function drawVipPass(guestName) {
    if (!vipCanvas) return;
    if (document.fonts?.ready) await document.fonts.ready;
    const ctx = vipCanvas.getContext('2d');
    if (!ctx) return;

    const chosen = cards.find((c) => c.id === selectedVipStandId) || cards[0];
    const accent = chosen?.accentHex || '#E8C56E';
    const w = vipCanvas.width;
    const h = vipCanvas.height;

    ctx.fillStyle = '#0D0C17';
    ctx.fillRect(0, 0, w, h);

    const grad = ctx.createLinearGradient(0, 0, w, h);
    grad.addColorStop(0, 'rgba(167, 139, 250, 0.22)');
    grad.addColorStop(0.55, 'rgba(13, 12, 23, 0.1)');
    grad.addColorStop(1, chosen?.accentGlow || 'rgba(232, 197, 110, 0.28)');
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, w, h);

    ctx.save();
    ctx.translate(w - 190, h / 2 + 12);
    ctx.strokeStyle = 'rgba(232, 197, 110, 0.35)';
    ctx.lineWidth = 2;
    ctx.beginPath();
    for (let i = 0; i < 16; i++) {
      const r = i % 2 === 0 ? 150 : 54;
      const ang = (i * Math.PI) / 8 - Math.PI / 2;
      const sx = Math.cos(ang) * r;
      const sy = Math.sin(ang) * r;
      if (i === 0) ctx.moveTo(sx, sy);
      else ctx.lineTo(sx, sy);
    }
    ctx.closePath();
    ctx.fillStyle = 'rgba(232, 197, 110, 0.06)';
    ctx.fill();
    ctx.stroke();
    ctx.restore();

    if (chosen?.characterImg) {
      const img = await loadStandImage(chosen.characterImg);
      if (img) {
        const targetH = h - 54;
        const scale = targetH / img.naturalHeight;
        const drawW = img.naturalWidth * scale;
        const drawX = w - drawW - 36;
        const drawY = h - targetH - 22;
        ctx.save();
        ctx.shadowColor = accent;
        ctx.shadowBlur = 24;
        ctx.drawImage(img, drawX, drawY, drawW, targetH);
        ctx.restore();
      }
    }

    ctx.strokeStyle = accent;
    ctx.lineWidth = 4;
    ctx.strokeRect(18, 18, w - 36, h - 36);
    ctx.strokeStyle = 'rgba(239, 236, 230, 0.25)';
    ctx.lineWidth = 1.5;
    ctx.strokeRect(30, 30, w - 60, h - 60);

    ctx.fillStyle = accent;
    ctx.font = '700 18px "JetBrains Mono", monospace';
    ctx.fillText(`ARCANA K28 // ${chosen?.rarityName || 'STAND PASS'}`, 56, 78);

    ctx.fillStyle = '#EFECE6';
    ctx.font = '700 50px "Cormorant Garamond", Georgia, serif';
    ctx.fillText(guestName || 'A3K28 FRIEND', 56, 178, w - 380);

    ctx.fillStyle = accent;
    ctx.font = '600 20px "JetBrains Mono", monospace';
    ctx.fillText(chosen?.arcana || 'CATCH THE MEMORY', 56, 222, w - 380);

    ctx.strokeStyle = 'rgba(194, 192, 212, 0.3)';
    ctx.beginPath();
    ctx.moveTo(56, 258);
    ctx.lineTo(w - 360, 258);
    ctx.stroke();

    ctx.fillStyle = '#C2C0D4';
    ctx.font = '500 20px "Be Vietnam Pro", sans-serif';
    const cleanDate = (data.event?.displayDate || '27/12/2026').replace(/\u00A0/g, ' ');
    ctx.fillText(`${cleanDate} · ${data.event?.displayTime || '08:30 — 11:30'}`, 56, 310, w - 380);
    ctx.fillText(data.event?.venueName || 'THPT Phan Huy Chú — Đống Đa', 56, 348, w - 380);

    ctx.fillStyle = '#E8C56E';
    ctx.font = '600 17px "JetBrains Mono", monospace';
    ctx.fillText(`TO BE CONTINUED ▸ ${(data.host?.name || 'NGO QUANG THANH HUNG').toUpperCase()}`, 56, 444, w - 360);
  }

  function renderVipPicker() {
    if (!vipPicker) return;
    vipPicker.innerHTML = '';
    for (const card of cards) {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'vip-stand-pill' + (card.id === selectedVipStandId ? ' is-selected' : '');
      btn.style.setProperty('--pill-accent', card.accentHex);
      btn.setAttribute('role', 'radio');
      btn.setAttribute('aria-checked', card.id === selectedVipStandId ? 'true' : 'false');
      btn.setAttribute('data-cursor-lock', '');
      btn.innerHTML = `<img src="${card.characterImg}" alt="" /><span>${card.rarityCode}</span>`;
      btn.addEventListener('click', () => {
        selectedVipStandId = card.id;
        animeFx?.playRarityPing();
        vipPicker.querySelectorAll('.vip-stand-pill').forEach((el) => {
          const active = el === btn;
          el.classList.toggle('is-selected', active);
          el.setAttribute('aria-checked', active ? 'true' : 'false');
        });
        drawVipPass(vipNameInput?.value.trim() || '');
      });
      vipPicker.appendChild(btn);
    }
  }

  function unlockVipPass(prefillName = '') {
    if (vipNameInput && prefillName) vipNameInput.value = prefillName;
    drawVipPass((vipNameInput?.value || prefillName || '').trim());
  }

  function scrollToVipPass() {
    vipWrap?.scrollIntoView({ behavior: 'smooth', block: 'center' });
  }

  vipNameInput?.addEventListener('input', () => {
    drawVipPass(vipNameInput.value.trim());
  });

  vipDownloadBtn?.addEventListener('click', () => {
    if (!vipCanvas) return;
    animeFx?.playUnlockChime();
    const guestRaw = vipNameInput?.value.trim() || '';
    if (vipStatusEl) {
      if (!guestRaw) {
        vipStatusEl.textContent = 'Mẹo: Bạn có thể nhập tên ở ô bên trên để in lên thẻ (đang tải bản mặc định A3K28 FRIEND).';
        vipStatusEl.hidden = false;
      } else {
        vipStatusEl.textContent = `✓ Đã xuất thẻ Stand Pass K28 cho ${guestRaw}.`;
        vipStatusEl.hidden = false;
      }
    }

    const fileName = `Stand-Pass-K28-${selectedVipStandId || 'vip'}.png`;
    const isTouch = window.matchMedia?.('(pointer: coarse)').matches || /iPhone|iPad|iPod|Android/i.test(navigator.userAgent);

    const fallbackDownload = (blobOrUrl, isBlob) => {
      const url = isBlob ? URL.createObjectURL(blobOrUrl) : blobOrUrl;
      const link = document.createElement('a');
      link.download = fileName;
      link.href = url;
      document.body.appendChild(link);
      link.click();
      link.remove();
      if (isBlob) window.setTimeout(() => URL.revokeObjectURL(url), 4000);
    };

    if (vipCanvas.toBlob) {
      vipCanvas.toBlob(async (blob) => {
        if (!blob) {
          fallbackDownload(vipCanvas.toDataURL('image/png'), false);
          return;
        }
        if (isTouch && navigator.canShare && typeof File !== 'undefined') {
          try {
            const file = new File([blob], fileName, { type: 'image/png' });
            if (navigator.canShare({ files: [file] })) {
              await navigator.share({ files: [file], title: 'Stand Pass K28' });
              return;
            }
          } catch (err) {
            if (err?.name === 'AbortError') return;
          }
        }
        fallbackDownload(blob, true);
      }, 'image/png');
    } else {
      fallbackDownload(vipCanvas.toDataURL('image/png'), false);
    }
  });

  const STAND_FORTUNES = {
    'the-world-over-heaven': 'Làm chủ thời gian: deadline nào rồi cũng khuất phục trước bạn.',
    'star-platinum-requiem': 'Ý chí rực lửa: cứ thẳng tiến như thế, cơ hội lớn đang chờ phía trước!',
    'silver-chariot-requiem': 'Điềm tĩnh & sắc bén: phong thái cực cuốn trong mọi khung hình kỷ yếu.',
    'wonder-of-u': 'Quy luật bất bại: càng cố bắt kịp bạn, khó khăn càng tự rẽ lối.',
    'made-in-heaven': 'Gia tốc bứt phá: mở ra chương mới rực rỡ ngay sau lễ tốt nghiệp!',
  };

  let gachaSpinning = false;
  vipGachaBtn?.addEventListener('click', () => {
    if (gachaSpinning || !cards.length || !vipPicker) return;
    gachaSpinning = true;
    vipGachaBtn.disabled = true;
    const pills = [...vipPicker.querySelectorAll('.vip-stand-pill')];
    const targetIdx = Math.floor(Math.random() * cards.length);
    const totalSteps = 12 + targetIdx;
    let step = 0;

    const runStep = () => {
      const idx = step % cards.length;
      pills.forEach((p, i) => {
        p.classList.toggle('is-selected', i === idx);
        p.setAttribute('aria-checked', i === idx ? 'true' : 'false');
      });
      animeFx?.playCarouselTick();

      if (step >= totalSteps) {
        const chosen = cards[targetIdx];
        selectedVipStandId = chosen.id;
        animeFx?.triggerCelebrationBurst();
        drawVipPass(vipNameInput?.value.trim() || '');
        if (vipFortuneEl) {
          const guest = vipNameInput?.value.trim();
          const line = STAND_FORTUNES[chosen.id] || 'Một hành trình rực rỡ đang chờ phía trước!';
          vipFortuneEl.textContent = `${guest ? `${guest} nhận được ` : 'Triệu hồi: '}${chosen.arcana} [${chosen.rarityCode}] — ${line}`;
          vipFortuneEl.hidden = false;
        }
        gachaSpinning = false;
        vipGachaBtn.disabled = false;
        return;
      }

      step += 1;
      const t = step / totalSteps;
      const delay = Math.round(68 + t * t * 170);
      window.setTimeout(runStep, delay);
    };
    runStep();
  });

  renderCarousel();
  renderVipPicker();
  drawVipPass(initialGuestName || '');

  return {
    unlockVipPass,
    scrollToVipPass,
  };
}

function renderStandRadar(svg, pillsWrap, noteEl, standProfile) {
  if (!svg || !standProfile?.stats?.length) return;
  const stats = standProfile.stats.slice(0, 6);
  const cx = 250;
  const cy = 190;
  const maxR = 104;
  const n = stats.length;
  const ns = 'http://www.w3.org/2000/svg';

  const mk = (tag, attrs) => {
    const el = document.createElementNS(ns, tag);
    for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, String(v));
    return el;
  };

  [0.25, 0.5, 0.75, 1.0].forEach((ratio) => {
    const pts = stats
      .map((_, i) => {
        const ang = (Math.PI * 2 * i) / n - Math.PI / 2;
        return `${(cx + Math.cos(ang) * maxR * ratio).toFixed(1)},${(cy + Math.sin(ang) * maxR * ratio).toFixed(1)}`;
      })
      .join(' ');
    svg.appendChild(mk('polygon', { points: pts, class: 'radar-ring' }));
  });

  const polyPts = [];
  stats.forEach((st, i) => {
    const ang = (Math.PI * 2 * i) / n - Math.PI / 2;
    svg.appendChild(
      mk('line', {
        x1: cx,
        y1: cy,
        x2: (cx + Math.cos(ang) * maxR).toFixed(1),
        y2: (cy + Math.sin(ang) * maxR).toFixed(1),
        class: 'radar-axis',
      })
    );
    const valR = Math.max(0.2, Math.min(1, (st.value || 80) / 100));
    polyPts.push(`${(cx + Math.cos(ang) * maxR * valR).toFixed(1)},${(cy + Math.sin(ang) * maxR * valR).toFixed(1)}`);

    const lx = cx + Math.cos(ang) * (maxR + 28);
    const ly = cy + Math.sin(ang) * (maxR + 28);
    const anchor = Math.cos(ang) > 0.25 ? 'start' : Math.cos(ang) < -0.25 ? 'end' : 'middle';

    const rTxt = mk('text', { x: lx.toFixed(1), y: (ly - 4).toFixed(1), 'text-anchor': anchor, class: 'radar-rank' });
    rTxt.textContent = `[${st.rank}]`;
    const lTxt = mk('text', { x: lx.toFixed(1), y: (ly + 12).toFixed(1), 'text-anchor': anchor, class: 'radar-label' });
    lTxt.textContent = st.shortLabel || st.label;
    svg.append(rTxt, lTxt);
  });

  svg.appendChild(mk('polygon', { points: polyPts.join(' '), class: 'radar-poly' }));

  const formatNote = (st) => `${st.label} [${st.rank}]: ${st.note}`;
  if (noteEl) noteEl.textContent = formatNote(stats[0]);

  if (pillsWrap) {
    stats.forEach((st, idx) => {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'stat-pill' + (idx === 0 ? ' is-active' : '');
      btn.setAttribute('data-cursor-lock', '');
      btn.innerHTML = `<span class="stat-pill__rank"></span><span></span>`;
      btn.querySelector('.stat-pill__rank').textContent = st.rank;
      btn.querySelectorAll('span')[1].textContent = st.label;
      btn.addEventListener('click', () => {
        pillsWrap.querySelectorAll('.stat-pill').forEach((p) => p.classList.remove('is-active'));
        btn.classList.add('is-active');
        if (noteEl) noteEl.textContent = formatNote(st);
      });
      pillsWrap.appendChild(btn);
    });
  }
}

function startCountdown(isoDate, { animeFx, world3d } = {}) {
  const wrapEl = document.getElementById('countdown-cosmic');
  const toastEl = document.getElementById('timestop-toast');
  const daysEl = document.getElementById('cd-days');
  const hoursEl = document.getElementById('cd-hours');
  const minsEl = document.getElementById('cd-mins');
  const secsEl = document.getElementById('cd-secs');
  if (!daysEl || !isoDate) return;
  const targetMs = new Date(isoDate).getTime();
  if (Number.isNaN(targetMs)) return;

  const pad = (v) => String(Math.max(0, v)).padStart(2, '0');
  let timer = 0;
  let isTimeStopped = false;
  let cooldownUntil = 0;
  const update = () => {
    if (isTimeStopped) return;
    const diff = targetMs - Date.now();
    if (diff <= 0) {
      if (wrapEl) {
        const isLive = Date.now() < targetMs + 3 * 3600 * 1000;
        wrapEl.innerHTML = `<p class="countdown-live-msg">${
          isLive
            ? '✦ Buổi lễ kỷ yếu A3K28 đang diễn ra! ✦'
            : '✦ Cảm ơn A3K28 đã cùng nhau lưu giữ thanh xuân! ✦'
        }</p>`;
      }
      if (timer) window.clearInterval(timer);
      return;
    }
    const totalSec = Math.floor(diff / 1000);
    daysEl.textContent = pad(Math.floor(totalSec / 86400));
    hoursEl.textContent = pad(Math.floor((totalSec % 86400) / 3600));
    minsEl.textContent = pad(Math.floor((totalSec % 3600) / 60));
    secsEl.textContent = pad(totalSec % 60);
  };
  update();
  if (targetMs > Date.now()) {
    timer = window.setInterval(update, 1000);
  }

  // Easter egg: Click countdown to trigger subtle "THE WORLD" 1.5s Time Stop!
  wrapEl?.addEventListener('click', () => {
    if (isTimeStopped || Date.now() < cooldownUntil || targetMs <= Date.now()) return;
    isTimeStopped = true;
    cooldownUntil = Date.now() + 2600;
    animeFx?.playTimeStop?.();
    world3d?.setTimeFrozen?.(true);
    document.body.classList.add('is-time-stopped');
    if (toastEl) toastEl.hidden = false;
    window.setTimeout(() => {
      isTimeStopped = false;
      document.body.classList.remove('is-time-stopped');
      world3d?.setTimeFrozen?.(false);
      if (toastEl) toastEl.hidden = true;
      update();
    }, 1500);
  });
}

function setupCopyLinkButton() {
  const btn = document.getElementById('btn-copy-link');
  if (!btn) return;
  btn.addEventListener('click', async () => {
    const url = window.location.href.split('#')[0];
    const span = btn.querySelector('span');
    try {
      await navigator.clipboard.writeText(url);
      if (span) span.textContent = '✓ Đã sao chép link!';
    } catch {
      if (span) span.textContent = url;
    }
    window.setTimeout(() => {
      if (span) span.textContent = 'Sao chép link thiệp';
    }, 2600);
  });
}
