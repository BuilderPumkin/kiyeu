import { initReticleCursor } from './reticleCursor.js';
import { initRippleBackground } from './rippleBackground.js';
import { createAnimeFx } from './animeFx.js';
import { createRsvpService } from './rsvpService.js';
import { initTarotDeck } from './tarotDeck.js';
import { initWorld3D } from './world3d.js';
import { initStoryTimeline } from './storyTimeline.js';

async function bootstrap() {
  let invitationData;
  try {
    const res = await fetch('./data/invitation.json');
    if (!res.ok) throw new Error('Failed to load invitation.json');
    invitationData = await res.json();
  } catch (err) {
    console.error(err);
    return;
  }

  initReticleCursor();
  const rippleBg = initRippleBackground();
  const animeFx = createAnimeFx();

  const loaderEl = document.getElementById('cosmic-loader');
  const loaderBar = document.getElementById('cosmic-loader-bar');
  let loaderClosed = false;
  const finishLoader = () => {
    if (loaderClosed || !loaderEl) return;
    loaderClosed = true;
    if (loaderBar) loaderBar.style.width = '100%';
    loaderEl.classList.add('is-done');
    window.setTimeout(() => {
      loaderEl.hidden = true;
    }, 460);
  };
  const loaderSafetyTimer = window.setTimeout(finishLoader, 3200);

  const world3d = initWorld3D({
    onLoadProgress(loaded, total) {
      const pct = total > 0 ? Math.min(100, Math.round((loaded / total) * 100)) : 100;
      if (loaderBar) loaderBar.style.width = `${pct}%`;
      if (loaded >= total) {
        window.clearTimeout(loaderSafetyTimer);
        window.setTimeout(finishLoader, 180);
      }
    },
  });
  if (!world3d) {
    window.clearTimeout(loaderSafetyTimer);
    finishLoader();
  }

  const storyTimeline = initStoryTimeline(world3d);

  // Sync Three.js Arcane Ring rotation & rim lighting with Tarot Carousel
  window.addEventListener('stand-carousel-change', (e) => {
    const { index, accentHex } = e.detail || {};
    world3d?.onCarouselRotate(index ?? 0, accentHex);
  });

  // Sync Three.js 3D shockwave pulse with Option B Summon Explosion
  window.addEventListener('stand-summon-burst', (e) => {
    const { accentHex } = e.detail || {};
    world3d?.triggerSummonShockwave(accentHex);
  });

  const urlGuestName = (new URLSearchParams(window.location.search).get('name') || '').trim().slice(0, 40);

  let deckController = null;
  const rsvpService = createRsvpService(invitationData.rsvp, {
    animeFx,
    initialGuestName: urlGuestName,
    onGuestSubmitted: (entry) => {
      deckController?.unlockVipPass(entry.name);
    },
    onViewVip: () => {
      deckController?.scrollToVipPass();
    },
  });

  deckController = initTarotDeck({
    data: invitationData,
    animeFx,
    rsvpService,
    world3d,
    initialGuestName: urlGuestName,
  });

  // [OVERRIDE: UI-14] Always run user-initiated 3D scroll storytelling & Option B card VFX
  // even when Windows has window animations disabled (MinAnimate=0 reports prefers-reduced-motion).
  document.body.classList.remove('is-fx-reduced');
  rippleBg.setReduced(false);
  animeFx.setReduced(false);
  storyTimeline.setReduced(false);
}

bootstrap();
