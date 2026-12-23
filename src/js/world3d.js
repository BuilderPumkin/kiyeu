import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';

const MODEL_PATHS = {
  arrow: './models/stand-arrow.glb',
  clockwork: './models/clockwork.glb',
  meteorite: './models/meteorite.glb',
  arcaneRing: './models/arcane-ring.glb',
  disc: './models/memory-disc.glb',
};

function createSoftDotTexture() {
  const size = 64;
  const c = document.createElement('canvas');
  c.width = size;
  c.height = size;
  const ctx = c.getContext('2d');
  const g = ctx.createRadialGradient(size / 2, size / 2, 0, size / 2, size / 2, size / 2);
  g.addColorStop(0, 'rgba(255, 250, 235, 1)');
  g.addColorStop(0.28, 'rgba(232, 197, 110, 0.72)');
  g.addColorStop(1, 'rgba(232, 197, 110, 0)');
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, size, size);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function normalizeModel(gltfScene, targetSize) {
  const root = new THREE.Group();
  const box = new THREE.Box3().setFromObject(gltfScene);
  const size = new THREE.Vector3();
  const center = new THREE.Vector3();
  box.getSize(size);
  box.getCenter(center);

  const maxDim = Math.max(size.x, size.y, size.z, 0.001);
  const s = targetSize / maxDim;
  gltfScene.scale.setScalar(s);
  gltfScene.position.sub(center.multiplyScalar(s));
  root.add(gltfScene);
  return root;
}

function collectMeshes(root) {
  const entries = [];
  root.traverse((obj) => {
    if (!obj.isMesh || !obj.material) return;
    const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
    mats.forEach((m) => {
      // Upgrade CD mirror material to authentic iridescent polycarbonate sheen
      if (m.name && m.name.includes('Iridescent_Mirror')) {
        const phys = new THREE.MeshPhysicalMaterial({
          name: m.name,
          color: new THREE.Color('#DCE6F7'),
          metalness: 0.94,
          roughness: 0.08,
          iridescence: 0.95,
          iridescenceIOR: 1.52,
          iridescenceThicknessMinimum: 180,
          iridescenceThicknessMaximum: 560,
          clearcoat: 1.0,
          clearcoatRoughness: 0.04,
          transparent: true,
          opacity: 1,
        });
        obj.material = Array.isArray(obj.material)
          ? obj.material.map((x) => (x === m ? phys : x))
          : phys;
        entries.push({ mat: phys, baseOpacity: 1 });
        return;
      }

      if (!m.userData._baseOpacityInit) {
        m.userData._baseOpacity = typeof m.opacity === 'number' ? m.opacity : 1;
        m.userData._wasTransparent = Boolean(m.transparent);
        m.userData._baseOpacityInit = true;
      }
      entries.push({ mat: m, baseOpacity: m.userData._baseOpacity });
    });
  });
  return entries;
}

/**
 * Fullscreen Three.js WebGL Storytelling World
 * Renders the 5 finalized Blender .glb models directly over the preserved
 * #06060B sparse cosmic starfield canvas with single ACES Filmic output.
 */
export function initWorld3D(options = {}) {
  const { onLoadProgress } = options || {};
  const canvas = document.getElementById('world-3d-canvas');
  if (!canvas) return null;

  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({
      canvas,
      alpha: true,
      antialias: true,
      powerPreference: 'high-performance',
    });
  } catch (err) {
    console.warn('[world3d] WebGL unavailable:', err);
    return null;
  }

  // Color management: linear working space -> single ACESFilmic ODT to sRGB (BASE-20/21)
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.24;
  renderer.setClearColor(0x000000, 0);
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.75));
  renderer.setSize(window.innerWidth, window.innerHeight, false);

  const scene = new THREE.Scene();

  // Crisp metallic PBR reflections via RoomEnvironment + PMREM
  const pmrem = new THREE.PMREMGenerator(renderer);
  const envTex = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environment = envTex;
  scene.environmentIntensity = 0.85;

  const camera = new THREE.PerspectiveCamera(40, window.innerWidth / Math.max(window.innerHeight, 1), 0.1, 100);
  camera.position.set(0, 0, 8.8);

  // 3-Point Studio + Back-Rim Cosmic Lighting (BASE-17 / BASE-18)
  const hemiLight = new THREE.HemisphereLight('#C6D0F8', '#141024', 0.58);
  scene.add(hemiLight);

  const keyLight = new THREE.DirectionalLight('#FFE7B8', 2.65);
  keyLight.position.set(5.2, 6.5, 6.8);
  scene.add(keyLight);

  const fillLight = new THREE.DirectionalLight('#7E8CFF', 1.25);
  fillLight.position.set(-6.2, -2.0, 4.2);
  scene.add(fillLight);

  const rimLight = new THREE.PointLight('#E8C56E', 22, 24, 1.4);
  rimLight.position.set(-2.5, 3.2, -3.5);
  scene.add(rimLight);

  const backRimLight = new THREE.DirectionalLight('#D8E4FF', 0.85);
  backRimLight.position.set(-2.5, 4.0, -6.5);
  scene.add(backRimLight);

  const targetRimColor = new THREE.Color('#E8C56E');
  const currentRimColor = new THREE.Color('#E8C56E');

  // Deeper Z-warp cosmic dust field (wraps seamlessly along Z while scrolling)
  const dustCount = 380;
  const dustPos = new Float32Array(dustCount * 3);
  for (let i = 0; i < dustCount; i++) {
    dustPos[i * 3] = (Math.random() - 0.5) * 24;
    dustPos[i * 3 + 1] = (Math.random() - 0.5) * 16;
    dustPos[i * 3 + 2] = Math.random() * 22 - 14;
  }
  const dustGeo = new THREE.BufferGeometry();
  dustGeo.setAttribute('position', new THREE.BufferAttribute(dustPos, 3));
  const dustMat = new THREE.PointsMaterial({
    size: 0.115,
    map: createSoftDotTexture(),
    transparent: true,
    opacity: 0.58,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    color: new THREE.Color('#E8D39E'),
  });
  const dustPoints = new THREE.Points(dustGeo, dustMat);
  scene.add(dustPoints);

  // Delicate 3D Summon Shockwave Ring (Option B explosion companion)
  const waveGeo = new THREE.RingGeometry(0.95, 1.0, 64);
  const waveMat = new THREE.MeshBasicMaterial({
    color: new THREE.Color('#E8C56E'),
    side: THREE.DoubleSide,
    transparent: true,
    opacity: 0,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
  });
  const shockwaveMesh = new THREE.Mesh(waveGeo, waveMat);
  shockwaveMesh.position.set(0, 0, 1.5);
  scene.add(shockwaveMesh);
  let shockwaveT = 0;
  let shockwaveActive = false;

  // Timeline-driven state proxies (synced to Master Timeline t=0.00!)
  const targets = {
    arrow: { x: 2.35, y: -0.2, z: -2.0, rx: 0.15, ry: -0.9, rz: -0.22, scale: 0.82, opacity: 0.96 },
    clockwork: { x: -4.8, y: -0.8, z: -5.2, rx: 0.75, ry: -1.6, rz: -0.5, scale: 0.48, opacity: 0.0 },
    meteorite: { x: -5.2, y: 1.1, z: -3.8, rx: -0.4, ry: -0.8, rz: -0.15, scale: 0.55, opacity: 0.0 },
    arcaneRing: { x: 0.0, y: -2.8, z: -3.8, rx: 1.45, ry: 0.0, rz: 0.0, scale: 0.62, opacity: 0.0 },
    disc: { x: 5.2, y: 1.8, z: -4.2, rx: 0.6, ry: -2.2, rz: 0.25, scale: 0.52, opacity: 0.0 },
    cameraX: 0.0,
    cameraY: 0.0,
    cameraZ: 8.8,
    fov: 40,
    scrollProgress: 0,
    scrollVel: 0,
  };
  let smoothVel = 0;

  // Carousel-driven rotation offset for Arcane Ring (shortest ±72° arc)
  let arcaneSpinTarget = 0;
  let arcaneSpinCurrent = 0;
  let vertexListener = null;

  // Exact 5 star-vertex anchors inside arcane-ring.glb (projected to screen px every frame)
  const starAnchors = [];
  const starProjVec = new THREE.Vector3();
  const projectedVertices = Array.from({ length: 5 }, () => ({ x: 0, y: 0, z: 0 }));
  window.__arcaneVertices = projectedVertices;
  window.__arcaneVerticesReady = false;

  // Container groups & material caches
  const slots = {};
  const matCaches = {};
  const clockSubParts = {
    outerRing: null,
    midRing: null,
    innerGimbal: null,
    gearMain: null,
    gearUpper: null,
    gearLower: null,
  };

  const applySlotOpacity = (key, alpha) => {
    const group = slots[key];
    const cache = matCaches[key];
    if (!group || !cache) return;
    const clamped = Math.max(0, Math.min(1, alpha));
    group.visible = clamped > 0.015;
    if (!group.visible) return;
    for (let i = 0; i < cache.length; i++) {
      const { mat, baseOpacity } = cache[i];
      const nextOp = baseOpacity * clamped;
      mat.opacity = nextOp;
      if (nextOp < 0.99 && !mat.transparent) {
        mat.transparent = true;
        mat.needsUpdate = true;
      } else if (nextOp >= 0.99 && !mat.userData._wasTransparent && mat.transparent && !(mat.name && mat.name.includes('Iridescent'))) {
        mat.transparent = false;
        mat.needsUpdate = true;
      }
    }
  };

  // Load all 5 finalized .glb assets in parallel
  const loader = new GLTFLoader();
  const modelKeys = Object.keys(MODEL_PATHS);
  const totalModels = modelKeys.length;
  let loadedCount = 0;
  const markLoaded = (key) => {
    loadedCount += 1;
    try {
      onLoadProgress?.(loadedCount, totalModels, key);
    } catch {}
  };
  const desiredSizes = {
    arrow: 4.5,
    clockwork: 4.15,
    meteorite: 2.05,
    arcaneRing: 5.8,
    disc: 2.95,
  };

  Object.entries(MODEL_PATHS).forEach(([key, url]) => {
    loader.load(
      url,
      (gltf) => {
        const wrapper = normalizeModel(gltf.scene, desiredSizes[key] || 3.5);
        wrapper.name = `slot_${key}`;
        scene.add(wrapper);
        slots[key] = wrapper;
        matCaches[key] = collectMeshes(wrapper);

        if (key === 'clockwork') {
          wrapper.traverse((node) => {
            if (node.name === 'Ring_Outer_Celestial') clockSubParts.outerRing = node;
            else if (node.name === 'Ring_Middle_Chapter') clockSubParts.midRing = node;
            else if (node.name === 'Ring_Inner_Gimbal') clockSubParts.innerGimbal = node;
            else if (node.name === 'Gear_Center_Main') clockSubParts.gearMain = node;
            else if (node.name === 'Gear_Upper_Right') clockSubParts.gearUpper = node;
            else if (node.name === 'Gear_Lower_Left') clockSubParts.gearLower = node;
          });
        } else if (key === 'arcaneRing') {
          const foundNodes = [];
          for (let i = 1; i <= 5; i++) {
            const node = wrapper.getObjectByName(`Arcane_Node_${i}`);
            if (node) foundNodes.push(node);
          }
          if (foundNodes.length === 5) {
            starAnchors.push(...foundNodes);
          } else {
            // Fallback exact 5-point anchors matching normalized outer diameter 5.8
            const R = 2.48;
            for (let i = 0; i < 5; i++) {
              const ang = (i * 72 * Math.PI) / 180;
              const empty = new THREE.Object3D();
              empty.position.set(Math.sin(ang) * R, Math.cos(ang) * R, 0);
              wrapper.add(empty);
              starAnchors.push(empty);
            }
          }
          window.__arcaneAnchorSource = foundNodes.length === 5 ? 'native' : 'fallback';
        }

        // Sync initial transform immediately
        const t = targets[key];
        if (t) {
          wrapper.position.set(t.x, t.y, t.z);
          wrapper.rotation.set(t.rx, t.ry, t.rz);
          wrapper.scale.setScalar(t.scale);
          applySlotOpacity(key, t.opacity);
        }
        markLoaded(key);
      },
      undefined,
      (err) => {
        console.warn(`[world3d] Failed to load ${url}:`, err);
        markLoaded(key);
      }
    );
  });

  // Gentle desktop pointer parallax
  let pointerX = 0;
  let pointerY = 0;
  let smoothPX = 0;
  let smoothPY = 0;

  const onPointerMove = (e) => {
    pointerX = (e.clientX / Math.max(window.innerWidth, 1) - 0.5) * 2;
    pointerY = (e.clientY / Math.max(window.innerHeight, 1) - 0.5) * 2;
  };
  window.addEventListener('pointermove', onPointerMove, { passive: true });

  const onResize = () => {
    const w = window.innerWidth;
    const h = Math.max(window.innerHeight, 1);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.75));
    renderer.setSize(w, h, false);
  };
  window.addEventListener('resize', onResize, { passive: true });

  let reduced = false;
  let timeFrozen = false;
  let rafId = 0;
  let disposed = false;
  let lastTime = performance.now();
  let elapsed = 0;

  const renderFrame = (now) => {
    if (disposed || document.hidden) {
      rafId = 0;
      return;
    }
    rafId = requestAnimationFrame(renderFrame);

    const dt = Math.min((now - lastTime) * 0.001, 0.05);
    lastTime = now;
    if (!reduced && !timeFrozen) elapsed += dt;

    // Smooth pointer parallax
    smoothPX += (pointerX - smoothPX) * Math.min(1, dt * 4.5);
    smoothPY += (pointerY - smoothPY) * Math.min(1, dt * 4.5);

    // Smooth dynamic Stand rim-light tinting
    currentRimColor.lerp(targetRimColor, Math.min(1, dt * 4.0));
    rimLight.color.copy(currentRimColor);

    // Smooth velocity decay for scroll-driven physics & space warp
    smoothVel += (targets.scrollVel - smoothVel) * Math.min(1, dt * 8.0);
    targets.scrollVel *= Math.pow(0.88, dt * 60);
    const velBoost = Math.min(4.5, Math.abs(smoothVel) * 0.22);

    // Camera breathing + scroll-velocity warp FOV (40 -> 44deg)
    const pScale = reduced ? 0 : 0.48;
    const camTargetX = targets.cameraX + smoothPX * pScale;
    const camTargetY = targets.cameraY - smoothPY * pScale * 0.65;
    camera.position.x += (camTargetX - camera.position.x) * Math.min(1, dt * 7.0);
    camera.position.y += (camTargetY - camera.position.y) * Math.min(1, dt * 7.0);
    camera.position.z += (targets.cameraZ - camera.position.z) * Math.min(1, dt * 6.5);
    const desiredFov = reduced ? 40 : targets.fov + velBoost * 0.9;
    if (Math.abs(desiredFov - camera.fov) > 0.03) {
      camera.fov += (desiredFov - camera.fov) * Math.min(1, dt * 6.0);
      camera.updateProjectionMatrix();
    }
    camera.lookAt(0, 0, -0.6);

    // Warp dust particles continuously along Z as user scrolls through deep space
    const posAttr = dustGeo.getAttribute('position');
    const dustShift = (smoothVel * 0.015 + 0.08 * dt) * (reduced || timeFrozen ? 0 : 1);
    for (let i = 0; i < dustCount; i++) {
      let z = posAttr.array[i * 3 + 2] + dustShift;
      if (z > 8) z -= 22;
      else if (z < -14) z += 22;
      posAttr.array[i * 3 + 2] = z;
    }
    posAttr.needsUpdate = true;
    dustPoints.rotation.y = elapsed * 0.018 + targets.scrollProgress * 0.6;

    // Frame-rate-independent exponential damping for silky Arcane Ring rotation
    const spinEase = 1 - Math.exp(-6.5 * dt);
    arcaneSpinCurrent += (arcaneSpinTarget - arcaneSpinCurrent) * spinEase;

    // Apply all 5 model slots with gentle idle levitation + scroll-driven clockwork speed
    const idleMult = reduced || timeFrozen ? 0 : 1;
    const gearMult = 1 + velBoost * 2.2;
    Object.keys(MODEL_PATHS).forEach((key, idx) => {
      const group = slots[key];
      const t = targets[key];
      if (!group || !t) return;

      const bob = Math.sin(elapsed * 0.95 + idx * 1.4) * 0.095 * idleMult;
      const isMobile = window.innerWidth <= 640;
      const mobileScale = isMobile ? 0.68 : 1.0;
      const mobileDim = isMobile ? 0.42 : 1.0;

      // Inverse parallax for background meteorite (Suggestion #5: 3-layer cosmic depth)
      const bgPx = key === 'meteorite' && !reduced ? -smoothPX * 0.65 : 0;
      const bgPy = key === 'meteorite' && !reduced ? smoothPY * 0.45 : 0;
      group.position.set(t.x * (isMobile ? 0.48 : 1) + bgPx, t.y + bob + bgPy, t.z);
      group.scale.setScalar(Math.max(0.01, t.scale * mobileScale));

      if (key === 'arrow') {
        group.rotation.set(
          t.rx + Math.sin(elapsed * 0.8) * 0.05 * idleMult,
          t.ry + Math.sin(elapsed * 0.65) * 0.18 * idleMult,
          t.rz
        );
      } else if (key === 'clockwork') {
        group.rotation.set(
          t.rx + Math.sin(elapsed * 0.6) * 0.06 * idleMult,
          t.ry + Math.sin(elapsed * 0.55) * 0.14 * idleMult,
          t.rz
        );
        if (!reduced && !timeFrozen) {
          if (clockSubParts.outerRing) clockSubParts.outerRing.rotation.z += dt * 0.08 * gearMult;
          if (clockSubParts.midRing) clockSubParts.midRing.rotation.z -= dt * 0.14 * gearMult;
          if (clockSubParts.innerGimbal) clockSubParts.innerGimbal.rotation.y += dt * 0.48 * gearMult;
          if (clockSubParts.gearMain) clockSubParts.gearMain.rotation.z += dt * 0.65 * gearMult;
          if (clockSubParts.gearUpper) clockSubParts.gearUpper.rotation.z -= dt * 0.95 * gearMult;
          if (clockSubParts.gearLower) clockSubParts.gearLower.rotation.z += dt * 0.82 * gearMult;
        }
      } else if (key === 'meteorite') {
        group.rotation.set(t.rx + Math.sin(elapsed * 0.45) * 0.14 * idleMult, t.ry + elapsed * 0.2 * idleMult, t.rz);
      } else if (key === 'arcaneRing') {
        group.rotation.set(t.rx, t.ry, t.rz + arcaneSpinCurrent);
      } else if (key === 'disc') {
        group.rotation.set(
          t.rx + Math.sin(elapsed * 0.65) * 0.07 * idleMult,
          t.ry + Math.sin(elapsed * 0.7) * 0.22 * idleMult,
          t.rz
        );
      }

      applySlotOpacity(key, t.opacity * mobileDim);
    });

    // Summon 3D shockwave ring pulse (subtle thin hairline)
    if (shockwaveActive) {
      shockwaveT += dt * 2.1;
      const s = 0.6 + shockwaveT * 5.2;
      shockwaveMesh.scale.setScalar(s);
      waveMat.opacity = Math.max(0, (1 - shockwaveT) * 0.42);
      if (shockwaveT >= 1) {
        shockwaveActive = false;
        waveMat.opacity = 0;
      }
    }

    // Project exact 5 3D star-point vertices to viewport pixel coords
    const arcaneGroup = slots.arcaneRing;
    if (arcaneGroup && starAnchors.length === 5) {
      arcaneGroup.updateWorldMatrix(true, true);
      camera.updateMatrixWorld(true);
      const vw = window.innerWidth;
      const vh = window.innerHeight;
      for (let i = 0; i < 5; i++) {
        starAnchors[i].getWorldPosition(starProjVec);
        starProjVec.project(camera);
        projectedVertices[i].x = (starProjVec.x * 0.5 + 0.5) * vw;
        projectedVertices[i].y = (-starProjVec.y * 0.5 + 0.5) * vh;
        projectedVertices[i].z = starProjVec.z;
      }
      window.__arcaneVerticesReady = arcaneGroup.visible && (targets.arcaneRing.opacity > 0.08);
      window.__arcaneOpacity = targets.arcaneRing.opacity;
      if (vertexListener) {
        vertexListener(projectedVertices, window.__arcaneVerticesReady, dt);
      }
    }

    renderer.render(scene, camera);
  };

  const onVisibilityChange = () => {
    if (disposed) return;
    if (document.hidden) {
      if (rafId) {
        cancelAnimationFrame(rafId);
        rafId = 0;
      }
    } else if (!rafId) {
      lastTime = performance.now();
      rafId = requestAnimationFrame(renderFrame);
    }
  };
  document.addEventListener('visibilitychange', onVisibilityChange);

  rafId = requestAnimationFrame(renderFrame);

  return {
    targets,
    setVertexListener(fn) {
      vertexListener = typeof fn === 'function' ? fn : null;
    },
    onCarouselRotate(index, accentHex) {
      const step = (Math.PI * 2) / 5;
      const desired = -index * step;
      // Compute shortest signed angular delta (always ±72° or ±144°, never 288°!)
      let delta = desired - arcaneSpinTarget;
      while (delta > Math.PI) delta -= Math.PI * 2;
      while (delta < -Math.PI) delta += Math.PI * 2;
      arcaneSpinTarget += delta;
      if (accentHex) targetRimColor.set(accentHex);
    },
    triggerSummonShockwave(accentHex) {
      if (reduced) return;
      if (accentHex) {
        targetRimColor.set(accentHex);
        waveMat.color.set(accentHex);
      }
      shockwaveT = 0;
      shockwaveActive = true;
      shockwaveMesh.scale.setScalar(0.6);
      waveMat.opacity = 0.85;
    },
    setReduced(nextReduced) {
      reduced = Boolean(nextReduced);
    },
    setTimeFrozen(flag) {
      timeFrozen = Boolean(flag);
    },
    setStaticChapter(chapterIdx) {
      if (!reduced) return;
      targets.arrow.opacity = chapterIdx === 0 ? 0.72 : 0;
      targets.arrow.x = 2.1;
      targets.arrow.y = 0.05;
      targets.clockwork.opacity = chapterIdx === 1 ? 0.42 : 0;
      targets.clockwork.x = -2.25;
      targets.clockwork.z = -1.8;
      targets.arcaneRing.opacity = chapterIdx === 2 ? 0.45 : 0;
      targets.arcaneRing.z = -1.6;
      targets.meteorite.opacity = chapterIdx === 2 ? 0.45 : 0;
      targets.meteorite.x = -3.3;
      targets.disc.opacity = chapterIdx === 3 ? 0.72 : 0;
      targets.disc.x = 2.35;
      targets.disc.z = -0.6;
    },
    resize: onResize,
    dispose() {
      disposed = true;
      if (rafId) cancelAnimationFrame(rafId);
      rafId = 0;
      document.removeEventListener('visibilitychange', onVisibilityChange);
      window.removeEventListener('pointermove', onPointerMove);
      window.removeEventListener('resize', onResize);
      pmrem.dispose();
      envTex.dispose();
      dustGeo.dispose();
      dustMat.dispose();
      waveGeo.dispose();
      waveMat.dispose();
      renderer.dispose();
    },
  };
}
