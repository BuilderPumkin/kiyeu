import fs from 'node:fs';
import path from 'node:path';
import sharp from 'sharp';

const OBJECTS = [
  'stand-arrow-3d',
  'clockwork-3d',
  'meteor-shard-3d',
  'memory-disc-3d',
];

const RAW_DIR = path.resolve('scratch_objects');
const OUT_DIR = path.resolve('public/images/objects');

function isBorderGreen(r, g, b) {
  const maxRB = Math.max(r, b);
  return g > 85 && (g - maxRB) > 28 && g > r * 1.14 && g > b * 1.14;
}

function isPureNeonPocket(r, g, b) {
  const maxRB = Math.max(r, b);
  return g > 175 && r < 95 && b < 95 && (g - maxRB) > 95;
}

async function keyObject(name) {
  const candidates = ['.png', '.jpg', '.jpeg', '.webp'].map((ext) => path.join(RAW_DIR, `${name}${ext}`));
  const inPath = candidates.find((p) => fs.existsSync(p));
  if (!inPath) throw new Error(`Missing raw object image for ${name}`);

  const { data, info } = await sharp(inPath)
    .ensureAlpha()
    .raw()
    .toBuffer({ resolveWithObject: true });

  const { width, height } = info;
  const total = width * height;
  const bgMask = new Uint8Array(total);
  const visited = new Uint8Array(total);

  const queue = new Int32Array(total);
  let head = 0;
  let tail = 0;

  const tryPush = (x, y) => {
    if (x < 0 || x >= width || y < 0 || y >= height) return;
    const idx = y * width + x;
    if (visited[idx]) return;
    visited[idx] = 1;
    const p = idx * 4;
    if (isBorderGreen(data[p], data[p + 1], data[p + 2])) {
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

  for (let idx = 0; idx < total; idx++) {
    if (bgMask[idx]) continue;
    const p = idx * 4;
    if (isPureNeonPocket(data[p], data[p + 1], data[p + 2])) {
      bgMask[idx] = 1;
    }
  }

  for (let idx = 0; idx < total; idx++) {
    if (bgMask[idx]) data[idx * 4 + 3] = 0;
  }

  const nearBg = (x, y, rad) => {
    for (let dy = -rad; dy <= rad; dy++) {
      for (let dx = -rad; dx <= rad; dx++) {
        const nx = x + dx;
        const ny = y + dy;
        if (nx >= 0 && nx < width && ny >= 0 && ny < height && bgMask[ny * width + nx]) return true;
      }
    }
    return false;
  };

  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      const idx = y * width + x;
      if (bgMask[idx] || !nearBg(x, y, 2)) continue;
      const p = idx * 4;
      const maxRB = Math.max(data[p], data[p + 2]);
      const ex = data[p + 1] - maxRB;
      if (ex > 0) data[p + 1] = maxRB;
      if (nearBg(x, y, 1) && ex > 16) {
        data[p + 3] = Math.max(0, Math.min(255, Math.round(255 - ex * 2.1)));
      }
    }
  }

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

  const pad = 12;
  const cx = Math.max(0, minX - pad);
  const cy = Math.max(0, minY - pad);
  const cw = Math.min(width - cx, maxX - cx + 1 + pad);
  const ch = Math.min(height - cy, maxY - cy + 1 + pad);

  const outPath = path.join(OUT_DIR, `${name}.webp`);
  await sharp(data, { raw: { width, height, channels: 4 } })
    .extract({ left: cx, top: cy, width: cw, height: ch })
    .resize({ width: 620, height: 620, fit: 'inside', withoutEnlargement: true })
    .webp({ quality: 86, alphaQuality: 92, effort: 6 })
    .toFile(outPath);

  const stat = fs.statSync(outPath);
  const verify = await sharp(fs.readFileSync(outPath)).ensureAlpha().raw().toBuffer({ resolveWithObject: true });
  const corners = [
    verify.data[3],
    verify.data[(verify.info.width - 1) * 4 + 3],
    verify.data[((verify.info.height - 1) * verify.info.width) * 4 + 3],
    verify.data[((verify.info.height - 1) * verify.info.width + (verify.info.width - 1)) * 4 + 3],
  ];
  console.log(`3D OBJECT OK: ${name}.webp ${verify.info.width}x${verify.info.height} ${(stat.size / 1024).toFixed(1)}KB corners=[${corners.join(',')}]`);
}

fs.mkdirSync(OUT_DIR, { recursive: true });
for (const name of OBJECTS) {
  await keyObject(name);
}
