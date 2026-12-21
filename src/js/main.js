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
  const world3d = initWorld3D();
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

  let deckController = null;
  const rsvpService = createRsvpService(invitationData.rsvp, {
    animeFx,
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
  });

  // [OVERRIDE: UI-14] Always run user-initiated 3D scroll storytelling & Option B card VFX
  // even when Windows has window animations disabled (MinAnimate=0 reports prefers-reduced-motion).
  document.body.classList.remove('is-fx-reduced');
  rippleBg.setReduced(false);
  animeFx.setReduced(false);
  storyTimeline.setReduced(false);
}

bootstrap();
