/**
 * Custom 4-Corner Bracket Reticle Cursor (Desktop pointer: fine)
 * - Center dot tracks pointer instantaneously and hides over text inputs so it never obscures typing.
 * - Rounded-corner hollow frame deletes exact middle 1/3 of every edge.
 * - Idle convergence sleep: stops RAF & DOM writes completely when converged, waking on pointer/scroll/resize.
 */
export function initReticleCursor() {
  const finePointer = window.matchMedia('(hover: hover) and (pointer: fine)');
  if (!finePointer.matches) return { destroy() {} };

  const layer = document.getElementById('reticle-layer');
  const svg = document.getElementById('reticle-svg');
  const dot = document.getElementById('reticle-dot');
  const tl = document.getElementById('reticle-tl');
  const tr = document.getElementById('reticle-tr');
  const br = document.getElementById('reticle-br');
  const bl = document.getElementById('reticle-bl');

  if (!layer || !svg || !dot || !tl || !tr || !br || !bl) {
    return { destroy() {} };
  }

  document.body.classList.add('has-reticle-cursor');

  const BASE_SIZE = 44;
  const LOCK_PAD = 12;
  const PRESS_SHRINK = 6;
  const DOT_MARGIN = 7;

  let mouseX = window.innerWidth / 2;
  let mouseY = window.innerHeight / 2;
  let fx = mouseX;
  let fy = mouseY;
  let curW = BASE_SIZE;
  let curH = BASE_SIZE;
  let pressed = false;
  let visible = false;
  let lockedEl = null;
  let rafId = null;
  let lastTime = performance.now();
  let dirty = true;
  let followFrames = 0;

  const TARGET_SELECTOR =
    '[data-cursor-lock], [role="button"], button:not(:disabled), a[href], input, select, textarea, .radio-card, .stat-pill';

  function updateCornerPaths(w, h) {
    const segW = Math.max(4, w / 3);
    const segH = Math.max(4, h / 3);
    const r = Math.min(6, segW * 0.65, segH * 0.65);

    svg.setAttribute('width', w.toFixed(1));
    svg.setAttribute('height', h.toFixed(1));
    svg.setAttribute('viewBox', `0 0 ${w.toFixed(1)} ${h.toFixed(1)}`);

    tl.setAttribute('d', `M ${segW.toFixed(1)} 0 H ${r.toFixed(1)} Q 0 0 0 ${r.toFixed(1)} V ${segH.toFixed(1)}`);
    tr.setAttribute('d', `M ${(w - segW).toFixed(1)} 0 H ${(w - r).toFixed(1)} Q ${w.toFixed(1)} 0 ${w.toFixed(1)} ${r.toFixed(1)} V ${segH.toFixed(1)}`);
    br.setAttribute('d', `M ${w.toFixed(1)} ${(h - segH).toFixed(1)} V ${(h - r).toFixed(1)} Q ${w.toFixed(1)} ${h.toFixed(1)} ${(w - r).toFixed(1)} ${h.toFixed(1)} H ${(w - segW).toFixed(1)}`);
    bl.setAttribute('d', `M ${segW.toFixed(1)} ${h.toFixed(1)} H ${r.toFixed(1)} Q 0 ${h.toFixed(1)} 0 ${(h - r).toFixed(1)} V ${(h - segH).toFixed(1)}`);
  }

  function resolveLockTarget(el) {
    if (!el || !(el instanceof Element)) return null;
    const target = el.closest(TARGET_SELECTOR);
    if (!target || target.matches(':disabled')) return null;
    if (document.body.classList.contains('is-modal-open') && !target.closest('#spread-backdrop')) {
      return null;
    }
    return target;
  }

  function wake(forceDirty = false, extraFrames = 0) {
    if (forceDirty) dirty = true;
    if (extraFrames > followFrames) followFrames = extraFrames;
    if (!rafId && visible) {
      lastTime = performance.now();
      rafId = window.requestAnimationFrame(tick);
    }
  }

  function onPointerMove(e) {
    mouseX = e.clientX;
    mouseY = e.clientY;
    dot.style.transform = `translate3d(${mouseX}px, ${mouseY}px, 0) scale(${pressed ? 0.75 : 1})`;

    const onTextField = e.target instanceof Element && Boolean(e.target.closest('input[type="text"], textarea'));
    layer.classList.toggle('is-text-field', onTextField);

    const nextLock = resolveLockTarget(e.target);
    if (nextLock !== lockedEl) {
      lockedEl = nextLock;
      layer.classList.toggle('is-locked', Boolean(lockedEl));
      if (lockedEl) {
        const accent = getComputedStyle(lockedEl).getPropertyValue('--card-accent').trim();
        if (accent) layer.style.setProperty('--card-accent', accent);
      } else {
        layer.style.removeProperty('--card-accent');
      }
    }

    if (!visible) {
      visible = true;
      fx = mouseX;
      fy = mouseY;
      layer.classList.add('is-visible');
    }
    wake(true);
  }

  function onPointerDown() {
    pressed = true;
    layer.classList.add('is-pressed');
    dot.style.transform = `translate3d(${mouseX}px, ${mouseY}px, 0) scale(0.75)`;
    wake(true);
  }

  function onPointerUp() {
    pressed = false;
    layer.classList.remove('is-pressed');
    dot.style.transform = `translate3d(${mouseX}px, ${mouseY}px, 0) scale(1)`;
    wake(true, 36);
  }

  function onPointerLeave() {
    visible = false;
    lockedEl = null;
    layer.classList.remove('is-visible', 'is-locked', 'is-text-field');
    if (rafId) {
      window.cancelAnimationFrame(rafId);
      rafId = null;
    }
  }

  function tick(now) {
    rafId = null;
    if (!visible) return;

    const dt = Math.min(0.05, Math.max(0.001, (now - lastTime) / 1000));
    lastTime = now;

    if (followFrames > 0) {
      followFrames--;
      const hovered = document.elementFromPoint(mouseX, mouseY);
      const nextLock = resolveLockTarget(hovered);
      if (nextLock !== lockedEl) {
        lockedEl = nextLock;
        layer.classList.toggle('is-locked', Boolean(lockedEl));
      }
    }

    let targetX = mouseX;
    let targetY = mouseY;
    let targetW = BASE_SIZE - (pressed ? PRESS_SHRINK : 0);
    let targetH = BASE_SIZE - (pressed ? PRESS_SHRINK : 0);

    if (lockedEl && document.contains(lockedEl)) {
      const modalOpen = document.body.classList.contains('is-modal-open');
      if (modalOpen && !lockedEl.closest('#spread-backdrop')) {
        lockedEl = null;
        layer.classList.remove('is-locked');
        layer.style.removeProperty('--card-accent');
      }
    }

    if (lockedEl && document.contains(lockedEl)) {
      const rect = lockedEl.getBoundingClientRect();
      if (rect.width > 0 && rect.height > 0) {
        targetX = rect.left + rect.width / 2;
        targetY = rect.top + rect.height / 2;
        const shrink = pressed ? PRESS_SHRINK : 0;
        targetW = Math.max(28, rect.width + LOCK_PAD - shrink);
        targetH = Math.max(28, rect.height + LOCK_PAD - shrink);
      } else {
        lockedEl = null;
        layer.classList.remove('is-locked');
      }
    }

    const posDiff = Math.abs(targetX - fx) + Math.abs(targetY - fy);
    const sizeDiff = Math.abs(targetW - curW) + Math.abs(targetH - curH);

    if (posDiff <= 0.08 && sizeDiff <= 0.08 && !dirty && followFrames <= 0) {
      // Converged — sleep until next input event!
      return;
    }

    const posEase = 1 - Math.exp(-15 * dt);
    const sizeEase = 1 - Math.exp(-17 * dt);

    fx += (targetX - fx) * posEase;
    fy += (targetY - fy) * posEase;
    curW += (targetW - curW) * sizeEase;
    curH += (targetH - curH) * sizeEase;

    if (!lockedEl) {
      const maxDx = Math.max(4, curW / 2 - DOT_MARGIN);
      const maxDy = Math.max(4, curH / 2 - DOT_MARGIN);
      if (fx - mouseX > maxDx) fx = mouseX + maxDx;
      else if (fx - mouseX < -maxDx) fx = mouseX - maxDx;
      if (fy - mouseY > maxDy) fy = mouseY + maxDy;
      else if (fy - mouseY < -maxDy) fy = mouseY - maxDy;
    }

    updateCornerPaths(curW, curH);
    svg.style.transform = `translate3d(${(fx - curW / 2).toFixed(2)}px, ${(fy - curH / 2).toFixed(2)}px, 0)`;
    dirty = false;

    const rem = Math.abs(targetX - fx) + Math.abs(targetY - fy) + Math.abs(targetW - curW) + Math.abs(targetH - curH);
    if (rem > 0.08 || followFrames > 0) {
      rafId = window.requestAnimationFrame(tick);
    }
  }

  const onWake = () => wake(true);
  window.addEventListener('pointermove', onPointerMove, { passive: true });
  window.addEventListener('pointerdown', onPointerDown, { passive: true });
  window.addEventListener('pointerup', onPointerUp, { passive: true });
  window.addEventListener('scroll', onWake, { passive: true });
  window.addEventListener('resize', onWake, { passive: true });
  document.addEventListener('pointerleave', onPointerLeave);

  // Immediately release lock & wake cursor whenever modal opens/closes (even without mouse movement)
  const modalObs = new MutationObserver(() => {
    if (document.body.classList.contains('is-modal-open') && lockedEl && !lockedEl.closest('#spread-backdrop')) {
      lockedEl = null;
      layer.classList.remove('is-locked');
      layer.style.removeProperty('--card-accent');
      curW = BASE_SIZE;
      curH = BASE_SIZE;
      fx = mouseX;
      fy = mouseY;
      dirty = true;
      wake(false);
    }
  });
  modalObs.observe(document.body, { attributes: true, attributeFilter: ['class'] });

  return {
    destroy() {
      modalObs.disconnect();
      if (rafId) window.cancelAnimationFrame(rafId);
      window.removeEventListener('pointermove', onPointerMove);
      window.removeEventListener('pointerdown', onPointerDown);
      window.removeEventListener('pointerup', onPointerUp);
      window.removeEventListener('scroll', onWake);
      window.removeEventListener('resize', onWake);
      document.removeEventListener('pointerleave', onPointerLeave);
      document.body.classList.remove('has-reticle-cursor');
    },
  };
}
