import fs from 'node:fs';
import path from 'node:path';
import sharp from 'sharp';

const STAND_NAMES = [
  'twoh',
  'sp-requiem-orange',
  'chariot-requiem',
  'wonder-of-u',
  'made-in-heaven',
];

const RAW_DIR = path.resolve('scratch_raw');
const OUT_CHAR_DIR = path.resolve('public/images/characters');
const OUT_BACK_PATH = path.resolve('public/images/gacha-back.webp');

function isChromaGreen(r, g, b, strict = false) {
  const maxRB = Math.max(r, b);
  if (strict) {
    return g > 145 && r < 110 && b < 110 && (g - maxRB) > 65;
  }
  return g > 85 && (g - maxRB) > 26 && g > r * 1.14 && g > b * 1.14;
}

async function processCharacter(name) {
  const inCandidates = ['.png', '.jpg', '.jpeg', '.webp'].map((ext) => path.join(RAW_DIR, `${name}${ext}`));
  const inPath = inCandidates.find((p) => fs.existsSync(p));
  if (!inPath) throw new Error(`Missing raw image for ${name}`);

  const { data, info } = await sharp(inPath)
    .ensureAlpha()
    .raw()
    .toBuffer({ resolveWithObject: true });

  const { width, height } = info;
  const total = width * height;
  const bgMask = new Uint8Array(total);
  const visited = new Uint8Array(total);

  // 1. BFS flood fill from all 4 borders
  const queue = new Int32Array(total);
  let head = 0;
  let tail = 0;

  const tryPush = (x, y) => {
    if (x < 0 || x >= width || y < 0 || y >= height) return;
    const idx = y * width + x;
    if (visited[idx]) return;
    visited[idx] = 1;
    const p = idx * 4;
    if (isChromaGreen(data[p], data[p + 1], data[p + 2], false)) {
      bgMask[idx] = 1;
      queue[tail++] = idx;
    }
  };

  for (let x = 0; x < width; x++) {
    tryPush(x, 0);
    tryPush(x, height - 1);
  }
  for (let y = 0; y < height; y++) {
    tryPush(0, y);
    tryPush(width - 1, y);
  }

  while (head < tail) {
    const idx = queue[head++];
    const x = idx % width;
    const y = (idx - x) / width;
    tryPush(x + 1, y);
    tryPush(x - 1, y);
    tryPush(x, y + 1);
    tryPush(x, y - 1);
  }

  // 2. Enclosed pure neon green pockets
  for (let idx = 0; idx < total; idx++) {
    if (bgMask[idx]) continue;
    const p = idx * 4;
    if (isChromaGreen(data[p], data[p + 1], data[p + 2], true)) {
      bgMask[idx] = 1;
    }
  }

  for (let idx = 0; idx < total; idx++) {
    if (bgMask[idx]) data[idx * 4 + 3] = 0;
  }

  const isNearTransparent = (x, y, radius) => {
    for (let dy = -radius; dy <= radius; dy++) {
      for (let dx = -radius; dx <= radius; dx++) {
        const nx = x + dx;
        const ny = y + dy;
        if (nx < 0 || nx >= width || ny < 0 || ny >= height) continue;
        if (bgMask[ny * width + nx]) return true;
      }
    }
    return false;
  };

  // 3. Green spill suppression & 1px anti-alias feathering
  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      const idx = y * width + x;
      if (bgMask[idx]) continue;
      if (isNearTransparent(x, y, 2)) {
        const p = idx * 4;
        const r = data[p];
        const g = data[p + 1];
        const b = data[p + 2];
        const maxRB = Math.max(r, b);
        const greenExcess = g - maxRB;
        if (greenExcess > 0) data[p + 1] = maxRB;
        if (isNearTransparent(x, y, 1) && greenExcess > 18) {
          data[p + 3] = Math.max(0, Math.min(255, Math.round(255 - greenExcess * 2.1)));
        }
      }
    }
  }

  // 4. Trim excess empty margin while preserving generous headroom
  let minX = width;
  let minY = height;
  let maxX = -1;
  let maxY = -1;
  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      if (data[(y * width + x) * 4 + 3] > 24) {
        if (x < minX) minX = x;
        if (x > maxX) maxX = x;
        if (y < minY) minY = y;
        if (y > maxY) maxY = y;
      }
    }
  }

  const cropX = Math.max(0, minX - 12);
  const cropY = Math.max(0, minY - 14);
  const cropW = Math.min(width - cropX, maxX - cropX + 1 + 12);
  const cropH = Math.min(height - cropY, maxY - cropY + 1 + 6);

  const outPath = path.join(OUT_CHAR_DIR, `${name}.webp`);
  await sharp(data, { raw: { width, height, channels: 4 } })
    .extract({ left: cropX, top: cropY, width: cropW, height: cropH })
    .resize({ height: 720, withoutEnlargement: true })
    .webp({ quality: 84, alphaQuality: 90, effort: 5 })
    .toFile(outPath);

  const stat = fs.statSync(outPath);
  console.log(`WebP character OK: ${name}.webp (${(stat.size / 1024).toFixed(1)} KB)`);
}

async function processGachaBack() {
  const inCandidates = ['.png', '.jpg', '.jpeg', '.webp'].map((ext) => path.join(RAW_DIR, `gacha-back${ext}`));
  const inPath = inCandidates.find((p) => fs.existsSync(p));
  if (!inPath) return;

  await sharp(inPath)
    .resize({ width: 560, withoutEnlargement: true })
    .webp({ quality: 84, effort: 5 })
    .toFile(OUT_BACK_PATH);

  const stat = fs.statSync(OUT_BACK_PATH);
  console.log(`WebP gacha-back OK: gacha-back.webp (${(stat.size / 1024).toFixed(1)} KB)`);
}

fs.mkdirSync(OUT_CHAR_DIR, { recursive: true });
await processGachaBack();
for (const name of STAND_NAMES) {
  await processCharacter(name);
}
